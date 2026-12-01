# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""What a student lets the school publish, who received their records, and how
they ask to see or correct one (privatedocs p030 §2-§5, §7).

* **Directory information** is a table on Student (`Student Directory Item`):
  each item Released or Withheld. `may_show(student, item)` is the one check a
  page that shows a student outside the staff reads.
* **Records Release**: a basis (Student consent, or one another app adds
  through the `seminary_release_bases` hook) for sending named records to a
  named recipient.
* **Disclosure Log**: one row per disclosure, append-only. `log_disclosure` is
  the one way code writes it; staff add rows by hand from the Student form.
* **Student Record Request**: inspect or amend, answered within 45 days, in the
  shape of the Grade Change Request (decisions/119 §3).
"""

import frappe
from frappe import _
from frappe.utils import add_days, cint, cstr, format_date, get_url, getdate, now_datetime

DIRECTORY_ITEMS = (
	"Name",
	"Programme",
	"Dates of attendance",
	"Degrees and honours",
	"Photograph",
	"E-mail",
	"Participation",
)
RELEASED, WITHHELD = "Released", "Withheld"

# Record type label -> the Check field that holds it on a release and a log row.
RECORD_TYPES = {
	"Transcript": "transcript",
	"Grades": "grades",
	"Enrollment": "enrollment",
	"Disciplinary": "disciplinary",
	"Financial": "financial",
	"Recommendation": "recommendation",
	"Attendance": "attendance",
}

CONSENT = "Student consent"
STAFF_ROLES = {"Registrar", "Seminary Manager", "System Manager"}
ANSWER_DAYS = 45
DECISIONS = ("Granted", "Amended", "Refused")
REQUEST_FLAG = "seminary_record_request_decision"

# Records a student may name in a request, and the field that names the student.
RECORD_DOCTYPES = {
	"Student": "name",
	"Program Enrollment": "student",
	"Scheduled Course Roster": "student",
	"Student Attendance": "student",
	"Chapel Attendance": "student",
	"Disciplinary Incident": "student",
	"Student Log": "student",
	"Transcript Request": "student",
	"Recommendation Letter": "student",
	"Graduation Request": "student",
	"Withdrawal Request": "student",
}


def _is_staff(user=None):
	user = user or frappe.session.user
	return user == "Administrator" or bool(set(frappe.get_roles(user)) & STAFF_ROLES)


def _require_staff():
	if not _is_staff():
		frappe.throw(_("Only the registrar can do this."), frappe.PermissionError)


def _current_student():
	from seminary.seminary.guards import current_student

	return current_student()


def _require_student():
	if frappe.session.user == "Guest":
		frappe.throw(_("Sign in to see your records."), frappe.PermissionError)
	student = _current_student()
	if not student:
		frappe.throw(_("Only a student has records here."), frappe.PermissionError)
	return student


# -- §2 directory information ---------------------------------------------------------------


def _check_item(item):
	if item not in DIRECTORY_ITEMS:
		raise ValueError(f"Unknown directory item: {item!r}")


def sync_directory_items(doc, method=None):
	"""Student validate: one row per item, in a fixed order, Released unless the
	student or the registrar withheld it; a changed status is stamped with who
	changed it and when."""
	user = frappe.session.user
	now = now_datetime()
	before = None if doc.is_new() else doc.get_doc_before_save()
	old = {r.item: r.status for r in (before.get("directory_information") or [])} if before else {}
	current = {}
	for row in doc.get("directory_information") or []:
		if row.item in DIRECTORY_ITEMS and row.item not in current:
			current[row.item] = row
	doc.set("directory_information", [current[i] for i in DIRECTORY_ITEMS if i in current])
	for row in doc.directory_information:
		if row.status not in (RELEASED, WITHHELD):
			row.status = RELEASED
		if not row.recorded_on or (row.item in old and old[row.item] != row.status):
			row.recorded_on, row.recorded_by = now, user
	for item in DIRECTORY_ITEMS:
		if item not in current:
			doc.append(
				"directory_information",
				{"item": item, "status": RELEASED, "recorded_on": now, "recorded_by": user},
			)
	doc.directory_information.sort(key=lambda r: DIRECTORY_ITEMS.index(r.item))
	for idx, row in enumerate(doc.directory_information, 1):
		row.idx = idx


def may_show(student: str, item: str) -> bool:
	"""May a page outside the staff show this item about this student? An item
	with no row reads as Released, which is what a new Student gets."""
	_check_item(item)
	if not student:
		return True
	return not frappe.db.exists(
		"Student Directory Item",
		{"parenttype": "Student", "parent": student, "item": item, "status": WITHHELD},
	)


def withheld_students(item: str) -> set:
	"""Every Student that withholds the item (a short list: withholding is rare)."""
	_check_item(item)
	return set(
		frappe.get_all(
			"Student Directory Item",
			filters={"parenttype": "Student", "item": item, "status": WITHHELD},
			pluck="parent",
		)
	)


def withheld_persons(item: str) -> set:
	"""The Persons behind `withheld_students`, for pages keyed on a Person."""
	students = withheld_students(item)
	if not students:
		return set()
	return set(
		frappe.get_all(
			"Student",
			filters={"name": ("in", sorted(students)), "person": ("is", "set")},
			pluck="person",
		)
	)


def may_show_person(person: str | None, item: str) -> bool:
	"""`may_show` for a Person: withheld if any of their Student records withholds it.
	Someone who was never a student has nothing to withhold."""
	_check_item(item)
	if not person:
		return True
	return all(may_show(s, item) for s in frappe.get_all("Student", filters={"person": person}, pluck="name"))


@frappe.whitelist()
def my_directory_items() -> dict:
	"""The caller's own directory items, for the portal's preferences page."""
	student = _current_student() if frappe.session.user != "Guest" else None
	if not student:
		return {"student": False, "items": []}
	rows = {
		r.item: r
		for r in frappe.get_all(
			"Student Directory Item",
			filters={"parenttype": "Student", "parent": student},
			fields=["item", "status", "recorded_on"],
		)
	}
	return {
		"student": True,
		"items": [
			{
				"item": item,
				"status": rows[item].status if item in rows else RELEASED,
				"recorded_on": rows[item].recorded_on if item in rows else None,
			}
			for item in DIRECTORY_ITEMS
		],
	}


@frappe.whitelist(methods=["POST"])
def set_my_directory_item(item: str, status: str) -> dict:
	"""The student releases or withholds one of their own directory items."""
	student = _require_student()
	if item not in DIRECTORY_ITEMS:
		frappe.throw(_("Unknown directory item."))
	if status not in (RELEASED, WITHHELD):
		frappe.throw(_("Choose Released or Withheld."))
	doc = frappe.get_doc("Student", student)
	sync_directory_items(doc)
	for row in doc.directory_information:
		if row.item == item:
			row.status = status
	# The caller is the student this row belongs to (resolved from the session,
	# never from an argument); a Student has no write permission on its own
	# record for anything else.
	doc.save(ignore_permissions=True)
	return my_directory_items()


# -- §3 records releases -------------------------------------------------------------------


def _bases():
	out = [{"value": CONSENT, "label": _("Student consent")}]
	seen = {CONSENT}
	for path in frappe.get_hooks("seminary_release_bases") or []:
		try:
			rows = frappe.get_attr(path)() or []
		except Exception:
			frappe.log_error(frappe.get_traceback(), f"seminary_release_bases failed: {path}")
			continue
		for row in rows:
			value = cstr(row.get("value")).strip()
			if value and value not in seen:
				seen.add(value)
				out.append({"value": value, "label": row.get("label") or value})
	return out


def basis_label(value):
	if not value:
		return ""
	return next((b["label"] for b in _bases() if b["value"] == value), value)


@frappe.whitelist()
def release_bases() -> list[dict]:
	"""The bases a Records Release may name: Student consent and what other apps add."""
	_require_staff()
	return _bases()


def parse_record_types(record_types):
	"""A list, or a comma or newline separated string, of record type labels
	(case is ignored) -> the labels in their canonical order."""
	if isinstance(record_types, str):
		record_types = [p for chunk in record_types.splitlines() for p in chunk.split(",")]
	wanted = set()
	known = {label.lower(): label for label in RECORD_TYPES} | {
		field: label for label, field in RECORD_TYPES.items()
	}
	for raw in record_types or []:
		key = cstr(raw).strip().lower()
		if not key:
			continue
		if key not in known:
			frappe.throw(_("Unknown record type: {0}").format(raw))
		wanted.add(known[key])
	return [label for label in RECORD_TYPES if label in wanted]


def _sync_record_types(doc):
	labels = [label for label, field in RECORD_TYPES.items() if cint(doc.get(field))]
	if not labels:
		frappe.throw(_("Tick at least one kind of record."))
	doc.record_types = ", ".join(labels)


def validate_release(doc, method=None):
	"""Records Release validate."""
	bases = {b["value"]: b["label"] for b in _bases()}
	if doc.basis not in bases:
		frappe.throw(_("Choose a basis from the list."))
	doc.basis_label = bases[doc.basis]
	if doc.basis == CONSENT and not doc.signed_on:
		frappe.throw(_("Give the date the student signed the consent."))
	_sync_record_types(doc)
	if doc.recipient_email:
		frappe.utils.validate_email_address(doc.recipient_email, throw=True)
	if doc.valid_until and doc.valid_from and getdate(doc.valid_until) < getdate(doc.valid_from):
		frappe.throw(_("A release can't end before it starts."))


# -- §4 disclosure log ---------------------------------------------------------------------


def log_disclosure(
	student: str,
	recipient: str,
	record_types: list[str] | str,
	basis: str | None = None,
	release: str | None = None,
	source: str | None = None,
	note: str | None = None,
	disclosed_by: str | None = None,
) -> str:
	"""Record one disclosure of a student's records; returns the Disclosure Log name.

	The seam every path that sends records outside the school calls. It is an
	internal write: the caller has already decided the disclosure may happen, so
	the log is written whoever the session user is."""
	labels = parse_record_types(record_types)
	if not labels:
		frappe.throw(_("Name at least one kind of record that was disclosed."))
	doc = frappe.get_doc(
		{
			"doctype": "Disclosure Log",
			"student": student,
			"recipient": recipient,
			"basis": basis,
			"release": release,
			"source": source,
			"note": note,
			"disclosed_by": disclosed_by or frappe.session.user,
			"disclosed_on": now_datetime(),
			**{RECORD_TYPES[label]: 1 for label in labels},
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.name


def validate_disclosure(doc, method=None):
	"""Disclosure Log validate: written once, never changed."""
	if not doc.is_new():
		frappe.throw(_("A disclosure can't be changed once it is logged."), frappe.PermissionError)
	if not cstr(doc.recipient).strip():
		frappe.throw(_("Name who received the records."))
	_sync_record_types(doc)
	if doc.release:
		release = frappe.db.get_value("Records Release", doc.release, ["student", "basis"], as_dict=True)
		if not release or release.student != doc.student:
			frappe.throw(_("That release belongs to another student."))
		doc.basis = doc.basis or release.basis
	if not doc.basis and not doc.source:
		# Entered by hand: say why it was allowed.
		frappe.throw(_("Name the Records Release or the basis for this disclosure."))
	doc.disclosed_by = doc.disclosed_by or frappe.session.user
	doc.disclosed_on = doc.disclosed_on or now_datetime()


def refuse_disclosure_delete(doc, method=None):
	frappe.throw(
		_("A disclosure is never deleted: the student may read the whole log."), frappe.PermissionError
	)


# -- §5 record requests --------------------------------------------------------------------


def _record_doctypes():
	"""RECORD_DOCTYPES limited to the doctypes this site has, with that field."""
	out = {}
	for doctype, field in RECORD_DOCTYPES.items():
		if not frappe.db.exists("DocType", doctype):
			continue
		if field == "name" or frappe.get_meta(doctype).has_field(field):
			out[doctype] = field
	return out


def _check_record(doc):
	if doc.record and not doc.record_doctype:
		frappe.throw(_("Say what kind of record it is."))
	if not doc.record_doctype:
		return
	field = _record_doctypes().get(doc.record_doctype)
	if not field:
		frappe.throw(_("A request can't name a {0}.").format(_(doc.record_doctype)))
	if not doc.record:
		return
	owner = doc.record if field == "name" else frappe.db.get_value(doc.record_doctype, doc.record, field)
	if not owner or owner != doc.student:
		frappe.throw(_("That record isn't this student's."))


PROTECTED_FIELDS = (
	"student",
	"kind",
	"record_doctype",
	"record",
	"request_text",
	"status",
	"submitted_on",
	"due_on",
	"decision",
	"answer",
	"decided_by",
	"decided_on",
)


def validate_record_request(doc, method=None):
	"""Student Record Request validate."""
	staff = _is_staff()
	if doc.is_new():
		if not staff:
			mine = _current_student()
			if not mine:
				frappe.throw(
					_("Only a student, or the registrar, can open a request."), frappe.PermissionError
				)
			doc.student = mine
			doc.hearing_note = None
		if not cstr(doc.request_text).strip():
			frappe.throw(_("Say what you are asking for."))
		doc.status = "Open"
		doc.decision = doc.answer = doc.decided_by = doc.decided_on = None
		doc.submitted_on = now_datetime()
		doc.due_on = add_days(getdate(doc.submitted_on), ANSWER_DAYS)
		_check_record(doc)
		return
	if frappe.flags.get(REQUEST_FLAG):
		return
	if not staff:
		frappe.throw(_("Only the registrar changes a request once it is sent."), frappe.PermissionError)
	before = doc.get_doc_before_save()
	if before and any(cstr(doc.get(f)) != cstr(before.get(f)) for f in PROTECTED_FIELDS):
		frappe.throw(_("Answer the request with Decide. Only the hearing note can be edited here."))


def after_insert_record_request(doc, method=None):
	from seminary.seminary import comms

	try:
		comms.send_to_role(
			"Registrar",
			"record-request-submitted",
			context=_request_ctx(doc),
			reference_doctype=doc.doctype,
			reference_name=doc.name,
			triggered_by="record-request-submitted",
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), f"record-request-submitted notice failed: {doc.name}")


def _request_ctx(doc):
	return {
		"student": doc.student_name or doc.student,
		"request": doc.name,
		"kind": _("inspect") if doc.kind == "Inspect" else _("amend"),
		"text": doc.request_text,
		"due": format_date(doc.due_on),
		"decision": _(doc.decision) if doc.decision else "",
		"answer": doc.answer or "",
		"refused_amend": doc.kind == "Amend" and doc.decision == "Refused",
		"url": get_url("/seminary/my-records"),
	}


def _save_flagged(doc):
	frappe.flags[REQUEST_FLAG] = True
	try:
		# Each caller checked who may act on this request before getting here:
		# the registrar for a decision, the request's own student or the
		# registrar for a withdrawal. A Student holds no write permission.
		doc.save(ignore_permissions=True)
	finally:
		frappe.flags[REQUEST_FLAG] = False


@frappe.whitelist(methods=["POST"])
def decide_record_request(name: str, decision: str, answer: str) -> str:
	"""The registrar's answer: Granted, Amended (an amendment request only) or Refused."""
	_require_staff()
	doc = frappe.get_doc("Student Record Request", name)
	if doc.status != "Open":
		frappe.throw(_("This request is already {0}.").format(_(doc.status)))
	if decision not in DECISIONS:
		frappe.throw(_("Choose Granted, Amended or Refused."))
	if decision == "Amended" and doc.kind != "Amend":
		frappe.throw(_("Only a request to amend a record can be answered Amended."))
	if not cstr(answer).strip():
		frappe.throw(_("Write the answer the student will read."))
	doc.update(
		{
			"decision": decision,
			"answer": answer.strip(),
			"decided_by": frappe.session.user,
			"decided_on": now_datetime(),
			"status": "Decided",
		}
	)
	_save_flagged(doc)
	_notify_student(doc)
	return doc.status


