# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""decisions/127: academic advisors from the 059 pool, My Advisees, My Schedule."""

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import add_days, add_to_date, get_datetime, getdate, today

from seminary.seminary import advising, faculty
from seminary.seminary.program_status import set_program_status
from seminary.seminary.tests import cohort_fixtures as fx
from seminary.seminary.tests.test_adr082_deadlines import _roster, _row, _scale, _section


def _advisor_capability():
	name = frappe.db.get_value(
		"Faculty Capability", {"routes_to": advising.ACADEMIC_ADVISOR_ROUTE, "is_active": 1}, "name"
	)
	if name:
		return name
	return (
		frappe.get_doc(
			{
				"doctype": "Faculty Capability",
				"capability_name": fx.uid("Advisor"),
				"routes_to": advising.ACADEMIC_ADVISOR_ROUTE,
				"tracks_capacity": 1,
				"requires_instructor": 1,
				"is_active": 1,
			}
		)
		.insert(ignore_permissions=True)
		.name
	)


def _seat(unit, instructor, max_students=0):
	doc = frappe.get_doc(
		{
			"doctype": "Academic Unit Membership",
			"unit": unit,
			"person": instructor.person,
			"instructor": instructor.name,
			"is_active": 1,
			"capabilities": [
				{
					"capability": _advisor_capability(),
					"tracks_capacity": 1,
					"max_students": max_students,
					"current_students": 0,
				}
			],
		}
	)
	doc.insert(ignore_permissions=True)
	return doc.capabilities[0].name


def _count(cap_row):
	return frappe.db.get_value("Academic Unit Capability", cap_row, "current_students")


