# Copyright (c) 2026, Murilo R. Melo and contributors
# For license information, please see license.txt

"""Dates worked out from a student's records.

What fails quietly if it regresses: a withdrawal dated from an old attendance row while the student
handed in work later, activity after the withdrawal counted, or a break outside the window counted.
"""

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary.attendance_dates import last_academic_activity, scheduled_break_days

PREFIX = "ZZ-ATD"


def _insert(doctype, values):
	doc = frappe.new_doc(doctype)
	doc.name = f"{PREFIX}-{doctype[:3].upper()}-{frappe.generate_hash(length=6)}"
	doc.update(values)
	doc.db_insert()
	for table in doc.meta.get_table_fields():
		for row in doc.get(table.fieldname) or []:
			row.db_insert()
	return doc.name


class TestAttendanceDates(IntegrationTestCase):
	def tearDown(self):
		frappe.db.rollback()

	def test_latest_activity_across_records_up_to_the_end(self):
		student = _insert("Student", {"first_name": PREFIX})
		_insert(
			"Student Attendance",
			{"student": student, "date": "2093-02-01", "status": "Present", "docstatus": 1},
		)
		_insert(
			"Student Attendance",
			{"student": student, "date": "2093-02-10", "status": "Absent", "docstatus": 1},
		)
		_insert("Assignment Submission", {"student": student, "submitted_on": "2093-02-05 21:30:00"})
		replies = _insert(
			"Discussion Submission",
			{
				"student": student,
				"replies": [
					{
						"student": student,
						"reply_dt": "2093-03-01 08:00:00",
						"parentfield": "replies",
						"parenttype": "Discussion Submission",
					}
				],
			},
		)
		frappe.db.set_value("Discussion Submission", replies, "creation", "2093-01-15 10:00:00")
		# The reply is the latest; an absence is not activity.
		self.assertEqual(str(last_academic_activity(student)), "2093-03-01")
		# Up to an end date, the later reply is left out, the same-day submission kept.
		self.assertEqual(str(last_academic_activity(student, end="2093-02-05")), "2093-02-05")
		self.assertIsNone(last_academic_activity(student, end="2093-01-01"))

	def test_break_days_inside_the_window(self):
		term = _insert(
			"Academic Term",
			{
				"term_name": PREFIX,
				"term_start_date": "2093-01-05",
				"term_end_date": "2093-05-03",
				"term_breaks": [
					{"break_start": "2093-03-08", "break_end": "2093-03-14", "parentfield": "term_breaks", "parenttype": "Academic Term"},
					{"break_start": "2093-04-01", "break_end": "2093-04-03", "parentfield": "term_breaks", "parenttype": "Academic Term"},
				],
			},
		)  # fmt: skip
		self.assertEqual(scheduled_break_days(term), 10)
		self.assertEqual(scheduled_break_days(term, min_days=5), 7)
		self.assertEqual(scheduled_break_days(term, end="2093-03-10"), 3)
		self.assertEqual(scheduled_break_days(term, start="2093-03-15", end="2093-03-31"), 0)

	def test_a_break_must_fall_inside_its_term(self):
		doc = frappe.get_doc(
			{
				"doctype": "Academic Term",
				"academic_year": frappe.db.get_value("Academic Year", {}, "name"),
				"term_name": f"{PREFIX} {frappe.generate_hash(length=4)}",
				"term_start_date": "2093-01-05",
				"term_end_date": "2093-05-03",
				"term_breaks": [{"break_start": "2093-06-01", "break_end": "2093-06-07"}],
			}
		)
		with self.assertRaises(frappe.ValidationError):
			doc.validate_breaks()
