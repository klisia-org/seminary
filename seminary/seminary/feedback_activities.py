# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Feedback from others: 360-style activities (decisions/128).

A student names people who know their life and ministry, by the roles the
instructor set (with a minimum and maximum each), and sends. Sending creates the
student's `Feedback Activity Submission` and one `Feedback Request` per contact,
and emails each contact a link to `/feedback/<token>` (tokens as in
`link_tokens`). Contacts answer the activity's questions and, when it has a
rubric, pick a level per criterion, without an account.

The student sees each request's status, never its content. Only the section's
instructors and the student's competency evaluators read the answers. The
instructor grades per the activity's `grading` and records a debrief: written,
a call or a meeting.

Every link stops working after the section's `feedback_closes_on` (or the
student's own extended date). The daily job reminds contacts once, a few days
before, and expires what nobody answered.
"""

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import (
	add_days,
	cint,
	cstr,
	date_diff,
	flt,
	get_datetime,
	get_url,
	getdate,
	now_datetime,
	today,
	validate_email_address,
)

from seminary.seminary import application_form, deadlines, link_tokens

SCAC = "Scheduled Course Assess Criteria"
ACTIVITY = "Feedback Activity"
SUBMISSION = "Feedback Activity Submission"
REQ = "Feedback Request"
OPEN = "Requested"
# A request the student may fix or replace while feedback is open.
CHANGEABLE = (OPEN, "Declined", "Expired")
TEMPLATE_REQUEST = "feedback-request"
TEMPLATE_REMINDER = "feedback-reminder"
REMIND_DAYS_BEFORE = 3
MAX_CONTACTS = 30
USED_FOR = "Feedback"
GRADED, COMPLETION, NOT_GRADED = "Graded", "Complete/Incomplete", "Not graded"


# --------------------------------------------------------------------------- #
# The activity
# --------------------------------------------------------------------------- #
def check_questions(doc):
	"""Questions come from the pool's feedback questions (decisions/128 §1)."""
	names = [r.question for r in doc.get("questions") or [] if r.question]
	if len(names) != len(set(names)):
		frappe.throw(_("A question is listed twice."))
	if not names:
		return
	pool = {
		q.name: q
		for q in frappe.get_all(
			application_form.QUESTION,
			filters={"name": ["in", names]},
			fields=["name", "question", "used_for", "answer_type"],
		)
	}
	for name in names:
		q = pool.get(name)
		if not q:
			continue
		if q.answer_type == application_form.TABLE_SECTION:
			frappe.throw(
				_("{0} is a table on the application form and cannot be asked here.").format(q.question)
			)
		if q.used_for != USED_FOR:
			frappe.throw(_("{0} is not a feedback question.").format(q.question))


def _activity(name):
	act = frappe.db.get_value(
		ACTIVITY,
		name,
		["name", "title", "course", "grading", "self_rating", "instructions", "contact_intro", "rubric"],
		as_dict=True,
	)
	if not act:
		frappe.throw(_("Feedback activity not found."), frappe.DoesNotExistError)
	return act


def questions(activity):
	"""The activity's questions joined to the pool, in order; inactive ones left out."""
	rows = frappe.get_all(
		"Program Application Question",
		filters={"parent": activity, "parenttype": ACTIVITY, "parentfield": "questions"},
		fields=["question", "required"],
		order_by="idx asc",
	)
	if not rows:
		return []
	pool = {
		q.name: q
		for q in frappe.get_all(
			application_form.QUESTION,
			filters={"name": ["in", [r.question for r in rows]], "is_active": 1},
			fields=["name", "question", "answer_type", "options", "group_label", "help_text"],
		)
	}
	out = []
	for r in rows:
		q = pool.get(r.question)
		if q and q.answer_type != application_form.TABLE_SECTION:
			out.append(frappe._dict(q, required=cint(r.required)))
	return out


def _question_payload(activity):
	return [
		{
			"question": q.name,
			"label": _(q.question),
			"answer_type": q.answer_type,
			"choices": [{"value": c, "label": _(c)} for c in application_form.choices(q)],
			"group": _(q.group_label) if q.group_label else "",
			"help": _(q.help_text) if q.help_text else "",
			"required": q.required,
		}
		for q in questions(activity)
	]


def roles(activity):
	return frappe.get_all(
		"Feedback Contact Role",
		filters={"parent": activity, "parenttype": ACTIVITY},
		fields=["role_label", "description", "min_contacts", "max_contacts"],
		order_by="idx asc",
	)


def criteria(rubric):
	"""The rubric's criteria with their levels, lowest first, without points."""
	from seminary.seminary.oral_activities import rubric_criteria

	return rubric_criteria(rubric) if rubric else []


# --------------------------------------------------------------------------- #
# Rows and dates
# --------------------------------------------------------------------------- #
def _scac_for(course, activity):
	name = frappe.db.get_value(
		SCAC, {"parent": course, "parenttype": "Course Schedule", "feedback": activity}
	)
	if not name:
		frappe.throw(
			_("This feedback activity is not part of the section's grading."),
			frappe.DoesNotExistError,
		)
	return name


