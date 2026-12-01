# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""privatedocs p030 §8: security signals, their thresholds, the hook and the mailed fallback."""

from unittest.mock import patch

import frappe
from frappe.core.doctype.system_settings.system_settings import clear_system_settings_cache
from frappe.tests import IntegrationTestCase

from seminary.seminary import security_signals as signals
from seminary.seminary.tests.identity_cleanup import IdentityCleanup

PREFIX = "zzt-p030-signal"
CALLS = []
REAL_ENQUEUE = signals._enqueue


def handler_ok(kind, summary, details):
	CALLS.append(("ok", kind))
	return True


def handler_declines(kind, summary, details):
	CALLS.append(("declines", kind))
	return False


def handler_raises(kind, summary, details):
	CALLS.append(("raises", kind))
	raise RuntimeError("handler down")


def _hooks_with(*paths):
	original = frappe.get_hooks

	def fake(hook=None, *args, **kwargs):
		if hook == signals.HOOK:
			return list(paths)
		return original(hook, *args, **kwargs)

	return patch.object(signals.frappe, "get_hooks", side_effect=fake)


def _fake_user(tag):
	return f"{PREFIX}-{tag}-{frappe.generate_hash(length=6)}@example.test"


class TestSecuritySignals(IdentityCleanup, IntegrationTestCase):
	def setUp(self):
		CALLS.clear()
		# Built per test and rolled back with it; IdentityCleanup is the net if a
		# User insert ever commits.
		email = _fake_user("staff")
		user = frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": "P030", "send_welcome_email": 0}
		)
		user.flags.no_welcome_mail = True
		user.insert(ignore_permissions=True)
		self.user = user.name
		self.emitted = []
		patcher = patch.object(
			signals, "_enqueue", side_effect=lambda kind, summary, details: self.emitted.append(kind)
		)
		patcher.start()
		self.addCleanup(patcher.stop)

	def tearDown(self):
		frappe.db.rollback()
		clear_system_settings_cache()
		frappe.local.system_settings = None
		frappe.clear_document_cache("Seminary Settings", "Seminary Settings")
		for key in frappe.cache.get_keys(signals.SENT_PREFIX):
			key = key.decode() if isinstance(key, bytes) else key
			if PREFIX in key:
				frappe.cache.delete_value(key.split("|", 1)[-1])

	# ------------------------------------------------------------ hourly kinds

	def _access_rows(self, user, n):
		for _ in range(n):
			frappe.get_doc(
				{"doctype": "Access Log", "user": user, "export_from": "Student", "file_type": "CSV"}
			).insert(ignore_permissions=True, ignore_links=True)

	def _failed_logins(self, user, n):
		from frappe.core.doctype.activity_log.activity_log import add_authentication_log

		for _ in range(n):
			add_authentication_log("Incorrect password", user, status="Failed")

	def _scan(self):
		with patch.object(signals, "deliver", return_value=True) as deliver:
			signals.scan()
		return [(c.args[0], c.args[2]["user"]) for c in deliver.call_args_list]

	def _thresholds(self, export=None, failed=None):
		settings = frappe.get_single("Seminary Settings")
		if export is not None:
			settings.export_alert_threshold = export
		if failed is not None:
			settings.failed_login_alert_threshold = failed
		settings.save(ignore_permissions=True)

	def test_bulk_export_above_threshold(self):
		self._thresholds(export=3)
		over, under = _fake_user("over"), _fake_user("under")
		self._access_rows(over, 4)
		self._access_rows(under, 3)

		sent = self._scan()
		self.assertIn(("bulk_export", over), sent)
		self.assertNotIn(("bulk_export", under), sent)

	def test_bulk_export_not_resent_in_the_same_hour(self):
		self._thresholds(export=2)
		user = _fake_user("dedupe")
		self._access_rows(user, 3)

		self.assertIn(("bulk_export", user), self._scan())
		self.assertNotIn(("bulk_export", user), self._scan())

	def test_threshold_zero_turns_the_check_off(self):
		self._thresholds(export=0, failed=0)
		user = _fake_user("off")
		self._access_rows(user, 5)
		self._failed_logins(user, 5)
		sent = self._scan()
		self.assertNotIn(("bulk_export", user), sent)
		self.assertNotIn(("failed_logins", user), sent)

	def test_failed_logins_above_threshold(self):
		self._thresholds(failed=2)
		user = _fake_user("guess")
		self._failed_logins(user, 3)
		# Successful sign-ins do not count.
		from frappe.core.doctype.activity_log.activity_log import add_authentication_log

		other = _fake_user("fine")
		for _ in range(5):
			add_authentication_log("Logged In", other)

		sent = self._scan()
		self.assertIn(("failed_logins", user), sent)
		self.assertNotIn(("failed_logins", other), sent)
		# A second scan in the same hour stays quiet.
		self.assertNotIn(("failed_logins", user), self._scan())

	def test_unsaved_threshold_falls_back_to_the_default(self):
		settings = frappe._dict()
		self.assertEqual(signals._threshold(settings, "export_alert_threshold"), 50)
		self.assertEqual(signals._threshold(settings, "failed_login_alert_threshold"), 10)

	# ------------------------------------------------------------ event kinds

	def test_privileged_role_granted(self):
		user = frappe.get_doc("User", self.user)
		user.add_roles("Registrar")
		self.assertIn("privileged_role", self.emitted)

		self.emitted.clear()
		user.add_roles("System Manager")
		self.assertEqual(self.emitted, ["privileged_role"])

	def test_new_user_with_a_privileged_role_and_the_welcome_mail(self):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": f"zz-new-{frappe.generate_hash(length=6)}@example.com",
				"first_name": "ZZ",
				"send_welcome_email": 1,
				"roles": [{"role": "System Manager"}],
			}
		).insert(ignore_permissions=True)
		self.assertEqual(self.emitted, ["privileged_role"])

	def test_ordinary_role_is_not_a_signal(self):
		if not frappe.db.exists("Role", "Student"):
			self.skipTest("no Student role")
		frappe.get_doc("User", self.user).add_roles("Student")
		self.assertNotIn("privileged_role", self.emitted)

	def test_api_key_issued(self):
		from frappe.core.doctype.user.user import generate_keys

		generate_keys(self.user)
		self.assertIn("api_key", self.emitted)

		# An unrelated save later is not another key.
		self.emitted.clear()
		user = frappe.get_doc("User", self.user)
		user.last_name = "Changed"
		user.save(ignore_permissions=True)
		self.assertNotIn("api_key", self.emitted)

	def test_two_factor_off_in_system_settings(self):
		frappe.db.set_single_value("System Settings", "enable_two_factor_auth", 1)
		settings = frappe.get_single("System Settings")
		settings.enable_two_factor_auth = 0
		settings.save(ignore_permissions=True)
		self.assertIn("two_factor_off", self.emitted)

	def test_two_factor_off_on_a_staff_role(self):
		frappe.db.set_value("Role", "Registrar", "two_factor_auth", 1)
		role = frappe.get_doc("Role", "Registrar")
		role.two_factor_auth = 0
		role.save(ignore_permissions=True)
		self.assertEqual(self.emitted, ["two_factor_off"])

	def test_turning_the_seminary_setting_off_is_one_signal(self):
		settings = frappe.get_single("Seminary Settings")
		settings.require_two_factor_for_staff = 1
		settings.save(ignore_permissions=True)
		self.emitted.clear()

		settings.require_two_factor_for_staff = 0
		settings.save(ignore_permissions=True)
		# One for the setting, none for the role flags it clears.
		self.assertEqual(self.emitted, ["two_factor_off"])

	def test_turning_it_on_is_not_a_signal(self):
		settings = frappe.get_single("Seminary Settings")
		settings.require_two_factor_for_staff = 1
		settings.save(ignore_permissions=True)
		self.assertNotIn("two_factor_off", self.emitted)

	def test_event_kinds_wait_for_commit(self):
		with (
			patch.object(signals.frappe, "enqueue") as enqueue,
			patch.object(signals.frappe, "in_test", False),
		):
			REAL_ENQUEUE("api_key", "summary", {"user": self.user})
		self.assertTrue(enqueue.call_args.kwargs["enqueue_after_commit"])
		self.assertEqual(enqueue.call_args.args[0], "seminary.seminary.security_signals.deliver")
		self.assertEqual(enqueue.call_args.kwargs["kind"], "api_key")

	# ------------------------------------------------------------ delivery

	def test_handler_that_delivers_stops_the_mail(self):
		with _hooks_with(f"{__name__}.handler_ok"), patch.object(signals.frappe, "sendmail") as sendmail:
			self.assertTrue(signals.deliver("api_key", "An API key", {"user": self.user}))
		self.assertEqual(CALLS, [("ok", "api_key")])
		sendmail.assert_not_called()

	def test_every_handler_is_called(self):
		with (
			_hooks_with(f"{__name__}.handler_declines", f"{__name__}.handler_ok"),
			patch.object(signals.frappe, "sendmail") as sendmail,
		):
			self.assertTrue(signals.deliver("bulk_export", "s", {"user": self.user}))
		self.assertEqual([c[0] for c in CALLS], ["declines", "ok"])
		sendmail.assert_not_called()

	def test_failing_handlers_fall_back_to_mail(self):
		frappe.get_doc("User", self.user).add_roles("System Manager")
		with (
			_hooks_with(f"{__name__}.handler_raises", f"{__name__}.handler_declines"),
			patch.object(signals.frappe, "sendmail") as sendmail,
			patch.object(signals.frappe, "log_error"),
		):
			self.assertTrue(signals.deliver("two_factor_off", "Two-factor off", {"setting": "x"}))
		sendmail.assert_called_once()
		recipients = sendmail.call_args.kwargs["recipients"]
		self.assertIn(self.user, recipients)
		self.assertNotIn("Administrator", recipients)
		self.assertNotIn("Guest", recipients)

	def test_no_handler_mails_system_managers(self):
		frappe.get_doc("User", self.user).add_roles("System Manager")
		with _hooks_with(), patch.object(signals.frappe, "sendmail") as sendmail:
			secret = frappe.generate_hash(length=16)
			signals.deliver("failed_logins", "Many failures", {"user": "someone", "api_secret": secret})
		recipients = sendmail.call_args.kwargs["recipients"]
		self.assertIn(self.user, recipients)
		# Secrets never reach the mail.
		self.assertNotIn(secret, sendmail.call_args.kwargs["message"])

	def test_disabled_system_manager_is_not_mailed(self):
		user = frappe.get_doc("User", self.user)
		user.add_roles("System Manager")
		frappe.db.set_value("User", self.user, "enabled", 0)
		self.assertNotIn(self.user, signals.system_managers())

	def test_every_signal_is_logged(self):
		details = {"user": self.user, "api_key": "hidden-value"}  # pragma: allowlist secret
		with _hooks_with(f"{__name__}.handler_ok"), patch.object(signals.security_log, "logger") as logger:
			signals.deliver("privileged_role", "granted", details)
		line = logger.return_value.warning.call_args.args[0]
		self.assertIn('"signal": "privileged_role"', line)
		self.assertNotIn("hidden-value", line)
