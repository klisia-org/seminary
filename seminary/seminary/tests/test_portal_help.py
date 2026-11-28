# Copyright (c) 2026, Frappe and contributors
# For license information, please see license.txt

"""The portal's Help button seam: shown only when an installed app offers it, and a failing app
never breaks the portal's user payload."""

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary import api


def offered():
	return {"available": True, "label": "Help", "ask": "x.ask", "escalate": "x.escalate"}


def not_offered():
	return {"available": False}


def broken():
	raise RuntimeError("down")


class IntegrationTestPortalHelp(IntegrationTestCase):
	def hooks(self, *paths):
		real = frappe.get_hooks
		return patch.object(
			frappe,
			"get_hooks",
			side_effect=lambda *a, **k: list(paths)
			if a and a[0] == "seminary_portal_help"
			else real(*a, **k),
		)

	def test_no_app_no_button(self):
		with self.hooks():
			self.assertIsNone(api.portal_help())

	def test_the_first_available_offer_wins_and_a_failing_one_is_skipped(self):
		here = "seminary.seminary.tests.test_portal_help"
		with self.hooks(f"{here}.broken", f"{here}.not_offered", f"{here}.offered"):
			self.assertEqual(api.portal_help()["ask"], "x.ask")
