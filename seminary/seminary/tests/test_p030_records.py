# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""privatedocs p030 §2-§5, §7: directory information, records releases, the
disclosure log and record requests, and the pages that read them."""

from unittest.mock import patch

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, getdate, today

from seminary import privacy
from seminary.seminary import transcripts
from seminary.seminary.tests import cohort_fixtures as fx
from seminary.seminary.tests.identity_cleanup import IdentityCleanup

EXTRA_BASIS = "ZZT legitimate interest"


def extra_bases():
	"""A `seminary_release_bases` hook, as another app would register it."""
	return [{"value": EXTRA_BASIS, "label": "ZZT school official"}]


def _hooks_with_extra(original):
	def get_hooks(hook=None, *args, **kwargs):
		if hook == "seminary_release_bases":
			return ["seminary.seminary.tests.test_p030_records.extra_bases"]
		return original(hook, *args, **kwargs)

	return get_hooks


class P030Case(IdentityCleanup, IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		frappe.db.savepoint("p030")
		self.student = fx.make_student()
		self.student_user = self.student.user
		self.other = fx.make_student()
		self.registrar = fx.make_user(roles=("Registrar",)).name

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="p030")
		super().tearDown()

	def withhold(self, student, *items):
		doc = frappe.get_doc("Student", getattr(student, "name", student))
		for row in doc.directory_information:
			if row.item in items:
				row.status = privacy.WITHHELD
		doc.save(ignore_permissions=True)

	def release(self, student=None, **values):
		doc = frappe.get_doc(
			{
				"doctype": "Records Release",
				"student": (student or self.student).name,
				"recipient_name": "ZZT Receiving School",
				"basis": privacy.CONSENT,
				"signed_on": today(),
				"valid_from": today(),
				"purpose": "Transfer of credit",
				"transcript": 1,
				**values,
			}
		)
		doc.insert(ignore_permissions=True)
		return doc


class TestDirectoryInformation(P030Case):
	def test_a_new_student_releases_every_item(self):
		rows = self.student.directory_information
		self.assertEqual([r.item for r in rows], list(privacy.DIRECTORY_ITEMS))
		self.assertTrue(all(r.status == privacy.RELEASED and r.recorded_on for r in rows))
		for item in privacy.DIRECTORY_ITEMS:
			self.assertTrue(privacy.may_show(self.student.name, item))

	def test_withholding_is_stamped_and_read(self):
		self.withhold(self.student, "Photograph")
		self.assertFalse(privacy.may_show(self.student.name, "Photograph"))
		self.assertTrue(privacy.may_show(self.student.name, "Name"))
		doc = frappe.get_doc("Student", self.student.name)
		self.assertEqual(len(doc.directory_information), len(privacy.DIRECTORY_ITEMS))
		self.assertIn(self.student.name, privacy.withheld_students("Photograph"))
		self.assertIn(self.student.person, privacy.withheld_persons("Photograph"))
		self.assertFalse(privacy.may_show_person(self.student.person, "Photograph"))
		row = next(r for r in doc.directory_information if r.item == "Photograph")
		self.assertEqual(row.recorded_by, "Administrator")

	def test_unknown_item_is_a_programming_error(self):
		with self.assertRaises(ValueError):
			privacy.may_show(self.student.name, "Shoe size")

	def test_rows_are_restored_and_deduplicated_on_save(self):
		doc = frappe.get_doc("Student", self.student.name)
		doc.directory_information = doc.directory_information[:2]
		doc.append("directory_information", {"item": "Name", "status": privacy.WITHHELD})
		doc.save(ignore_permissions=True)
		items = [r.item for r in doc.directory_information]
		self.assertEqual(items, list(privacy.DIRECTORY_ITEMS))
		# The first Name row wins; the duplicate is dropped.
		self.assertTrue(privacy.may_show(self.student.name, "Name"))

	def test_student_sets_own_item_on_the_portal(self):
		frappe.set_user(self.student_user)
		out = privacy.set_my_directory_item("E-mail", privacy.WITHHELD)
		self.assertEqual(
			next(i["status"] for i in out["items"] if i["item"] == "E-mail"),
			privacy.WITHHELD,
		)
		frappe.set_user("Administrator")
		self.assertFalse(privacy.may_show(self.student.name, "E-mail"))
		row = frappe.db.get_value(
			"Student Directory Item",
			{"parent": self.student.name, "item": "E-mail"},
			"recorded_by",
		)
		self.assertEqual(row, self.student_user)

	def test_non_student_cannot_set_items(self):
		frappe.set_user(self.registrar)
		self.assertEqual(privacy.my_directory_items(), {"student": False, "items": []})
		with self.assertRaises(frappe.PermissionError):
			privacy.set_my_directory_item("Name", privacy.WITHHELD)

	def test_patch_adds_rows_to_existing_students(self):
		from seminary.seminary.patches import p030_directory_items

		frappe.db.delete("Student Directory Item", {"parent": self.student.name})
		p030_directory_items.execute()
		self.assertEqual(
			frappe.db.count("Student Directory Item", {"parent": self.student.name}),
			len(privacy.DIRECTORY_ITEMS),
		)


class TestDisplayPaths(P030Case):
	def alumnus(self):
		program = fx.make_program()
		person = frappe.get_doc("Person", self.student.person)
		profile = fx.make_alumni_profile(person, program_completed=program.name)
		profile.db_set({"enabled": 1, "show_in_directory": 1})
		viewer = fx.make_user(roles=("Alumni",)).name
		fx.make_person("Viewer", user=viewer)
		return profile, program.name, viewer

	def test_alumni_directory_drops_a_withheld_name(self):
		from seminary.alumni import api

		profile, program, viewer = self.alumnus()
		frappe.set_user(viewer)
		names = {r["name"] for r in api.directory_search(program=program, limit=100)["results"]}
		self.assertIn(profile.name, names)
		frappe.set_user("Administrator")
		self.withhold(self.student, "Name")
		frappe.set_user(viewer)
		result = api.directory_search(program=program, limit=100)
		self.assertNotIn(profile.name, {r["name"] for r in result["results"]})
		with self.assertRaises(frappe.DoesNotExistError):
			api.get_directory_profile(profile.name)

	def test_alumni_directory_strips_photo_and_degree(self):
		from seminary.alumni import api

		profile, program, viewer = self.alumnus()
		frappe.db.set_value("Alumni Profile", profile.name, "image", "/files/zzt-photo.png")
		self.withhold(self.student, "Photograph", "Degrees and honours")
		frappe.set_user(viewer)
		rows = [r for r in api.directory_search(limit=100)["results"] if r["name"] == profile.name]
		self.assertEqual(len(rows), 1)
		self.assertIsNone(rows[0]["image"])
		self.assertEqual(rows[0]["graduations"], [])
		self.assertNotIn("person", rows[0])
		# Searching by the withheld programme does not find them either.
		names = {r["name"] for r in api.directory_search(program=program, limit=100)["results"]}
		self.assertNotIn(profile.name, names)
		one = api.get_directory_profile(profile.name)
		self.assertIsNone(one["image"])
		self.assertEqual(one["graduations"], [])

	def issued(self):
		code = "ZZTA-%s" % frappe.generate_hash(length=8).upper()
		frappe.get_doc(
			{
				"doctype": "Transcript Request",
				"name": fx.uid("TRQ"),
				"student": self.student.name,
				"student_name": "ZZT Shown Name",
				"delivery": "Student",
				"status": "Issued",
				"verification_code": code,
				"pdf_sha256": "0" * 64,
				"issued_on": frappe.utils.now_datetime(),
			}
		).db_insert()
		return code

	def test_verification_page_hides_a_withheld_name(self):
		from seminary.www import transcript_verify

		code = self.issued()
		self.assertEqual(transcripts.verify(code).student_name, "ZZT Shown Name")
		self.withhold(self.student, "Name")
		result = transcripts.verify(code)
		self.assertIsNone(result.student_name)
		self.assertEqual(result.sha256, "0" * 64)
		frappe.set_user("Guest")
		frappe.form_dict.code = code
		try:
			context = frappe._dict()
			transcript_verify.get_context(context)
		finally:
			frappe.form_dict.pop("code", None)
		self.assertIsNone(context.result.student_name)

	def test_public_team_roster_hides_a_withheld_student(self):
		from seminary.seminary import faculty

		unit = frappe.get_doc(
			{"doctype": "Academic Unit", "unit_name": fx.uid("Unit"), "is_active": 1, "publish_on_web": 1}
		).insert(ignore_permissions=True)
		frappe.get_doc(
			{
				"doctype": "Academic Unit Membership",
				"unit": unit.name,
				"person": self.student.person,
				"is_active": 1,
			}
		).insert(ignore_permissions=True)
		frappe.db.set_value("Person", self.student.person, "block_from_web", 0)
		people = {r["person"] for r in faculty.get_unit_roster(unit.name, public=True)}
		self.assertIn(self.student.person, people)
		self.withhold(self.student, "Name")
		people = {r["person"] for r in faculty.get_unit_roster(unit.name, public=True)}
		self.assertNotIn(self.student.person, people)


class TestReleasesAndDisclosures(P030Case):
	def test_consent_needs_a_signature_date_and_records(self):
		with self.assertRaises(frappe.ValidationError):
			self.release(signed_on=None)
		with self.assertRaises(frappe.ValidationError):
			self.release(transcript=0)
		doc = self.release(grades=1)
		self.assertEqual(doc.record_types, "Transcript, Grades")
		self.assertEqual(doc.basis_label, "Student consent")

	def test_basis_must_come_from_the_list(self):
		with self.assertRaises(frappe.ValidationError):
			self.release(basis=EXTRA_BASIS)
		with patch.object(privacy.frappe, "get_hooks", _hooks_with_extra(frappe.get_hooks)):
			values = [b["value"] for b in privacy.release_bases()]
			self.assertEqual(values, [privacy.CONSENT, EXTRA_BASIS])
			doc = self.release(basis=EXTRA_BASIS, signed_on=None)
		self.assertEqual(doc.basis_label, "ZZT school official")

	def test_log_disclosure_contract(self):
		release = self.release()
		frappe.set_user(self.registrar)
		name = privacy.log_disclosure(
			self.student.name,
			"ZZT Receiving School",
			"transcript, Grades",
			release=release.name,
			source="zzt.test",
			note="sent",
		)
		frappe.set_user("Administrator")
		row = frappe.get_doc("Disclosure Log", name)
		self.assertEqual(row.record_types, "Transcript, Grades")
		self.assertEqual(row.basis, privacy.CONSENT)  # from the release
		self.assertEqual(row.disclosed_by, self.registrar)
		with self.assertRaises(frappe.ValidationError):
			privacy.log_disclosure(self.student.name, "x", ["Horoscope"], basis=privacy.CONSENT)
		with self.assertRaises(frappe.ValidationError):
			privacy.log_disclosure(self.other.name, "x", ["Grades"], release=release.name)

	def test_disclosure_log_is_append_only(self):
		name = privacy.log_disclosure(self.student.name, "ZZT Board", ["Enrollment"], source="zzt.test")
		doc = frappe.get_doc("Disclosure Log", name)
		doc.note = "changed"
		with self.assertRaises(frappe.PermissionError):
			doc.save(ignore_permissions=True)
		with self.assertRaises(frappe.PermissionError):
			frappe.delete_doc("Disclosure Log", name, ignore_permissions=True)
		self.assertTrue(frappe.db.exists("Disclosure Log", name))

	def test_hand_entry_needs_a_basis(self):
		frappe.set_user(self.registrar)
		doc = frappe.get_doc(
			{"doctype": "Disclosure Log", "student": self.student.name, "recipient": "ZZT", "grades": 1}
		)
		with self.assertRaises(frappe.ValidationError):
			doc.insert()
		doc.basis = privacy.CONSENT
		doc.insert()
		self.assertEqual(doc.disclosed_by, self.registrar)

	def test_student_reads_only_own_rows(self):
		mine = privacy.log_disclosure(self.student.name, "ZZT A", ["Grades"], source="zzt.test")
		theirs = privacy.log_disclosure(self.other.name, "ZZT B", ["Grades"], source="zzt.test")
		release = self.release()
		frappe.set_user(self.student_user)
		self.assertEqual(set(frappe.get_list("Disclosure Log", pluck="name")), {mine})
		self.assertEqual(set(frappe.get_list("Records Release", pluck="name")), {release.name})
		self.assertTrue(frappe.has_permission("Disclosure Log", "read", doc=mine))
		self.assertFalse(frappe.has_permission("Disclosure Log", "read", doc=theirs))
		self.assertFalse(frappe.has_permission("Disclosure Log", "create"))
		self.assertFalse(frappe.has_permission("Records Release", "create"))
		out = privacy.my_records()
		self.assertEqual([d["name"] for d in out["disclosures"]], [mine])
		self.assertEqual([r["name"] for r in out["releases"]], [release.name])

	def test_transcript_sent_to_a_recipient_is_logged(self):
		doc = frappe.get_doc(
			{
				"doctype": "Transcript Request",
				"name": fx.uid("TRQ"),
				"student": self.student.name,
				"delivery": "Email",
				"recipient_name": "ZZT Admissions",
				"recipient_email": "admissions@example.test",
				"owner": self.student_user,
			}
		)
		transcripts._log_disclosure(doc)
		row = frappe.get_all(
			"Disclosure Log",
			filters={"student": self.student.name},
			fields=["recipient", "record_types", "basis", "source"],
		)
		self.assertEqual(len(row), 1)
		self.assertEqual(row[0].recipient, "ZZT Admissions (admissions@example.test)")
		self.assertEqual(row[0].record_types, "Transcript")
		self.assertEqual(row[0].basis, privacy.CONSENT)
		self.assertEqual(row[0].source, "seminary.seminary.transcripts")


class TestRecordRequests(P030Case):
	def open(self, kind="Inspect", **kw):
		frappe.set_user(self.student_user)
		try:
			return privacy.open_record_request(kind, "ZZT please", **kw)
		finally:
			frappe.set_user("Administrator")

	def test_student_opens_a_request_due_in_45_days(self):
		out = self.open()
		doc = frappe.get_doc("Student Record Request", out["name"])
		self.assertEqual(doc.student, self.student.name)
		self.assertEqual(doc.status, "Open")
		self.assertEqual(getdate(doc.due_on), getdate(add_days(getdate(doc.submitted_on), 45)))
		frappe.set_user(self.student_user)
		self.assertEqual([r["name"] for r in privacy.my_records()["requests"]], [doc.name])
		frappe.set_user(self.other.user)
		self.assertEqual(frappe.get_list("Student Record Request", pluck="name"), [])
		self.assertFalse(frappe.has_permission("Student Record Request", "read", doc=doc.name))

	def test_a_record_must_be_the_students_own(self):
		with self.assertRaises(frappe.ValidationError):
			self.open(record_doctype="Student", record=self.other.name)
		out = self.open(record_doctype="Student", record=self.student.name)
		self.assertTrue(out["name"])
		with self.assertRaises(frappe.ValidationError):
			self.open(record_doctype="User", record=self.student_user)
		frappe.set_user(self.student_user)
		choices = privacy.record_choices("Student")
		self.assertEqual([c["value"] for c in choices], [self.student.name])

	def test_registrar_decides_and_student_cannot(self):
		name = self.open(kind="Inspect")["name"]
		frappe.set_user(self.student_user)
		with self.assertRaises(frappe.PermissionError):
			privacy.decide_record_request(name, "Granted", "ok")
		doc = frappe.get_doc("Student Record Request", name)
		doc.request_text = "changed"
		with self.assertRaises(frappe.PermissionError):
			doc.save(ignore_permissions=True)
		frappe.set_user(self.registrar)
		with self.assertRaises(frappe.ValidationError):
			privacy.decide_record_request(name, "Amended", "fixed")
		self.assertEqual(privacy.decide_record_request(name, "Granted", "Come on Monday"), "Decided")
		doc = frappe.get_doc("Student Record Request", name)
		self.assertEqual((doc.decision, doc.decided_by), ("Granted", self.registrar))
		with self.assertRaises(frappe.ValidationError):
			privacy.decide_record_request(name, "Refused", "no")
		# Only the hearing note is the registrar's to edit afterwards.
		doc.hearing_note = "Heard on Friday"
		doc.save()
		doc.answer = "rewritten"
		with self.assertRaises(frappe.ValidationError):
			doc.save()

	def test_withdraw_is_the_owners(self):
		name = self.open(kind="Amend")["name"]
		frappe.set_user(self.other.user)
		with self.assertRaises(frappe.PermissionError):
			privacy.withdraw_record_request(name)
		frappe.set_user(self.student_user)
		self.assertEqual(privacy.withdraw_record_request(name), "Withdrawn")

	def test_guest_and_staff_have_no_portal_records(self):
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			privacy.open_record_request("Inspect", "x")
		frappe.set_user(self.registrar)
		self.assertIsNone(privacy.my_records()["student"])
		with self.assertRaises(frappe.PermissionError):
			privacy.open_record_request("Inspect", "x")
