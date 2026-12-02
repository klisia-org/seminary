# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""decisions/126: ordination tracks on the program enrollment."""

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary import ordination
from seminary.seminary.api import _program_audit
from seminary.seminary.graduation_candidate import _has_pending_blocker
from seminary.seminary.report.ordination_tracks.ordination_tracks import execute as run_report
from seminary.seminary.tests import cohort_fixtures as fx


def _course():
	name = fx.uid("C126")
	frappe.get_doc(
		{"doctype": "Course", "name": name, "course_name": name, "coursecode": name[-10:]}
	).db_insert()
	return name


def _item(requirement_type="Manual Verification"):
	return frappe.get_doc(
		{
			"doctype": "Graduation Requirement Item",
			"requirement_name": fx.uid("Step"),
			"requirement_type": requirement_type,
			"mandatory": 1,
		}
	).insert(ignore_permissions=True)


def _denomination():
	return frappe.get_doc(
		{
			"doctype": "Partner Organization",
			"organization_name": fx.uid("Denomination"),
			"partner_type": "Denomination",
			"status": "Active",
			"listing_status": "Unlisted",
		}
	).insert(ignore_permissions=True)


def _track(courses=(), steps=(), blocks=0, active=1):
	return frappe.get_doc(
		{
			"doctype": "Ordination Track",
			"track_name": fx.uid("Track"),
			"denomination": _denomination().name,
			"active": active,
			"blocks_graduation": blocks,
			"courses": [{"course": c} for c in courses],
			"steps": [{"grad_requirement_item": item, "quantity_required": qty} for item, qty in steps],
		}
	).insert(ignore_permissions=True)


def _pass(pe, course):
	frappe.get_doc(
		{
			"doctype": "Program Enrollment Course",
			"name": frappe.generate_hash(length=10),
			"parent": pe.name,
			"parenttype": "Program Enrollment",
			"parentfield": "courses",
			"course_name": course,
			"credits": 3,
			"status": "Pass",
		}
	).db_insert()


class OrdinationCase(IntegrationTestCase):
	def setUp(self):
		super().setUp()
		frappe.set_user("Administrator")
		frappe.db.savepoint("decisions126")
		self.course = _course()
		self.letter = _item()
		self.interview = _item()
		self.track = _track([self.course], [(self.letter.name, 2), (self.interview.name, 1)])
		self.program = fx.make_program("Credits-based")
		self.pe = fx.make_enrollment(fx.make_student(), self.program)

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="decisions126")
		super().tearDown()

	def declare(self, track=None, pe=None):
		pe = pe or self.pe
		pe.append("ordination_tracks", {"ordination_track": (track or self.track).name})
		pe.save()
		pe.reload()
		return pe

	def rows(self, pe=None):
		return [r for r in (pe or self.pe).graduation_requirements if r.ordination_track]


class TestDeclaring(OrdinationCase):
	def test_declaring_adds_non_mandatory_step_rows(self):
		self.declare()
		rows = self.rows()
		self.assertEqual(
			sorted((r.grad_requirement_item, r.slot_index) for r in rows),
			sorted([(self.letter.name, 1), (self.letter.name, 2), (self.interview.name, 1)]),
		)
		self.assertTrue(all(r.ordination_track == self.track.name for r in rows))
		self.assertFalse(any(r.mandatory or r.blocks_graduation_request for r in rows))
		decl = self.pe.ordination_tracks[0]
		self.assertEqual(decl.status, "Active")
		self.assertTrue(decl.declared_date)
		self.assertFalse(_has_pending_blocker(self.pe.name))

	def test_an_inactive_track_cannot_be_declared(self):
		closed = _track(steps=[(self.interview.name, 1)], active=0)
		with self.assertRaises(frappe.ValidationError):
			self.declare(closed)

	def test_the_same_track_cannot_be_declared_twice(self):
		self.declare()
		with self.assertRaises(frappe.ValidationError):
			self.declare()

	def test_declared_before_submit_rows_come_after_the_catalog(self):
		pe = fx.make_enrollment(fx.make_student(), self.program, submit=False)
		pe.append("ordination_tracks", {"ordination_track": self.track.name})
		pe.save()
		self.assertFalse(pe.graduation_requirements)
		pe.submit()
		pe.reload()
		self.assertEqual(len(self.rows(pe)), 3)

	def test_an_item_the_program_already_requires_is_not_added_twice(self):
		self.pe.append(
			"graduation_requirements",
			{
				"requirement_name": self.interview.requirement_name,
				"requirement_type": "Manual Verification",
				"mandatory": 1,
				"status": "Not Started",
				"grad_requirement_item": self.interview.name,
			},
		)
		self.declare()
		interview_rows = [
			r for r in self.pe.graduation_requirements if r.grad_requirement_item == self.interview.name
		]
		self.assertEqual(len(interview_rows), 1)
		self.assertFalse(interview_rows[0].ordination_track)


