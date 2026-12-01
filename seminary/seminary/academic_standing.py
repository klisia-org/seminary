# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Academic standing and academic progress (decisions/125).

Standing is per Program Enrollment. Every GPA recalculation calls `evaluate`, which compares the
enrollment's latest term with the rules of the student's catalog year and sets a flag:

- while the term is open, *Probation risk* or *Suspension risk* from the grades sent so far;
- once it closes, *Probation due*, *Suspension due* or *Good standing due*.

Staff decide by submitting an Academic Standing record. The system never sets a standing itself.

Billing apps ask for the figures with `get_academic_progress` and compare them with each
scholarship's own thresholds through `check_academic_progress`. They do not read seminary's
tables.
"""

import frappe
from frappe import _
from frappe.utils import cint, flt, get_url_to_form

from seminary.seminary.credits import format_credits

GOOD = "Good Standing"
PROBATION = "Probation"
SUSPENSION = "Suspension"

PROBATION_RISK = "Probation risk"
SUSPENSION_RISK = "Suspension risk"
DUE = {GOOD: "Good standing due", PROBATION: "Probation due", SUSPENSION: "Suspension due"}

# A seat the student holds, graded or not. Waitlisted and unseated rows hold no credits.
SEATED_STATES = ("Submitted", "Awaiting Payment", "Concluded")
# A seat whose grade is not sent yet.
UNGRADED_STATES = ("Submitted", "Awaiting Payment")


# -- figures ------------------------------------------------------------------------------


def get_academic_progress(program_enrollment, academic_term=None):
	"""The enrollment's progress figures for a term (default: its latest term).

	`credits_this_term` is what a credits-per-term rule compares: the credits enrolled while
	the term is open, and the credits earned once it closes."""
	from seminary.seminary.catalog_year import for_enrollment
	from seminary.seminary.gpa import gpa_of_rows

	pe = frappe.get_doc("Program Enrollment", program_enrollment)
	term = academic_term or latest_term(pe)
	program = for_enrollment(pe)
	attempted, earned = _graded_credits(pe, term) if term else (0.0, 0.0)
	enrolled = _enrolled_credits(pe.name, term)
	is_open = term_is_open(pe.name, term)
	term_gpa = gpa_of_rows(pe, program, term) if term and not program.is_ongoing else None
	return frappe._dict(
		program_enrollment=pe.name,
		academic_term=term,
		term_open=is_open,
		cumulative_gpa=flt(pe.current_gpa, 2),
		term_gpa=term_gpa,
		credits_enrolled=enrolled,
		credits_attempted=attempted,
		credits_earned=earned,
		credits_this_term=enrolled if is_open else earned,
		total_credits=flt(pe.totalcredits, 2),
		academic_standing=pe.academic_standing or GOOD,
		standing_flag=pe.standing_flag or None,
	)


def check_academic_progress(
	program_enrollment,
	min_gpa=None,
	min_credits_per_term=None,
	min_credits_total=None,
	academic_term=None,
):
	"""Compare an enrollment's figures with thresholds a caller sets, such as one scholarship's.

	A blank or zero threshold is not checked. The credits-per-term check needs a term.
	Returns {"ok", "reasons", "progress"}; `reasons` holds one sentence per missed threshold."""
	progress = get_academic_progress(program_enrollment, academic_term)
	reasons = []
	if flt(min_gpa) and progress.cumulative_gpa < flt(min_gpa, 2):
		reasons.append(_("GPA {0} below the {1} required.").format(progress.cumulative_gpa, flt(min_gpa, 2)))
	if flt(min_credits_per_term) and progress.academic_term:
		required = flt(min_credits_per_term, 2)
		if progress.credits_this_term < required:
			text = (
				_("Enrolled in {0} credits this term; {1} required.")
				if progress.term_open
				else _("Earned {0} credits in {2}; {1} required.")
			)
			reasons.append(
				text.format(
					format_credits(progress.credits_this_term),
					format_credits(required),
					progress.academic_term,
				)
			)
	if flt(min_credits_total) and progress.total_credits < flt(min_credits_total, 2):
		reasons.append(
			_("Minimum {0} total credits required (current {1}).").format(
				format_credits(min_credits_total), format_credits(progress.total_credits)
			)
		)
	return {"ok": not reasons, "reasons": reasons, "progress": progress}


def latest_term(pe):
	"""The latest Academic Term the enrollment has a seat or a graded row in."""
	from seminary.seminary.gpa import row_terms

	terms = {t for t in row_terms(pe).values() if t}
	terms.update(
		frappe.get_all(
			"Course Enrollment Individual",
			filters={
				"program_ce": pe.name,
				"docstatus": 1,
				"workflow_state": ("in", SEATED_STATES),
				"academic_term": ("is", "set"),
			},
			pluck="academic_term",
			distinct=True,
		)
	)
	if not terms:
		return None
	dated = frappe.get_all(
		"Academic Term",
		filters={"name": ("in", list(terms))},
		fields=["name"],
		order_by="term_start_date desc, name desc",
		limit=1,
		pluck="name",
	)
	return dated[0] if dated else None


def term_is_open(pe_name, academic_term):
	"""True while the student holds a seat in a dated section of the term whose grade is not sent.
	An open-ended section never keeps a term open (decisions/084 §2)."""
	if not academic_term:
		return False
	return bool(
		frappe.db.sql(
			"""SELECT 1
               FROM `tabCourse Enrollment Individual` cei
               INNER JOIN `tabCourse Schedule` cs ON cs.name = cei.coursesc_ce
               WHERE cei.program_ce = %(pe)s
                 AND cei.academic_term = %(term)s
                 AND cei.docstatus = 1
                 AND cei.workflow_state IN %(states)s
                 AND IFNULL(cei.withdrawn, 0) = 0
                 AND IFNULL(cei.course_cancelled, 0) = 0
                 AND IFNULL(cei.audit, 0) = 0
                 AND COALESCE(cs.open_ended, 0) = 0
                 AND COALESCE(cs.workflow_state, '') != 'Cancelled'
               LIMIT 1""",
			{"pe": pe_name, "term": academic_term, "states": UNGRADED_STATES},
		)
	)


def _enrolled_credits(pe_name, academic_term):
	if not academic_term:
		return 0.0
	rows = frappe.db.sql(
		"""SELECT COALESCE(SUM(credits), 0) FROM `tabCourse Enrollment Individual`
           WHERE program_ce = %(pe)s AND academic_term = %(term)s AND docstatus = 1
             AND workflow_state IN %(states)s
             AND IFNULL(withdrawn, 0) = 0 AND IFNULL(course_cancelled, 0) = 0
             AND IFNULL(audit, 0) = 0""",
		{"pe": pe_name, "term": academic_term, "states": SEATED_STATES},
	)
	return flt(rows[0][0], 2) if rows else 0.0


def _graded_credits(pe, academic_term):
	"""(attempted, earned) in the term: every row with a final grade is attempted, and the
	passed ones are earned. A withdrawal with a grade counts as attempted."""
	from seminary.seminary.gpa import row_terms

	terms = row_terms(pe)
	attempted = earned = 0.0
	for pec in pe.courses or []:
		if terms.get(pec.name) != academic_term or not pec.pec_finalgradecode:
			continue
		attempted += flt(pec.credits)
		if pec.status == "Pass":
			earned += flt(pec.credits)
	return flt(attempted, 2), flt(earned, 2)


# -- rules and flags ---------------------------------------------------------------------


def _rules(program):
	return frappe._dict(
		min_gpa=flt(program.get("standing_min_gpa")),
		min_term_gpa=flt(program.get("standing_min_term_gpa")),
		probation_terms=cint(program.get("standing_probation_terms")),
	)


def _missed(rules, progress):
	reasons = []
	if rules.min_gpa and progress.cumulative_gpa < rules.min_gpa:
		reasons.append(_("Cumulative GPA {0} is below {1}.").format(progress.cumulative_gpa, rules.min_gpa))
	if rules.min_term_gpa and progress.term_gpa is not None and progress.credits_attempted:
		if progress.term_gpa < rules.min_term_gpa:
			reasons.append(
				_("Term GPA {0} in {1} is below {2}.").format(
					progress.term_gpa, progress.academic_term, rules.min_term_gpa
				)
			)
	return reasons


def evaluate_safe(pe_name):
	"""`evaluate`, logged instead of raised: a standing bug must never break grade entry."""
	try:
		evaluate(pe_name)
	except Exception:
		frappe.log_error(frappe.get_traceback(), f"Academic standing check failed ({pe_name})")


def evaluate(pe_name):
	"""Set or clear the enrollment's standing flag. Returns the flag (or None)."""
	from seminary.seminary.catalog_year import for_enrollment

	pe = frappe.db.get_value(
		"Program Enrollment",
		pe_name,
		["name", "docstatus", "standing_flag", "standing_flag_term"],
		as_dict=True,
	)
	if not pe or pe.docstatus != 1:
		return None
	program = for_enrollment(pe_name)
	rules = _rules(program)
	if program.is_ongoing or not (rules.min_gpa or rules.min_term_gpa):
		_set_flag(pe, None, None, [])
		return None

	progress = get_academic_progress(pe_name)
	term = progress.academic_term
	if not term:
		_set_flag(pe, None, None, [])
		return None

	missed = _missed(rules, progress)
	before = standing_before(pe_name, term)
	decided = _decision(pe_name, term)
	outcome = _outcome(pe_name, rules, missed, before, term)

	if progress.term_open and not decided:
		flag = None
		if missed:
			flag = SUSPENSION_RISK if outcome == SUSPENSION else PROBATION_RISK
	elif decided:
		# Grades changed after the decision: reflag, never rewrite it (§4).
		flag = DUE[outcome] if outcome != decided else None
		if flag:
			missed = [_("The grades changed after the {0} decision.").format(_(decided)), *missed]
	else:
		flag = None if outcome == GOOD and before == GOOD else DUE[outcome]

	_set_flag(pe, flag, term if flag else None, missed)
	return flag


