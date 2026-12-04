# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""decisions/128: feedback from others (360-style activities)."""

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_to_date, now_datetime, today

from seminary.seminary import feedback_activities as fb
from seminary.seminary import link_tokens
from seminary.seminary.tests import cohort_fixtures as fx
from seminary.seminary.tests.test_adr082_deadlines import _card, _roster, _row, _scale, _section

REQ = "Feedback Request"
SUB = "Feedback Activity Submission"


def _question(text, answer_type="Long text", used_for="Feedback", options=None):
	return frappe.get_doc(
		{
			"doctype": "Application Question",
			"question": fx.uid(text),
			"answer_type": answer_type,
			"options": options,
			"used_for": used_for,
			"is_active": 1,
		}
	).insert(ignore_permissions=True)


def _activity(
	grading="Graded", self_rating=0, questions=(), roles=(("Supervisor", 1, 1), ("Church member", 1, 2))
):
	doc = frappe.get_doc(
		{
			"doctype": "Feedback Activity",
			"title": fx.uid("360"),
			"course": fx.uid("C"),
			"grading": grading,
			"self_rating": self_rating,
			"contact_roles": [
				{"role_label": label, "min_contacts": lo, "max_contacts": hi} for label, lo, hi in roles
			],
			"questions": [{"question": q.name, "required": 1} for q in questions],
		}
	)
	doc.flags.ignore_links = True
	doc.insert(ignore_permissions=True)
	return doc


def _contacts(*pairs):
	return [
		{
			"full_name": name,
			"email": f"c{frappe.generate_hash(length=8)}@example.test",
			"role": role,
			"relation": "Pastor",
		}
		for name, role in pairs
	]


class FeedbackCase(IntegrationTestCase):
	grading = "Graded"
	self_rating = 0

	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		self.q = _question("What strengths have you seen?")
		self.cs = _section(_scale())
		self.activity = _activity(self.grading, self.self_rating, [self.q])
		self.row = _row(
			self.cs,
			add_to_date(now_datetime(), days=7),
			kind="Feedback",
			feedback=self.activity.name,
			feedback_closes_on=add_days(today(), 14),
		)
		self.student = fx.make_student()
		self.card = _card(_roster(self.cs, self.student.name), self.row, self.student.name)
		self.sent = []
		self._send = fb.send_request
		fb.send_request = self._capture

	def tearDown(self):
		fb.send_request = self._send
		frappe.set_user("Administrator")
		super().tearDown()

	def _capture(self, doc, template=fb.TEMPLATE_REQUEST, keep_old=True):
		token = link_tokens.issue(doc, keep_old=keep_old)
		self.sent.append((doc.name, template, token))
		return "LOG"

	def as_student(self, fn, *args, **kwargs):
		frappe.set_user(self.student.user)
		try:
			return fn(*args, **kwargs)
		finally:
			frappe.set_user("Administrator")

	def send(self, contacts=None, **kwargs):
		contacts = contacts or _contacts(("Rev. A", "Supervisor"), ("B. Member", "Church member"))
		return self.as_student(fb.send, self.cs, self.activity.name, contacts, **kwargs)["submission"]

	def token_for(self, request):
		return [t for name, _tpl, t in self.sent if name == request][-1]


