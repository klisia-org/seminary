# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Applicant references (decisions/124).

Each referee on an application gets a `Reference Request` when the application
is submitted, and an email with a link to `/reference/<token>`. The referee
answers the program's reference questions, writes or uploads a letter, or
declines, without an account. A token is `<request name>_<secret>`. Only
sha256 hashes of the secrets are stored, and the last three stay valid, so a
reminder (which carries a new link) does not break the link in the first
email.

A program needs `required_count` references Received (or Waived by staff)
before 112 sends the application to review. The daily job reminds referees and
expires old requests. The applicant's status page shows each request's status,
never its content, and lets the applicant change or replace a referee.
"""

import base64
import hashlib
import hmac
import re

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import (
	add_days,
	cint,
	cstr,
	escape_html,
	get_datetime,
	get_url,
	getdate,
	now_datetime,
	today,
	validate_email_address,
)

from seminary.seminary import application_form

REF = "Reference Request"
APPLICANT = "Student Applicant"
ROW = "Student Applicant Reference"
TEMPLATE_REQUEST = "reference-request"
TEMPLATE_REMINDER = "reference-reminder"
TEMPLATE_NOT_RECEIVED = "reference-not-received"
MAX_REMINDERS = 2
KEEP_HASHES = 3
MAX_LETTER_BYTES = 10 * 1024 * 1024
LETTER_EXTENSIONS = ("pdf", "doc", "docx", "odt", "rtf", "txt", "jpg", "jpeg", "png")
# Statuses that settle a request, and those that count toward the requirement.
OPEN = "Requested"
COUNTS = ("Received", "Waived")
# Application statuses during which referees are still asked.
ASKING = ("Applied", "In Review")
_DATA_URL = re.compile(r"^data:[\w.+/-]*;base64,(?P<data>[A-Za-z0-9+/=\s]+)$")


def N_(text):
	"""Marks a seeded label for translation; `_()` translates it when shown."""
	return text


# --------------------------------------------------------------------------- #
# Settings and program rules
# --------------------------------------------------------------------------- #
def _settings():
	s = frappe.get_cached_doc("Seminary Settings")
	return frappe._dict(
		waiver_default=cint(s.get("reference_waiver_default")),
		reminder_days=cint(s.get("reference_reminder_days")) or 7,
		expiry_days=cint(s.get("reference_expiry_days")) or 30,
	)


def references_section_required(program):
	return any(
		q.answer_type == application_form.TABLE_SECTION and q.table_section == "References" and q.required
		for q in application_form.program_questions(program)
	)


def required_count(program):
	"""How many references must be Received or Waived (decisions/124 §7)."""
	if not program:
		return 0
	n = cint(frappe.db.get_value("Program", program, "references_required"))
	if n:
		return n
	return 1 if references_section_required(program) else 0


def reference_questions(program):
	return application_form.program_questions(program, parentfield="reference_questions")


# --------------------------------------------------------------------------- #
# On the application
# --------------------------------------------------------------------------- #
def validate(applicant):
	"""A new application names as many referees as its program needs."""
	if not applicant.is_new() or frappe.flags.in_import:
		return
	# The form can't point a row at someone else's request.
	for row in applicant.get("references") or []:
		row.reference_request = None
	if not applicant.program:
		return
	need = required_count(applicant.program)
	have = len([r for r in applicant.get("references") or [] if cstr(r.full_name).strip()])
	if have < need:
		frappe.throw(
			_("This program asks for {0} references. Add {1} more.").format(need, need - have),
			title=_("Missing information"),
		)


def sync(applicant, first=False):
	"""after_insert (first=True) and on_update: each named referee row gets a
	Reference Request. Rows staff add later are asked too, once the
	application was asked at all."""
	if frappe.flags.in_import or not applicant.program:
		return
	if not first and not cint(applicant.get("reference_requests_sent")):
		return
	if applicant.application_status not in ASKING:
		return
	for row in applicant.get("references") or []:
		if row.reference_request or not cstr(row.full_name).strip():
			continue
		create_request(applicant, row)
	if first and not cint(applicant.get("reference_requests_sent")):
		applicant.db_set("reference_requests_sent", 1, update_modified=False)


def create_request(applicant, row):
	doc = frappe.get_doc(
		{
			"doctype": REF,
			"student_applicant": applicant.name,
			"status": OPEN,
			"full_name": cstr(row.full_name).strip(),
			"relation": row.relation,
			"email": cstr(row.email).strip(),
			"phone": row.phone,
			"waived_access": cint(row.get("waives_access")),
			"reference_row": row.name,
			"requested_on": now_datetime(),
		}
	)
	doc.flags.from_references = True
	doc.insert(ignore_permissions=True)
	row.db_set("reference_request", doc.name, update_modified=False)
	if doc.email:
		send_request(doc)
	else:
		_no_email_todo(applicant, doc)
	return doc


def _no_email_todo(applicant, doc):
	from seminary.seminary.cei_lifecycle import _registrar_emails

	for user in _registrar_emails():
		frappe.get_doc(
			{
				"doctype": "ToDo",
				"owner": user,
				"allocated_to": user,
				"reference_type": REF,
				"reference_name": doc.name,
				"description": _(
					"Referee {0} for applicant {1} has no email address. Ask them for the reference "
					"and record it on the Reference Request."
				).format(escape_html(doc.full_name), escape_html(applicant.title or applicant.name)),
			}
		).insert(ignore_permissions=True)


# --------------------------------------------------------------------------- #
# Tokens
# --------------------------------------------------------------------------- #
def _hash(secret):
	return hashlib.sha256(cstr(secret).encode()).hexdigest()


def issue_token(doc, keep_old=True):
	"""A new link for the request. Earlier links stay valid unless keep_old is
	False (the referee changed, or staff resent it)."""
	secret = frappe.generate_hash(length=40)
	hashes = [h for h in cstr(doc.token_hashes).split() if h] if keep_old else []
	hashes = ([*hashes, _hash(secret)])[-KEEP_HASHES:]
	doc.db_set("token_hashes", "\n".join(hashes), update_modified=False)
	return f"{doc.name}_{secret}"


def _clear_tokens(doc):
	doc.db_set("token_hashes", None, update_modified=False)


def lookup(token):
	"""The open request a token opens, or None. Wrong, old, expired and
	settled tokens all give None, so the page can't tell them apart."""
	name, _sep, secret = cstr(token).strip().partition("_")
	if not (name and secret):
		return None
	row = frappe.db.get_value(REF, name, ["status", "token_hashes", "expires_on"], as_dict=True)
	if not row or row.status != OPEN or not row.token_hashes:
		return None
	digest = _hash(secret)
	if not any(hmac.compare_digest(digest, h) for h in row.token_hashes.split() if h):
		return None
	if row.expires_on and getdate(row.expires_on) < getdate(today()):
		return None
	return frappe.get_doc(REF, name)


