# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Ordination Tracks: who follows each track, and how far along they are (decisions/126 §6)."""

import frappe
from frappe import _

from seminary.seminary import ordination


def execute(filters=None):
	filters = frappe._dict(filters or {})
	return columns(), data(filters)


def columns():
	def col(fieldname, label, fieldtype="Data", options=None, width=150):
		c = {"fieldname": fieldname, "label": label, "fieldtype": fieldtype, "width": width}
		if options:
			c["options"] = options
		return c

	return [
		col("student", _("Student"), "Link", "Student", 120),
		col("student_name", _("Student Name"), width=180),
		col("program_enrollment", _("Program Enrollment"), "Link", "Program Enrollment", 150),
		col("program", _("Program"), "Link", "Program", 160),
		col("ordination_track", _("Ordination Track"), "Link", "Ordination Track", 180),
		col("denomination", _("Denomination"), width=180),
		col("status", _("Status"), width=100),
		col("declared_date", _("Declared"), "Date", width=100),
		col("dropped_date", _("Dropped"), "Date", width=100),
		col("courses", _("Courses Met"), width=110),
		col("steps", _("Steps Met"), width=100),
		col("required", _("Required for Graduation"), "Check", width=90),
	]


def data(filters):
	conditions = {"parenttype": "Program Enrollment"}
	if filters.ordination_track:
		conditions["ordination_track"] = filters.ordination_track
	if filters.status:
		conditions["status"] = filters.status
	if filters.denomination:
		tracks = frappe.get_all(
			ordination.TRACK, filters={"denomination": filters.denomination}, pluck="name"
		)
		conditions["ordination_track"] = ("in", tracks or ["__none__"])  # a sentinel that matches nothing
	rows = frappe.get_all(
		ordination.DECLARATION,
		filters=conditions,
		fields=["parent", "ordination_track", "status", "declared_date", "dropped_date"],
		order_by="ordination_track asc, declared_date asc",
	)
	pe_filters = {"name": ("in", list({r.parent for r in rows}) or ["__none__"]), "docstatus": 1}
	if filters.program:
		pe_filters["program"] = filters.program
	if not filters.include_inactive:
		pe_filters["pgmenrol_active"] = 1
	# Reading rows through get_list keeps the user's own enrollment permissions.
	enrollments = {
		e.name: e
		for e in frappe.get_list(
			"Program Enrollment", filters=pe_filters, fields=["name", "student", "student_name", "program"]
		)
	}

	docs, out = {}, []
	for r in rows:
		pe = enrollments.get(r.parent)
		if not pe:
			continue
		track = frappe.get_cached_doc(ordination.TRACK, r.ordination_track)
		courses = steps = ""
		if r.status != ordination.DROPPED:
			if r.parent not in docs:
				doc = frappe.get_doc("Program Enrollment", r.parent)
				docs[r.parent] = (doc, ordination._Context(doc))
			doc, ctx = docs[r.parent]
			progress = ordination.track_progress(doc, r.ordination_track, ctx)
			courses = _("{0} of {1}").format(progress.courses_met, len(progress.courses))
			steps = _("{0} of {1}").format(progress.steps_met, len(progress.steps))
		out.append(
			{
				"student": pe.student,
				"student_name": pe.student_name,
				"program_enrollment": pe.name,
				"program": pe.program,
				"ordination_track": r.ordination_track,
				"denomination": track.denomination_name or track.denomination,
				"status": _(r.status),
				"declared_date": r.declared_date,
				"dropped_date": r.dropped_date,
				"courses": courses,
				"steps": steps,
				"required": track.blocks_graduation,
			}
		)
	return out
