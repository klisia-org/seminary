"""A Partner Contact given portal access signs in as its Person's user when no Portal User is named."""

import frappe
from frappe.tests import IntegrationTestCase

EMAIL = "porg-portal-user@example.com"


class TestPartnerPortalUser(IntegrationTestCase):
	def _person(self, first_name, user=None):
		return frappe.get_doc({"doctype": "Person", "first_name": first_name, "user": user}).insert(
			ignore_permissions=True
		)

	def test_portal_user_comes_from_the_person(self):
		if not frappe.db.exists("User", EMAIL):
			frappe.get_doc(
				{"doctype": "User", "email": EMAIL, "first_name": "Portal", "send_welcome_email": 0}
			).insert(ignore_permissions=True)
		with_user = self._person("Portal", EMAIL)
		without_user = self._person("Nouser")
		no_access = self._person("Noaccess")
		org = frappe.get_doc(
			{
				"doctype": "Partner Organization",
				"organization_name": "PORG Portal User Test",
				"contacts": [
					{"person": with_user.name, "portal_access": 1},
					{"person": without_user.name, "portal_access": 1},
					{"person": no_access.name, "portal_access": 0},
				],
			}
		).insert(ignore_permissions=True)
		self.assertEqual([c.portal_user for c in org.contacts], [EMAIL, None, None])
		# The filled-in user also gets the Partner role, as a hand-picked one does.
		self.assertIn("Partner", frappe.get_roles(EMAIL))
