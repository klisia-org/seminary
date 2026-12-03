# Copyright (c) 2026, Klisia / SeminaryERP and Contributors
# See license.txt
"""A hold edited by hand on the Student form (ADR 033): raising it stamps who and
when, unticking it stamps the lift, ticking it again clears the lift, and the
standing follows each save."""

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import today

from seminary.seminary.tests.cohort_fixtures import make_student


class TestStudentHoldByHand(IntegrationTestCase):
	def setUp(self):
		self.student = make_student()

	def _hold(self):
		return self.student.student_holds[0]

	def test_raise_lift_and_reinstate_by_hand(self):
		self.student.append(
			"student_holds",
			{"hold_type": "Academic", "is_active": 1, "reason": "By hand"},
		)
		self.student.save()
		self.assertEqual(str(self._hold().raised_on), today())
		self.assertEqual(self._hold().raised_by, frappe.session.user)
		self.assertEqual(self.student.student_standing, "Suspended")
		self.assertEqual(frappe.db.get_value("Student", self.student.name, "student_standing"), "Suspended")

		self._hold().is_active = 0
		self.student.save()
		self.assertEqual(str(self._hold().lifted_on), today())
		self.assertEqual(self._hold().lifted_by, frappe.session.user)
		self.assertEqual(self.student.student_standing, "Good Standing")
		self.assertEqual(
			frappe.db.get_value("Student", self.student.name, "student_standing"), "Good Standing"
		)

		self._hold().is_active = 1
		self.student.save()
		self.assertIsNone(self._hold().lifted_on)
		self.assertIsNone(self._hold().lifted_by)
		self.assertEqual(self.student.student_standing, "Suspended")

	def test_unrelated_save_leaves_holds_alone(self):
		self.student.append("student_holds", {"hold_type": "Financial", "is_active": 0})
		self.student.save()
		row = self._hold()
		self.assertIsNone(row.lifted_on)
		self.student.save()
		self.assertIsNone(self._hold().lifted_on)
		self.assertFalse(self.student.flags.holds_changed)
