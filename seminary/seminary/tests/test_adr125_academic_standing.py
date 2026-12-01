# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""decisions/125: academic standing flags and decisions, and the academic progress figures."""

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_months, getdate

from seminary.seminary import academic_standing as standing
from seminary.seminary.gpa import recompute_program_enrollment_gpa
from seminary.seminary.tests import cohort_fixtures as fx
from seminary.seminary.tests.test_adr119_final_grades import _scale


class ADR125Case(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		frappe.db.savepoint("adr125")
		# Notices are not under test, and the test site may send real ones.
		self._notices = patch.object(standing, "_notify_flag")
		self._notices.start()
		self.scale = _scale()
		self.terms = [self.term(-12), self.term(-6), self.term(0)]
		self.program = self.make_program(min_gpa=2.0, probation_terms=1)
		self.student = fx.make_student()
		self.pe = fx.make_enrollment(self.student, self.program)

	def tearDown(self):
		self._notices.stop()
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="adr125")
		frappe.local.grading_scale_intervals = {}
		super().tearDown()

	# -- fixtures --------------------------------------------------------------------

	def term(self, months):
		start = getdate(add_months(getdate(), months - 2))
		year = fx.uid("AY")
		frappe.get_doc(
			{
				"doctype": "Academic Year",
				"academic_year_name": year,
				"year_start_date": start,
				"year_end_date": add_months(start, 5),
			}
		).insert(ignore_permissions=True)
		return (
			frappe.get_doc(
				{
					"doctype": "Academic Term",
					"academic_year": year,
					"term_name": fx.uid("T"),
					"term_start_date": start,
					"term_end_date": add_months(start, 4),
				}
			)
			.insert(ignore_permissions=True)
			.name
		)

	def make_program(self, min_gpa=0, min_term_gpa=0, probation_terms=0):
		program = fx.make_program()
		frappe.db.set_value(
			"Program",
			program.name,
			{
				"basis_for_gpa": 4,
				"is_weighted": 1,
				"standing_min_gpa": min_gpa,
				"standing_min_term_gpa": min_term_gpa,
				"standing_probation_terms": probation_terms,
			},
		)
		frappe.clear_document_cache("Program", program.name)
		return frappe.get_doc("Program", program.name)

	def course(self, term, grade=None, credits=3, state="Submitted"):
		"""A seat in a dated section of `term`; with `grade` (0-100), its graded row too."""
		cs = fx.uid("CS")
		frappe.get_doc(
			{
				"doctype": "Course Schedule",
				"name": cs,
				"workflow_state": "Grading",
				"open_ended": 0,
				"gradesc_cs": self.scale,
				"maxnumgrade": 100,
				"academic_term": term,
				"title": "Test Course",
			}
		).db_insert()
		frappe.get_doc(
			{
				"doctype": "Course Enrollment Individual",
				"name": fx.uid("CEI"),
				"program_ce": self.pe.name,
				"student_ce": self.student.name,
				"coursesc_ce": cs,
				"academic_term": term,
				"credits": credits,
				"docstatus": 1,
				"workflow_state": "Concluded" if grade is not None else state,
			}
		).db_insert()
		if grade is not None:
			self.grade(cs, term, grade, credits)
		return cs

	def grade(self, cs, term, grade, credits=3):
		code = "A" if grade >= 90 else "B" if grade >= 80 else "C" if grade >= 70 else "F"
		idx = frappe.db.count("Program Enrollment Course", {"parent": self.pe.name}) + 1
		frappe.get_doc(
			{
				"doctype": "Program Enrollment Course",
				"name": fx.uid("PEC"),
				"parent": self.pe.name,
				"parenttype": "Program Enrollment",
				"parentfield": "courses",
				"idx": idx,
				"course": cs,
				"academic_term": term,
				"credits": credits,
				"pec_finalgradenum": grade,
				"pec_finalgradecode": code,
				"status": "Fail" if code == "F" else "Pass",
				"count_in_gpa": 1,
			}
		).db_insert()

	def recompute(self):
		recompute_program_enrollment_gpa(self.pe.name)
		return frappe.db.get_value(
			"Program Enrollment",
			self.pe.name,
			["standing_flag", "standing_flag_term", "academic_standing", "current_gpa"],
			as_dict=True,
		)

	def decide(self, term, value):
		doc = frappe.get_doc(
			{
				"doctype": "Academic Standing",
				"program_enrollment": self.pe.name,
				"academic_term": term,
				"standing": value,
				"note": "ZZ test",
			}
		).insert()
		doc.submit()
		return doc


