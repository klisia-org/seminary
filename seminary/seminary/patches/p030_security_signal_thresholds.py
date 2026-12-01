"""privatedocs p030 §8: the alert thresholds start at 50 exports and 10 failed sign-ins an
hour. On an existing site the new fields would otherwise read as 0, which turns the checks off."""

import frappe


def execute():
	for field, value in (("export_alert_threshold", 50), ("failed_login_alert_threshold", 10)):
		if not frappe.db.exists("Singles", {"doctype": "Seminary Settings", "field": field}):
			frappe.db.set_single_value("Seminary Settings", field, value)
