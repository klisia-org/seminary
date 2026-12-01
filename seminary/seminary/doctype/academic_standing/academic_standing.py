# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""One staff decision on a student's academic standing (decisions/125 §4)."""

import frappe
from frappe import _
from frappe.model.document import Document

from seminary.seminary import academic_standing


class AcademicStanding(Document):
	def validate(self):
		pe = frappe.db.get_value(
			"Program Enrollment",
			self.program_enrollment,
			["docstatus", "student", "student_name", "program"],
			as_dict=True,
		)
		if not pe or pe.docstatus != 1:
			frappe.throw(_("Choose a submitted Program Enrollment."))
		self.student, self.student_name, self.program = pe.student, pe.student_name, pe.program
		if self.docstatus == 0:
			self._fill_figures()

	def _fill_figures(self):
		progress = academic_standing.get_academic_progress(self.program_enrollment, self.academic_term)
		self.cumulative_gpa = progress.cumulative_gpa
		self.term_gpa = progress.term_gpa or 0
		self.credits_attempted = progress.credits_attempted
		self.credits_earned = progress.credits_earned
		flag = frappe.db.get_value(
			"Program Enrollment",
			self.program_enrollment,
			["standing_flag", "standing_flag_term"],
			as_dict=True,
		)
		self.flag = flag.standing_flag if flag and flag.standing_flag_term == self.academic_term else ""

	def before_submit(self):
		if frappe.db.exists(
			"Academic Standing",
			{
				"program_enrollment": self.program_enrollment,
				"academic_term": self.academic_term,
				"docstatus": 1,
				"name": ("!=", self.name),
			},
		):
			frappe.throw(
				_("A standing is already recorded for {0}. Cancel it and amend it to change it.").format(
					self.academic_term
				)
			)

	def on_submit(self):
		academic_standing.apply_decision(self)
		academic_standing.notify_decision(self)

	def on_cancel(self):
		academic_standing.apply_decision(self)
