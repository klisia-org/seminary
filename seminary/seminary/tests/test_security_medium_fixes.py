# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""The Medium rows of the 2026-12 security review.

1. An alumnus lists only their own Alumni Profile; the directory keeps its opt-in.
2. State-changing whitelisted methods refuse GET (a link click is no CSRF token).
3. The four sensitive student-record DocTypes keep a change history.
4. The applicant payment page's rate-limit key names a field the request has."""

import json
import os
from types import SimpleNamespace

import frappe
from frappe.tests import IntegrationTestCase

from seminary.alumni.doctype.alumni_profile import alumni_profile as ap
from seminary.seminary.tests.cohort_fixtures import make_alumni_profile, make_person, make_user


class TestAlumniProfileRowScope(IntegrationTestCase):
	def setUp(self):
		frappe.local.p007_cache = {}
		self.me = make_alumni_profile(make_person("Alum", user=make_user().name))
		self.listed = make_alumni_profile(make_person("Listed", user=make_user().name))
		self.unlisted = make_alumni_profile(make_person("Unlisted", user=make_user().name))
		self.listed.db_set("show_in_directory", 1)
		self.unlisted.db_set("show_in_directory", 0)

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_an_alumnus_lists_only_their_own_profile(self):
		names = frappe.get_list("Alumni Profile", pluck="name", user=self.me.user)
		self.assertEqual(names, [self.me.name])

	def test_an_alumnus_cannot_open_another_profile(self):
		self.assertTrue(frappe.has_permission("Alumni Profile", "read", doc=self.me, user=self.me.user))
		self.assertFalse(
			frappe.has_permission("Alumni Profile", "read", doc=self.unlisted, user=self.me.user)
		)
		self.assertFalse(ap.has_permission(self.unlisted, "read", self.me.user))

	def test_school_roles_are_not_scoped(self):
		self.assertEqual(ap.get_permission_query_conditions("Administrator"), "")
		self.assertTrue(ap.has_permission(self.unlisted, "read", "Administrator"))

	def test_directory_still_lists_opted_in_alumni(self):
		from seminary.alumni.api import directory_search

		# Dropping to the alumnus (never up): the directory checks the session's roles.
		frappe.set_user(self.me.user)
		names = {r["name"] for r in directory_search(limit=100)["results"]}
		self.assertIn(self.listed.name, names)
		self.assertNotIn(self.unlisted.name, names)


POST_ONLY = (
	"seminary.seminary.api.delete_chapter",
	"seminary.seminary.api.delete_lesson",
	"seminary.seminary.api.send_grades",
	"seminary.seminary.api.enroll_student",
	"seminary.seminary.api.mark_attendance",
	"seminary.seminary.api.save_discussion_submission_grade",
	# Cancels and creates Payment Requests in the financial backend.
	"seminary.seminary.api.get_invoice_payment_url",
	"seminary.seminary.grade_changes.approve",
	"seminary.seminary.grade_changes.reject",
	"seminary.seminary.incompletes.mark_incomplete",
	"seminary.seminary.graduation.waive_sgr",
	"seminary.alumni.api.update_profile",
	"seminary.seminary.recommender.submit_letter",
)


class TestWritersArePostOnly(IntegrationTestCase):
	def test_named_writers_refuse_get(self):
		for path in POST_ONLY:
			with self.subTest(method=path):
				fn = frappe.get_attr(path)
				self.assertEqual(frappe.allowed_http_methods_for_whitelisted_func.get(fn), ["POST"])

	def test_readers_keep_get(self):
		fn = frappe.get_attr("seminary.seminary.api.get_course_schedule_events")
		self.assertIn("GET", frappe.allowed_http_methods_for_whitelisted_func.get(fn))


TRACKED = (
	"program_enrollment",
	"disciplinary_incident",
	"student_log",
	"student_applicant",
)


class TestStudentRecordsTrackChanges(IntegrationTestCase):
	def test_track_changes_is_on(self):
		base = frappe.get_app_path("seminary", "seminary", "doctype")
		for name in TRACKED:
			with self.subTest(doctype=name):
				with open(os.path.join(base, name, name + ".json")) as f:
					self.assertEqual(json.load(f).get("track_changes"), 1)


class TestApplicantPaymentRateLimitKey(IntegrationTestCase):
	"""The limiter only runs when `frappe.request` is set, so tests that call the
	function directly never saw it throw. These give it a request."""

	def setUp(self):
		self._saved = {k: getattr(frappe.local, k, None) for k in ("request", "request_ip", "form_dict")}
		self.applicant = "ZZT-no-such-applicant-" + frappe.generate_hash(length=8)
		frappe.local.request = SimpleNamespace(method="GET")
		frappe.local.request_ip = "203.0.113.9"
		# The page's visitor: a guest, so the access-key check applies. Before the
		# form_dict: set_user clears it.
		frappe.set_user("Guest")
		frappe.local.form_dict = frappe._dict(applicant=self.applicant, key="wrong")

	def tearDown(self):
		frappe.set_user("Administrator")
		for k, v in self._saved.items():
			setattr(frappe.local, k, v)
		frappe.cache.delete_keys("rl:seminary.seminary.api.get_application_payment_url")
		frappe.clear_messages()

	def test_the_limiter_finds_the_applicant_field(self):
		from seminary.seminary.api import get_application_payment_url

		# With the key naming a field the request lacks, the limiter threw a
		# ValidationError before the key check ever ran.
		with self.assertRaises(frappe.PermissionError):
			get_application_payment_url(self.applicant, "wrong")

	def test_the_limit_is_per_applicant(self):
		from seminary.seminary.api import get_application_payment_url

		for _i in range(20):
			with self.assertRaises(frappe.PermissionError):
				get_application_payment_url(self.applicant, "wrong")
		with self.assertRaises(frappe.RateLimitExceededError):
			get_application_payment_url(self.applicant, "wrong")

	def test_the_page_shows_a_bad_link_without_an_error_log(self):
		from seminary.www import applicant_payment

		before = frappe.db.count("Error Log")
		context = applicant_payment.get_context(frappe._dict())
		self.assertTrue(context.invalid_link)
		self.assertEqual(frappe.db.count("Error Log"), before)