def _outcome(pe_name, rules, missed, before, term):
	if not missed:
		return GOOD
	if (
		before in (PROBATION, SUSPENSION)
		and rules.probation_terms
		and _probation_run(pe_name, term) >= rules.probation_terms
	):
		return SUSPENSION
	return PROBATION


def _set_flag(pe, flag, term, reasons):
	note = " ".join(reasons) if flag else ""
	if (pe.standing_flag or None) == flag and (pe.standing_flag_term or None) == term:
		if flag:
			frappe.db.set_value(
				"Program Enrollment", pe.name, "standing_flag_note", note, update_modified=False
			)
		return
	frappe.db.set_value(
		"Program Enrollment",
		pe.name,
		{"standing_flag": flag or "", "standing_flag_term": term, "standing_flag_note": note},
		update_modified=False,
	)
	if flag:
		_notify_flag(pe.name, flag, term, note)


# -- decisions ----------------------------------------------------------------------------


def _decisions(pe_name):
	"""Submitted decisions, latest term first."""
	return frappe.db.sql(
		"""SELECT s.name, s.standing, s.academic_term
           FROM `tabAcademic Standing` s
           LEFT JOIN `tabAcademic Term` t ON t.name = s.academic_term
           WHERE s.program_enrollment = %s AND s.docstatus = 1
           ORDER BY t.term_start_date DESC, s.creation DESC""",
		(pe_name,),
		as_dict=True,
	)