class TestSending(FeedbackCase):
	def test_send_creates_the_submission_and_one_request_per_contact(self):
		sub = self.send()
		reqs = frappe.get_all(
			REQ, filters={"submission": sub}, fields=["status", "contact_role", "expires_on"]
		)
		self.assertEqual(len(reqs), 2)
		self.assertEqual({r.status for r in reqs}, {"Requested"})
		self.assertEqual({str(r.expires_on) for r in reqs}, {str(add_days(today(), 14))})
		self.assertEqual(len(self.sent), 2)
		self.assertTrue(frappe.db.get_value(SUB, sub, "submitted_on"))

	def test_role_minimums_and_maximums(self):
		with self.assertRaises(frappe.ValidationError):
			self.send(_contacts(("Rev. A", "Supervisor")))
		with self.assertRaises(frappe.ValidationError):
			self.send(_contacts(("Rev. A", "Supervisor"), ("Rev. B", "Supervisor"), ("C", "Church member")))
		with self.assertRaises(frappe.ValidationError):
			self.send(_contacts(("Rev. A", "Supervisor"), ("C", "Neighbour")))

	def test_no_close_date_no_sending(self):
		frappe.db.set_value("Scheduled Course Assess Criteria", self.row, "feedback_closes_on", None)
		with self.assertRaises(frappe.ValidationError):
			self.send()

	def test_student_sees_status_never_answers(self):
		sub = self.send()
		req = frappe.get_all(REQ, filters={"submission": sub}, pluck="name")[0]
		fb.submit(self.token_for(req), confirmed=1, answers={self.q.name: "Faithful."})
		state = self.as_student(fb.my_state, self.cs, self.activity.name)
		self.assertIn("Received", [r["status"] for r in state["requests"]])
		self.assertNotIn("Faithful.", frappe.as_json(state))
		frappe.set_user(self.student.user)
		try:
			self.assertFalse(frappe.has_permission(REQ, "read", doc=frappe.get_doc(REQ, req)))
		finally:
			frappe.set_user("Administrator")

	def test_add_and_change_contacts(self):
		sub = self.send()
		with self.assertRaises(frappe.ValidationError):
			self.as_student(fb.add_contact, sub, "Rev. Z", "z@example.test", "Supervisor")
		self.as_student(fb.add_contact, sub, "D. Member", "d@example.test", "Church member")
		with self.assertRaises(frappe.ValidationError):
			self.as_student(fb.add_contact, sub, "E. Member", "e@example.test", "Church member")
		req = frappe.get_all(REQ, filters={"submission": sub, "contact_role": "Supervisor"}, pluck="name")[0]
		old = self.token_for(req)
		self.as_student(fb.change_contact, req, "Rev. A", "fixed@example.test")
		self.assertIsNone(fb.lookup(old))
		self.assertEqual(frappe.db.get_value(REQ, req, "email"), "fixed@example.test")
		self.as_student(fb.change_contact, req, "Rev. New", "new@example.test")
		self.assertEqual(frappe.db.get_value(REQ, req, "status"), "Cancelled")
		self.assertTrue(
			frappe.db.exists(REQ, {"submission": sub, "full_name": "Rev. New", "status": "Requested"})
		)


class TestContactPage(FeedbackCase):
	def test_submit_once_and_link_stops(self):
		sub = self.send()
		req = frappe.get_all(REQ, filters={"submission": sub}, pluck="name")[0]
		token = self.token_for(req)
		page = fb.page(token)
		self.assertEqual(page.questions[0]["question"], self.q.name)
		with self.assertRaises(frappe.ValidationError):
			fb.submit(token, confirmed=0, answers={self.q.name: "x"})
		with self.assertRaises(frappe.ValidationError):
			fb.submit(token, confirmed=1, answers={})
		fb.submit(token, confirmed=1, answers={self.q.name: "Humble and steady."})
		doc = frappe.get_doc(REQ, req)
		self.assertEqual(doc.status, "Received")
		self.assertFalse(doc.token_hashes)
		self.assertIsNone(fb.page(token))
		self.assertRaises(frappe.PermissionError, fb.submit, token, confirmed=1, answers={self.q.name: "y"})

	def test_decline(self):
		sub = self.send()
		req = frappe.get_all(REQ, filters={"submission": sub}, pluck="name")[0]
		fb.decline(self.token_for(req), reason="I hardly know them.")
		self.assertEqual(frappe.db.get_value(REQ, req, "status"), "Declined")
		state = self.as_student(fb.my_state, self.cs, self.activity.name)
		self.assertTrue(next(r for r in state["requests"] if r["name"] == req)["can_change"])

	def test_daily_reminds_once_then_expires(self):
		sub = self.send()
		req = frappe.get_all(REQ, filters={"submission": sub}, pluck="name")[0]
		frappe.db.set_value(
			REQ, req, {"expires_on": add_days(today(), 2), "last_sent_on": add_days(now_datetime(), -3)}
		)
		fb.daily()
		self.assertEqual([t for n, t, _x in self.sent if n == req][-1], fb.TEMPLATE_REMINDER)
		self.assertEqual(frappe.db.get_value(REQ, req, "reminders_sent"), 1)
		before = len(self.sent)
		fb.daily()
		self.assertEqual(len(self.sent), before)
		frappe.db.set_value(REQ, req, "expires_on", add_days(today(), -1))
		fb.daily()
		self.assertEqual(frappe.db.get_value(REQ, req, "status"), "Expired")