class TestFlags(ADR125Case):
	def test_open_term_flags_probation_risk(self):
		t = self.terms[2]
		self.course(t, grade=30)  # an F already sent
		self.course(t)  # still being taught
		pe = self.recompute()
		self.assertEqual((pe.standing_flag, pe.standing_flag_term), ("Probation risk", t))

	def test_closed_term_flags_probation_due_and_the_decision_clears_it(self):
		t = self.terms[0]
		self.course(t, grade=30)
		self.assertEqual(self.recompute().standing_flag, "Probation due")
		doc = self.decide(t, "Probation")
		self.assertEqual(doc.flag, "Probation due")
		self.assertEqual((doc.credits_attempted, doc.credits_earned), (3, 0))
		pe = self.recompute()
		self.assertEqual((pe.academic_standing, pe.standing_flag), ("Probation", ""))

	def test_good_grades_raise_no_flag(self):
		self.course(self.terms[0], grade=95)
		pe = self.recompute()
		self.assertEqual((pe.standing_flag, pe.academic_standing), ("", "Good Standing"))

	def test_no_rules_no_flag(self):
		program = self.make_program()
		self.pe = fx.make_enrollment(self.student, program)
		self.course(self.terms[0], grade=30)
		self.assertEqual(self.recompute().standing_flag, "")

	def test_term_gpa_rule(self):
		program = self.make_program(min_term_gpa=2.5)
		self.pe = fx.make_enrollment(self.student, program)
		self.course(self.terms[0], grade=95, credits=9)
		self.course(self.terms[1], grade=75)  # term GPA 3.0: fine
		self.assertEqual(self.recompute().standing_flag, "")
		self.course(self.terms[1], grade=10)  # term GPA 1.7, cumulative still high
		self.assertEqual(self.recompute().standing_flag, "Probation due")


class TestDecisions(ADR125Case):
	def test_probation_then_suspension_then_reinstatement(self):
		t1, t2, t3 = self.terms
		self.course(t1, grade=30)
		self.recompute()
		self.decide(t1, "Probation")

		self.course(t2, grade=40)
		self.assertEqual(self.recompute().standing_flag, "Suspension due")
		suspension = self.decide(t2, "Suspension")
		holds = frappe.get_all(
			"Student Hold",
			filters={"source_name": suspension.name, "is_active": 1},
			pluck="hold_type",
		)
		self.assertEqual(holds, ["Academic"])
		self.assertEqual(frappe.db.get_value("Student", self.student.name, "student_standing"), "Suspended")

		self.course(t3, grade=99, credits=12)
		self.assertEqual(self.recompute().standing_flag, "Good standing due")
		self.decide(t3, "Good Standing")
		self.assertFalse(frappe.db.exists("Student Hold", {"source_name": suspension.name, "is_active": 1}))
		self.assertEqual(self.recompute().academic_standing, "Good Standing")

	def test_cancelling_a_suspension_lifts_the_hold(self):
		t1, t2, _ = self.terms
		self.course(t1, grade=30)
		self.decide(t1, "Probation")
		self.course(t2, grade=40)
		suspension = self.decide(t2, "Suspension")
		suspension.cancel()
		self.assertFalse(frappe.db.exists("Student Hold", {"source_name": suspension.name, "is_active": 1}))
		self.assertEqual(
			frappe.db.get_value("Program Enrollment", self.pe.name, "academic_standing"), "Probation"
		)

	def test_one_decision_per_term(self):
		t = self.terms[0]
		self.course(t, grade=30)
		self.decide(t, "Probation")
		self.assertRaises(frappe.ValidationError, self.decide, t, "Good Standing")

	def test_a_grade_change_reflags_and_keeps_the_decision(self):
		t = self.terms[0]
		self.course(t, grade=30)
		self.recompute()
		doc = self.decide(t, "Probation")
		frappe.db.set_value(
			"Program Enrollment Course",
			{"parent": self.pe.name},
			{"pec_finalgradenum": 95, "pec_finalgradecode": "A", "status": "Pass"},
		)
		pe = self.recompute()
		self.assertEqual(pe.standing_flag, "Good standing due")
		self.assertEqual(frappe.db.get_value("Academic Standing", doc.name, "standing"), "Probation")


class TestProgress(ADR125Case):
	def test_credits_this_term_are_enrolled_while_open(self):
		t = self.terms[2]
		self.course(t, grade=30)
		self.course(t, credits=6)
		progress = standing.get_academic_progress(self.pe.name, t)
		self.assertTrue(progress.term_open)
		self.assertEqual(
			(progress.credits_enrolled, progress.credits_attempted, progress.credits_this_term), (9, 3, 9)
		)

	def test_credits_this_term_are_earned_once_closed(self):
		t = self.terms[0]
		self.course(t, grade=30)
		self.course(t, grade=95)
		progress = standing.get_academic_progress(self.pe.name, t)
		self.assertFalse(progress.term_open)
		self.assertEqual((progress.credits_earned, progress.credits_this_term), (3, 3))

	def test_waitlisted_seats_hold_no_credits(self):
		t = self.terms[2]
		self.course(t, state="Waitlisted", credits=6)
		self.assertEqual(standing.get_academic_progress(self.pe.name, t).credits_enrolled, 0)

	def test_check_reports_each_missed_threshold(self):
		t = self.terms[0]
		self.course(t, grade=30)
		self.course(t, grade=95)
		self.recompute()
		result = standing.check_academic_progress(
			self.pe.name, min_gpa=3, min_credits_per_term=6, min_credits_total=200, academic_term=t
		)
		self.assertFalse(result["ok"])
		self.assertEqual(len(result["reasons"]), 3)
		self.assertIn("Earned 3 credits", result["reasons"][1])
		self.assertTrue(standing.check_academic_progress(self.pe.name, academic_term=t)["ok"])

	def test_latest_term_is_the_default(self):
		self.course(self.terms[0], grade=95)
		self.course(self.terms[2])
		self.assertEqual(standing.get_academic_progress(self.pe.name).academic_term, self.terms[2])
