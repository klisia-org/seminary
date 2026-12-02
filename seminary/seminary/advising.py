# Copyright (c) 2026, Murilo R. Melo and contributors
# For license information, please see license.txt
"""Academic advisors (decisions/127).

One advisor per Program Enrollment, drawn from the program's academic unit
through the faculty capability pool (decisions/059). The claim is recorded on
the enrollment as ``advisor_unit``: set when a place was counted, cleared when
it is given back. That one field makes the release idempotent and keeps it
pointed at the unit the place came from, even if the program later moves to
another unit.

Manual entry wins, as everywhere in the pool: a person picked on the form
counts against their place in that unit when they hold one, and is simply
not counted when they don't.
"""

import frappe
from frappe import _

from seminary.seminary import faculty
from seminary.seminary.guards import require_registrar

ACADEMIC_ADVISOR_ROUTE = "Academic Advisor"
ADVISEES_KEY = "Advisees"

# An advisor stays through a leave of absence (decisions/127 §3).
ADVISED_STATUSES = ("Active", "Leave of Absence")


def _unit(program):
	return frappe.db.get_value("Program", program, "academic_unit") if program else None


def _note(pe_name, instructor):
	name = frappe.db.get_value("Instructor", instructor, "instructor_name") or instructor
	frappe.get_doc("Program Enrollment", pe_name).add_comment(
		"Info", _("Academic advisor assigned from the advising pool: {0}").format(name)
	)


# ------------------------------------------------------------------ lifecycle


def on_submit(pe):
	"""Claim a place for the advisor typed on the form, or draw one."""
	from seminary.seminary import history

	if history.importing() or (pe.status or "Active") not in ADVISED_STATUSES:
		return
	unit = _unit(pe.program)
	if not unit:
		return
	if pe.academic_advisor:
		if faculty.claim_for(unit, ACADEMIC_ADVISOR_ROUTE, pe.academic_advisor):
			pe.db_set("advisor_unit", unit, update_modified=False)
		return
	advisor = faculty.claim_capability(unit, ACADEMIC_ADVISOR_ROUTE)
	if advisor:
		pe.db_set({"academic_advisor": advisor, "advisor_unit": unit}, update_modified=False)
		_note(pe.name, advisor)


def before_update_after_submit(pe):
	"""A changed advisor gives back the old place and counts the new one; a
	save that leaves the enrollment gives the place back."""
	before = getattr(pe, "_doc_before_save", None)
	if not before:
		return
	if before.academic_advisor != pe.academic_advisor:
		if before.advisor_unit and before.academic_advisor:
			faculty.release_capability(before.advisor_unit, before.academic_advisor, ACADEMIC_ADVISOR_ROUTE)
		pe.advisor_unit = None
		if pe.academic_advisor and pe.status in ADVISED_STATUSES:
			unit = _unit(pe.program)
			if unit and faculty.claim_for(unit, ACADEMIC_ADVISOR_ROUTE, pe.academic_advisor):
				pe.advisor_unit = unit
	if pe.advisor_unit and pe.status not in ADVISED_STATUSES:
		faculty.release_capability(pe.advisor_unit, pe.academic_advisor, ACADEMIC_ADVISOR_ROUTE)
		pe.advisor_unit = None


def release(pe):
	"""Give the place back. Called on every status change out of advising
	and on cancel; safe to call twice."""
	if pe.get("advisor_unit") and pe.get("academic_advisor"):
		faculty.release_capability(pe.advisor_unit, pe.academic_advisor, ACADEMIC_ADVISOR_ROUTE)
		pe.db_set("advisor_unit", None, update_modified=False)


@frappe.whitelist(methods=["POST"])
def assign_advisors(program: str):
	"""Draw advisors for this program's enrollments that have none (§4).

	Never runs on its own: some schools advise by hand or with outside
	faculty, and a migration that seated advisors for them would be wrong.
	"""
	require_registrar()
	unit = _unit(program)
	if not unit:
		frappe.throw(_("Set the program's Academic Unit before assigning advisors."))
	names = frappe.get_all(
		"Program Enrollment",
		filters={
			"program": program,
			"docstatus": 1,
			"status": ("in", ADVISED_STATUSES),
			"academic_advisor": ("is", "not set"),
		},
		pluck="name",
		order_by="enrollment_date asc",
	)
	assigned = 0
	for name in names:
		advisor = faculty.claim_capability(unit, ACADEMIC_ADVISOR_ROUTE)
		if not advisor:
			break
		frappe.db.set_value(
			"Program Enrollment",
			name,
			{"academic_advisor": advisor, "advisor_unit": unit},
			update_modified=False,
		)
		_note(name, advisor)
		assigned += 1
	return {"assigned": assigned, "without": len(names) - assigned}