# --------------------------------------------------------------------------- #
# Messages
# --------------------------------------------------------------------------- #
def _school_name():
	return (
		frappe.db.get_single_value("Website Settings", "app_name") or frappe.db.get_default("company") or ""
	)


def send_request(doc, template=TEMPLATE_REQUEST, keep_old=True):
	"""Email the referee a link. A missing template or a send failure is logged
	and never stops the application."""
	from seminary.seminary import comms

	if not (doc.email and frappe.db.exists("Communication Template", template)):
		return None
	if template == TEMPLATE_REQUEST or not doc.expires_on:
		doc.db_set("expires_on", add_days(today(), _settings().expiry_days), update_modified=False)
	token = issue_token(doc, keep_old=keep_old)
	app = frappe.db.get_value(APPLICANT, doc.student_applicant, ["title", "program"], as_dict=True) or {}
	try:
		log = comms.send(
			None,
			template,
			to_address=doc.email,
			channel="Email",
			reference_doctype=REF,
			reference_name=doc.name,
			# A hash of the secret, never the token: the dedupe key is readable.
			dedupe_key=f"{template}-{doc.name}-{token_digest(token)[:16]}",
			context={
				"referee": doc.full_name,
				"applicant": app.get("title") or "",
				"program": app.get("program") or "",
				"school": _school_name(),
				"url": get_url(f"/reference/{token}"),
				"expires": frappe.format(doc.expires_on, "Date"),
				"waived": cint(doc.waived_access),
			},
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), f"reference request {doc.name}: send failed")
		return None
	doc.db_set("last_sent_on", now_datetime(), update_modified=False)
	return log


