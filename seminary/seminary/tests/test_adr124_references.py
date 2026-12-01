# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""decisions/124: applicant references."""

import base64

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_to_date, now_datetime, today

from seminary.seminary import admissions
from seminary.seminary import references as refs
from seminary.seminary.doctype.student_applicant.test_student_applicant import make_applicant
from seminary.seminary.tests import cohort_fixtures as fx
from seminary.seminary.tests.identity_cleanup import module_hooks

setUpModule, tearDownModule = module_hooks()

REF = "Reference Request"


def _question(question=None, answer_type="Short text", **kw):
	return frappe.get_doc(
		{
			"doctype": "Application Question",
			"question": question or fx.uid("Question"),
			"answer_type": answer_type,
			**kw,
		}
	).insert(ignore_permissions=True)


def _program(required=True, count=0, questions=(), director=None):
	program = fx.make_program()
	section = _question(answer_type="Table section", table_section="References")
	program.append("application_questions", {"question": section.name, "required": 1 if required else 0})
	for q, req in questions:
		program.append("reference_questions", {"question": q.name, "required": req})
	program.references_required = count
	program.program_director = director
	program.admission_mode = "Reviewed"
	program.save(ignore_permissions=True)
	return program


def _referee(name=None, email=True, **kw):
	name = name or fx.uid("Pastor")
	row = {"full_name": name, "relation": "Pastor", **kw}
	if email:
		row["email"] = f"{name.replace(' ', '-').lower()}@example.test"
	return row


def _director():
	return fx.make_user(roles=("Instructor",))


def _request(applicant, idx=0):
	return frappe.get_doc(
		REF, frappe.get_doc("Student Applicant", applicant.name).references[idx].reference_request
	)


def _token(doc, keep_old=True):
	return refs.issue_token(frappe.get_doc(REF, doc.name), keep_old=keep_old)


def _key(applicant):
	return frappe.db.get_value("Student Applicant", applicant.name, "access_key")


def _status(applicant):
	return frappe.db.get_value("Student Applicant", applicant.name, "application_status")


class ReferencesCase(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		frappe.db.savepoint("adr124_test")

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="adr124_test")
		super().tearDown()


class TestAsking(ReferencesCase):
	def test_each_referee_is_emailed_and_the_application_waits(self):
		program = _program(director=_director().name)
		applicant = make_applicant(program=program.name, references=[_referee()])
		req = _request(applicant)
		self.assertEqual(req.status, "Requested")
		self.assertTrue(req.expires_on)
		self.assertTrue(req.token_hashes)
		self.assertTrue(
			frappe.db.exists(
				"Communication Log",
				{"reference_doctype": REF, "reference_name": req.name, "to_address": req.email},
			)
		)
		self.assertEqual(_status(applicant), "Applied")
		self.assertEqual(admissions.missing(applicant), ["References: 0 of 1 received"])

	def test_a_program_needs_as_many_referees_as_it_asks_for(self):
		program = _program(count=2)
		with self.assertRaises(frappe.ValidationError):
			make_applicant(program=program.name, references=[_referee()])
		applicant = make_applicant(program=program.name, references=[_referee(), _referee()])
		self.assertEqual(frappe.db.count(REF, {"student_applicant": applicant.name}), 2)

	def test_a_referee_without_email_goes_to_the_registrars(self):
		registrar = fx.make_user(roles=("Registrar",))
		applicant = make_applicant(program=_program().name, references=[_referee(email=False)])
		req = _request(applicant)
		self.assertEqual(req.status, "Requested")
		self.assertTrue(
			frappe.db.exists(
				"ToDo", {"allocated_to": registrar.name, "reference_type": REF, "reference_name": req.name}
			)
		)

	def test_the_form_cannot_point_a_row_at_another_request(self):
		first = make_applicant(program=_program().name, references=[_referee()])
		other = make_applicant(
			program=_program().name, references=[_referee(reference_request=_request(first).name)]
		)
		self.assertNotEqual(_request(other).name, _request(first).name)
		self.assertEqual(_request(other).student_applicant, other.name)

	def test_an_application_from_before_124_is_not_held(self):
		program = _program(director=_director().name)
		applicant = make_applicant(program=program.name, references=[_referee()])
		frappe.db.set_value("Student Applicant", applicant.name, "reference_requests_sent", 0)
		self.assertEqual(admissions.check(applicant.name), "In Review")

	def test_the_form_learns_the_count_and_the_waiver_default(self):
		from seminary.seminary import application_form

		program = _program(count=2)
		frappe.db.set_single_value("Seminary Settings", "reference_waiver_default", 1)
		frappe.clear_document_cache("Seminary Settings", "Seminary Settings")
		table = application_form.application_questions(program.name)["tables"]["references"]
		self.assertEqual((table["count"], table["waiver_default"]), (2, 1))