@frappe.whitelist(methods=["POST"])
def withdraw_record_request(name: str) -> str:
	"""The student who opened it, or the registrar, withdraws an open request."""
	doc = frappe.get_doc("Student Record Request", name)
	if not _is_staff() and (not _current_student() or _current_student() != doc.student):
		frappe.throw(_("Not permitted."), frappe.PermissionError)
	if doc.status != "Open":
		frappe.throw(_("This request is already {0}.").format(_(doc.status)))
	doc.status = "Withdrawn"
	_save_flagged(doc)
	return doc.status


def _notify_student(doc):
	from seminary.seminary import comms

	person = frappe.db.get_value("Student", doc.student, "person")
	if not person:
		return
	try:
		comms.send(
			person,
			"record-request-decided",
			context=_request_ctx(doc),
			reference_doctype=doc.doctype,
			reference_name=doc.name,
			triggered_by="record-request-decided",
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), f"record-request-decided notice failed: {doc.name}")


# -- portal: My records --------------------------------------------------------------------


@frappe.whitelist()
def my_records() -> dict:
	"""The caller's releases, disclosures and record requests. Every list is
	filtered to the session's own Student; anyone else gets empty lists."""
	student = _current_student() if frappe.session.user != "Guest" else None
	kinds = [{"value": d, "label": _(d)} for d in _record_doctypes()]
	if not student:
		return {
			"student": None,
			"releases": [],
			"disclosures": [],
			"requests": [],
			"record_doctypes": kinds,
		}
	labels = {b["value"]: b["label"] for b in _bases()}
	releases = frappe.get_all(
		"Records Release",
		filters={"student": student},
		fields=[
			"name",
			"recipient_name",
			"recipient_organisation",
			"record_types",
			"basis",
			"purpose",
			"valid_from",
			"valid_until",
			"signed_on",
		],
		order_by="valid_from desc, creation desc",
	)
	disclosures = frappe.get_all(
		"Disclosure Log",
		filters={"student": student},
		fields=["name", "disclosed_on", "recipient", "record_types", "basis", "release", "note"],
		order_by="disclosed_on desc",
	)
	for row in releases + disclosures:
		row["basis_label"] = labels.get(row.basis, row.basis or "")
	requests = frappe.get_all(
		"Student Record Request",
		filters={"student": student},
		fields=[
			"name",
			"kind",
			"status",
			"record_doctype",
			"record",
			"request_text",
			"submitted_on",
			"due_on",
			"decision",
			"answer",
			"decided_on",
		],
		order_by="submitted_on desc",
	)
	return {
		"student": student,
		"releases": releases,
		"disclosures": disclosures,
		"requests": requests,
		"record_doctypes": kinds,
	}