def token_digest(token):
	return _hash(cstr(token).partition("_")[2])


def tell_applicant(doc):
	"""A referee declined, or the link expired: the applicant can name another."""
	from seminary.seminary import admissions, comms

	if not frappe.db.exists("Communication Template", TEMPLATE_NOT_RECEIVED):
		return
	app = frappe.db.get_value(
		APPLICANT, doc.student_applicant, ["person", "student_email_id", "title", "program"], as_dict=True
	)
	if not (app and app.student_email_id):
		return
	try:
		comms.send(
			app.person,
			TEMPLATE_NOT_RECEIVED,
			to_address=app.student_email_id,
			channel="Email",
			reference_doctype=REF,
			reference_name=doc.name,
			dedupe_key=f"{TEMPLATE_NOT_RECEIVED}-{doc.name}",
			context={
				"applicant": app.title,
				"referee": doc.full_name,
				"program": app.program,
				"declined": doc.status == "Declined",
				"status_url": admissions.status_url(doc.student_applicant),
			},
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), f"reference notice {doc.name} failed")


# --------------------------------------------------------------------------- #
# Status changes
# --------------------------------------------------------------------------- #
def _set(doc, **values):
	doc.update(values)
	doc.flags.from_references = True
	doc.save(ignore_permissions=True)


def _settled(doc):
	"""After a request settles: no link works, and review may start."""
	from seminary.seminary import admissions

	_clear_tokens(doc)
	if doc.status in COUNTS:
		try:
			admissions.check(doc.student_applicant)
		except Exception:
			frappe.log_error(frappe.get_traceback(), f"admission check after {doc.name} failed")
	elif doc.status in ("Declined", "Expired"):
		tell_applicant(doc)


def received_count(applicant):
	return frappe.db.count(REF, {"student_applicant": applicant, "status": ("in", COUNTS)})


def missing(doc):
	"""For admissions.missing: references still to come (decisions/124 §7)."""
	if not cint(doc.get("reference_requests_sent")):
		return []
	need = required_count(doc.program)
	if not need:
		return []
	have = received_count(doc.name)
	if have >= need:
		return []
	return [_("References: {0} of {1} received").format(have, need)]


# --------------------------------------------------------------------------- #
# The referee's page (guest)
# --------------------------------------------------------------------------- #
def page(token):
	"""What /reference/<token> shows, or None for any link that doesn't open."""
	doc = lookup(token)
	if not doc:
		return None
	app = frappe.db.get_value(APPLICANT, doc.student_applicant, ["title", "program"], as_dict=True) or {}
	questions = []
	for q in reference_questions(app.get("program")):
		if q.answer_type == application_form.TABLE_SECTION:
			continue
		questions.append(
			frappe._dict(
				question=q.name,
				label=_(q.question),
				answer_type=q.answer_type,
				choices=[(c, _(c)) for c in application_form.choices(q)],
				group=_(q.group_label) if q.group_label else "",
				help=_(q.help_text) if q.help_text else "",
				required=q.required,
			)
		)
	return frappe._dict(
		referee=doc.full_name,
		applicant=app.get("title") or "",
		program=app.get("program") or "",
		school=_school_name(),
		waived=cint(doc.waived_access),
		expires_on=doc.expires_on,
		questions=questions,
	)


def _decode_letter(data, file_name):
	file_name = cstr(file_name).strip().replace("/", "_").replace("\\", "_")[:140]
	ext = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
	if ext not in LETTER_EXTENSIONS:
		frappe.throw(_("The letter must be one of: {0}.").format(", ".join(LETTER_EXTENSIONS)))
	m = _DATA_URL.match(cstr(data).strip())
	if not m:
		frappe.throw(_("The letter could not be read. Choose the file again."))
	# 4 base64 characters carry 3 bytes; refuse before decoding a huge body.
	if len(m.group("data")) * 3 // 4 > MAX_LETTER_BYTES:
		frappe.throw(_("The letter is larger than 10 MB."))
	try:
		content = base64.b64decode(re.sub(r"\s", "", m.group("data")), validate=True)
	except Exception:
		frappe.throw(_("The letter could not be read. Choose the file again."))
	if not content:
		frappe.throw(_("The letter file is empty."))
	if len(content) > MAX_LETTER_BYTES:
		frappe.throw(_("The letter is larger than 10 MB."))
	return file_name, content


