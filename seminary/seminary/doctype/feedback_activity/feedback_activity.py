# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class FeedbackActivity(Document):
	"""Settings of a feedback-from-others activity (decisions/128 §1)."""

	def validate(self):
		from seminary.seminary import feedback_activities

		if not self.contact_roles:
			frappe.throw(_("Add at least one contact role."))
		seen = set()
		for row in self.contact_roles:
			row.role_label = (row.role_label or "").strip()
			key = row.role_label.lower()
			if key in seen:
				frappe.throw(_("Role {0} is listed twice.").format(row.role_label))
			seen.add(key)
			row.min_contacts = max(cint(row.min_contacts), 0)
			row.max_contacts = max(cint(row.max_contacts), row.min_contacts, 1)
		feedback_activities.check_questions(self)
		if not self.questions and not self.rubric and not self.is_new():
			frappe.msgprint(
				_("Contacts have nothing to answer until you add questions or a rubric."), alert=True
			)
