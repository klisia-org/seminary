# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""A request to inspect or amend a record (privatedocs p030 §5)."""

from frappe.model.document import Document

from seminary import privacy


class StudentRecordRequest(Document):
	def validate(self):
		privacy.validate_record_request(self)

	def after_insert(self):
		privacy.after_insert_record_request(self)
