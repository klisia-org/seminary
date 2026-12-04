# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class FeedbackActivitySubmission(Document):
	def validate(self):
		from seminary.seminary import feedback_activities
		from seminary.seminary.utils import stamp_first_grading

		stamp_first_grading(self)
		self.populate()
		feedback_activities.apply_grade(self)

	def populate(self):
		if not self.student and self.member:
			self.student = frappe.db.get_value("Student", {"user": self.member})
		if self.student and not self.member_name:
			self.member_name = frappe.db.get_value("Student", self.student, "student_name")
		row = frappe.db.get_value(
			"Scheduled Course Assess Criteria",
			{"feedback": self.feedback_activity, "parent": self.course},
			["name", "extracredit_scac"],
			as_dict=True,
		)
		if row:
			self.course_assess = row.name
			self.extra_credit = row.extracredit_scac