def _check_answers(program, given):
	given = {cstr(k): cstr(v).strip() for k, v in (given or {}).items()}
	rows = []
	for q in reference_questions(program):
		if q.answer_type == application_form.TABLE_SECTION:
			continue
		value = given.get(q.name, "")
		if q.answer_type == "Check":
			value = "1" if value in ("1", "true", "True", "on") else ("0" if value else "")
		if q.required and application_form._empty(q, value):
			frappe.throw(_("{0} is required.").format(_(q.question)), title=_("Missing information"))
		if value:
			application_form._check_value(q, value)
		rows.append(
			{"question": q.name, "question_label": q.question, "group_label": q.group_label, "answer": value}
		)
	return rows


def _invalid():
	frappe.throw(_("This link is not valid any more."), frappe.PermissionError)


# The token is the referee's authorization; rate-limited per token, so rotating
# addresses buys no more guesses.
@frappe.whitelist(allow_guest=True, methods=["POST"])  # nosemgrep
@rate_limit(key="token", limit=20, seconds=3600)
def submit(
	token: str,
	confirmed: str | int | None = None,
	answers: str | dict | None = None,
	letter_text: str | None = None,
	letter_data: str | None = None,
	letter_name: str | None = None,
):
	"""The referee sends the reference (decisions/124 §3). It can't be changed afterwards."""
	doc = lookup(token)
	if not doc:
		_invalid()
	if not cint(confirmed) and cstr(confirmed).lower() not in ("true", "on"):
		frappe.throw(_("Confirm that you are {0}.").format(doc.full_name))
	program = frappe.db.get_value(APPLICANT, doc.student_applicant, "program")
	rows = _check_answers(program, frappe.parse_json(answers) if isinstance(answers, str) else answers)
	letter_text = cstr(letter_text).strip()[:20000]
	has_questions = bool(rows)
	if not has_questions and not (letter_text or letter_data):
		frappe.throw(_("Write your reference or attach a letter."), title=_("Missing information"))

	file_url = None
	if letter_data:
		file_name, content = _decode_letter(letter_data, letter_name)
		f = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": file_name,
				"is_private": 1,
				"attached_to_doctype": REF,
				"attached_to_name": doc.name,
				"attached_to_field": "letter",
				"content": content,
			}
		)
		f.flags.ignore_permissions = True
		f.save(ignore_permissions=True)
		file_url = f.file_url

	doc.set("answers", rows)
	_set(
		doc,
		status="Received",
		received_on=now_datetime(),
		letter_text=letter_text or None,
		letter=file_url,
		confirmed_name=doc.full_name,
		submitted_ip=cstr(getattr(frappe.local, "request_ip", "") or "")[:64],
	)
	_settled(doc)
	return {"status": doc.status}


@frappe.whitelist(allow_guest=True, methods=["POST"])  # nosemgrep
@rate_limit(key="token", limit=20, seconds=3600)
def decline(token: str, reason: str | None = None):
	"""The referee can't give a reference. The applicant is told and can name another."""
	doc = lookup(token)
	if not doc:
		_invalid()
	_set(
		doc,
		status="Declined",
		decline_reason=cstr(reason).strip()[:1000] or None,
		submitted_ip=cstr(getattr(frappe.local, "request_ip", "") or "")[:64],
	)
	_settled(doc)
	return {"status": doc.status}


# --------------------------------------------------------------------------- #
# The applicant's status page (guest, with the application's access key)
# --------------------------------------------------------------------------- #
def _applicant_by_key(applicant, key):
	expected = frappe.db.get_value(APPLICANT, applicant, "access_key") if applicant else None
	if not (expected and key and hmac.compare_digest(cstr(key), cstr(expected))):
		return None
	return frappe.db.get_value(APPLICANT, applicant, ["name", "application_status"], as_dict=True)