@frappe.whitelist()
def gradeable(course: str, activity: str):
	return bool(
		frappe.db.exists(SCAC, {"parent": course, "parenttype": "Course Schedule", "feedback": activity})
	)


def closes_on(course_assess, submission=None):
	"""The last day contacts may answer: the student's own date, or the section's."""
	if submission:
		own = frappe.db.get_value(SUBMISSION, submission, "closes_on_override")
		if own:
			return getdate(own)
	value = frappe.db.get_value(SCAC, course_assess, "feedback_closes_on")
	return getdate(value) if value else None


def _is_open(close):
	return bool(close) and getdate(close) >= getdate(today())


# --------------------------------------------------------------------------- #
# Grading (decisions/128 §6)
# --------------------------------------------------------------------------- #
def apply_grade(doc):
	"""validate: the grade the activity's grading asks for, as a percentage."""
	mode = frappe.db.get_value(ACTIVITY, doc.feedback_activity, "grading") or GRADED
	if mode == COMPLETION:
		doc.grade = None
		doc.percentage = {"Complete": 100.0, "Incomplete": 0.0}.get(doc.completion)
	elif mode == NOT_GRADED:
		doc.grade = doc.percentage = None
		doc.completion = None
	else:
		doc.completion = None
		doc.percentage = flt(doc.grade) if doc.grade not in (None, "") else None


def to_card(doc, method=None):
	"""on_update: the gradebook cell. A *Not graded* activity is excused for the
	student once the instructor marks it done, so it never counts."""
	from seminary.seminary import api

	mode = frappe.db.get_value(ACTIVITY, doc.feedback_activity, "grading") or GRADED
	if mode != NOT_GRADED:
		api.quizresult_to_card(doc, method)
		return
	if doc.status != "Graded" or doc.extra_credit or not doc.course_assess:
		return
	card = frappe.db.get_value(
		"Course Assess Results Detail",
		{"assessment_criteria": doc.course_assess, "student_card": doc.student},
		["name", "excused"],
		as_dict=True,
	)
	if card and not card.excused:
		from seminary.seminary.gradebook_weights import set_excused

		try:
			set_excused(card=card.name, excused=1, reason=_("Not graded"))
		except frappe.ValidationError:
			# Grades already sent: the cell stays as it was.
			frappe.clear_last_message()


# --------------------------------------------------------------------------- #
# Messages
# --------------------------------------------------------------------------- #
def _school_name():
	return (
		frappe.db.get_single_value("Website Settings", "app_name") or frappe.db.get_default("company") or ""
	)


def send_request(doc, template=TEMPLATE_REQUEST, keep_old=True):
	"""Email the contact a link. A missing template or a send failure is logged
	and never stops the student."""
	from seminary.seminary import comms

	if not (doc.email and frappe.db.exists("Communication Template", template)):
		return None
	token = link_tokens.issue(doc, keep_old=keep_old)
	course_title = frappe.db.get_value("Course Schedule", doc.course, "title") or doc.course
	try:
		log = comms.send(
			None,
			template,
			to_address=doc.email,
			channel="Email",
			reference_doctype=REQ,
			reference_name=doc.name,
			# A hash of the secret, never the token: the dedupe key is readable.
			dedupe_key=f"{template}-{doc.name}-{link_tokens.digest(token)[:16]}",
			context={
				"contact": doc.full_name,
				"student": doc.student_name or frappe.db.get_value("Student", doc.student, "student_name"),
				"course": course_title,
				"role": doc.contact_role,
				"school": _school_name(),
				"url": get_url(f"/feedback/{token}"),
				"expires": frappe.format(doc.expires_on, "Date") if doc.expires_on else "",
			},
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), f"feedback request {doc.name}: send failed")
		return None
	doc.db_set("last_sent_on", now_datetime(), update_modified=False)
	return log


def _set(doc, **values):
	doc.update(values)
	doc.flags.from_feedback = True
	doc.save(ignore_permissions=True)


# --------------------------------------------------------------------------- #
# The student (decisions/128 §3)
# --------------------------------------------------------------------------- #
def _me():
	from seminary.seminary.guards import current_student

	student = current_student()
	if not student:
		frappe.throw(_("Only students can do this."), frappe.PermissionError)
	return student


def _on_roster(course, student):
	if not frappe.db.exists(
		"Scheduled Course Roster", {"course_sc": course, "student": student, "active": 1}
	):
		frappe.throw(_("You are not enrolled in this section."), frappe.PermissionError)


def _own_submission(name):
	student = _me()
	if not frappe.db.exists(SUBMISSION, name):
		frappe.throw(_("This is not your activity."), frappe.PermissionError)
	doc = frappe.get_doc(SUBMISSION, name)
	if doc.student != student:
		frappe.throw(_("This is not your activity."), frappe.PermissionError)
	return doc


