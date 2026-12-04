# Copyright (c) 2026, Murilo Melo and contributors
# For license information, please see license.txt

"""p034: an audience another app keeps as a Communication Trigger's recipients."""

from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary import communication_triggers as ct

HERE = "seminary.seminary.tests.test_p034_trigger_audiences"


def _options():
	return [{"value": "Donors", "label": "Donors"}, {"value": "Donors", "label": "again"}, {"value": ""}]


def _broken(*args, **kwargs):
	raise RuntimeError("boom")


def _members(value, doc=None):
	return ["P-1", "P-2"] if value == "Donors" else None


def _not_mine(value, doc=None):
	return None


class TestTriggerAudiences(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def _hooks(self, audiences=(), members=()):
		real = frappe.get_hooks

		def fake(name=None, *a, **k):
			if name == "seminary_trigger_audiences":
				return list(audiences)
			if name == "seminary_trigger_audience_members":
				return list(members)
			return real(name, *a, **k)

		return patch.object(ct.frappe, "get_hooks", fake)

	def test_options_are_deduplicated_and_a_broken_hook_is_skipped(self):
		with self._hooks(audiences=[f"{HERE}._broken", f"{HERE}._options"]):
			self.assertEqual(ct.audience_providers(), [{"value": "Donors", "label": "Donors"}])

	def test_first_app_that_claims_the_value_answers(self):
		with self._hooks(members=[f"{HERE}._broken", f"{HERE}._not_mine", f"{HERE}._members"]):
			self.assertEqual(ct.audience_members("Donors"), ["P-1", "P-2"])
			self.assertIsNone(ct.audience_members("Nobody"))

	def test_an_audience_row_resolves_to_its_members(self):
		row = SimpleNamespace(recipient_type="Audience", audience="Donors")
		with self._hooks(members=[f"{HERE}._members"]):
			self.assertEqual(ct._resolve_recipient(row, None), [("P-1", None), ("P-2", None)])
		with self._hooks():
			self.assertEqual(ct._resolve_recipient(row, None), [])

	def test_saving_refuses_an_audience_no_app_offers(self):
		template = frappe.get_doc(
			{
				"doctype": "Communication Template",
				"template_key": f"p034-{frappe.generate_hash(length=6)}",
				"category": "Transactional",
				"versions": [{"channel": "Email", "body": "Hello"}],
			}
		).insert(ignore_permissions=True)
		trigger = frappe.get_doc(
			{
				"doctype": "Communication Trigger",
				"trigger_name": f"p034 {template.name}",
				"reference_doctype": "ToDo",
				"trigger_on": "Insert",
				"template": template.name,
				"recipients": [{"recipient_type": "Audience", "audience": "Donors", "channel": "Email"}],
			}
		)
		with self._hooks():
			self.assertRaises(frappe.ValidationError, trigger.insert, ignore_permissions=True)
		with self._hooks(audiences=[f"{HERE}._options"]):
			trigger.insert(ignore_permissions=True)