def for_applicant(applicant, key):
	"""Each request's referee and status, never its content (decisions/124 §5)."""
	app = _applicant_by_key(applicant, key)
	if not app:
		return []
	rows = frappe.get_all(
		REF,
		filters={"student_applicant": app.name, "status": ("!=", "Cancelled")},
		fields=["name", "full_name", "relation", "email", "status"],
		order_by="creation asc",
	)
	# A referee who was replaced drops off the page; the request stays for the record.
	current = set(
		frappe.get_all(ROW, filters={"parent": app.name, "parenttype": APPLICANT}, pluck="reference_request")
	)
	rows = [r for r in rows if r.name in current]
	changeable = app.application_status in ASKING
	for r in rows:
		r.can_change = changeable and r.status in (OPEN, "Declined", "Expired")
	return rows


@frappe.whitelist(allow_guest=True, methods=["POST"])  # nosemgrep
@rate_limit(limit=20, seconds=3600)
def change_referee(
	applicant: str,
	key: str,
	request: str,
	full_name: str,
	email: str,
	relation: str | None = None,
):
	"""The applicant corrects a referee's email, or names another referee in
	place of one who declined or did not answer (decisions/124 §6)."""
	app = _applicant_by_key(applicant, key)
	if not app or app.application_status not in ASKING:
		_invalid()
	old = frappe.db.get_value(
		REF,
		{"name": request, "student_applicant": app.name},
		["name", "status", "reference_row"],
		as_dict=True,
	)
	current = old and frappe.db.get_value(ROW, old.reference_row, "reference_request") == old.name
	if not current or old.status not in (OPEN, "Declined", "Expired"):
		frappe.throw(_("This reference can no longer be changed."))
	full_name, email = cstr(full_name).strip()[:140], cstr(email).strip()
	if not full_name or not validate_email_address(email):
		frappe.throw(_("Give the referee's name and an email address."))
	relations = frappe.get_meta(ROW).get_field("relation").options.split("\n")
	relation = relation if relation in relations else None

	doc = frappe.get_doc(REF, old.name)
	if doc.status == OPEN and full_name.lower() == cstr(doc.full_name).strip().lower():
		# The same referee at a better address: a fresh link, the old ones stop working.
		_set(doc, email=email, relation=relation or doc.relation, reminders_sent=0)
		frappe.db.set_value(ROW, doc.reference_row, "email", email, update_modified=False)
		send_request(doc, keep_old=False)
		return {"request": doc.name}

	# An open request is cancelled; a declined or expired one keeps its status as the record.
	if doc.status == OPEN:
		_set(doc, status="Cancelled")
	_clear_tokens(doc)
	row = frappe._dict(
		name=doc.reference_row,
		full_name=full_name,
		email=email,
		relation=relation,
		phone=None,
		waives_access=doc.waived_access,
	)
	new = frappe.get_doc(
		{
			"doctype": REF,
			"student_applicant": app.name,
			"status": OPEN,
			"full_name": full_name,
			"relation": relation,
			"email": email,
			"waived_access": cint(row.waives_access),
			"reference_row": row.name,
			"requested_on": now_datetime(),
		}
	)
	new.flags.from_references = True
	new.insert(ignore_permissions=True)
	if row.name and frappe.db.exists(ROW, row.name):
		frappe.db.set_value(
			ROW,
			row.name,
			{
				"full_name": full_name,
				"email": email,
				"relation": relation,
				"phone": None,
				"reference_request": new.name,
			},
			update_modified=False,
		)
	send_request(new)
	frappe.get_doc(APPLICANT, app.name).add_comment(
		"Info", _("Referee {0} replaced by {1}.").format(escape_html(doc.full_name), escape_html(full_name))
	)
	return {"request": new.name}


# --------------------------------------------------------------------------- #
# Staff actions
# --------------------------------------------------------------------------- #
def _staff_doc(name):
	from seminary.seminary import admissions

	if not admissions.is_staff():
		frappe.throw(_("Only the registrars can do this."), frappe.PermissionError)
	return frappe.get_doc(REF, name)


