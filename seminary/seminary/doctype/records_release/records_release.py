# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Who may receive a student's records (privatedocs p030 §3)."""

from frappe.model.document import Document

from seminary import privacy


class RecordsRelease(Document):
	def validate(self):
		privacy.validate_release(self)
