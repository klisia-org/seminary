# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""decisions/123: credits are fractional.

A 1.5-, a 1- and a 0.5-credit course make a 3-credit program. The values must survive the catalog,
the enrollment total and the program audit, and read without trailing zeros.
"""

import frappe
from frappe.tests import IntegrationTestCase, UnitTestCase

from seminary.seminary import catalog_year as cy
from seminary.seminary.api import _program_audit
from seminary.seminary.credits import credits, format_credits
from seminary.seminary.doctype.partner_transcript_import_batch.partner_transcript_import_batch import (
	_refresh_totalcredits,
)
from seminary.seminary.tests import cohort_fixtures as fx

# Every credit count or credit threshold seminary stores.
CREDIT_FIELDS = {
	"Course": ["course_credits"],
	"Program": ["credits_complete", "max_transfer_credits"],
	"Program Course": ["pgmcourse_credits"],
	"Program Track": ["addcredits", "max_credits", "min_credits_to_declare"],
	"Program Graduation Requirement": ["credits_complete", "max_transfer_credits"],
	"Catalog Course": ["credits"],
	"Catalog Track": ["addcredits", "max_credits"],
	"Program Grad Req Items": ["activation_credits"],
	"Program Enrollment": ["totalcredits"],
	"Program Enrollment Course": ["credits"],
	"Program Enrollment Emphasis": ["trackcredits"],
	"Course Enrollment Individual": ["credits"],
}


class TestCreditHelpers(UnitTestCase):
	def test_credits_round_to_two_places(self):
		self.assertEqual(credits(None), 0)
		self.assertEqual(credits(""), 0)
		self.assertEqual(credits(2.666), 2.67)
		self.assertEqual(credits(0.1 + 0.2), 0.3)
		self.assertEqual(credits(2.67 + 0.33), 3)

	def test_format_drops_trailing_zeros(self):
		self.assertEqual(format_credits(3), "3")
		self.assertEqual(format_credits(1.5), "1.5")
		self.assertEqual(format_credits(2.666), "2.67")
		self.assertEqual(format_credits(None), "0")


class TestCreditFields(IntegrationTestCase):
	def test_every_credit_field_is_a_two_place_float(self):
		for doctype, fields in CREDIT_FIELDS.items():
			meta = frappe.get_meta(doctype)
			for fieldname in fields:
				df = meta.get_field(fieldname)
				with self.subTest(doctype=doctype, field=fieldname):
					self.assertEqual(df.fieldtype, "Float")
					self.assertEqual(str(df.precision), "2")


def _course():
	name = fx.uid("C123")
	frappe.get_doc(
		{"doctype": "Course", "name": name, "course_name": name, "coursecode": name[-10:]}
	).db_insert()
	return name


class TestFractionalProgram(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		# Users commit, so the student is made once and kept out of the savepoint.
		cls.student = fx.make_student()

	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		frappe.db.savepoint("decisions123_test")
		self.courses = dict(zip((_course(), _course(), _course()), (1.5, 1, 0.5), strict=True))
		program = fx.make_program("Credits-based")
		program.credits_complete = 3
		for course, value in self.courses.items():
			program.append("courses", {"course": course, "required": 1, "pgmcourse_credits": value})
		program.save(ignore_permissions=True)
		self.program = program
		self.pe = fx.make_enrollment(self.student, program)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="decisions123_test")
		super().tearDown()

	def _pass(self, course):
		frappe.get_doc(
			{
				"doctype": "Program Enrollment Course",
				"parent": self.pe.name,
				"parenttype": "Program Enrollment",
				"parentfield": "courses",
				"course": course,
				"course_name": course,
				"credits": cy.course_credits(self.pe.name, course),
				"status": "Pass",
			}
		).db_insert()
		_refresh_totalcredits(self.pe.name)

	def test_the_catalog_keeps_fractional_credits(self):
		for course, value in self.courses.items():
			self.assertEqual(cy.course_credits(self.pe.name, course), value)
		self.assertEqual(cy.curriculum(self.program)["credits_complete"], 3)

	def test_fractional_courses_add_up_to_the_requirement(self):
		one_and_a_half, one, half = list(self.courses)
		self._pass(one_and_a_half)
		self._pass(half)
		self.assertEqual(frappe.db.get_value("Program Enrollment", self.pe.name, "totalcredits"), 2)
		audit = _program_audit(self.pe.name)
		self.assertEqual(audit["credits_earned"], 2)
		self.assertEqual(audit["effective_credits_required"], 3)

		self._pass(one)
		self.assertEqual(frappe.db.get_value("Program Enrollment", self.pe.name, "totalcredits"), 3)
		self.assertEqual(_program_audit(self.pe.name)["credits_earned"], 3)

	def test_a_half_credit_is_not_truncated(self):
		half = list(self.courses)[2]
		self._pass(half)
		self.assertEqual(frappe.db.get_value("Program Enrollment", self.pe.name, "totalcredits"), 0.5)
		self.assertEqual(format_credits(_program_audit(self.pe.name)["credits_earned"]), "0.5")
