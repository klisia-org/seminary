# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Billing fields and actions follow whichever billing app is active, not one
named app: the online-payment gateway field, the Program pay-gate fields, the
payer re-sync on saving a Program Enrollment."""

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary.doctype.seminary_settings import seminary_settings
from seminary.seminary.financial import desk
from seminary.seminary.tests import cohort_fixtures as fx


class TestBillingAppSeams(IntegrationTestCase):
	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback()

	def test_the_gateway_field_is_seminarys_own(self):
		field = frappe.get_meta("Seminary Settings").get_field("payment_gateway")
		self.assertIsNotNone(field, "every billing app reads it, so seminary ships it")
		self.assertFalse(field.get("is_custom_field"))
		with patch.object(frappe, "get_installed_apps", return_value=["frappe", "seminary"]):
			self.assertFalse(seminary_settings.link_payment_gateway_field())
		if "payments" in frappe.get_installed_apps():
			self.assertTrue(seminary_settings.link_payment_gateway_field())
			field = frappe.get_meta("Seminary Settings").get_field("payment_gateway")
			self.assertEqual((field.fieldtype, field.options), ("Link", "Payment Gateway"))

	def test_boot_names_the_active_billing_app(self):
		for app in ("alpha", None):
			bootinfo = frappe._dict()
			with patch.object(desk, "active_financial_app", return_value=app):
				desk.boot_session(bootinfo)
			self.assertEqual(bootinfo.billing_app, app)

	def test_program_pay_gate_follows_the_billing_app(self):
		meta = frappe.get_meta("Program")
		for fieldname in ("require_pay_submit", "percent_to_pay"):
			depends_on = meta.get_field(fieldname).depends_on
			self.assertIn("frappe.boot.billing_app", depends_on)
			self.assertNotIn("versions", depends_on)

	def test_payer_resync_needs_write_on_the_enrollment(self):
		frappe.set_user("Administrator")
		pe = fx.make_enrollment(fx.make_student(), fx.make_program())
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			frappe.get_doc("Program Enrollment", pe.name).get_payers()