def _requests(submission, include_cancelled=False):
	filters = {"submission": submission}
	if not include_cancelled:
		filters["status"] = ["!=", "Cancelled"]
	return frappe.get_all(
		REQ,
		filters=filters,
		fields=[
			"name",
			"full_name",
			"email",
			"contact_role",
			"relation",
			"status",
			"received_on",
			"requested_on",
		],
		order_by="creation asc",
	)


@frappe.whitelist()
def my_state(course: str, activity: str):
	"""What the student sees: the activity, their contacts' statuses, and once
	graded the grade, comments and debrief. Never a contact's answers."""
	if not gradeable(course, activity):
		return {"gradeable": False}
	student = _me()
	_on_roster(course, student)
	act = _activity(activity)
	scac = _scac_for(course, activity)
	dates = deadlines.effective(scac, student)
	sub = frappe.db.get_value(
		SUBMISSION,
		{"course_assess": scac, "student": student},
		[
			"name",
			"status",
			"grade",
			"completion",
			"comments",
			"submitted_on",
			"late",
			"debrief_mode",
			"debrief_on",
			"debrief_place",
		],
		as_dict=True,
	)
	close = closes_on(scac, sub.name if sub else None)
	requests = []
	if sub:
		if sub.status != "Graded":
			sub.grade = sub.completion = sub.comments = None
		for r in _requests(sub.name):
			r.can_change = _is_open(close) and r.status in CHANGEABLE
			r.pop("received_on", None)
			requests.append(r)
	return {
		"gradeable": True,
		"scac": scac,
		"title": act.title,
		"instructions": act.instructions,
		"grading": act.grading or GRADED,
		"self_rating": cint(act.self_rating),
		"roles": roles(activity),
		"questions": _question_payload(activity) if cint(act.self_rating) and not sub else [],
		"criteria": criteria(act.rubric) if cint(act.self_rating) and not sub else [],
		"due_date": dates.due_date if dates else None,
		"closes_on": close,
		"open": _is_open(close),
		"submission": sub,
		"requests": requests,
	}


def _clean_contact(full_name, email, relation=None):
	full_name = cstr(full_name).strip()[:140]
	email = cstr(email).strip()
	if not full_name or not validate_email_address(email):
		frappe.throw(_("Give each contact's name and an email address."))
	return full_name, email.lower(), cstr(relation).strip()[:140] or None


def _check_role(activity, role, counts, adding=1):
	spec = next((r for r in roles(activity) if r.role_label == role), None)
	if not spec:
		frappe.throw(_("Choose a role for each contact."))
	if counts.get(role, 0) + adding > cint(spec.max_contacts):
		frappe.throw(_("You can name at most {0} for {1}.").format(cint(spec.max_contacts), role))
	return spec


def _check_answers(activity, given):
	"""The student's own answers, checked as the contact's are."""
	given = {cstr(k): cstr(v).strip() for k, v in (given or {}).items()}
	rows = []
	for q in questions(activity):
		value = given.get(q.name, "")
		if q.answer_type == "Check":
			value = "1" if value in ("1", "true", "True", "on") else ("0" if value else "")
		if q.required and application_form._empty(q, value):
			frappe.throw(_("{0} is required.").format(_(q.question)), title=_("Missing information"))
		if value:
			application_form._check_value(q, value)
		rows.append(
			{
				"question": q.name,
				"question_label": q.question,
				"group_label": q.group_label,
				"answer": value[:20000],
			}
		)
	return rows


def _check_levels(rubric, given, required=True):
	"""A level for every rubric criterion, from that criterion's own levels."""
	given = {cstr(k): cstr(v).strip() for k, v in (given or {}).items()}
	rows = []
	for c in criteria(rubric):
		level = given.get(c["criterion_code"], "")
		allowed = [lv["label"] for lv in c["levels"]]
		if not level:
			if required:
				frappe.throw(_("Choose a level for {0}.").format(c["title"]), title=_("Missing information"))
			continue
		if level not in allowed:
			frappe.throw(_("{0}: choose one of the levels.").format(c["title"]))
		rows.append({"criterion_code": c["criterion_code"], "criterion": c["title"], "level": level})
	return rows


def _new_request(sub, full_name, email, role, relation, expires):
	doc = frappe.get_doc(
		{
			"doctype": REQ,
			"submission": sub.name,
			"feedback_activity": sub.feedback_activity,
			"course": sub.course,
			"student": sub.student,
			"status": OPEN,
			"full_name": full_name,
			"email": email,
			"contact_role": role,
			"relation": relation,
			"requested_on": now_datetime(),
			"expires_on": expires,
		}
	)
	doc.flags.from_feedback = True
	doc.insert(ignore_permissions=True)
	send_request(doc)
	return doc