class TestInstructor(FeedbackCase):
	def test_grade_reaches_the_card(self):
		sub = self.send()
		fb.save_grade(sub, grade=91, comments="Your supervisor sees growth.")
		self.assertEqual(
			float(frappe.db.get_value("Course Assess Results Detail", self.card, "rawscore_card")), 91.0
		)
		state = self.as_student(fb.my_state, self.cs, self.activity.name)
		self.assertEqual(state["submission"]["grade"], 91)

	def test_record_received_cancel_and_extend(self):
		sub = self.send()
		a, b = frappe.get_all(REQ, filters={"submission": sub}, pluck="name", order_by="creation asc")
		with self.assertRaises(frappe.ValidationError):
			fb.record_received(a)
		fb.record_received(a, note="Called me: very reliable.")
		fb.cancel_request(b)
		self.assertEqual(frappe.db.get_value(REQ, a, "status"), "Received")
		self.assertEqual(frappe.db.get_value(REQ, b, "status"), "Cancelled")
		fb.extend_close(sub, add_days(today(), 30))
		view = fb.get_submission(sub)
		self.assertEqual(str(view["closes_on"]), str(add_days(today(), 30)))
		self.assertEqual(view["requests"][0]["staff_note"], "Called me: very reliable.")

	def test_debrief_shows_on_my_schedule(self):
		from seminary.seminary.student_schedule import get_my_schedule

		sub = self.send()
		when = add_to_date(now_datetime(), days=3)
		fb.save_debrief(sub, mode="Meeting", on=str(when), place="Room 2", notes="Talk about anger.")
		sched = self.as_student(get_my_schedule, today(), add_days(today(), 10))
		self.assertEqual([d.name for d in sched["debriefs"]], [sub])
		state = self.as_student(fb.my_state, self.cs, self.activity.name)
		self.assertNotIn("Talk about anger.", frappe.as_json(state))

	def test_a_stranger_instructor_reads_nothing(self):
		sub = self.send()
		req = frappe.get_all(REQ, filters={"submission": sub}, pluck="name")[0]
		inst = fx.make_instructor()
		user = frappe.db.get_value("Instructor", inst.name, "user") or inst.get("user")
		frappe.set_user(user)
		try:
			self.assertFalse(frappe.has_permission(REQ, "read", doc=frappe.get_doc(REQ, req)))
			self.assertRaises(frappe.PermissionError, fb.get_submission, sub)
		finally:
			frappe.set_user("Administrator")

	def test_a_program_chair_off_the_section_reads_nothing(self):
		sub = self.send()
		req = frappe.get_all(REQ, filters={"submission": sub}, pluck="name")[0]
		chair = fx.make_user(roles=("Program Chair",))
		frappe.set_user(chair.name)
		try:
			self.assertFalse(frappe.has_permission(REQ, "read", doc=frappe.get_doc(REQ, req)))
			self.assertEqual(fb.query(chair.name), "1=0")
		finally:
			frappe.set_user("Administrator")


class TestCompletion(FeedbackCase):
	grading = "Complete/Incomplete"

	def test_complete_is_full_marks(self):
		sub = self.send()
		with self.assertRaises(frappe.ValidationError):
			fb.save_grade(sub)
		fb.save_grade(sub, completion="Complete")
		self.assertEqual(frappe.db.get_value(SUB, sub, "percentage"), 100.0)


class TestNotGraded(FeedbackCase):
	grading = "Not graded"

	def test_done_excuses_the_cell(self):
		sub = self.send()
		fb.save_grade(sub, comments="Let's talk.")
		self.assertEqual(frappe.db.get_value("Course Assess Results Detail", self.card, "excused"), 1)


class TestSelfRating(FeedbackCase):
	self_rating = 1

	def test_self_rating_is_required_and_kept(self):
		with self.assertRaises(frappe.ValidationError):
			self.send()
		sub = self.send(answers={self.q.name: "I am learning patience."})
		view = fb.get_submission(sub)
		self.assertEqual(view["self_answers"][0]["answer"], "I am learning patience.")


class TestQuestionPool(IntegrationTestCase):
	def test_only_feedback_questions_on_an_activity(self):
		frappe.set_user("Administrator")
		app_q = _question("Your church?", used_for="Application")
		with self.assertRaises(frappe.ValidationError):
			_activity(questions=[app_q])
		self.assertTrue(_activity(questions=[_question("Strengths?")]).name)

	def test_references_still_use_the_shared_token_helpers(self):
		from seminary.seminary import references

		self.assertEqual(references.token_digest("X_abc"), link_tokens.digest("X_abc"))
