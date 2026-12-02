# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""The Low rows of the 2026-12 security review.

1. Agreement Template bodies and Letter Head HTML render without a `frappe` global.
2. `delete_documents` deletes only the assessment child rows the portal removes.
3. The recommender upload takes the referee portal's file types and size.
4. A generic provider's webhook secret lives in an encrypted field, not the JSON."""

import inspect
import io
import json
from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from jinja2.exceptions import SecurityError, UndefinedError
from werkzeug.datastructures import FileStorage

from seminary.seminary.author_templates import render_document_template
from seminary.seminary.tests.cohort_fixtures import make_user


class TestDocumentTemplates(IntegrationTestCase):
	def test_frappe_db_is_not_reachable(self):
		with self.assertRaises(UndefinedError):
			render_document_template("{{ frappe.db.sql('select 1') }}", {})
		with self.assertRaises(UndefinedError):
			render_document_template("{% set x = frappe.get_all('User') %}", {})

	def test_context_values_and_filters_still_render(self):
		ctx = {"person": frappe._dict(full_name="Ana <b>Lima</b>"), "format_date": lambda d: f"[{d}]"}
		out = render_document_template(
			"<p>{{ person.full_name }} {{ format_date('2026-01-01') }} {{ 3 | int }}</p>", ctx
		)
		# Not autoescaped: the agreement context is escaped by its builder.
		self.assertEqual(out, "<p>Ana <b>Lima</b> [2026-01-01] 3</p>")

	def test_unknown_name_prints_its_source_like_frappe(self):
		self.assertEqual(render_document_template("a {{ nope }} b", {}), "a {{ nope }} b")

	def test_document_methods_are_refused(self):
		doc = frappe.get_doc({"doctype": "ToDo", "description": "x"})
		with self.assertRaises(SecurityError):
			render_document_template("{{ doc.save() }}", {"doc": doc})

	def test_letterhead_cannot_query(self):
		from seminary.seminary.doctype.seminary_announcement.seminary_announcement import (
			_render_letterhead,
		)

		html = _render_letterhead("<p>Head</p>{{ frappe.db.sql('select name from tabUser') }}")
		self.assertEqual(html, "<p>Head</p>")


class TestDeleteDocuments(IntegrationTestCase):
	def setUp(self):
		self.addCleanup(frappe.set_user, "Administrator")
		self.todo = frappe.get_doc({"doctype": "ToDo", "description": "low-fix delete probe"}).insert()

	def test_a_doctype_off_the_list_is_refused(self):
		from seminary.seminary.api import delete_documents

		with self.assertRaises(frappe.PermissionError):
			delete_documents("ToDo", [self.todo.name])
		self.assertTrue(frappe.db.exists("ToDo", self.todo.name))

	def test_each_row_is_permission_checked(self):
		from seminary.seminary.api import delete_documents

		frappe.set_user(make_user(roles=["Instructor"]).name)
		with self.assertRaises(frappe.PermissionError):
			delete_documents("Quiz Question", json.dumps(["ZZT-no-such-row"]))


def _letter():
	doc = frappe.get_doc(
		{
			"doctype": "Recommendation Letter",
			"recommender_name": "Prof. Low Fix",
			"recommender_email": "lowfix@example.test",
			"delivery_method": "Portal Form",
		}
	)
	doc.flags.ignore_mandatory = True
	doc.flags.ignore_links = True
	doc.insert(ignore_permissions=True)
	return doc


class TestRecommenderUpload(IntegrationTestCase):
	def setUp(self):
		from seminary.seminary import recommender

		self.upload = inspect.unwrap(recommender.upload_attachment)
		self.letter = _letter()

	def _send(self, filename, content):
		request = SimpleNamespace(
			files={"file": FileStorage(stream=io.BytesIO(content), filename=filename)},
			host="testable.localhost",
			headers={},
		)
		with patch.object(frappe.local, "request", request, create=True):
			return self.upload(self.letter.name, self.letter.request_token)

	def test_a_page_or_script_is_refused(self):
		for name in ("letter.html", "letter.svg", "letter.php", "letter"):
			with self.assertRaises(frappe.ValidationError, msg=name):
				self._send(name, b"<script>alert(1)</script>")
		self.assertFalse(
			frappe.db.exists(
				"File",
				{"attached_to_doctype": "Recommendation Letter", "attached_to_name": self.letter.name},
			)
		)

	def test_an_oversized_letter_is_refused(self):
		from seminary.seminary.references import MAX_LETTER_BYTES

		with self.assertRaises(frappe.ValidationError):
			self._send("letter.pdf", b"x" * (MAX_LETTER_BYTES + 1))

	def test_an_allowed_type_is_taken_whatever_its_case(self):
		out = self._send("Letter.TXT", b"A letter for the low fix test.")
		self.assertEqual(out["file_name"], "Letter.TXT")


# Throwaway test values, not credentials.
SECRET = "s3cret"  # pragma: allowlist secret  # nosec B105 -- a throwaway test value
TYPED = "typed"  # pragma: allowlist secret


class TestGenericWebhookSecret(IntegrationTestCase):
	def _account(self, provider, **values):
		return frappe.get_doc({"doctype": "Channel Provider Account", "provider": provider, **values})

	def test_a_json_secret_moves_to_the_encrypted_field(self):
		acc = self._account("zz-custom", settings=json.dumps({"webhook_secret": SECRET, "region": "x"}))
		acc._move_json_webhook_secret()
		self.assertEqual(acc.webhook_secret, SECRET)
		self.assertEqual(json.loads(acc.settings), {"region": "x"})
		self.assertEqual(acc.get_config(), {"region": "x", "webhook_secret": SECRET})

	def test_the_typed_secret_wins_and_the_json_copy_is_dropped(self):
		acc = self._account(
			"zz-custom", webhook_secret=TYPED, settings=json.dumps({"webhook_secret": SECRET})
		)
		acc._move_json_webhook_secret()
		self.assertIsNone(acc.settings)
		self.assertEqual(acc.get_config()["webhook_secret"], TYPED)

	def test_telegram_keeps_its_own_secret_field(self):
		acc = self._account("telegram", settings=json.dumps({"webhook_secret": SECRET}))
		acc._move_json_webhook_secret()
		self.assertFalse(acc.get("webhook_secret"))
		self.assertEqual(json.loads(acc.settings), {"webhook_secret": SECRET})

	def test_the_patch_moves_a_stored_secret(self):
		from seminary.seminary.patches import encrypt_channel_webhook_secret

		if not frappe.db.has_column("Channel Provider Account", "webhook_secret"):
			self.skipTest("site not migrated for the Webhook Secret field")
		name = "zz-lowfix-webhook"
		frappe.db.delete("Channel Provider Account", {"name": name})
		# Inserted raw: the provider has no adapter on this site, which `validate` refuses.
		frappe.db.sql(
			"""insert into `tabChannel Provider Account` (name, account_name, provider, settings,
			creation, modified, owner, modified_by, docstatus)
			values (%s, %s, 'zz-custom', %s, now(), now(), 'Administrator', 'Administrator', 0)""",
			(name, name, json.dumps({"webhook_secret": SECRET, "region": "x"})),
		)
		encrypt_channel_webhook_secret.execute()
		doc = frappe.get_doc("Channel Provider Account", name)
		self.assertEqual(json.loads(doc.settings), {"region": "x"})
		self.assertEqual(doc.get_password("webhook_secret"), SECRET)
		self.assertNotIn(SECRET, doc.webhook_secret)
