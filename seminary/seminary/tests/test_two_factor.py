# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""privatedocs p030 §1: Seminary Settings › Require two-factor sign-in for staff."""

import frappe
from frappe.core.doctype.system_settings.system_settings import clear_system_settings_cache
from frappe.tests import IntegrationTestCase

from seminary.seminary import two_factor
from seminary.setup_steps import setup_steps

#: Changing this list is a decision (decisions/034 and p030 §1), not a refactor.
PINNED_STAFF_ROLES = (
	"Registrar",
	"Seminary Manager",
	"Program Chair",
	"Bursar",
	"Instructor",
	"Advancement Officer",
	"Accounts User",
	"Accounts Manager",
	"System Manager",
)


def _flag(role):
	return frappe.db.get_value("Role", role, "two_factor_auth")


class TestTwoFactor(IntegrationTestCase):
	def setUp(self):
		self.all_flag = _flag("All")
		self._set_require(0)

	def tearDown(self):
		frappe.db.rollback()
		clear_system_settings_cache()
		frappe.local.system_settings = None
		frappe.clear_document_cache("Seminary Settings", "Seminary Settings")

	def _set_require(self, value):
		settings = frappe.get_single("Seminary Settings")
		settings.require_two_factor_for_staff = value
		settings.save(ignore_permissions=True)

	def test_role_list_is_pinned(self):
		self.assertEqual(two_factor.STAFF_ROLES, PINNED_STAFF_ROLES)
		self.assertNotIn("Student", two_factor.STAFF_ROLES)

	def test_missing_roles_are_skipped(self):
		present = set(two_factor.staff_roles())
		self.assertTrue(present <= set(PINNED_STAFF_ROLES))
		for role in present:
			self.assertTrue(frappe.db.exists("Role", role))

	def test_default_is_off(self):
		meta = frappe.get_meta("Seminary Settings").get_field("require_two_factor_for_staff")
		self.assertEqual(str(meta.default), "0")

	def test_turning_on_sets_system_settings_and_flags_staff_roles(self):
		frappe.db.set_single_value("System Settings", "enable_two_factor_auth", 0)
		self._set_require(1)

		self.assertEqual(frappe.db.get_single_value("System Settings", "enable_two_factor_auth"), 1)
		self.assertEqual(frappe.db.get_single_value("System Settings", "two_factor_method"), "OTP App")
		for role in two_factor.staff_roles():
			self.assertEqual(_flag(role), 1, role)
		# Frappe flags "All" when the system setting goes on; students must not be asked.
		self.assertEqual(_flag("All"), self.all_flag)
		if frappe.db.exists("Role", "Student"):
			self.assertEqual(_flag("Student"), 0)

	def test_turning_off_clears_roles_and_leaves_system_settings(self):
		self._set_require(1)
		self._set_require(0)

		for role in two_factor.staff_roles():
			self.assertEqual(_flag(role), 0, role)
		self.assertEqual(frappe.db.get_single_value("System Settings", "enable_two_factor_auth"), 1)

	def test_setup_step_stays_open_until_everything_is_on(self):
		step = next(s for s in setup_steps()["steps"] if s["key"] == "two-factor")
		self.assertEqual(step["title"], "Two-factor sign-in")

		done, total = step["check"]()
		self.assertLess(done, total)

		self._set_require(1)
		done, total = step["check"]()
		self.assertEqual(done, total)

		# One staff role unflagged by hand reopens it.
		role = two_factor.staff_roles()[0]
		frappe.db.set_value("Role", role, "two_factor_auth", 0)
		done, total = step["check"]()
		self.assertLess(done, total)
