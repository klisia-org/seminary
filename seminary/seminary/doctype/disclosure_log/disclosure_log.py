# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""One disclosure of a student's records; append-only (privatedocs p030 §4)."""

from frappe.model.document import Document

from seminary import privacy


class DisclosureLog(Document):
	def validate(self):
		privacy.validate_disclosure(self)

	def on_trash(self):
		privacy.refuse_disclosure_delete(self)