@frappe.whitelist(methods=["POST"])
def resend(name: str):
	"""Send the referee a new link with a new expiry; earlier links stop working."""
	doc = _staff_doc(name)
	if doc.status not in (OPEN, "Expired"):
		frappe.throw(_("Only an open or expired request can be sent again."))
	if not doc.email:
		frappe.throw(_("This referee has no email address."))
	_set(doc, status=OPEN, reminders_sent=0, expires_on=None)
	if not send_request(doc, keep_old=False):
		frappe.throw(_("The message could not be sent. See the Error Log."))
	return doc.status


@frappe.whitelist(methods=["POST"])
def record_received(name: str, file_url: str | None = None, note: str | None = None):
	"""A reference that came by post or email (decisions/124 §7)."""
	doc = _staff_doc(name)
	if doc.status not in (OPEN, "Expired", "Declined"):
		frappe.throw(_("This request is already {0}.").format(_(doc.status)))
	if file_url:
		# The letter just uploaded in the dialog: it joins this request, private,
		# so the reviewers who can read the request can open it.
		f = frappe.db.get_value(
			"File",
			{"file_url": file_url, "owner": frappe.session.user},
			["name", "attached_to_doctype", "attached_to_name"],
			as_dict=True,
			order_by="creation desc",
		)
		if not f or (f.attached_to_doctype or None, f.attached_to_name or None) not in (
			(REF, doc.name),
			(None, None),
		):
			frappe.throw(_("Upload the letter in this dialog."))
		fdoc = frappe.get_doc("File", f.name)
		fdoc.update(
			{
				"attached_to_doctype": REF,
				"attached_to_name": doc.name,
				"attached_to_field": "letter",
				"is_private": 1,
			}
		)
		fdoc.save(ignore_permissions=True)
		file_url = fdoc.file_url
	if not (file_url or cstr(note).strip()):
		frappe.throw(_("Attach the letter or say how the reference was given."))
	_set(
		doc,
		status="Received",
		received_on=now_datetime(),
		letter=file_url or None,
		staff_note=cstr(note).strip() or None,
		recorded_by=frappe.session.user,
	)
	_settled(doc)
	return doc.status


@frappe.whitelist(methods=["POST"])
def waive(name: str, reason: str):
	"""Staff decide this reference isn't needed; it counts as received."""
	doc = _staff_doc(name)
	if doc.status not in (OPEN, "Expired", "Declined"):
		frappe.throw(_("This request is already {0}.").format(_(doc.status)))
	reason = cstr(reason).strip()
	if len(reason) < 3:
		frappe.throw(_("Say why this reference is not needed."))
	_set(doc, status="Waived", staff_note=reason, recorded_by=frappe.session.user)
	_settled(doc)
	return doc.status


# --------------------------------------------------------------------------- #
# Reviewers (decisions/124 §8)
# --------------------------------------------------------------------------- #
def for_review(applicant):
	rows = frappe.get_all(
		REF,
		filters={"student_applicant": applicant, "status": ("!=", "Cancelled")},
		fields=[
			"name",
			"full_name",
			"relation",
			"status",
			"waived_access",
			"received_on",
			"letter_text",
			"letter",
			"staff_note",
			"decline_reason",
		],
		order_by="creation asc",
	)
	for r in rows:
		r.answers = frappe.get_all(
			"Student Applicant Answer",
			filters={"parenttype": REF, "parent": r.name},
			fields=["question_label", "group_label", "answer"],
			order_by="idx asc",
		)
		for a in r.answers:
			a.question_label = _(a.question_label)
	return rows


# --------------------------------------------------------------------------- #
# Daily: reminders and expiry (decisions/124 §6)
# --------------------------------------------------------------------------- #
def daily():
	s = _settings()
	now = now_datetime()
	for r in frappe.get_all(
		REF,
		filters={"status": OPEN},
		fields=["name", "student_applicant", "email", "expires_on", "last_sent_on", "reminders_sent"],
	):
		try:
			status = frappe.db.get_value(APPLICANT, r.student_applicant, "application_status")
			doc = frappe.get_doc(REF, r.name)
			if status not in ASKING:
				_set(doc, status="Cancelled")
				_clear_tokens(doc)
			elif not r.email:
				continue
			elif r.expires_on and getdate(r.expires_on) < getdate(today()):
				_set(doc, status="Expired")
				_settled(doc)
			elif (
				cint(r.reminders_sent) < MAX_REMINDERS
				and r.last_sent_on
				and (now - get_datetime(r.last_sent_on)).days >= s.reminder_days
			):
				if send_request(doc, TEMPLATE_REMINDER):
					doc.db_set("reminders_sent", cint(r.reminders_sent) + 1, update_modified=False)
		except Exception:
			frappe.log_error(frappe.get_traceback(), f"reference daily failed for {r.name}")


