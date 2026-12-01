"""privatedocs p030 §2: every existing Student gets its directory items, Released,
as a new Student does on insert."""

import frappe
from frappe.utils import now_datetime

from seminary.privacy import DIRECTORY_ITEMS, RELEASED


def execute():
	now = now_datetime()
	have = {}
	for row in frappe.get_all(
		"Student Directory Item",
		filters={"parenttype": "Student"},
		fields=["parent", "item"],
	):
		have.setdefault(row.parent, set()).add(row.item)
	for student in frappe.get_all("Student", pluck="name"):
		present = have.get(student, set())
		for idx, item in enumerate(DIRECTORY_ITEMS, 1):
			if item in present:
				continue
			frappe.get_doc(
				{
					"doctype": "Student Directory Item",
					"parent": student,
					"parenttype": "Student",
					"parentfield": "directory_information",
					"idx": idx,
					"item": item,
					"status": RELEASED,
					"recorded_on": now,
					"recorded_by": "Administrator",
				}
			).db_insert()