@frappe.whitelist(methods=["POST"])
def send(
	course: str,
	activity: str,
	contacts: str | list,
	answers: str | dict | None = None,
	levels: str | dict | None = None,
):
	"""The student sends their requests, with their self-rating when the
	activity asks for one. Each role's minimum must be met."""
	student = _me()
	_on_roster(course, student)
	act = _activity(activity)
	scac = _scac_for(course, activity)
	if frappe.db.exists(SUBMISSION, {"course_assess": scac, "student": student}):
		frappe.throw(_("You have already sent your requests. Add or change contacts below."))
	close = closes_on(scac)
	if not close:
		frappe.throw(_("Your instructor has not yet set when feedback closes. Try again later."))
	if not _is_open(close):
		frappe.throw(_("Feedback for this activity closed on {0}.").format(frappe.format(close, "Date")))
	dates = deadlines.effective(scac, student)
	if dates:
		deadlines.assert_open(dates)

	contacts = frappe.parse_json(contacts) if isinstance(contacts, str) else contacts
	if not isinstance(contacts, list) or not contacts:
		frappe.throw(_("Name at least one contact."))
	if len(contacts) > MAX_CONTACTS:
		frappe.throw(_("Name at most {0} contacts.").format(MAX_CONTACTS))
	cleaned, counts, emails = [], {}, set()
	for c in contacts:
		c = frappe._dict(c or {})
		full_name, email, relation = _clean_contact(c.full_name, c.email, c.relation)
		if email in emails:
			frappe.throw(_("{0} is named twice.").format(email))
		emails.add(email)
		_check_role(activity, c.role, counts)
		counts[c.role] = counts.get(c.role, 0) + 1
		cleaned.append((full_name, email, c.role, relation))
	for spec in roles(activity):
		if counts.get(spec.role_label, 0) < cint(spec.min_contacts):
			frappe.throw(
				_("Name at least {0} for {1}.").format(cint(spec.min_contacts), spec.role_label),
				title=_("Missing information"),
			)

	self_answers, self_levels = [], []
	if cint(act.self_rating):
		self_answers = _check_answers(
			activity, frappe.parse_json(answers) if isinstance(answers, str) else answers
		)
		self_levels = _check_levels(
			act.rubric, frappe.parse_json(levels) if isinstance(levels, str) else levels
		)

	at = now_datetime()
	sub = frappe.get_doc(
		{
			"doctype": SUBMISSION,
			"feedback_activity": activity,
			"course": course,
			"course_assess": scac,
			"member": frappe.session.user,
			"student": student,
			"submitted_on": at,
			"late": deadlines.seconds_late(dates, at) if dates else 0,
		}
	)
	sub.set("self_answers", self_answers)
	sub.set("self_levels", self_levels)
	sub.insert(ignore_permissions=True)
	for full_name, email, role, relation in cleaned:
		_new_request(sub, full_name, email, role, relation, close)
	return {"submission": sub.name}


@frappe.whitelist(methods=["POST"])
def add_contact(submission: str, full_name: str, email: str, role: str, relation: str | None = None):
	"""Another contact, within the role's maximum, while feedback is open."""
	sub = _own_submission(submission)
	close = closes_on(sub.course_assess, sub.name)
	if not _is_open(close):
		frappe.throw(_("Feedback for this activity has closed."))
	full_name, email, relation = _clean_contact(full_name, email, relation)
	current = _requests(sub.name)
	if any(r.email == email for r in current):
		frappe.throw(_("{0} is already one of your contacts.").format(email))
	counts = {}
	for r in current:
		counts[r.contact_role] = counts.get(r.contact_role, 0) + 1
	_check_role(sub.feedback_activity, role, counts)
	if len(current) >= MAX_CONTACTS:
		frappe.throw(_("Name at most {0} contacts.").format(MAX_CONTACTS))
	return {"request": _new_request(sub, full_name, email, role, relation, close).name}


@frappe.whitelist(methods=["POST"])
def change_contact(request: str, full_name: str, email: str, relation: str | None = None):
	"""Fix a contact's email (a new link; the old ones stop), or name someone
	else in the same role in place of one who declined or did not answer."""
	_me()
	if not frappe.db.exists(REQ, request):
		frappe.throw(_("This is not your activity."), frappe.PermissionError)
	req = frappe.get_doc(REQ, request)
	sub = _own_submission(req.submission)
	close = closes_on(sub.course_assess, sub.name)
	if not _is_open(close) or req.status not in CHANGEABLE:
		frappe.throw(_("This contact can no longer be changed."))
	full_name, email, relation = _clean_contact(full_name, email, relation)
	if req.status == OPEN and full_name.lower() == cstr(req.full_name).strip().lower():
		_set(req, email=email, relation=relation or req.relation, reminders_sent=0, expires_on=close)
		send_request(req, keep_old=False)
		return {"request": req.name}
	if any(r.email == email and r.name != req.name for r in _requests(sub.name)):
		frappe.throw(_("{0} is already one of your contacts.").format(email))
	# An open request is cancelled; a declined or expired one keeps its status
	# as the record, and drops off the student's list once replaced.
	link_tokens.clear(req)
	_set(req, status="Cancelled", staff_note=_("Replaced by the student."))
	new = _new_request(sub, full_name, email, req.contact_role, relation, close)
	return {"request": new.name}