class TestDropping(OrdinationCase):
	def test_dropping_removes_unmet_rows_and_keeps_met_ones(self):
		self.declare()
		for r in self.pe.graduation_requirements:
			if r.grad_requirement_item == self.interview.name:
				r.status = "Fulfilled"
		self.pe.ordination_tracks[0].status = "Dropped"
		self.pe.save()
		self.pe.reload()
		rows = self.rows()
		self.assertEqual([r.grad_requirement_item for r in rows], [self.interview.name])
		self.assertEqual(rows[0].mandatory, 0)
		self.assertTrue(self.pe.ordination_tracks[0].dropped_date)

	def test_changing_denomination_keeps_the_history(self):
		self.declare()
		other = _track(steps=[(self.interview.name, 1)])
		self.pe.ordination_tracks[0].status = "Dropped"
		self.pe.append("ordination_tracks", {"ordination_track": other.name})
		self.pe.save()
		self.pe.reload()
		self.assertEqual(
			[(d.ordination_track, d.status) for d in self.pe.ordination_tracks],
			[(self.track.name, "Dropped"), (other.name, "Active")],
		)
		rows = self.rows()
		self.assertEqual(
			[(r.grad_requirement_item, r.ordination_track) for r in rows], [(self.interview.name, other.name)]
		)


class TestProgress(OrdinationCase):
	def complete(self):
		_pass(self.pe, self.course)
		self.pe.reload()
		for r in self.pe.graduation_requirements:
			if r.ordination_track:
				r.status = "Fulfilled"
		self.pe.save()
		self.pe.reload()

	def test_completed_is_derived(self):
		self.declare()
		progress = ordination.track_progress(self.pe, self.track.name)
		self.assertEqual((progress.courses_met, progress.steps_met, progress.complete), (0, 0, False))
		self.complete()
		self.assertEqual(self.pe.ordination_tracks[0].status, "Completed")
		# Marking Completed by hand doesn't stick while anything is unmet.
		self.pe.graduation_requirements[0].status = "Not Started"
		self.pe.save()
		self.pe.reload()
		self.assertEqual(self.pe.ordination_tracks[0].status, "Active")

	def test_a_passed_course_completes_through_the_candidacy_refresh(self):
		self.declare()
		for r in self.pe.graduation_requirements:
			if r.ordination_track:
				r.status = "Fulfilled"
		self.pe.save()
		_pass(self.pe, self.course)
		ordination.refresh_statuses_for(self.pe.name)
		self.assertEqual(
			frappe.db.get_value(ordination.DECLARATION, {"parent": self.pe.name}, "status"), "Completed"
		)

	def test_audit_has_a_section_that_does_not_block(self):
		self.declare()
		audit = _program_audit(self.pe.name)
		section = next(s for s in audit["extra_sections"] if self.track.track_name in s["title"])
		self.assertEqual(len(section["items"]), 3)
		self.assertFalse(section["blocking"])
		self.assertFalse(any(self.track.track_name in line for line in audit["blocking"]))
		self.assertEqual(ordination.completion_check(frappe._dict(name=self.pe.name), None), [])

	def test_report_lists_the_track_with_progress(self):
		self.declare()
		_pass(self.pe, self.course)
		data = run_report({"ordination_track": self.track.name})[1]
		self.assertEqual(len(data), 1)
		self.assertEqual(data[0]["program_enrollment"], self.pe.name)
		self.assertEqual(data[0]["courses"], "1 of 1")
		self.assertEqual(data[0]["steps"], "0 of 2")
		by_denomination = run_report({"denomination": self.track.denomination})[1]
		self.assertEqual([r["program_enrollment"] for r in by_denomination], [self.pe.name])


class TestBlocking(OrdinationCase):
	def test_a_blocking_track_holds_up_graduation(self):
		self.track.blocks_graduation = 1
		self.track.save()
		ordination.resync_track(self.track.name)
		self.declare()
		self.assertTrue(all(r.mandatory and r.blocks_graduation_request for r in self.rows()))
		self.assertTrue(_has_pending_blocker(self.pe.name))
		unmet = ordination.completion_check(frappe._dict(name=self.pe.name), None)
		self.assertEqual(len(unmet), 1)
		self.assertIn(self.course, unmet[0])
		audit = _program_audit(self.pe.name)
		self.assertTrue(any(self.track.track_name in line for line in audit["blocking"]))

	def test_turning_blocking_on_reaches_existing_enrollments(self):
		self.declare()
		self.track.blocks_graduation = 1
		self.track.save()
		ordination.resync_track(self.track.name)
		self.pe.reload()
		self.assertTrue(all(r.mandatory for r in self.rows()))

	def test_a_new_step_reaches_existing_enrollments(self):
		self.declare()
		extra = _item()
		self.track.append("steps", {"grad_requirement_item": extra.name})
		self.track.save()
		ordination.resync_track(self.track.name)
		self.pe.reload()
		self.assertIn(extra.name, [r.grad_requirement_item for r in self.rows()])


class TestCatalogMove(OrdinationCase):
	def test_resnapshot_keeps_ordination_rows(self):
		from seminary.seminary.graduation import resnapshot

		self.declare()
		before = sorted((r.grad_requirement_item, r.slot_index) for r in self.rows())
		resnapshot(self.pe.name)
		self.pe.reload()
		self.assertEqual(sorted((r.grad_requirement_item, r.slot_index) for r in self.rows()), before)
