# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class OrdinationTrack(Document):
	def validate(self):
		from seminary.seminary.ordination import validate_track

		validate_track(self)

	def on_update(self):
		from seminary.seminary.ordination import on_track_update

		on_track_update(self)