class TestTokens(ReferencesCase):
	def test_only_a_current_link_opens_the_request(self):
		req = _request(make_applicant(program=_program().name, references=[_referee()]))
		token = _token(req)
		self.assertEqual(refs.lookup(token).name, req.name)
		self.assertIsNone(refs.lookup(token[:-1] + ("x" if token[-1] != "x" else "y")))
		self.assertIsNone(refs.lookup("nonsense"))
		self.assertIsNone(refs.lookup(f"{req.name}_"))
		frappe.db.set_value(REF, req.name, "expires_on", add_days(today(), -1))
		self.assertIsNone(refs.lookup(token))

	def test_a_reminder_keeps_the_first_link_and_a_resend_drops_it(self):
		req = _request(make_applicant(program=_program().name, references=[_referee()]))
		first = _token(req)
		second = _token(req)
		self.assertTrue(refs.lookup(first) and refs.lookup(second))
		refs.resend(req.name)
		self.assertIsNone(refs.lookup(first))
		self.assertIsNone(refs.lookup(second))


class TestTheReferee(ReferencesCase):
	def test_the_referee_answers_and_the_application_goes_to_review(self):
		q = _question("How long have you known them?")
		program = _program(questions=[(q, 1)], director=_director().name)
		applicant = make_applicant(program=program.name, references=[_referee()])
		req = _request(applicant)
		token = _token(req)
		page = refs.page(token)
		self.assertEqual([x.question for x in page.questions], [q.name])
		frappe.set_user("Guest")
		with self.assertRaises(frappe.ValidationError):
			refs.submit(token, confirmed=1, answers={})
		with self.assertRaises(frappe.ValidationError):
			refs.submit(token, confirmed=0, answers={q.name: "Ten years"})
		refs.submit(token, confirmed=1, answers={q.name: "Ten years"}, letter_text="A faithful servant.")
		frappe.set_user("Administrator")
		req.reload()
		self.assertEqual(req.status, "Received")
		self.assertEqual([(a.question, a.answer) for a in req.answers], [(q.name, "Ten years")])
		self.assertEqual(req.confirmed_name, req.full_name)
		self.assertFalse(req.token_hashes)
		self.assertEqual(_status(applicant), "In Review")
		self.assertIsNone(refs.page(token))
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			refs.submit(token, confirmed=1, answers={q.name: "again"})

	def test_without_questions_a_letter_is_needed_and_files_are_checked(self):
		req = _request(make_applicant(program=_program().name, references=[_referee()]))
		token = _token(req)
		frappe.set_user("Guest")
		with self.assertRaises(frappe.ValidationError):
			refs.submit(token, confirmed=1)
		data = "data:text/plain;base64," + base64.b64encode(b"He is ready.").decode()
		with self.assertRaises(frappe.ValidationError):
			refs.submit(token, confirmed=1, letter_data=data, letter_name="letter.exe")
		refs.submit(token, confirmed=1, letter_data=data, letter_name="letter.txt")
		frappe.set_user("Administrator")
		req.reload()
		self.assertEqual(req.status, "Received")
		f = frappe.get_doc("File", {"file_url": req.letter})
		self.assertEqual((f.is_private, f.attached_to_doctype, f.attached_to_name), (1, REF, req.name))

	def test_a_declined_reference_tells_the_applicant(self):
		applicant = make_applicant(program=_program().name, references=[_referee()])
		req = _request(applicant)
		frappe.set_user("Guest")
		refs.decline(_token(req), reason="I barely know them.")
		frappe.set_user("Administrator")
		self.assertEqual(frappe.db.get_value(REF, req.name, "status"), "Declined")
		self.assertTrue(
			frappe.db.exists(
				"Communication Log",
				{
					"reference_name": req.name,
					"to_address": applicant.student_email_id,
					"template": refs.TEMPLATE_NOT_RECEIVED,
				},
			)
		)


