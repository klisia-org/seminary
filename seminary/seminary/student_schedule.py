# Copyright (c) 2026, Murilo R. Melo and contributors
# For license information, please see license.txt
"""My Schedule: the session student's class meetings and due dates (decisions/127 §7).

Meetings come from every section the student is on the roster of, published or
not, since a class meets whether or not its pages are ready. Due dates come only
from published sections, where the instructor has finished setting them. Each due
date is the student's own: an override moves it (decisions/082).
"""

import frappe
from frappe import _
from frappe.utils import add_days, date_diff, get_datetime, getdate

from seminary.seminary import deadlines
from seminary.seminary.guards import current_student, student_sections

MAX_SPAN_DAYS = 200

SUBMISSION_DOCTYPE = {
	"Quiz": "Quiz Submission",
	"Exam": "Exam Submission",
	"Assignment": "Assignment Submission",
	"Discussion": "Discussion Submission",
	"Oral": "Oral Activity Submission",
	"Feedback": "Feedback Activity Submission",
}


@frappe.whitelist()
def get_my_schedule(start: str, end: str):
	student = current_student()
	if not student:
		frappe.throw(_("My Schedule is only available for students."), frappe.PermissionError)
	start, end = getdate(start), getdate(end)
	if date_diff(end, start) > MAX_SPAN_DAYS:
		end = add_days(start, MAX_SPAN_DAYS)

	sections = frappe.get_all(
		"Scheduled Course Roster",
		filters={"student": student, "active": 1},
		pluck="course_sc",
	)
	debriefs = _debriefs(student, start, end)
	if not sections:
		return {"meetings": [], "due": [], "advisors": _advisors(student), "debriefs": debriefs}
	sections = sorted(set(sections))
	titles = dict(
		frappe.get_all(
			"Course Schedule",
			filters={"name": ("in", sections)},
			fields=["name", "title"],
			as_list=True,
		)
	)
	return {
		"meetings": _meetings(sections, titles, start, end),
		"due": _due(student, [s for s in student_sections() if s in titles], titles, start, end),
		"advisors": _advisors(student),
		"debriefs": debriefs,
	}


def _debriefs(student, start, end):
	"""Planned feedback debrief calls and meetings (decisions/128 §6)."""
	from seminary.seminary.feedback_activities import debriefs_for

	return debriefs_for(student, start, end)


def _meetings(sections, titles, start, end):
	rows = frappe.db.sql(
		"""
        SELECT m.parent AS course_schedule, m.cs_meetdate AS date, m.cs_fromtime AS from_time,
               m.cs_totime AS to_time, m.cs_online AS online,
               COALESCE(NULLIF(m.cs_room, ''), cs.room) AS room,
               COALESCE(NULLIF(m.cs_web_meeting, ''), cs.web_meeting) AS link
        FROM `tabCourse Schedule Meeting Dates` m
        JOIN `tabCourse Schedule` cs ON cs.name = m.parent
        WHERE m.parenttype = 'Course Schedule' AND m.parent IN %(sections)s
          AND m.cs_meetdate BETWEEN %(start)s AND %(end)s
        ORDER BY m.cs_meetdate, m.cs_fromtime
        """,
		{"sections": tuple(sections), "start": start, "end": end},
		as_dict=True,
	)
	for r in rows:
		r["title"] = titles.get(r.course_schedule, r.course_schedule)
		# A room class has no link to give; an online one keeps its own.
		if not r.online:
			r["link"] = None
	return rows


def _due(student, sections, titles, start, end):
	if not sections:
		return []
	rows = frappe.get_all(
		"Scheduled Course Assess Criteria",
		filters={"parent": ("in", sections), "parenttype": "Course Schedule"},
		fields=deadlines._ROW_FIELDS,
	)
	excused = set(
		frappe.get_all(
			"Course Assess Results Detail",
			filters={
				"assessment_criteria": ("in", [r.name for r in rows] or [""]),
				"student_card": student,
				"excused": 1,
			},
			pluck="assessment_criteria",
		)
	)
	done = _turned_in(student, rows)
	window_start, window_end = get_datetime(start), get_datetime(add_days(end, 1))
	out = []
	for row in rows:
		dates = deadlines.effective(row.name, student, row=row)
		due = dates.due_date if dates else None
		if not due or not (window_start <= get_datetime(due) < window_end):
			continue
		out.append(
			{
				"course_assess": row.name,
				"course_schedule": row.parent,
				"course_title": titles.get(row.parent, row.parent),
				"title": row.title,
				"type": row.type,
				"due_date": due,
				"extended": bool(dates.override),
				"excused": row.name in excused,
				"done": row.name in done,
			}
		)
	out.sort(key=lambda r: get_datetime(r["due_date"]))
	return out


def _turned_in(student, rows):
	"""Assessment rows this student has a submission on."""
	by_doctype = {}
	for r in rows:
		doctype = SUBMISSION_DOCTYPE.get(r.type)
		if doctype:
			by_doctype.setdefault(doctype, []).append(r.name)
	done = set()
	for doctype, names in by_doctype.items():
		done.update(
			frappe.get_all(
				doctype,
				filters={"course_assess": ("in", names), "student": student},
				pluck="course_assess",
			)
		)
	return done


def _advisors(student):
	from seminary.seminary.advising import ADVISED_STATUSES, advisor_card

	out = []
	for pe in frappe.get_all(
		"Program Enrollment",
		filters={"student": student, "docstatus": 1, "status": ("in", ADVISED_STATUSES)},
		fields=["name", "program"],
	):
		card = advisor_card(pe.name)
		if card:
			out.append({**card, "program": pe.program})
	return out
