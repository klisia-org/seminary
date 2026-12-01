# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""Disciplinary Incident, Student Log and Program Enrollment are student-keyed
rows with no section of their own. Their Instructor DocPerm is school-wide, so
until they joined the row-permission factory every grader, assistant and mentor
could list and export every student's incidents, logs and enrollments. Now an
instructor reaches the rows of students on their rosters, as for Student itself.
"""

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary import student_permissions as sp
from seminary.seminary.tests.test_p006_api import _make_user

DOCTYPES = ("Disciplinary Incident", "Student Log", "Program Enrollment")


class TestInstructorStudentRecordScope(IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.grader = _make_user("Instructor", "scope-grader")
		cls.registrar = _make_user("Registrar", "scope-registrar")

	def setUp(self):
		frappe.local.p007_cache = {}

	def tearDown(self):
		frappe.set_user("Administrator")

	def _row(self, doctype, student="STU-SCOPE-OTHER"):
		doc = frappe.new_doc(doctype)
		doc.student = student
		return doc

	def test_the_three_doctypes_are_registered(self):
		from seminary import hooks

		for doctype in DOCTYPES:
			with self.subTest(doctype=doctype):
				self.assertIn(doctype, sp.CONFIG)
				self.assertIn(doctype, hooks.permission_query_conditions)
				self.assertIn(doctype, hooks.has_permission)

	def test_an_instructor_with_no_sections_reads_nothing(self):
		# Every Instructor with no section rows and no of-record category is
		# a "section" tier instructor of no sections at all.
		with (
			patch.object(sp, "instructor_tier", return_value="section"),
			patch.object(sp, "readable_course_schedules", return_value=[]),
			patch.object(sp, "own_course_schedules", return_value=[]),
		):
			for doctype in DOCTYPES:
				with self.subTest(doctype=doctype):
					query = getattr(sp, f"query_{frappe.scrub(doctype)}")
					has = getattr(sp, f"has_permission_{frappe.scrub(doctype)}")
					self.assertEqual(query(self.grader), "1=0")
					self.assertFalse(has(self._row(doctype), "read", self.grader))
					self.assertFalse(has(self._row(doctype), "write", self.grader))

	def test_a_grader_is_scoped_to_the_students_on_their_rosters(self):
		with (
			patch.object(sp, "instructor_tier", return_value="section"),
			patch.object(sp, "readable_course_schedules", return_value=["CS-SCOPE-A"]),
			patch.object(sp, "own_course_schedules", return_value=["CS-SCOPE-A"]),
		):
			for doctype in DOCTYPES:
				with self.subTest(doctype=doctype):
					query = getattr(sp, f"query_{frappe.scrub(doctype)}")
					has = getattr(sp, f"has_permission_{frappe.scrub(doctype)}")
					cond = query(self.grader)
					self.assertIn(f"`tab{doctype}`.`student` in (select student", cond)
					self.assertIn("(select student from `tabScheduled Course Roster`", cond)
					self.assertIn("'CS-SCOPE-A'", cond)
					# Nobody by that name is on the roster of CS-SCOPE-A.
					self.assertFalse(has(self._row(doctype), "read", self.grader))
					# A row not yet tied to a student is not the roster's to vouch for.
					self.assertFalse(has(self._row(doctype, student=None), "read", self.grader))
					# The real check refuses it too.
					self.assertFalse(
						frappe.has_permission(doctype, "read", self._row(doctype), user=self.grader)
					)

	def test_a_school_role_is_untouched(self):
		for doctype in DOCTYPES:
			with self.subTest(doctype=doctype):
				query = getattr(sp, f"query_{frappe.scrub(doctype)}")
				has = getattr(sp, f"has_permission_{frappe.scrub(doctype)}")
				self.assertEqual(query(self.registrar), "")
				self.assertTrue(has(self._row(doctype), "read", self.registrar))