# --------------------------------------------------------------------------- #
# The contact's page (guest, decisions/128 §4)
# --------------------------------------------------------------------------- #
def lookup(token):
	"""The open request a token opens, or None. Wrong, old, expired and
	settled tokens all give None, so the page can't tell them apart."""
	name = link_tokens.record_name(token)
	if not name:
		return None
	row = frappe.db.get_value(REQ, name, ["status", "token_hashes", "expires_on"], as_dict=True)
	if not row or row.status != OPEN or not link_tokens.matches(token, row.token_hashes):
		return None
	if not row.expires_on or getdate(row.expires_on) < getdate(today()):
		return None
	return frappe.get_doc(REQ, name)


def page(token):
	"""What /feedback/<token> shows, or None for any link that doesn't open."""
	doc = lookup(token)
	if not doc:
		return None
	act = _activity(doc.feedback_activity)
	return frappe._dict(
		contact=doc.full_name,
		student=doc.student_name or frappe.db.get_value("Student", doc.student, "student_name"),
		course=frappe.db.get_value("Course Schedule", doc.course, "title") or "",
		role=doc.contact_role,
		school=_school_name(),
		intro=act.contact_intro or "",
		expires_on=doc.expires_on,
		questions=[frappe._dict(q) for q in _question_payload(act.name)],
		criteria=criteria(act.rubric),
	)


def _invalid():
	frappe.throw(_("This link is not valid any more."), frappe.PermissionError)


def _ip():
	return cstr(getattr(frappe.local, "request_ip", "") or "")[:64]


# The token is the contact's authorization; rate-limited per token, so rotating
# addresses buys no more guesses.
@frappe.whitelist(allow_guest=True, methods=["POST"])  # nosemgrep
@rate_limit(key="token", limit=20, seconds=3600)
def submit(
	token: str,
	confirmed: str | int | None = None,
	answers: str | dict | None = None,
	levels: str | dict | None = None,
):
	"""The contact sends their feedback. It can't be changed afterwards."""
	doc = lookup(token)
	if not doc:
		_invalid()
	if not cint(confirmed) and cstr(confirmed).lower() not in ("true", "on"):
		frappe.throw(_("Confirm that you are {0}.").format(doc.full_name))
	act = _activity(doc.feedback_activity)
	rows = _check_answers(act.name, frappe.parse_json(answers) if isinstance(answers, str) else answers)
	level_rows = _check_levels(act.rubric, frappe.parse_json(levels) if isinstance(levels, str) else levels)
	if not any(r["answer"] for r in rows) and not level_rows:
		frappe.throw(_("Answer at least one question."), title=_("Missing information"))
	doc.set("answers", rows)
	doc.set("levels", level_rows)
	_set(
		doc,
		status="Received",
		received_on=now_datetime(),
		confirmed_name=doc.full_name,
		submitted_ip=_ip(),
	)
	link_tokens.clear(doc)
	return {"status": doc.status}


@frappe.whitelist(allow_guest=True, methods=["POST"])  # nosemgrep
@rate_limit(key="token", limit=20, seconds=3600)
def decline(token: str, reason: str | None = None):
	"""The contact can't give feedback. The student sees it and can name someone else."""
	doc = lookup(token)
	if not doc:
		_invalid()
	_set(doc, status="Declined", decline_reason=cstr(reason).strip()[:1000] or None, submitted_ip=_ip())
	link_tokens.clear(doc)
	return {"status": doc.status}


# --------------------------------------------------------------------------- #
# Who reads the answers (decisions/128 §7)
# --------------------------------------------------------------------------- #
def may_read(course, student, user=None):
	"""The section's own instructors and the student's evaluators (decisions/128
	§7). Not the student, not observers, and not school roles by themselves:
	a Program Chair reads only on sections they teach. System Manager keeps
	access for support."""
	from seminary.seminary.guards import own_course_schedules, section_mentees

	user = user or frappe.session.user
	if user == "Administrator" or "System Manager" in frappe.get_roles(user):
		return True
	if course and course in own_course_schedules(user):
		return True
	return bool(student) and student in section_mentees(course, user)


def _require_reader(course, student):
	if not may_read(course, student):
		frappe.throw(_("You are not on the teaching staff of this section."), frappe.PermissionError)


def _require_role():
	"""Teaching staff only, before any record is looked up."""
	from seminary.seminary.guards import require_grader

	require_grader()


def _require_grader(course):
	from seminary.seminary.guards import GRADE, require_grader, require_section_capability

	require_grader()
	require_section_capability(course, GRADE)


def has_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if user == "Administrator" or "System Manager" in frappe.get_roles(user):
		return True
	if ptype not in (None, "read", "print", "report", "export"):
		return False
	return may_read(doc.get("course"), doc.get("student"), user)


