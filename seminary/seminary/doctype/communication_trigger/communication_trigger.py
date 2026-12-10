# Copyright (c) 2026, Murilo Melo and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from seminary.seminary.communication_triggers import audience_providers, clear_trigger_cache


class CommunicationTrigger(Document):
	def validate(self):
		meta = frappe.get_meta(self.reference_doctype)
		for cond in self.conditions:
			if not meta.get_field(cond.fieldname) and cond.fieldname not in (
				"name",
				"owner",
				"docstatus",
			):
				frappe.throw(
					_("Condition field {0} does not exist on {1}.").format(
						cond.fieldname, self.reference_doctype
					)
				)
		audiences = None
		for r in self.recipients:
			if r.recipient_type == "Audience":
				if audiences is None:
					audiences = {row["value"] for row in audience_providers()}
				if r.audience not in audiences:
					frappe.throw(_("No installed app offers the audience {0}.").format(r.audience))
			if r.recipient_type == "Document Field":
				self.validate_document_field(meta, r.document_field)
			template = frappe.get_doc("Communication Template", self.template)
			if not template.get_version(r.channel):
				frappe.throw(
					_("Template {0} has no version for channel {1}.").format(self.template, r.channel)
				)

	def validate_document_field(self, meta, fieldname):
		"""A field of the document, or `table.field` for every row of a child table (p037)."""
		table, _dot, column = (fieldname or "").partition(".")
		df = meta.get_field(table)
		if column:
			if not df or df.fieldtype not in ("Table", "Table MultiSelect"):
				frappe.throw(
					_("Recipient table {0} does not exist on {1}.").format(table, self.reference_doctype)
				)
			if not frappe.get_meta(df.options).get_field(column):
				frappe.throw(_("Recipient field {0} does not exist on {1}.").format(column, df.options))
		elif not df:
			frappe.throw(
				_("Recipient field {0} does not exist on {1}.").format(fieldname, self.reference_doctype)
			)

	def on_update(self):
		clear_trigger_cache()

	def on_trash(self):
		clear_trigger_cache()
