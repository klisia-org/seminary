# Copyright (c) 2026, Murilo Melo and contributors
# See license.txt
"""p031: the signed preferences link, and consent recorded by staff."""

from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary import comms
from seminary.seminary import preference_link as link
from seminary.seminary.doctype.person import person as person_module
from seminary.www import seminary as portal

EMAIL = "p031-person@example.com"


def _person():
	return frappe.get_doc({"doctype": "Person", "first_name": "Priscilla", "primary_email": EMAIL}).insert(
		ignore_permissions=True
	)


def _set(person, status, category="Promotional", note=None, by=None):
	"""Change one consent and save, as staff (`by`) or as a background job."""
	doc = frappe.get_doc("Person", person)
	comms.apply_consents(doc, [{"channel": "Email", "category": category, "status": status}], "test", note)
	if by:
		row = next(r for r in doc.consents if r.channel == "Email" and r.category == category)
		row.recorded_by = by
	doc.save(ignore_permissions=True)
	return doc


class TestPreferenceLink(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		self.person = _person().name

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.local.form_dict = frappe._dict()
		frappe.db.rollback()

	def test_a_token_names_its_person(self):
		self.assertEqual(link.person_from_token(link.make_token(self.person)), self.person)

	def test_a_tampered_or_expired_token_fails_alike(self):
		token = link.make_token(self.person)
		encoded, sig = token.split(".")
		other = link._b64(f"PERS-99999|{9999999999}".encode())
		for bad in (
			f"{other}.{sig}",
			f"{encoded}.{sig[:-2]}xx",
			link.make_token(self.person, days=-1),
			"",
			"x",
		):
			with self.assertRaises(frappe.PermissionError):
				link.person_from_token(bad)

	def test_the_link_page_writes_consent_with_no_name(self):
		token = link.make_token(self.person)
		frappe.set_user("Guest")
		view = link.update_link_preferences(
			token,
			[
				{"channel": "Email", "category": "Promotional", "status": "Opted Out"},
				{"channel": "Email", "category": "Emergency", "status": "Opted Out"},
			],
		)
		self.assertEqual(view["consents"]["Email::Promotional"], "Opted Out")
		self.assertNotIn("Email::Emergency", view["consents"])
		row = frappe.get_doc("Person", self.person).consents[0]
		self.assertEqual((row.source, row.recorded_by), ("link", None))
		self.assertTrue(row.recorded_on)

	def test_staff_opt_in_needs_a_note_and_shows_their_name(self):
		with self.assertRaises(frappe.ValidationError):
			_set(self.person, "Opted In", by="Administrator")
		doc = _set(self.person, "Opted In", note="Said yes by phone", by="Administrator")
		shown = comms.recorded_consents(doc)["Email::Promotional"]
		self.assertEqual(shown["status"], "Opted In")
		self.assertEqual(shown["by"], frappe.utils.get_fullname("Administrator"))
		self.assertTrue(shown["on"])

	def test_an_interactive_staff_save_is_stamped_from_the_session(self):
		with patch.object(person_module.frappe.local, "request", SimpleNamespace(), create=True):
			doc = _set(self.person, "Opted Out")
		self.assertEqual(doc.consents[0].recorded_by, "Administrator")

	def test_a_background_change_names_nobody_and_drops_the_old_note(self):
		_set(self.person, "Opted In", note="Said yes by phone", by="Administrator")
		doc = _set(self.person, "Opted Out")
		row = doc.consents[0]
		self.assertEqual((row.recorded_by, row.note), (None, None))
		self.assertEqual(comms.recorded_consents(doc), {})

	def test_request_link_answers_the_same_and_emails_only_a_known_address(self):
		before = frappe.db.count("Communication Log")
		self.assertEqual(link.request_link("nobody-p031@example.com"), {"sent": True})
		self.assertEqual(frappe.db.count("Communication Log"), before)
		self.assertEqual(link.request_link(EMAIL.upper()), {"sent": True})
		self.assertTrue(frappe.db.exists("Communication Log", {"person": self.person}))

	def test_a_guest_with_a_token_may_open_the_page(self):
		frappe.set_user("Guest")
		frappe.local.form_dict = frappe._dict(token="t")  # nosec B106 -- a dummy link token, not a password
		with patch.object(
			portal.frappe, "request", SimpleNamespace(path="/seminary/preference-link"), create=True
		):
			self.assertTrue(portal._guest_may_open())


def _links(person):
	return [
		{"label": "More", "url": "/more-choices", "description": "Other choices."},
		{"label": "Elsewhere", "url": "https://example.com/x"},
		{"label": "Script", "url": "javascript:alert(1)"},
		{"label": "Other host", "url": "//evil.example.com"},
		{"label": "", "url": "/nolabel"},
	]


def _broken(person):
	raise RuntimeError("down")


class TestPreferenceLinks(IntegrationTestCase):
	"""p033: links an app adds to the signed-in preferences page."""

	def tearDown(self):
		frappe.db.rollback()

	def _hooks(self, paths):
		real = frappe.get_hooks
		return patch.object(
			comms.frappe,
			"get_hooks",
			lambda name=None, *a, **k: paths if name == "seminary_preference_links" else real(name, *a, **k),
		)

	def test_none_without_a_hook(self):
		with self._hooks([]):
			self.assertEqual(comms.preference_links("P"), [])

	def test_only_site_paths_and_https_are_kept_and_a_broken_hook_is_skipped(self):
		here = "seminary.seminary.tests.test_p031_preference_link"
		with self._hooks([f"{here}._broken", f"{here}._links"]):
			links = comms.preference_links("P")
		self.assertEqual(
			links,
			[
				{"label": "More", "url": "/more-choices", "description": "Other choices."},
				{"label": "Elsewhere", "url": "https://example.com/x", "description": ""},
			],
		)

	def test_the_link_page_shows_none(self):
		person = _person().name
		here = "seminary.seminary.tests.test_p031_preference_link"
		with self._hooks([f"{here}._links"]):
			self.assertNotIn("links", link._view(person, link.make_token(person)))