def query(user=None):
	from seminary.seminary.guards import mentored_sections, own_course_schedules, section_mentees

	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if user == "Administrator" or "System Manager" in roles:
		return ""
	parts = []
	own = own_course_schedules(user) if "Instructor" in roles else []
	if own:
		parts.append(
			"`tabFeedback Request`.course in ({})".format(", ".join(frappe.db.escape(c) for c in own))
		)
	for cs in mentored_sections(user) if "Instructor" in roles else []:
		mentees = section_mentees(cs, user)
		if mentees:
			parts.append(
				"(`tabFeedback Request`.course = {} and `tabFeedback Request`.student in ({}))".format(
					frappe.db.escape(cs), ", ".join(frappe.db.escape(s) for s in mentees)
				)  # nosec B608 -- every value is escaped
			)
	return "(" + " or ".join(parts) + ")" if parts else "1=0"


# --------------------------------------------------------------------------- #
# The instructor (decisions/128 §5, §6)
# --------------------------------------------------------------------------- #
def _roster(course):
	return frappe.get_all(
		"Scheduled Course Roster",
		filters={"course_sc": course, "active": 1, "audit_bool": 0},
		fields=["student", "stuname_roster"],
		order_by="stuname_roster asc",
	)


@frappe.whitelist()
def section_summary(course: str, activity: str):
	"""Each student's contacts received against the role minimums."""
	from seminary.seminary.guards import is_course_staff, require_grader, section_mentees

	require_grader()
	if not is_course_staff(course) and not section_mentees(course):
		frappe.throw(_("You are not on the teaching staff of this section."), frappe.PermissionError)
	scac = _scac_for(course, activity)
	act = _activity(activity)
	role_rows = roles(activity)
	visible = None if is_course_staff(course) else section_mentees(course)
	subs = {
		s.student: s
		for s in frappe.get_all(
			SUBMISSION,
			filters={"course_assess": scac},
			fields=[
				"name",
				"student",
				"status",
				"grade",
				"completion",
				"submitted_on",
				"late",
				"debrief_mode",
				"debrief_on",
				"closes_on_override",
			],
		)
	}
	by_sub = {}
	if subs:
		for r in frappe.get_all(
			REQ,
			filters={"submission": ["in", [s.name for s in subs.values()]], "status": ["!=", "Cancelled"]},
			fields=["submission", "contact_role", "status"],
		):
			by_sub.setdefault(r.submission, []).append(r)
	out = []
	for row in _roster(course):
		if visible is not None and row.student not in visible:
			continue
		s = subs.get(row.student)
		reqs = by_sub.get(s.name, []) if s else []
		per_role = []
		for spec in role_rows:
			mine = [r for r in reqs if r.contact_role == spec.role_label]
			per_role.append(
				{
					"role": spec.role_label,
					"min": cint(spec.min_contacts),
					"named": len(mine),
					"received": len([r for r in mine if r.status == "Received"]),
				}
			)
		out.append(
			{
				"student": row.student,
				"student_name": row.stuname_roster or row.student,
				"submission": s.name if s else None,
				"status": s.status if s else None,
				"grade": s.grade if s else None,
				"completion": s.completion if s else None,
				"submitted_on": s.submitted_on if s else None,
				"late": s.late if s else 0,
				"debrief_mode": s.debrief_mode if s else None,
				"closes_on": closes_on(scac, s.name) if s else closes_on(scac),
				"roles": per_role,
				"received": len([r for r in reqs if r.status == "Received"]),
				"named": len(reqs),
				"short": any(p["received"] < p["min"] for p in per_role),
			}
		)
	return {
		"scac": scac,
		"title": act.title,
		"grading": act.grading or GRADED,
		"closes_on": closes_on(scac),
		"roles": role_rows,
		"students": out,
	}


def _answers(parenttype, parent):
	rows = frappe.get_all(
		"Student Applicant Answer",
		filters={"parenttype": parenttype, "parent": parent},
		fields=["question", "question_label", "group_label", "answer"],
		order_by="idx asc",
	)
	for a in rows:
		a.question_label = _(a.question_label)
	return rows


def _levels(parenttype, parent):
	return frappe.get_all(
		"Feedback Rubric Level",
		filters={"parenttype": parenttype, "parent": parent},
		fields=["criterion_code", "criterion", "level"],
		order_by="idx asc",
	)