@frappe.whitelist()
def record_choices(record_doctype: str) -> list[dict]:
	"""The caller's own records of one kind, to name one in a request."""
	student = _require_student()
	field = _record_doctypes().get(record_doctype)
	if not field:
		frappe.throw(_("A request can't name a {0}.").format(_(record_doctype)))
	meta = frappe.get_meta(record_doctype)
	title = meta.title_field if meta.title_field and meta.has_field(meta.title_field) else None
	fields = ["name", "creation"] + ([title] if title else [])
	rows = frappe.get_all(
		record_doctype,
		filters={field: student},
		fields=fields,
		order_by="creation desc",
		limit_page_length=200,
	)
	return [
		{"value": r.name, "label": f"{r.get(title)} ({r.name})" if title and r.get(title) else r.name}
		for r in rows
	]


@frappe.whitelist(methods=["POST"])
def open_record_request(
	kind: str,
	request_text: str,
	record_doctype: str | None = None,
	record: str | None = None,
) -> dict:
	"""The student asks to inspect or amend one of their records."""
	student = _require_student()
	if kind not in ("Inspect", "Amend"):
		frappe.throw(_("Choose Inspect or Amend."))
	doc = frappe.get_doc(
		{
			"doctype": "Student Record Request",
			"student": student,
			"kind": kind,
			"request_text": request_text,
			"record_doctype": record_doctype or None,
			"record": record or None,
		}
	)
	doc.insert()
	return {"name": doc.name, "due_on": doc.due_on}
