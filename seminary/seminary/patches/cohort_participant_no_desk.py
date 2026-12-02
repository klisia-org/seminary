"""Cohort Participant loses desk access (security review Low, 2026-11-30), as
Student and Alumni did before it. Saved through the Role document so Frappe
re-evaluates each holder's user_type: a participant with no other desk role
becomes a Website User; one who also holds a staff role stays a System User."""

import frappe


def execute():
	if not frappe.db.get_value("Role", "Cohort Participant", "desk_access"):
		return
	role = frappe.get_doc("Role", "Cohort Participant")
	role.desk_access = 0
	role.save()