@frappe.whitelist()
def get_submission(submission: str):
	"""One student's feedback for the instructor: the self-rating beside the
	others, grouped by role, every answer named."""
	from seminary.seminary.guards import GRADE, may_act

	_require_role()
	doc = frappe.get_doc(SUBMISSION, submission)
	_require_reader(doc.course, doc.student)
	act = _activity(doc.feedback_activity)
	requests = frappe.get_all(
		REQ,
		filters={"submission": doc.name},
		fields=[
			"name",
			"full_name",
			"email",
			"contact_role",
			"relation",
			"status",
			"requested_on",
			"received_on",
			"expires_on",
			"reminders_sent",
			"last_sent_on",
			"decline_reason",
			"staff_note",
			"recorded_by",
			"attachment",
		],
		order_by="creation asc",
	)
	for r in requests:
		r.answers = _answers(REQ, r.name)
		r.levels = _levels(REQ, r.name)
	return {
		"name": doc.name,
		"student": doc.student,
		"member_name": doc.member_name,
		"course": doc.course,
		"course_assess": doc.course_assess,
		"feedback_activity": doc.feedback_activity,
		"title": act.title,
		"grading": act.grading or GRADED,
		"self_rating": cint(act.self_rating),
		"roles": roles(act.name),
		"questions": _question_payload(act.name),
		"criteria": criteria(act.rubric),
		"self_answers": _answers(SUBMISSION, doc.name),
		"self_levels": _levels(SUBMISSION, doc.name),
		"requests": requests,
		"closes_on": closes_on(doc.course_assess, doc.name),
		"closes_on_override": doc.closes_on_override,
		"section_closes_on": closes_on(doc.course_assess),
		"submitted_on": doc.submitted_on,
		"late": doc.late,
		"status": doc.status,
		"grade": doc.grade,
		"completion": doc.completion,
		"comments": doc.comments,
		"debrief_mode": doc.debrief_mode,
		"debrief_on": doc.debrief_on,
		"debrief_place": doc.debrief_place,
		"debrief_notes": doc.debrief_notes,
		"may_grade": may_act(doc.course, GRADE),
	}


@frappe.whitelist(methods=["POST"])
def save_grade(
	submission: str,
	grade: float | int | str | None = None,
	completion: str | None = None,
	comments: str | None = None,
):
	"""Grade per the activity's grading. *Not graded* only marks it done."""
	_require_role()
	doc = frappe.get_doc(SUBMISSION, submission)
	_require_grader(doc.course)
	mode = frappe.db.get_value(ACTIVITY, doc.feedback_activity, "grading") or GRADED
	if mode == GRADED:
		if grade in (None, ""):
			frappe.throw(_("Enter a grade."))
		doc.grade = flt(grade)
	elif mode == COMPLETION:
		if completion not in ("Complete", "Incomplete"):
			frappe.throw(_("Choose Complete or Incomplete."))
		doc.completion = completion
	doc.status = "Graded"
	if comments is not None:
		doc.comments = comments
	doc.save(ignore_permissions=True)
	return {
		"status": doc.status,
		"grade": doc.grade,
		"completion": doc.completion,
		"percentage": doc.percentage,
	}


@frappe.whitelist(methods=["POST"])
def save_debrief(
	submission: str,
	mode: str | None = None,
	on: str | None = None,
	place: str | None = None,
	notes: str | None = None,
):
	"""How the feedback was, or will be, given back (decisions/128 §6)."""
	_require_role()
	doc = frappe.get_doc(SUBMISSION, submission)
	_require_grader(doc.course)
	if mode and mode not in ("Written", "Call", "Meeting"):
		frappe.throw(_("Choose Written, Call or Meeting."))
	doc.debrief_mode = mode or None
	doc.debrief_on = get_datetime(on) if on else None
	doc.debrief_place = cstr(place).strip()[:140] or None
	doc.debrief_notes = cstr(notes).strip() or None
	doc.save(ignore_permissions=True)
	return {"debrief_mode": doc.debrief_mode, "debrief_on": doc.debrief_on}


@frappe.whitelist(methods=["POST"])
def extend_close(submission: str, closes_on_date: str | None = None):
	"""More time for one student. Open links move to the new date; a blank
	date returns the student to the section's date."""
	_require_role()
	doc = frappe.get_doc(SUBMISSION, submission)
	_require_grader(doc.course)
	new = getdate(closes_on_date) if closes_on_date else None
	if new and new < getdate(today()):
		frappe.throw(_("Choose today or a later day."))
	doc.db_set("closes_on_override", new)
	close = closes_on(doc.course_assess, doc.name)
	for name in frappe.get_all(REQ, filters={"submission": doc.name, "status": OPEN}, pluck="name"):
		frappe.db.set_value(REQ, name, "expires_on", close, update_modified=False)
	return {"closes_on": close}


def _staff_request(name):
	_require_role()
	req = frappe.get_doc(REQ, name)
	_require_grader(req.course)
	return req


@frappe.whitelist(methods=["POST"])
def record_received(request: str, note: str | None = None, file_url: str | None = None):
	"""Feedback the contact gave by phone or on paper."""
	req = _staff_request(request)
	if req.status not in CHANGEABLE:
		frappe.throw(_("This request is already {0}.").format(_(req.status)))
	note = cstr(note).strip()
	if file_url:
		f = frappe.db.get_value(
			"File",
			{"file_url": file_url, "owner": frappe.session.user},
			["name", "attached_to_doctype", "attached_to_name"],
			as_dict=True,
			order_by="creation desc",
		)
		if not f or (f.attached_to_doctype or None, f.attached_to_name or None) not in (
			(REQ, req.name),
			(None, None),
		):
			frappe.throw(_("Upload the file in this dialog."))
		fdoc = frappe.get_doc("File", f.name)
		fdoc.update(
			{
				"attached_to_doctype": REQ,
				"attached_to_name": req.name,
				"attached_to_field": "attachment",
				"is_private": 1,
			}
		)
		fdoc.save(ignore_permissions=True)
		file_url = fdoc.file_url
	if not (note or file_url):
		frappe.throw(_("Write what the contact said, or attach it."))
	link_tokens.clear(req)
	_set(
		req,
		status="Received",
		received_on=now_datetime(),
		staff_note=note or None,
		attachment=file_url or None,
		recorded_by=frappe.session.user,
	)
	return {"status": req.status}


