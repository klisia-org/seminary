# Copyright (c) 2026, Murilo Melo and contributors
# For license information, please see license.txt

"""p037: a Communication Trigger recipient can be `table.field`, every row of a child table."""

from types import SimpleNamespace

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary import communication_triggers as ct


class TestTableRecipients(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_every_row_resolves_once_per_person(self):
		schedule = frappe.get_doc(
			{
				"doctype": "Course Schedule",
				"observers": [{"person": "P-1"}, {"person": "P-2"}, {"person": "P-1"}, {"person": None}],
			}
		)
		row = SimpleNamespace(recipient_type="Document Field", document_field="observers.person")
		self.assertEqual(ct._resolve_recipient(row, schedule), [("P-1", None), ("P-2", None)])

	def test_a_single_field_still_resolves(self):
		todo = frappe.get_doc({"doctype": "ToDo", "allocated_to": None, "description": "x"})
		row = SimpleNamespace(recipient_type="Document Field", document_field="allocated_to")
		self.assertEqual(ct._resolve_recipient(row, todo), [])

	def _trigger(self, field):
		template = frappe.get_doc(
			{
				"doctype": "Communication Template",
				"template_key": f"p037-{frappe.generate_hash(length=6)}",
				"category": "Transactional",
				"versions": [{"channel": "Email", "body": "Hello"}],
			}
		).insert(ignore_permissions=True)
		return frappe.get_doc(
			{
				"doctype": "Communication Trigger",
				"trigger_name": f"p037 {template.name}",
				"reference_doctype": "Course Schedule",
				"trigger_on": "Save",
				"template": template.name,
				"recipients": [
					{"recipient_type": "Document Field", "document_field": field, "channel": "Email"}
				],
			}
		)

	def test_saving_checks_the_table_and_its_field(self):
		self.assertRaises(
			frappe.ValidationError, self._trigger("nope.person").insert, ignore_permissions=True
		)
		self.assertRaises(
			frappe.ValidationError, self._trigger("observers.nope").insert, ignore_permissions=True
		)
		self.assertRaises(
			frappe.ValidationError, self._trigger("course.person").insert, ignore_permissions=True
		)
		self._trigger("observers.person").insert(ignore_permissions=True)
