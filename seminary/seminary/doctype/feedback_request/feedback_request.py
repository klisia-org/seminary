# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class FeedbackRequest(Document):
	"""One contact's feedback for one student (decisions/128 §3). Made when
	the student sends their requests; changed only by the contact's page, the
	student's activity page, the instructor's actions and the daily job, all
	through `seminary.seminary.feedback_activities`."""

	def before_insert(self):
		if not self.flags.from_feedback:
			frappe.throw(_("Feedback requests are made by the student from the activity."))

	def validate(self):
		if self.is_new() or self.flags.from_feedback:
			return
		before = self.get_doc_before_save()
		for field in ("status", "submission", "full_name", "email", "contact_role"):
			if self.get(field) != before.get(field):
				frappe.throw(_("{0} cannot be changed here.").format(_(self.meta.get_label(field))))
		if [r.answer for r in self.answers] != [r.answer for r in before.answers]:
			frappe.throw(_("Feedback cannot be changed here."))