class TestTheApplicant(ReferencesCase):
	def test_the_applicant_sees_status_and_replaces_a_referee_who_declined(self):
		applicant = make_applicant(program=_program().name, references=[_referee("Pastor Lee")])
		req = _request(applicant)
		refs.decline(_token(req))
		self.assertEqual(refs.for_applicant(applicant.name, "wrong"), [])
		shown = refs.for_applicant(applicant.name, _key(applicant))
		self.assertEqual(
			[(r.full_name, r.status, r.can_change) for r in shown], [("Pastor Lee", "Declined", True)]
		)
		self.assertNotIn("letter_text", shown[0])
		frappe.set_user("Guest")
		with self.assertRaises(frappe.PermissionError):
			refs.change_referee(applicant.name, "wrong", req.name, "Elder Kim", "kim@example.test")
		new = refs.change_referee(applicant.name, _key(applicant), req.name, "Elder Kim", "kim@example.test")
		frappe.set_user("Administrator")
		# The decline stays on record; the old referee leaves the page and can't be replaced again.
		self.assertEqual(frappe.db.get_value(REF, req.name, "status"), "Declined")
		self.assertEqual(
			[r.full_name for r in refs.for_applicant(applicant.name, _key(applicant))], ["Elder Kim"]
		)
		with self.assertRaises(frappe.ValidationError):
			refs.change_referee(applicant.name, _key(applicant), req.name, "Deacon Ana", "ana@example.test")
		row = frappe.get_doc("Student Applicant", applicant.name).references[0]
		self.assertEqual(
			(row.full_name, row.email, row.reference_request),
			("Elder Kim", "kim@example.test", new["request"]),
		)
		self.assertEqual(frappe.db.get_value(REF, new["request"], "status"), "Requested")

	def test_replacing_an_open_request_cancels_it(self):
		applicant = make_applicant(program=_program().name, references=[_referee("Pastor Lee")])
		req = _request(applicant)
		refs.change_referee(applicant.name, _key(applicant), req.name, "Elder Kim", "kim@example.test")
		self.assertEqual(frappe.db.get_value(REF, req.name, "status"), "Cancelled")

	def test_correcting_an_email_keeps_the_request_and_drops_the_old_link(self):
		applicant = make_applicant(program=_program().name, references=[_referee("Pastor Lee")])
		req = _request(applicant)
		old = _token(req)
		out = refs.change_referee(applicant.name, _key(applicant), req.name, "pastor lee", "lee@church.test")
		self.assertEqual(out["request"], req.name)
		self.assertEqual(frappe.db.get_value(REF, req.name, "email"), "lee@church.test")
		self.assertIsNone(refs.lookup(old))
		self.assertEqual(
			frappe.get_doc("Student Applicant", applicant.name).references[0].email, "lee@church.test"
		)