# ------------------------------------------------------------------ reading


def advises(program_enrollment, user=None) -> bool:
	"""Is the user the advisor on this enrollment?"""
	inst = faculty.current_instructor(user)
	if not (inst and program_enrollment):
		return False
	return frappe.db.get_value("Program Enrollment", program_enrollment, "academic_advisor") == inst


def has_advisees(inst) -> bool:
	return bool(
		inst
		and frappe.db.exists(
			"Program Enrollment",
			{"academic_advisor": inst, "docstatus": 1, "status": ("in", ADVISED_STATUSES)},
		)
	)


def advisor_card(program_enrollment):
	"""Who advises this student, for the student's own pages (§6)."""
	inst = frappe.db.get_value("Program Enrollment", program_enrollment, "academic_advisor")
	if not inst:
		return None
	row = frappe.db.get_value("Instructor", inst, ["instructor_name", "person"], as_dict=True)
	if not row:
		return None
	return {"instructor": inst, "name": row.instructor_name, "person": row.person}


def advisee_rows(full, inst, limit=500):
	"""The My Advisees list (§5): the caller's advisees, or every advised
	student for a full-access role."""
	filters = {"docstatus": 1, "status": ("in", ADVISED_STATUSES)}
	if full:
		filters["academic_advisor"] = ("is", "set")
	elif inst:
		filters["academic_advisor"] = inst
	else:
		return []
	rows = frappe.get_all(
		"Program Enrollment",
		filters=filters,
		fields=[
			"name",
			"student",
			"student_name",
			"program",
			"status",
			"academic_advisor",
			"current_std_term",
			"totalcredits",
			"current_gpa",
			"academic_standing",
			"standing_flag",
		],
		order_by="student_name asc",
		limit=limit,
	)
	if not rows:
		return []
	students = list({r.student for r in rows})

	holds = {}
	for h in frappe.get_all(
		"Student Hold",
		filters={"parent": ("in", students), "parentfield": "student_holds", "is_active": 1},
		fields=["parent", "hold_type"],
	):
		holds.setdefault(h.parent, []).append(h.hold_type)

	# Sections still in progress: on the roster and not yet sent to the record.
	courses = {}
	for c in frappe.db.sql(
		"""
        SELECT r.student, r.course_sc, cs.title, r.fscore, r.fgrade,
               r.attendance_alert_level, r.failed_for_absence, r.incomplete
        FROM `tabScheduled Course Roster` r
        JOIN `tabCourse Schedule` cs ON cs.name = r.course_sc
        WHERE r.student IN %(students)s AND r.active = 1 AND r.grades_sent_on IS NULL
        ORDER BY cs.title
        """,
		{"students": tuple(students)},
		as_dict=True,
	):
		courses.setdefault(c.student, []).append(c)

	names = {}
	if full:
		names = dict(
			frappe.get_all(
				"Instructor",
				filters={"name": ("in", list({r.academic_advisor for r in rows}))},
				fields=["name", "instructor_name"],
				as_list=True,
			)
		)
	for r in rows:
		r["holds"] = holds.get(r.student, [])
		r["courses"] = courses.get(r.student, [])
		if full:
			r["advisor_name"] = names.get(r.academic_advisor, r.academic_advisor)
	return rows


def advisor_recipients():
	"""Messaging audience "Academic Advisor": the session student's advisors."""
	from seminary.seminary.guards import current_student

	student = current_student()
	if not student:
		return []
	rows = frappe.db.sql(
		"""
        SELECT DISTINCT i.person, i.instructor_name
        FROM `tabProgram Enrollment` pe
        JOIN `tabInstructor` i ON i.name = pe.academic_advisor
        WHERE pe.student = %(student)s AND pe.docstatus = 1
          AND pe.status IN %(statuses)s AND IFNULL(i.person, '') != ''
        """,
		{"student": student, "statuses": ADVISED_STATUSES},
		as_dict=True,
	)
	return [
		{"person": r.person, "label": r.instructor_name, "kind": "Instructor", "courses": []} for r in rows
	]