def _decision(pe_name, term):
	return frappe.db.get_value(
		"Academic Standing",
		{"program_enrollment": pe_name, "academic_term": term, "docstatus": 1},
		"standing",
	)


def _term_start(term):
	return frappe.db.get_value("Academic Term", term, "term_start_date") if term else None


def _earlier(pe_name, term):
	"""Decisions for terms before `term`, latest first."""
	start = _term_start(term)
	rows = [d for d in _decisions(pe_name) if d.academic_term != term]
	if not start:
		return rows
	return [d for d in rows if (_term_start(d.academic_term) or start) < start]


def standing_before(pe_name, term):
	"""The standing a student carried into `term`."""
	rows = _earlier(pe_name, term)
	return rows[0].standing if rows else GOOD


def _probation_run(pe_name, term):
	"""How many terms in a row, before `term`, the student was on probation."""
	run = 0
	for d in _earlier(pe_name, term):
		if d.standing != PROBATION:
			break
		run += 1
	return run


def current_standing(pe_name):
	rows = _decisions(pe_name)
	return rows[0].standing if rows else GOOD


def apply_decision(doc):
	"""On submit or cancel of an Academic Standing record: refresh the enrollment's standing,
	place or lift the Academic hold, and re-flag."""
	from seminary.seminary.student_standing import add_hold, recompute_standing

	standing = current_standing(doc.program_enrollment)
	frappe.db.set_value(
		"Program Enrollment", doc.program_enrollment, "academic_standing", standing, update_modified=False
	)
	if standing == SUSPENSION:
		latest = _decisions(doc.program_enrollment)[0]
		add_hold(
			doc.student,
			"Academic",
			reason=_("Academic suspension from {0}.").format(doc.program),
			source_doctype="Academic Standing",
			source_name=latest.name,
		)
	else:
		_lift_suspension_holds(doc.program_enrollment)
	if doc.student:
		recompute_standing(doc.student)
	evaluate(doc.program_enrollment)