@frappe.whitelist(methods=["POST"])
def cancel_request(request: str):
	req = _staff_request(request)
	if req.status != OPEN:
		frappe.throw(_("Only an open request can be cancelled."))
	link_tokens.clear(req)
	_set(req, status="Cancelled", recorded_by=frappe.session.user)
	return {"status": req.status}


@frappe.whitelist(methods=["POST"])
def resend(request: str):
	"""A new link, until the student's close date; earlier links stop working."""
	req = _staff_request(request)
	if req.status not in (OPEN, "Expired"):
		frappe.throw(_("Only an open or expired request can be sent again."))
	sub = frappe.db.get_value(SUBMISSION, req.submission, ["name", "course_assess"], as_dict=True)
	close = closes_on(sub.course_assess, sub.name)
	if not _is_open(close):
		frappe.throw(_("Feedback has closed. Give the student more time first."))
	_set(req, status=OPEN, reminders_sent=0, expires_on=close)
	if not send_request(req, keep_old=False):
		frappe.throw(_("The message could not be sent. See the Error Log."))
	return {"status": req.status}


# --------------------------------------------------------------------------- #
# My Schedule (decisions/128 §6, 127)
# --------------------------------------------------------------------------- #
def debriefs_for(student, start, end):
	"""Planned debrief calls and meetings for the student, in the window."""
	rows = frappe.get_all(
		SUBMISSION,
		filters={
			"student": student,
			"debrief_mode": ["in", ["Call", "Meeting"]],
			"debrief_on": ["between", [get_datetime(start), get_datetime(add_days(end, 1))]],
		},
		fields=["name", "course", "activity_title", "debrief_mode", "debrief_on", "debrief_place"],
		order_by="debrief_on asc",
	)
	for r in rows:
		r.course_title = frappe.db.get_value("Course Schedule", r.course, "title") or r.course
	return rows


# --------------------------------------------------------------------------- #
# Daily: reminders and expiry
# --------------------------------------------------------------------------- #
def daily():
	now = now_datetime()
	day = getdate(today())
	for r in frappe.get_all(
		REQ,
		filters={"status": OPEN},
		fields=["name", "email", "expires_on", "last_sent_on", "reminders_sent"],
	):
		try:
			doc = frappe.get_doc(REQ, r.name)
			if not r.expires_on or getdate(r.expires_on) < day:
				link_tokens.clear(doc)
				_set(doc, status="Expired")
			elif (
				r.email
				and not cint(r.reminders_sent)
				and date_diff(r.expires_on, day) <= REMIND_DAYS_BEFORE
				and (not r.last_sent_on or (now - get_datetime(r.last_sent_on)).days >= 1)
			):
				if send_request(doc, TEMPLATE_REMINDER):
					doc.db_set("reminders_sent", 1, update_modified=False)
		except Exception:
			frappe.log_error(frappe.get_traceback(), f"feedback daily failed for {r.name}")


# --------------------------------------------------------------------------- #
# The question pool, for the activity form
# --------------------------------------------------------------------------- #
@frappe.whitelist()
def feedback_questions():
	"""The pool's active feedback questions, for the activity form's picker."""
	from seminary.seminary.guards import require_grader

	require_grader()
	return frappe.get_all(
		application_form.QUESTION,
		filters={"used_for": USED_FOR, "is_active": 1},
		fields=["name", "question", "answer_type", "options", "group_label", "help_text", "owner"],
		order_by="question asc",
	)


@frappe.whitelist(methods=["POST"])
def create_question(
	question: str,
	answer_type: str,
	options: str | None = None,
	group_label: str | None = None,
	help_text: str | None = None,
):
	"""An instructor adds a feedback question to the shared list. They may add
	feedback questions only; the application and reference lists stay with
	the registrars."""
	from seminary.seminary.guards import require_grader

	require_grader()
	allowed = [
		t for t in frappe.get_meta(application_form.QUESTION).get_field("answer_type").options.split("\n")
	]
	if answer_type not in allowed or answer_type == application_form.TABLE_SECTION:
		frappe.throw(_("Choose an answer type."))
	question = cstr(question).strip()[:240]
	if not question:
		frappe.throw(_("Write the question."))
	doc = frappe.get_doc(
		{
			"doctype": application_form.QUESTION,
			"question": question,
			"answer_type": answer_type,
			"options": options,
			"group_label": cstr(group_label).strip() or None,
			"help_text": cstr(help_text).strip() or None,
			"used_for": USED_FOR,
			"is_active": 1,
		}
	)
	doc.insert(ignore_permissions=True)
	return {"name": doc.name, "question": doc.question, "answer_type": doc.answer_type}
