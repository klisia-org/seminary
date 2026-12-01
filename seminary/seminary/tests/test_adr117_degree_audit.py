# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""decisions/117: the degree audit and registration read the student's catalog year.

The audit names the catalog, gives one answer to "eligible" (a list of what blocks it), shows
leveling, limits, transfer credit and the courses outside the requirements, and the course picker
keeps a course the student's catalog requires after the Program drops it.
"""

import frappe
from frappe.utils import add_days

from seminary.seminary import catalog_year as cy
from seminary.seminary.api import _graduate_by_state, _program_audit, registrable_courses
from seminary.seminary.graduation_candidate import _compute
from seminary.seminary.tests.test_adr115_catalog_years import CatalogCase, _course, _enroll


def _result(pe, course, status="Pass", credits=3, **extra):
	frappe.get_doc(
		{
			"doctype": "Program Enrollment Course",
			"name": frappe.generate_hash(length=10),
			"parent": pe,
			"parenttype": "Program Enrollment",
			"parentfield": "courses",
			"course_name": course,
			"credits": credits,
			"count_in_gpa": 1,
			"status": status,
			**extra,
		}
	).db_insert()


def _leveling(pe, course, resolution="Required"):
	frappe.get_doc(
		{
			"doctype": "Program Enrollment Leveling",
			"name": frappe.generate_hash(length=10),
			"parent": pe,
			"parenttype": "Program Enrollment",
			"parentfield": "leveling",
			"kind": "Leveling Course",
			"course": course,
			"resolution": resolution,
		}
	).db_insert()


def _set_catalog(catalog, **values):
	for field, value in values.items():
		frappe.db.set_value(cy.CATALOG, catalog, field, value, update_modified=False)
	frappe.clear_document_cache(cy.CATALOG, catalog)


class TestAuditReadsTheCatalog(CatalogCase):
	def setUp(self):
		super().setUp()
		self.pe = _enroll(self.early, self.program, self.t2).name

	def test_the_catalog_is_named(self):
		audit = _program_audit(self.pe)
		year = frappe.db.get_value(cy.CATALOG, self.first, "catalog_year")
		self.assertEqual(audit["catalog_year"], year)
		self.assertIn(year, audit["disclaimer"])
		self.assertIn(self.program, audit["disclaimer"])
		meta = frappe.get_meta("Program Enrollment").get_field("graduation_policy")
		self.assertTrue(meta.in_list_view and meta.in_standard_filter)

	def test_eligible_only_when_nothing_blocks(self):
		audit = _program_audit(self.pe)
		self.assertFalse(audit["graduation_eligible"])
		self.assertTrue(any(self.core in line for line in audit["blocking"]))

		_result(self.pe, self.core)
		_result(self.pe, self.elective)
		_result(self.pe, self.dropped)
		frappe.db.set_value("Program Enrollment", self.pe, "totalcredits", 9)
		audit = _program_audit(self.pe)
		self.assertEqual(audit["blocking"], [])
		self.assertTrue(audit["graduation_eligible"])

	def test_required_leveling_blocks_as_the_graduation_check_does(self):
		remedial = _course()
		_leveling(self.pe, remedial)
		for course in (self.core, self.elective, self.dropped):
			_result(self.pe, course)
		frappe.db.set_value("Program Enrollment", self.pe, "totalcredits", 9)

		audit = _program_audit(self.pe)
		row = audit["leveling"][0]
		self.assertTrue(row["blocking"])
		self.assertEqual(row["status"], "Not Started")
		self.assertFalse(audit["graduation_eligible"])
		self.assertTrue(any("Leveling" in line for line in audit["blocking"]))
		self.assertFalse(_compute(frappe.db.get_value("Program Enrollment", self.pe, "*", as_dict=True)))

		_result(self.pe, remedial)
		audit = _program_audit(self.pe)
		self.assertFalse(audit["leveling"][0]["blocking"])
		self.assertTrue(audit["graduation_eligible"])
		# A leveling course doesn't count toward the degree.
		other = next(r for r in audit["other_courses"] if r["course"] == remedial)
		self.assertTrue(other["leveling"])
		self.assertIsNone(other["counts_toward"])

	def test_the_gpa_floor_is_a_line_and_blocks(self):
		_set_catalog(self.first, min_graduation_gpa=3.0)
		frappe.db.set_value("Program Enrollment", self.pe, "current_gpa", 2.5)
		audit = _program_audit(self.pe)
		gpa = next(limit for limit in audit["limits"] if limit["key"] == "gpa")
		self.assertEqual(gpa["state"], "over")
		self.assertIn(gpa["blocking_label"], audit["blocking"])

	def test_transfer_credit_is_marked_and_counted_against_the_cap(self):
		_set_catalog(self.first, max_transfer_credits=2)
		_result(self.pe, self.core, is_transfer=1, source_course_code="TH-101", source_term="Fall 2020")
		audit = _program_audit(self.pe)
		core = next(mc for mc in audit["mandatory_courses"] if mc["course"] == self.core)
		self.assertEqual(core["status"], "Completed")
		self.assertEqual(core["transfer"]["source_course_code"], "TH-101")
		self.assertEqual(core["transfer"]["source_term"], "Fall 2020")
		self.assertEqual(audit["transfer_credits_earned"], 3)
		cap = next(limit for limit in audit["limits"] if limit["key"] == "transfer")
		self.assertEqual(cap["state"], "over")
		# Shown, not blocking.
		self.assertNotIn("blocking_label", cap)

	def test_other_courses_are_listed_with_what_they_count_toward(self):
		_result(self.pe, self.core)
		_result(self.pe, self.elective)
		audit = _program_audit(self.pe)
		other = {r["course"]: r for r in audit["other_courses"]}
		self.assertNotIn(self.core, other)
		self.assertEqual(other[self.elective]["counts_toward"], "Elective")
		self.assertEqual(other[self.elective]["status"], "Completed")


class TestGraduateBy(CatalogCase):
	def test_amber_in_the_last_term_before_and_red_after(self):
		start = frappe.db.get_value("Academic Term", self.t3, "term_start_date")
		deadline = add_days(start, 1)
		self.assertEqual(_graduate_by_state(deadline, on=add_days(start, -1)), "ok")
		self.assertEqual(_graduate_by_state(deadline, on=start), "warn")
		self.assertEqual(_graduate_by_state(deadline, on=add_days(deadline, 1)), "over")


class TestRegistrationReadsTheCatalog(CatalogCase):
	def test_a_course_dropped_from_the_program_stays_registrable_for_its_catalog(self):
		early = _enroll(self.early, self.program, self.t2)

		def drop(doc):
			doc.catalog_courses = [r for r in doc.catalog_courses if r.course != self.dropped]

		second = self._next_catalog(edit=drop)
		self._take_effect(second.name)
		self.assertTrue(
			frappe.db.get_value(
				"Program Course", {"parent": self.program, "course": self.dropped}, "disabled"
			)
		)
		late = _enroll(self.late, self.program, self.t3)

		self.assertIn(self.dropped, registrable_courses(early.name))
		self.assertNotIn(self.dropped, registrable_courses(late.name))
		self.assertIn(self.core, registrable_courses(late.name))

	def test_a_time_based_catalog_term_limit_comes_from_the_catalog(self):
		pe = _enroll(self.early, self.program, self.t2)
		frappe.db.set_value("Program Enrollment", pe.name, "current_std_term", 1)
		# The live Program puts the elective in term 3 and adds a term-3 course the catalog lacks.
		later = _course()
		frappe.db.set_value("Program", self.program, "program_type", "Time-based")
		frappe.db.set_value(
			"Program Course", {"parent": self.program, "course": self.elective}, "course_term", 3
		)
		program = frappe.get_doc("Program", self.program)
		program.append("courses", {"course": later, "course_term": 3})
		program.courses[-1].db_insert()
		frappe.clear_document_cache("Program", self.program)

		registrable = registrable_courses(pe.name)
		# The catalog has the elective with no term, so it governs: open in term 1.
		self.assertIn(self.elective, registrable)
		# A live-only course keeps the Program's term limit.
		self.assertNotIn(later, registrable)
		frappe.db.set_value("Program Enrollment", pe.name, "current_std_term", 3)
		self.assertIn(later, registrable_courses(pe.name))