# --------------------------------------------------------------------------- #
# Permissions: staff, the application's reviewers, and whoever decides it
# --------------------------------------------------------------------------- #
def query(user=None):
	from seminary.seminary import admissions

	user = user or frappe.session.user
	if admissions.is_staff(user):
		return ""
	u = frappe.db.escape(user)
	return (
		f"(`tabReference Request`.student_applicant in "
		f"(select student_applicant from `tabApplication Review` where reviewer = {u}) "
		f"or `tabReference Request`.program in (select name from `tabProgram` where program_director = {u} "
		f"or admissions_unit in (select au.name from `tabAcademic Unit` au join `tabPerson` p on p.name = au.chair "
		f"where p.user = {u} and au.unit_type = 'Program Admissions' and au.is_active = 1)))"  # nosec B608 -- user is escaped
	)


def has_permission(doc, ptype=None, user=None):
	from seminary.seminary import admissions

	user = user or frappe.session.user
	if admissions.is_staff(user):
		return True
	if ptype not in (None, "read", "print"):
		return False
	program = doc.get("program") or frappe.db.get_value(APPLICANT, doc.get("student_applicant"), "program")
	if admissions.is_director(program, user) or (program and admissions.unit_chair(program) == user):
		return True
	return bool(
		frappe.db.exists(
			admissions.REVIEW, {"student_applicant": doc.get("student_applicant"), "reviewer": user}
		)
	)


# --------------------------------------------------------------------------- #
# Seeding (decisions/124 §4)
# --------------------------------------------------------------------------- #
_RECOMMEND = "\n".join(
	(
		N_("I recommend the applicant highly"),
		N_("I recommend the applicant"),
		N_("I recommend the applicant with reservations"),
		N_("I do not recommend the applicant"),
	)
)

SEED = (
	("ref-known-how-long", N_("How long have you known the applicant?"), "Short text", None, 1),
	("ref-known-role", N_("In what role do you know the applicant?"), "Short text", None, 1),
	(
		"ref-character",
		N_("How would you describe the applicant's character and walk with Christ?"),
		"Long text",
		None,
		1,
	),
	(
		"ref-ministry",
		N_("What part does the applicant take in the life and ministry of the church?"),
		"Long text",
		None,
		0,
	),
	("ref-recommendation", N_("Do you recommend the applicant for this program?"), "Select", _RECOMMEND, 1),
	("ref-comments", N_("Is there anything else we should know?"), "Long text", None, 0),
)


def seed_questions():
	"""Create the missing seeded reference questions. Returns (name, required) in order."""
	out = []
	for key, question, answer_type, options, required in SEED:
		name = frappe.db.get_value(application_form.QUESTION, {"seed_key": key})
		if not name:
			name = (
				frappe.get_doc(
					{
						"doctype": application_form.QUESTION,
						"seed_key": key,
						"question": question,
						"answer_type": answer_type,
						"options": options,
						"group_label": N_("Reference"),
						"is_active": 1,
					}
				)
				.insert(ignore_permissions=True)
				.name
			)
		out.append((name, required))
	return out


def link_to_programs(questions, programs=None):
	"""Programs that require references and ask referees nothing get the seeded set."""
	for program in programs or frappe.get_all("Program", pluck="name"):
		if not references_section_required(program) or frappe.db.exists(
			"Program Application Question",
			{"parent": program, "parenttype": "Program", "parentfield": "reference_questions"},
		):
			continue
		doc = frappe.get_doc("Program", program)
		for name, required in questions:
			doc.append("reference_questions", {"question": name, "required": required})
		doc.flags.ignore_validate = True
		doc.flags.ignore_mandatory = True
		doc.save(ignore_permissions=True)


def setup():
	if frappe.db.exists("DocType", REF):
		link_to_programs(seed_questions())
