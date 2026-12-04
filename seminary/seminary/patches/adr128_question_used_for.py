"""decisions/128 §1: Application Question gains `used_for`.

Questions linked only from a program's reference questions become *Reference*;
every other question stays *Application* (the field's default). A question
linked from both lists stays *Application*, so no form loses a question.
"""

import frappe


def execute():
	if not frappe.db.has_column("Application Question", "used_for"):
		return
	frappe.db.sql(
		"""update `tabApplication Question` set used_for = 'Application'
        where used_for is null or used_for = ''"""
	)
	rows = frappe.get_all(
		"Program Application Question",
		filters={"parenttype": "Program"},
		fields=["question", "parentfield"],
	)
	asked = {r.question for r in rows if r.parentfield == "application_questions"}
	referee = {r.question for r in rows if r.parentfield == "reference_questions"} - asked
	# The seeded reference set, even where no program links it yet.
	referee |= set(
		frappe.get_all("Application Question", filters={"seed_key": ["like", "ref-%"]}, pluck="name")
	)
	referee -= asked
	for name in referee:
		frappe.db.set_value("Application Question", name, "used_for", "Reference", update_modified=False)
