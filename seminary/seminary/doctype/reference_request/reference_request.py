# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class ReferenceRequest(Document):
	"""One referee's reference for one application (decisions/124 §1). Made
	when the application is submitted; changed only by the referee's page, the
	applicant's status page, the daily job and the staff buttons, all through
	`seminary.seminary.references`."""

	def before_insert(self):
		if not self.flags.from_references:
			frappe.throw(_("Reference requests are made from the referees on an application."))

	def validate(self):
		if self.is_new() or self.flags.from_references:
			return
		before = self.get_doc_before_save()
		for field in (
			"status",
			"student_applicant",
			"full_name",
			"email",
			"answers",
			"letter",
			"letter_text",
		):
			if field == "answers":
				if [r.answer for r in self.answers] != [r.answer for r in before.answers]:
					frappe.throw(_("A reference cannot be changed here."))
			elif self.get(field) != before.get(field):
				frappe.throw(_("{0} cannot be changed here.").format(_(self.meta.get_label(field))))

	def on_trash(self):
		if self.status == "Received" and not frappe.flags.in_test:
			frappe.throw(_("A received reference is kept with the application."))