class AdvisingCase(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		self.unit = (
			frappe.get_doc(
				{
					"doctype": "Academic Unit",
					"unit_name": fx.uid("Dept"),
					"unit_type": "Academic Department",
					"is_active": 1,
				}
			)
			.insert(ignore_permissions=True)
			.name
		)
		self.program = fx.make_program()
		self.program.db_set("academic_unit", self.unit)
		self.advisor = fx.make_instructor()
		self.slot = _seat(self.unit, self.advisor, max_students=2)

	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def enroll(self, **values):
		student = fx.make_student()
		pe = fx.make_enrollment(student, self.program, submit=False)
		for k, v in values.items():
			pe.set(k, v)
		pe.submit()
		pe.reload()
		return pe


class TestAssignment(AdvisingCase):
	def test_a_blank_advisor_is_drawn_from_the_program_unit(self):
		pe = self.enroll()
		self.assertEqual(pe.academic_advisor, self.advisor.name)
		self.assertEqual(pe.advisor_unit, self.unit)
		self.assertEqual(_count(self.slot), 1)

	def test_a_full_pool_leaves_the_advisor_blank(self):
		self.enroll()
		self.enroll()
		pe = self.enroll()
		self.assertFalse(pe.academic_advisor)
		self.assertFalse(pe.advisor_unit)
		self.assertEqual(_count(self.slot), 2)

	def test_the_faculty_audit_lists_students_left_without_one(self):
		from seminary.seminary.report.academic_unit_faculty_audit.academic_unit_faculty_audit import execute

		self.enroll()
		self.enroll()
		self.enroll()
		_, rows = execute({"academic_unit": self.unit, "only_issues": 1})
		self.assertIn("Students without an advisor: 1", [r["issue"] for r in rows])

	def test_a_typed_advisor_wins_and_is_counted(self):
		other = fx.make_instructor()
		other_slot = _seat(self.unit, other)
		pe = self.enroll(academic_advisor=other.name)
		self.assertEqual(pe.academic_advisor, other.name)
		self.assertEqual(_count(other_slot), 1)
		self.assertEqual(_count(self.slot), 0)

	def test_an_advisor_outside_the_pool_is_kept_but_not_counted(self):
		outsider = fx.make_instructor()
		pe = self.enroll(academic_advisor=outsider.name)
		self.assertEqual(pe.academic_advisor, outsider.name)
		self.assertFalse(pe.advisor_unit)

	def test_changing_the_advisor_moves_the_place(self):
		pe = self.enroll()
		other = fx.make_instructor()
		other_slot = _seat(self.unit, other)
		pe.academic_advisor = other.name
		pe.save(ignore_permissions=True)
		self.assertEqual(_count(self.slot), 0)
		self.assertEqual(_count(other_slot), 1)
		self.assertEqual(pe.advisor_unit, self.unit)

	def test_leaving_gives_the_place_back_once(self):
		pe = self.enroll()
		set_program_status(pe.name, "Withdrawn", "Voluntary")
		self.assertEqual(_count(self.slot), 0)
		self.assertFalse(frappe.db.get_value("Program Enrollment", pe.name, "advisor_unit"))
		# The advisor stays on the record as history.
		self.assertEqual(
			frappe.db.get_value("Program Enrollment", pe.name, "academic_advisor"), self.advisor.name
		)
		advising.release(frappe.get_doc("Program Enrollment", pe.name))
		self.assertEqual(_count(self.slot), 0)

	def test_a_leave_of_absence_keeps_the_advisor(self):
		pe = self.enroll()
		set_program_status(pe.name, "Leave of Absence", "Medical/LOA")
		self.assertEqual(_count(self.slot), 1)
		self.assertEqual(frappe.db.get_value("Program Enrollment", pe.name, "advisor_unit"), self.unit)

	def test_assign_advisors_fills_only_the_blank_ones(self):
		frappe.db.set_value("Academic Unit Capability", self.slot, "max_students", 0)
		pe = self.enroll()
		blank = self.enroll()
		frappe.db.set_value(
			"Program Enrollment", blank.name, {"academic_advisor": None, "advisor_unit": None}
		)
		faculty.release_capability(self.unit, self.advisor.name, advising.ACADEMIC_ADVISOR_ROUTE)
		out = advising.assign_advisors(self.program.name)
		self.assertEqual(out, {"assigned": 1, "without": 0})
		self.assertEqual(
			frappe.db.get_value("Program Enrollment", blank.name, "academic_advisor"), self.advisor.name
		)
		self.assertEqual(
			frappe.db.get_value("Program Enrollment", pe.name, "academic_advisor"), self.advisor.name
		)
		self.assertEqual(_count(self.slot), 2)


class TestReading(AdvisingCase):
	def test_the_advisor_sees_the_advisee_and_reads_the_audit(self):
		from seminary.seminary.api import get_program_audit

		pe = self.enroll()
		frappe.set_user(self.advisor.user)
		rows = faculty.get_my_faculty_worklist()[advising.ADVISEES_KEY]
		self.assertEqual([r.name for r in rows], [pe.name])
		audit = get_program_audit(pe.name)
		self.assertEqual(audit["academic_advisor"]["instructor"], self.advisor.name)

	def test_another_instructor_is_refused(self):
		from seminary.seminary.api import get_program_audit

		pe = self.enroll()
		stranger = fx.make_instructor()
		frappe.set_user(stranger.user)
		self.assertNotIn(advising.ADVISEES_KEY, faculty.get_my_faculty_worklist())
		with self.assertRaises(frappe.PermissionError):
			get_program_audit(pe.name)

	def test_the_student_can_message_their_advisor(self):
		from seminary.seminary.comms import get_my_messaging_scope

		pe = self.enroll()
		user = frappe.db.get_value("Student", pe.student, "user")
		settings = frappe.get_single("Seminary Settings")
		saved = [r.as_dict() for r in settings.portal_messaging_rules]
		settings.set("portal_messaging_rules", [])
		settings.append(
			"portal_messaging_rules",
			{"enabled": 1, "sender_role": "Student", "audience": "Academic Advisor"},
		)
		settings.flags.ignore_permissions = True
		settings.save()

		def restore():
			s = frappe.get_single("Seminary Settings")
			s.set(
				"portal_messaging_rules",
				[
					{
						k: r[k]
						for k in (
							"enabled",
							"sender_role",
							"audience",
							"audience_role",
							"audience_user",
							"group_label",
						)
					}
					for r in saved
				],
			)
			s.flags.ignore_permissions = True
			s.save()

		self.addCleanup(restore)
		frappe.set_user(user)
		people = [r["person"] for r in get_my_messaging_scope()["recipients"]]
		self.assertIn(self.advisor.person, people)


class TestSchedule(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		self.student = fx.make_student()
		self.cs = _section(_scale(), published=1)
		self.due = get_datetime(add_to_date(today(), days=3, as_datetime=True)).replace(hour=23, minute=59)
		self.row = _row(self.cs, self.due)
		_roster(self.cs, self.student.name)
		frappe.get_doc(
			{
				"doctype": "Course Schedule Meeting Dates",
				"name": fx.uid("MTG"),
				"parent": self.cs,
				"parenttype": "Course Schedule",
				"parentfield": "cs_meetinfo",
				"cs_meetdate": add_days(today(), 1),
				"cs_fromtime": "09:00:00",
				"cs_totime": "10:00:00",
				"cs_online": 1,
				"cs_web_meeting": "https://meet.example.test/x",
			}
		).db_insert()

	def tearDown(self):
		frappe.set_user("Administrator")
		super().tearDown()

	def fetch(self):
		from seminary.seminary.student_schedule import get_my_schedule

		frappe.set_user(self.student.user)
		try:
			return get_my_schedule(today(), add_days(today(), 14))
		finally:
			frappe.set_user("Administrator")

	def test_meetings_and_due_dates_come_back(self):
		out = self.fetch()
		self.assertEqual([m.course_schedule for m in out["meetings"]], [self.cs])
		self.assertEqual(out["meetings"][0].link, "https://meet.example.test/x")
		self.assertEqual([d["course_assess"] for d in out["due"]], [self.row])
		self.assertFalse(out["due"][0]["done"])

	def test_an_extension_moves_the_due_date(self):
		later = add_to_date(self.due, days=20)
		frappe.get_doc(
			{
				"doctype": "Student Due Date Override",
				"course_schedule": self.cs,
				"course_assess": self.row,
				"student": self.student.name,
				"due_date": later,
				"reason": "test",
			}
		).insert(ignore_permissions=True)
		# Outside the two-week window now.
		self.assertEqual(self.fetch()["due"], [])

	def test_an_unpublished_section_shows_meetings_but_no_due_dates(self):
		frappe.db.set_value("Course Schedule", self.cs, "published", 0)
		out = self.fetch()
		self.assertEqual(len(out["meetings"]), 1)
		self.assertEqual(out["due"], [])

	def test_someone_else_sees_nothing_of_it(self):
		from seminary.seminary.student_schedule import get_my_schedule

		other = fx.make_student()
		frappe.set_user(other.user)
		try:
			out = get_my_schedule(today(), add_days(today(), 14))
		finally:
			frappe.set_user("Administrator")
		self.assertEqual(out["meetings"], [])
		self.assertEqual(out["due"], [])

	def test_a_non_student_is_refused(self):
		from seminary.seminary.student_schedule import get_my_schedule

		frappe.set_user(fx.make_instructor().user)
		try:
			with self.assertRaises(frappe.PermissionError):
				get_my_schedule(today(), add_days(today(), 14))
		finally:
			frappe.set_user("Administrator")


class TestOwnSectionsOnly(IntegrationTestCase):
	"""decisions/127 §8: the roster, gradebook and attendance endpoints refuse an
	instructor who does not teach the section."""

	def test_an_instructor_off_the_section_is_refused(self):
		from seminary.seminary import api, attendance, course_students, utils

		frappe.set_user("Administrator")
		cs = _section(_scale())
		outsider = fx.make_instructor()
		calls = {
			"get_course_rosters": lambda: api.get_course_rosters(cs),
			"get_course_students": lambda: course_students.get_course_students(cs),
			"get_gradebook": lambda: utils.get_gradebook(cs),
			"get_course_meetingdates": lambda: utils.get_course_meetingdates(cs),
			"get_course_attendance_standings": lambda: attendance.get_course_attendance_standings(cs),
			"mark_attendance": lambda: api.mark_attendance(
				students_present="[]", students_absent="[]", course_schedule=cs
			),
		}
		frappe.set_user(outsider.user)
		try:
			for name, call in calls.items():
				with self.subTest(endpoint=name):
					with self.assertRaises(frappe.PermissionError):
						call()
		finally:
			frappe.set_user("Administrator")
