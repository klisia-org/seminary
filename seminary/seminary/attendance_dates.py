# Copyright (c) 2026, Murilo R. Melo and contributors
# For license information, please see license.txt

"""Dates and loads worked out from a student's records, never typed in.

- `last_academic_activity`: the latest day a student attended class, handed in work, sat a quiz or
  exam, or posted in a discussion, up to a date. Withdrawal requests and enrollment reports read it.
- `scheduled_break_days`: the days of a term's scheduled breaks inside a window.
"""

import frappe
from frappe.utils import add_days, date_diff, get_datetime, getdate

# Attendance that counts as being in class.
ATTENDED = ("Present", "Tardy")


def _latest(values):
	dates = [getdate(get_datetime(v)) for v in values if v]
	return max(dates) if dates else None


def _max(doctype, filters, field):
	"""The latest value of `field`, by sorting: string SQL functions are refused by the query
	builder, and the dict syntax differs between Frappe versions."""
	rows = frappe.get_all(
		doctype,
		filters={**filters, field: filters.get(field) or ("is", "set")},
		fields=[field],
		order_by=f"{field} desc",
		limit=1,
		pluck=field,
	)
	return rows[0] if rows else None


def last_academic_activity(student: str, start=None, end=None):
	"""The latest day of academic activity for `student` between `start` and `end` (both
	inclusive, either open), or None."""
	if not student:
		return None
	start = getdate(start) if start else None
	end = getdate(end) if end else None

	def window(field):
		cond = {}
		if start and end:
			# Frappe widens a date-only upper bound to the end of that day on a Datetime field.
			cond[field] = ("between", [start, end])
		elif start:
			cond[field] = (">=", start)
		elif end:
			cond[field] = ("<", add_days(end, 1)) if field != "date" else ("<=", end)
		return cond

	found = []
	found.append(
		_max(
			"Student Attendance",
			{"student": student, "docstatus": 1, "status": ("in", ATTENDED), **window("date")},
			"date",
		)
	)
	found.append(
		_max(
			"Assignment Submission",
			{"student": student, "submitted_on": ("is", "set"), **window("submitted_on")},
			"submitted_on",
		)
	)
	found.append(_max("Quiz Submission", {"student": student, **window("creation")}, "creation"))
	found.append(
		_max(
			"Exam Submission",
			{
				"student": student,
				"status": ("!=", "Not Submitted"),
				"docstatus": ("<", 2),
				**window("creation"),
			},
			"creation",
		)
	)
	found.append(_max("Discussion Submission", {"student": student, **window("creation")}, "creation"))
	found.append(
		_max(
			"Discussion Submission Replies",
			{"student": student, "parenttype": "Discussion Submission", **window("reply_dt")},
			"reply_dt",
		)
	)
	return _latest(found)


def scheduled_break_days(academic_term: str, start=None, end=None, min_days: int = 1) -> int:
	"""Days of the term's scheduled breaks that fall between `start` and `end` (the term's own
	dates when omitted). A break shorter than `min_days` is not counted."""
	term = frappe.db.get_value(
		"Academic Term", academic_term, ["term_start_date", "term_end_date"], as_dict=True
	)
	if not term:
		return 0
	start = getdate(start or term.term_start_date)
	end = getdate(end or term.term_end_date)
	total = 0
	for b in frappe.get_all(
		"Academic Term Break",
		filters={"parent": academic_term, "parenttype": "Academic Term"},
		fields=["break_start", "break_end"],
	):
		b_start, b_end = getdate(b.break_start), getdate(b.break_end)
		if date_diff(b_end, b_start) + 1 < min_days:
			continue
		lo, hi = max(b_start, start), min(b_end, end)
		if hi >= lo:
			total += date_diff(hi, lo) + 1
	return total