class TestDaily(ReferencesCase):
	def test_referees_are_reminded_twice_then_the_request_expires(self):
		applicant = make_applicant(program=_program().name, references=[_referee()])
		req = _request(applicant)
		for expected in (1, 2, 2):
			frappe.db.set_value(REF, req.name, "last_sent_on", add_to_date(now_datetime(), days=-8))
			refs.daily()
			self.assertEqual(frappe.db.get_value(REF, req.name, "reminders_sent"), expected)
		frappe.db.set_value(REF, req.name, "expires_on", add_days(today(), -1))
		refs.daily()
		self.assertEqual(frappe.db.get_value(REF, req.name, "status"), "Expired")

	def test_a_withdrawn_application_stops_asking(self):
		applicant = make_applicant(program=_program().name, references=[_referee()])
		admissions.set_status(applicant.name, "Withdrawn")
		refs.daily()
		self.assertEqual(frappe.db.get_value(REF, _request(applicant).name, "status"), "Cancelled")


class TestStaff(ReferencesCase):
	def test_recording_and_waiving_count_toward_the_requirement(self):
		program = _program(count=2, director=_director().name)
		applicant = make_applicant(program=program.name, references=[_referee(), _referee()])
		first, second = _request(applicant, 0), _request(applicant, 1)
		refs.record_received(first.name, note="Letter came by post; filed.")
		self.assertEqual(admissions.missing(applicant), ["References: 1 of 2 received"])
		with self.assertRaises(frappe.ValidationError):
			refs.waive(second.name, "")
		refs.waive(second.name, "Known to the faculty")
		self.assertEqual(_status(applicant), "In Review")

	def test_only_registrars_act_on_a_request(self):
		req = _request(make_applicant(program=_program().name, references=[_referee()]))
		frappe.set_user(fx.make_user(roles=("Instructor",)).name)
		for call in (
			lambda: refs.resend(req.name),
			lambda: refs.waive(req.name, "not needed"),
			lambda: refs.record_received(req.name, note="x"),
		):
			with self.assertRaises(frappe.PermissionError):
				call()

	def test_a_request_is_not_made_by_hand(self):
		applicant = make_applicant(program=_program().name, references=[_referee()])
		with self.assertRaises(frappe.ValidationError):
			frappe.get_doc({"doctype": REF, "student_applicant": applicant.name, "full_name": "X"}).insert(
				ignore_permissions=True
			)


class TestReaders(ReferencesCase):
	def test_reviewers_and_the_director_read_and_others_do_not(self):
		director = _director()
		program = _program(director=director.name)
		applicant = make_applicant(program=program.name, references=[_referee()])
		req = _request(applicant)
		stranger = fx.make_user(roles=("Instructor",))
		self.assertTrue(refs.has_permission(req, "read", director.name))
		self.assertFalse(refs.has_permission(req, "write", director.name))
		self.assertFalse(refs.has_permission(req, "read", stranger.name))

	def test_the_reviewer_sees_the_reference_beside_the_answers(self):
		director = _director()
		q = _question("Character")
		program = _program(questions=[(q, 1)], director=director.name)
		applicant = make_applicant(program=program.name, references=[_referee()])
		refs.submit(_token(_request(applicant)), confirmed=1, answers={q.name: "Humble"})
		review = frappe.db.get_value(
			admissions.REVIEW, {"student_applicant": applicant.name, "reviewer": director.name}
		)
		frappe.set_user(director.name)
		panel = admissions.review_panel(review)
		self.assertEqual(panel["references"][0].status, "Received")
		self.assertEqual(panel["references"][0].answers[0].answer, "Humble")


class TestSetup(ReferencesCase):
	def test_seeding_is_idempotent_and_links_only_programs_that_require_references(self):
		first = refs.seed_questions()
		self.assertEqual(refs.seed_questions(), first)
		requires, optional = _program(), _program(required=False)
		refs.link_to_programs(first, programs=[requires.name, optional.name])
		self.assertEqual(len(frappe.get_doc("Program", requires.name).reference_questions), len(refs.SEED))
		self.assertEqual(len(frappe.get_doc("Program", optional.name).reference_questions), 0)

	def test_a_table_section_is_not_a_reference_question(self):
		section = _question(answer_type="Table section", table_section="Education history")
		with self.assertRaises(frappe.ValidationError):
			_program(questions=[(section, 0)])
