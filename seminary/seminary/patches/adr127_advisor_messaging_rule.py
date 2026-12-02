"""Students can message their academic advisor (decisions/127 §6).

The rules are the school's own once seeded, so this adds one row and only
where the seeded shape is still there: students already reach their course
instructors. A school that turned student messaging off stays off.
"""

import frappe


def execute():
	settings = frappe.get_single("Seminary Settings")
	rules = settings.get("portal_messaging_rules") or []
	if any(r.sender_role == "Student" and r.audience == "Academic Advisor" for r in rules):
		return
	if not any(
		r.enabled and r.sender_role == "Student" and r.audience == "Course Instructors" for r in rules
	):
		return
	settings.append(
		"portal_messaging_rules",
		{"enabled": 1, "sender_role": "Student", "audience": "Academic Advisor"},
	)
	settings.flags.ignore_permissions = True
	settings.save()
