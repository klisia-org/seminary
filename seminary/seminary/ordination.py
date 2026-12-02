# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Ordination tracks on the program enrollment (decisions/126).

A school defines an Ordination Track per denomination: courses it requires and
steps from the graduation requirement library. Staff declare tracks on a
Program Enrollment. Each step becomes a Student Graduation Requirement row
tagged with `ordination_track`; courses are read against the passed-course
set the graduation check uses. Rows are not mandatory unless the track has
`blocks_graduation`.
"""

import frappe
from frappe import _
from frappe.utils import cint, today

TRACK = "Ordination Track"
DECLARATION = "Program Enrollment Ordination Track"
ACTIVE, COMPLETED, DROPPED = "Active", "Completed", "Dropped"
MET = ("Fulfilled", "Waived")
_COURSE_MET = ("Completed", "Exempt", "Waived")


# --------------------------------------------------------------------------- #
# Ordination Track controller
# --------------------------------------------------------------------------- #
def validate_track(doc):
	seen = set()
	for row in doc.courses or []:
		if row.course in seen:
			frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, row.course))
		seen.add(row.course)
	seen = set()
	for row in doc.steps or []:
		if row.grad_requirement_item in seen:
			frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, row.requirement_name))
		seen.add(row.grad_requirement_item)
		row.quantity_required = max(cint(row.quantity_required), 1)
		kind = frappe.db.get_value(
			"Graduation Requirement Item", row.grad_requirement_item, "requirement_type"
		)
		if kind != "Manual Verification":
			row.quantity_required = 1


def on_track_update(doc):
	"""A changed track reaches every enrollment that follows it."""
	if doc.flags.in_insert:
		return
	frappe.enqueue(
		"seminary.seminary.ordination.resync_track",
		track=doc.name,
		enqueue_after_commit=True,
	)


def resync_track(track):
	"""Re-sync the requirement rows of every submitted enrollment on `track`."""
	parents = frappe.get_all(
		DECLARATION,
		filters={"ordination_track": track, "status": ("!=", DROPPED), "parenttype": "Program Enrollment"},
		pluck="parent",
		distinct=True,
	)
	for name in parents:
		if frappe.db.get_value("Program Enrollment", name, "docstatus") != 1:
			continue
		pe = frappe.get_doc("Program Enrollment", name)
		# A system re-sync after a permitted track edit; the editor may not
		# have write on every enrollment.
		pe.flags.ignore_permissions = True
		pe.flags.ignore_emphasis_freeze = True
		pe.save()


# --------------------------------------------------------------------------- #
# Declarations on the Program Enrollment
# --------------------------------------------------------------------------- #
def declared(pe):
	"""Declaration rows that count: Active or Completed."""
	return [r for r in pe.get("ordination_tracks") or [] if r.status != DROPPED and r.ordination_track]


def validate_declarations(pe):
	before = pe.get_doc_before_save() if not pe.is_new() else None
	held = {r.ordination_track for r in declared(before)} if before else set()
	seen = set()
	for row in pe.get("ordination_tracks") or []:
		row.status = row.status or ACTIVE
		row.declared_date = row.declared_date or today()
		if row.status == DROPPED:
			row.dropped_date = row.dropped_date or today()
			continue
		row.dropped_date = None
		if row.ordination_track in seen:
			frappe.throw(_("{0} is declared twice.").format(row.ordination_track))
		seen.add(row.ordination_track)
		if row.ordination_track not in held and not frappe.db.get_value(
			TRACK, row.ordination_track, "active"
		):
			frappe.throw(_("{0} is not active and can't be declared.").format(row.ordination_track))


def _track(name):
	return frappe.get_cached_doc(TRACK, name)


def _wanted_steps(pe):
	"""{library item: (track, quantity, blocking, [tracks requiring it])} over declared tracks."""
	wanted = {}
	for decl in declared(pe):
		track = _track(decl.ordination_track)
		for step in track.steps or []:
			lib = step.grad_requirement_item
			qty = max(cint(step.quantity_required), 1)
			blocking = bool(track.blocks_graduation)
			if lib in wanted:
				first, q, b, tracks = wanted[lib]
				wanted[lib] = (first, max(q, qty), b or blocking, [*tracks, track.name])
			else:
				wanted[lib] = (track.name, qty, blocking, [track.name])
	return wanted


def sync_requirements(pe):
	"""Make the enrollment's ordination rows match its declared tracks.

	Adds a row per step (N slots for a Manual Verification of quantity N),
	unless the program already requires the item: its row serves both. Removes
	rows of a step no longer required unless Fulfilled or Waived; those stay as
	history and stop counting as mandatory. A spawned option row follows its
	umbrella."""
	from seminary.seminary.graduation import _build_sgr_row

	wanted = _wanted_steps(pe)
	rows = list(pe.get("graduation_requirements") or [])
	program_libs = {r.grad_requirement_item for r in rows if not r.ordination_track}

	keep, dropped_rows = [], set()
	for r in rows:
		if not r.ordination_track or r.parent_choice:
			keep.append(r)
			continue
		lib = r.grad_requirement_item
		met = r.status in MET
		want = wanted.get(lib) if lib not in program_libs else None
		if want and cint(r.slot_index or 1) <= want[1]:
			if r.ordination_track not in want[3]:
				r.ordination_track = want[0]
			r.mandatory = r.blocks_graduation_request = int(want[2])
			keep.append(r)
		elif met:
			r.mandatory = r.blocks_graduation_request = 0
			keep.append(r)
		else:
			dropped_rows.add(r.name)
	# A spawned option row goes with its umbrella, and takes its umbrella's weight.
	by_name = {r.name: r for r in keep if r.name}
	final = []
	for r in keep:
		if r.ordination_track and r.parent_choice:
			umbrella = by_name.get(r.parent_choice)
			if r.parent_choice in dropped_rows or (umbrella is None and r.status not in MET):
				continue
			if umbrella is not None:
				r.mandatory = umbrella.mandatory
				r.blocks_graduation_request = umbrella.blocks_graduation_request
		final.append(r)

	have = {
		(r.grad_requirement_item, cint(r.slot_index or 1))
		for r in final
		if r.ordination_track and not r.parent_choice
	}
	added = []
	for lib, (track, qty, blocking, _tracks) in wanted.items():
		if lib in program_libs:
			continue
		kind = frappe.db.get_value("Graduation Requirement Item", lib, "requirement_type")
		slots = range(1, qty + 1) if kind == "Manual Verification" else range(1, 2)
		step = frappe._dict(
			name=None,
			grad_requirement_item=lib,
			mandatory=int(blocking),
			blocks_graduation_request=int(blocking),
			quantity_required=qty,
			activation_mode="Always Active",
		)
		for slot in slots:
			if (lib, slot) in have:
				continue
			row = _build_sgr_row(pe, step, slot)
			row["pgr_item"] = None
			row["ordination_track"] = track
			added.append(row)

	if len(final) == len(rows) and not added:
		return
	pe.set("graduation_requirements", [])
	for r in final:
		pe.append("graduation_requirements", r)
	for row in added:
		pe.append("graduation_requirements", row)


# --------------------------------------------------------------------------- #
# Progress: courses and steps of one declared track
# --------------------------------------------------------------------------- #
class _Context:
	"""What the course lines read, loaded once per enrollment."""

	def __init__(self, pe):
		from seminary.seminary.api import _best_attempt_per_course
		from seminary.seminary.exceptions import course_exceptions, satisfied_courses
		from seminary.seminary.graduation_candidate import _course_status_sets
		from seminary.seminary.leveling import leveling_sets

		self.student_courses = _best_attempt_per_course(pe.get("courses") or [])
		completed, in_progress = _course_status_sets(pe.name)
		self.in_progress = in_progress
		self.exempted = leveling_sets(pe.name)[0]
		self.exceptions = course_exceptions(pe.name)
		self.satisfied = satisfied_courses(pe.name, completed)
		self.satisfied_counting_in_progress = satisfied_courses(pe.name, completed | in_progress)


def track_progress(pe, track_name, ctx=None):
	"""{courses: [...], steps: [...], courses_met, steps_met, complete} for one track."""
	from seminary.seminary.api import _mandatory_course_line

	ctx = ctx or _Context(pe)
	track = _track(track_name)
	courses = []
	for row in track.courses or []:
		line = _mandatory_course_line(
			row.course, ctx.student_courses, ctx.in_progress, ctx.exempted, ctx.exceptions
		)
		status = line["status"]
		met = status in _COURSE_MET or row.course in ctx.satisfied
		if met and status not in _COURSE_MET:
			status = "Completed"
		courses.append(
			frappe._dict(
				course=row.course,
				course_name=row.course_name
				or frappe.db.get_value("Course", row.course, "course_name")
				or row.course,
				status=status,
				grade_code=line["grade_code"],
				met=met,
				in_progress_met=met or row.course in ctx.satisfied_counting_in_progress,
			)
		)

	sgr = list(pe.get("graduation_requirements") or [])
	steps = []
	for row in track.steps or []:
		# Every slot of the item must be met; an umbrella is met through its chosen option.
		lib_rows = [
			r for r in sgr if r.grad_requirement_item == row.grad_requirement_item and not r.parent_choice
		]
		pending = [
			r
			for r in lib_rows
			if r.status not in MET and not any(s.parent_choice == r.name and s.status in MET for s in sgr)
		]
		met = bool(lib_rows) and not pending
		if met:
			status = "Waived" if all(r.status == "Waived" for r in lib_rows) else "Fulfilled"
		else:
			status = pending[0].status if pending else "Not Started"
		steps.append(
			frappe._dict(
				grad_requirement_item=row.grad_requirement_item,
				requirement_name=row.requirement_name or row.grad_requirement_item,
				quantity=len(lib_rows) or max(cint(row.quantity_required), 1),
				status=status or "Not Started",
				met=met,
			)
		)
	courses_met = sum(1 for c in courses if c.met)
	steps_met = sum(1 for s in steps if s.met)
	return frappe._dict(
		track=track,
		courses=courses,
		steps=steps,
		courses_met=courses_met,
		steps_met=steps_met,
		complete=bool(courses or steps) and courses_met == len(courses) and steps_met == len(steps),
	)


def refresh_statuses(pe, persist=False):
	"""Derive Active/Completed on each declaration. With `persist`, write the
	changed ones straight to the database (the document isn't being saved)."""
	rows = declared(pe)
	if not rows:
		return
	ctx = _Context(pe)
	for row in rows:
		status = COMPLETED if track_progress(pe, row.ordination_track, ctx).complete else ACTIVE
		if row.status == status:
			continue
		row.status = status
		if persist and row.name:
			frappe.db.set_value(DECLARATION, row.name, "status", status, update_modified=False)


def refresh_statuses_for(pe_name):
	"""Called where candidacy is re-evaluated (grades, enrollments, withdrawals)."""
	if not frappe.db.exists(
		DECLARATION, {"parent": pe_name, "parenttype": "Program Enrollment", "status": ("!=", DROPPED)}
	):
		return
	refresh_statuses(frappe.get_doc("Program Enrollment", pe_name), persist=True)


# --------------------------------------------------------------------------- #
# Hooks read by the graduation check and the program audit
# --------------------------------------------------------------------------- #
def completion_check(pe, view, count_in_progress=False):
	"""`completion_checks`: courses of a track that's required for graduation and
	not yet met. Its steps are mandatory rows, which the blocker check reads."""
	tracks = frappe.get_all(
		DECLARATION,
		filters={"parent": pe.name, "parenttype": "Program Enrollment", "status": ("!=", DROPPED)},
		pluck="ordination_track",
	)
	blocking = [t for t in tracks if frappe.db.get_value(TRACK, t, "blocks_graduation")]
	if not blocking:
		return []
	doc = frappe.get_doc("Program Enrollment", pe.name)
	ctx = _Context(doc)
	out = []
	for t in blocking:
		progress = track_progress(doc, t, ctx)
		unmet = [
			c.course_name for c in progress.courses if not (c.in_progress_met if count_in_progress else c.met)
		]
		if unmet:
			out.append(_("{0}: courses not completed: {1}").format(t, ", ".join(unmet)))
	return out


def audit_sections(pe, view):
	"""`program_audit_sections`: one section per declared track."""
	rows = declared(pe)
	if not rows:
		return []
	ctx = _Context(pe)
	sections = []
	for row in rows:
		progress = track_progress(pe, row.ordination_track, ctx)
		track = progress.track
		items = [
			{
				"label": c.course_name,
				"detail": _("Course"),
				"level": c.grade_code,
				"status": _(c.status),
				"met": c.met,
				"status_theme": "orange" if c.status == "In Progress" else "gray",
			}
			for c in progress.courses
		]
		items += [
			{
				"label": s.requirement_name,
				"detail": _("Step") if s.quantity == 1 else _("Step, {0} needed").format(s.quantity),
				"level": None,
				"status": _(s.status),
				"met": s.met,
				"status_theme": "orange" if s.status in ("In Progress", "Submitted") else "gray",
			}
			for s in progress.steps
		]
		required = bool(track.blocks_graduation)
		notes = [
			track.denomination_name,
			_("Required for graduation") if required else _("Doesn't affect graduation"),
			_("Completed") if progress.complete else None,
		]
		sections.append(
			{
				"title": _("Ordination: {0}").format(track.track_name),
				"description": " · ".join(n for n in notes if n),
				"columns": [_("Requirement"), _("Grade"), _("Status")],
				"items": items,
				# Steps block through their own mandatory rows; the section blocks for courses.
				"blocking": required and any(not c.met for c in progress.courses),
			}
		)
	return sections