def _lift_suspension_holds(pe_name):
	records = frappe.get_all("Academic Standing", filters={"program_enrollment": pe_name}, pluck="name")
	if not records:
		return
	for row in frappe.get_all(
		"Student Hold",
		filters={
			"source_doctype": "Academic Standing",
			"source_name": ("in", records),
			"is_active": 1,
		},
		pluck="name",
	):
		frappe.db.set_value(
			"Student Hold",
			row,
			{
				"is_active": 0,
				"lifted_on": frappe.utils.today(),
				"lifted_by": frappe.session.user,
			},
			update_modified=False,
		)


# -- notices ------------------------------------------------------------------------------


def _staff_people(pe_name):
	return frappe.db.sql_list(
		"""SELECT DISTINCT i.person
           FROM `tabProgram Enrollment Mentor` m
           JOIN `tabInstructor` i ON i.name = m.instructor
           WHERE m.parent = %s AND m.parenttype = 'Program Enrollment'
             AND IFNULL(m.active, 0) = 1 AND IFNULL(i.person, '') != ''""",
		(pe_name,),
	)


def _notify_flag(pe_name, flag, term, note):
	from seminary.seminary import comms

	if not frappe.db.exists("Communication Template", "academic-standing-flag"):
		return
	pe = frappe.db.get_value("Program Enrollment", pe_name, ["student_name", "program"], as_dict=True)
	ctx = {
		"student": pe.student_name,
		"program": pe.program,
		"flag": _(flag),
		"term": term,
		"reasons": note,
		"url": get_url_to_form("Program Enrollment", pe_name),
	}
	kwargs = {
		"context": ctx,
		"reference_doctype": "Program Enrollment",
		"reference_name": pe_name,
		"triggered_by": "academic-standing-flag",
	}
	for person in _staff_people(pe_name):
		try:
			comms.send(person, "academic-standing-flag", **kwargs)
		except Exception:
			frappe.log_error(frappe.get_traceback(), f"Standing flag notice failed: {pe_name}")
	try:
		comms.send_to_role("Registrar", "academic-standing-flag", **kwargs)
	except Exception:
		frappe.log_error(frappe.get_traceback(), f"Standing flag notice failed: {pe_name}")


def notify_decision(doc):
	"""Tell the student the standing staff recorded."""
	from seminary.seminary import comms

	if not frappe.db.exists("Communication Template", "academic-standing-decided"):
		return
	person = frappe.db.get_value("Student", doc.student, "person")
	if not person:
		return
	try:
		comms.send(
			person,
			"academic-standing-decided",
			context={
				"student": doc.student_name,
				"program": doc.program,
				"standing": _(doc.standing),
				"term": doc.academic_term,
				"note": doc.note or "",
			},
			reference_doctype="Academic Standing",
			reference_name=doc.name,
			triggered_by="academic-standing-decided",
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), f"Standing decision notice failed: {doc.name}")
