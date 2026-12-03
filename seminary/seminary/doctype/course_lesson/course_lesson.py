# Copyright (c) 2021, FOSS United and contributors
# For license information, please see license.txt

import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils.telemetry import capture

from seminary.seminary.utils import get_course_progress

from ...md import find_macros


class CourseLesson(Document):
	def sanitize_editor_content(self):
		"""Clean the EditorJS blocks before anything else looks at them (p008 F4).

		Frappe's own save-time sanitiser returns JSON unchanged, so without this
		nothing on the server ever looks inside a lesson, and the lesson view
		renders several block types as HTML. Repairs and says so; never blocks
		the save -- see seminary.seminary.editorjs_safety."""
		from seminary.seminary.editorjs_safety import sanitize_content

		notes = []
		for fieldname in ("content", "instructor_content"):
			cleaned, found = sanitize_content(self.get(fieldname))
			if found:
				self.set(fieldname, cleaned)
				notes.extend(found)
		if notes:
			frappe.msgprint(
				"<br>".join(frappe.utils.escape_html(n) for n in notes),
				title=frappe._("Some lesson content was cleaned on save"),
				indicator="orange",
			)

	def validate(self):
		from seminary.seminary import cbe_reflection

		# A reflection lesson keeps its block and its flag (ADR 079 decision 3).
		cbe_reflection.assert_not_unflagged(self)
		cbe_reflection.assert_block_kept(self)
		self.sanitize_editor_content()
		self.validate_captions()
		# self.check_and_create_folder()
		self.validate_quiz_id()
		self.validate_lti()
		self.updates_lessons()

	def validate_lti(self):
		"""An LTI lesson (decisions/110 §3): a resource link id of our own, a
		launch URL that is https, and a grade mapping inside its own section."""
		if not self.lti_tool:
			self.lti_assessment_criteria = None
			return
		if not self.lti_resource_link_id:
			self.lti_resource_link_id = frappe.generate_hash(length=20)
		from seminary.lti.keys import require_https
		from seminary.seminary.doctype.lti_tool.lti_tool import parse_custom

		if self.lti_url:
			self.lti_url = self.lti_url.strip()
			require_https(self.lti_url, _("Launch URL"))
		parse_custom(self.lti_custom)
		if self.lti_score_maximum is not None and self.lti_score_maximum <= 0:
			self.lti_score_maximum = 100
		if self.lti_assessment_criteria:
			course = frappe.db.get_value("Course Schedule Chapter", self.chapter, "coursesc")
			parent = frappe.db.get_value(
				"Scheduled Course Assess Criteria", self.lti_assessment_criteria, "parent"
			)
			if not course or parent != course:
				frappe.throw(_("That criterion belongs to a different section."), frappe.PermissionError)

	def validate_captions(self):
		"""Each caption row is a WebVTT file (102 §6): the player hands it to a
		<track>, which reads nothing else. A file changed in this save is opened
		and must start with the WEBVTT signature."""
		before = self.get_doc_before_save()
		saved = {row.name: row.caption_file for row in (before.get("captions") if before else [])}
		for row in self.get("captions") or []:
			url = (row.caption_file or "").strip()
			if not url:
				continue
			if not is_vtt_name(caption_file_name(url)):
				frappe.throw(
					_("Captions row {0}: {1} is not a WebVTT file. Upload a .vtt file.").format(
						row.idx, caption_file_name(url) or url
					),
					title=_("Captions"),
				)
			if saved.get(row.name) != url and not has_vtt_signature(url):
				frappe.throw(
					_(
						"Captions row {0}: {1} does not start with WEBVTT, so players can't read it. "
						"Export the captions as WebVTT and upload them again."
					).format(row.idx, caption_file_name(url)),
					title=_("Captions"),
				)

	def validate_quiz_id(self):
		if self.quiz_id and not frappe.db.exists("Quiz", self.quiz_id):
			frappe.throw(_("Invalid Quiz ID"))

	def updates_lessons(self):
		if self.is_new():
			lesson_count = frappe.db.count("Course Lesson", filters={"course_sc": self.course_sc}) + 1
		else:
			lesson_count = frappe.db.count("Course Lesson", filters={"course_sc": self.course_sc})
		frappe.db.set_value("Course Schedule", self.course_sc, "lessons", lesson_count)

	def on_trash(self):
		from seminary.seminary import cbe_reflection

		cbe_reflection.assert_lesson_deletable(self.name)

	def on_update(self):
		dynamic_documents = ["Exam", "Quiz", "Assignment", "Discussion"]
		for section in dynamic_documents:
			self.update_lesson_assessments(section)
		# An activity placed in (or moved out of) a lesson takes its chapter's
		# competency. A move between chapters is left to update_lesson_index,
		# which refiles and tells the instructor what changed (ADR 079 §8).
		if self.has_value_changed("content"):
			from seminary.seminary.doctype.course_schedule.course_schedule import (
				refile_chapter_competencies,
			)

			refile_chapter_competencies(self.course_sc)

	def update_lesson_assessments(self, section):
		"""
		Updates the lesson's assessment criteria fields (quiz, assignment, exam, discussion)
		by linking them to the corresponding Scheduled Course Assess Criteria.
		"""
		if not frappe.db.exists("Course Lesson", self.name):
			return

		# Field mapping for clearing stale links
		lesson_field_map = {
			"Exam": ("exam", "assessment_criteria_exam"),
			"Quiz": ("quiz_id", "assessment_criteria_quiz"),
			"Assignment": ("assignment_id", "assessment_criteria_assignment"),
			"Discussion": ("discussion_id", "assessment_criteria_discussion"),
		}

		# Parse lesson.content as JSON
		documents = []
		if self.content:
			content = json.loads(self.content)
			for block in content.get("blocks", []):
				block_type = block.get("type")
				block_data = block.get("data", {})

				if section == "Discussion":
					if block_type in {"discussion", "discussionActivity"}:
						documents.append(block_data.get("discussion") or block_data.get("discussionID"))
				elif block_type == section.lower():  # Match section type (e.g., "quiz", "assignment", "exam")
					documents.append(block_data.get(section.lower()))

		# SCAC's `lesson` field is now computed on read in
		# `seminary.seminary.utils.get_assessments`, so we do not write to it
		# here. We still maintain the lesson-side denormalization
		# (`assignment_id`, `assessment_criteria_*`, etc.) because
		# `get_lesson_due_date` and other read paths use it.
		activity_field, criteria_field = lesson_field_map[section]
		if not documents:
			frappe.db.set_value("Course Lesson", self.name, activity_field, None)
			frappe.db.set_value("Course Lesson", self.name, criteria_field, None)
			return

		scac_activity_field = {
			"Exam": "exam",
			"Quiz": "quiz",
			"Assignment": "assignment",
			"Discussion": "discussion",
		}[section]

		for name in documents:
			if not name:
				continue
			frappe.db.set_value("Course Lesson", self.name, activity_field, name)
			scheduled_criteria = frappe.db.get_value(
				"Scheduled Course Assess Criteria",
				{scac_activity_field: name, "parent": self.course_sc},
				"name",
			)
			frappe.db.set_value("Course Lesson", self.name, criteria_field, scheduled_criteria)

	# def update_orphan_documents(self, doctype, documents):
	# 	"""Updates the documents that were previously part of this lesson,
	# 	but not any more.
	# 	"""
	# 	linked_documents = {
	# 		row["name"] for row in frappe.get_all(doctype, {"lesson": self.name})
	# 	}
	# 	active_documents = set(documents)
	# 	orphan_documents = linked_documents - active_documents
	# 	for name in orphan_documents:
	# 		ex = frappe.get_doc(doctype, name)
	# 		ex.lesson = None
	# 		ex.course = None
	# 		ex.index_ = 0
	# 		ex.save(ignore_permissions=True)

	def check_and_create_folder(self):
		args = {
			"doctype": "File",
			"is_folder": True,
			"file_name": f"{self.name} {self.course}",
		}
		if not frappe.db.exists(args):
			folder = frappe.get_doc(args)
			folder.save(ignore_permissions=True)

	# def get_exercises(self):
	# 	if not self.body:
	# 		return []

	# 	macros = find_macros(self.body)
	# 	exercises = [value for name, value in macros if name == "Exercise"]
	# 	return [frappe.get_doc("LMS Exercise", name) for name in exercises]


def caption_file_name(url):
	"""The file name behind an Attach value: the File row's, else the URL's last part."""
	from seminary.storage.backend import normalize_file_url

	name = frappe.db.get_value("File", {"file_url": normalize_file_url(url)}, "file_name")
	return name or url.split("?", 1)[0].rstrip("/").rsplit("/", 1)[-1]


def is_vtt_name(name):
	return (name or "").lower().endswith(".vtt")


def has_vtt_signature(url):
	"""True when the file starts with WEBVTT (after an optional byte-order mark).
	A URL with no File row on this site can't be opened here and isn't judged."""
	from seminary.storage.backend import normalize_file_url

	file_name = frappe.db.get_value("File", {"file_url": normalize_file_url(url)}, "name")
	if not file_name:
		return True
	try:
		content = frappe.get_doc("File", file_name).get_content()
	except Exception:
		frappe.clear_last_message()
		return True
	if isinstance(content, bytes):
		content = content.decode("utf-8", errors="replace")
	return content.lstrip("\ufeff").startswith("WEBVTT")


def lesson_captions(lesson):
	"""The caption tracks and transcript the player needs for a lesson (102 §6)."""
	rows = frappe.get_all(
		"Course Lesson Caption",
		filters={"parent": lesson, "parenttype": "Course Lesson", "parentfield": "captions"},
		fields=["language", "label", "caption_file", "status", "translated"],
		order_by="idx asc",
	)
	if not rows:
		return []
	from seminary.language import native_choices
	from seminary.seminary.captions import draft_label

	names = dict(native_choices([r.language for r in rows]))
	return [
		{
			"language": r.language,
			# A draft is shown, labelled machine-generated or machine-translated (p029 §7, p033).
			"label": draft_label(r.label or names.get(r.language) or r.language, r.status, r.translated),
			"file": r.caption_file,
			"status": r.status or "Reviewed",
		}
		for r in rows
		if r.caption_file
	]


@frappe.whitelist(methods=["POST"])
def save_progress(lesson: str, chapter: str | None, course: str):
	membership = frappe.db.exists(
		"Scheduled Course Roster",
		{"course_sc": course, "stuemail_rc": frappe.session.user},
	)
	if not membership:
		return 0

	# A locked chapter's lessons cannot be completed: completing one is what
	# opens the next chapter (decisions/107).
	from seminary.seminary import content_release

	# The lesson's own chapter, not the one the caller names.
	if content_release.chapter_locked(course, frappe.db.get_value("Course Lesson", lesson, "chapter")):
		return 0

	frappe.db.set_value("Scheduled Course Roster", membership, "current_lesson", lesson)
	already_completed = frappe.db.exists(
		"Course Schedule Progress", {"lesson": lesson, "member": frappe.session.user}
	)

	quiz_completed = get_quiz_progress(lesson)
	assignment_completed = get_assignment_progress(lesson)
	discussion_completed = get_discussion_progress(lesson)
	# when uncomment, add (and quiz_completed and assignment_completed and discussion_completed) to the if condition below

	# A reflection lesson is complete when its reflection is submitted, not
	# when it has been open for thirty seconds (ADR 079 decision 4).
	from seminary.seminary import cbe_reflection

	student = frappe.db.get_value("Scheduled Course Roster", membership, "student")
	reflection_done = cbe_reflection.lesson_done(lesson, student)

	if (
		not already_completed
		and quiz_completed
		and assignment_completed
		and discussion_completed
		and reflection_done is not False
	):
		frappe.get_doc(
			{
				"doctype": "Course Schedule Progress",
				"lesson": lesson,
				"chapter": chapter,
				"course": course,
				"status": "Complete",
				"member": frappe.session.user,
			}
		).save(ignore_permissions=True)

	progress = get_course_progress(course)
	# capture_progress_for_analytics(progress, course)

	# One derived field on the caller's OWN roster row. The row was looked up by
	# `stuemail_rc = frappe.session.user` above, and `progress` is counted from
	# Course Schedule Progress here -- the caller supplies neither.
	#
	# This used to be a full `enrollment.save()`, which a Student cannot do:
	# p007 F1 took Student write off Scheduled Course Roster, so reading any
	# lesson raised PermissionError and no student's progress had been recorded
	# since (found on the p008 browser pass). `db_set` writes the single field
	# and runs `on_change` for the badge -- which is why the doc is loaded at
	# all -- without opening the rest of the row (grade, active, program) to a
	# writer that must not have it. `ignore_permissions=True` on the save would
	# have done exactly that.
	enrollment = frappe.get_doc("Scheduled Course Roster", membership)
	enrollment.db_set("progress", progress)

	return progress


# def capture_progress_for_analytics(progress, course):
# 	if progress in [25, 50, 75, 100]:
# 		capture("course_progress", "lms", properties={"course": course, "progress": progress})


def get_quiz_progress(lesson):
	lesson_details = frappe.db.get_value("Course Lesson", lesson, ["body", "content"], as_dict=1)
	quizzes = []

	if lesson_details.content:
		content = json.loads(lesson_details.content)

		for block in content.get("blocks"):
			if block.get("type") == "quiz":
				quizzes.append(block.get("data").get("quiz"))

	elif lesson_details.body:
		macros = find_macros(lesson_details.body)
		quizzes = [value for name, value in macros if name == "Quiz"]

	for quiz in quizzes:
		passing_percentage = frappe.db.get_value("Quiz", quiz, "passing_percentage")
		if not frappe.db.exists(
			"Quiz Submission",
			{
				"quiz": quiz,
				"member": frappe.session.user,
				"percentage": [">=", passing_percentage],
			},
		):
			return False
	return True


def get_assignment_progress(lesson):
	lesson_details = frappe.db.get_value("Course Lesson", lesson, ["body", "content"], as_dict=1)
	assignments = []

	if lesson_details.content:
		content = json.loads(lesson_details.content)

		for block in content.get("blocks"):
			if block.get("type") == "assignment":
				assignments.append(block.get("data").get("assignment"))

	elif lesson_details.body:
		macros = find_macros(lesson_details.body)
		assignments = [value for name, value in macros if name == "Assignment"]

	for assignment in assignments:
		if not frappe.db.exists(
			"Assignment Submission",
			{"assignment": assignment, "member": frappe.session.user},
		):
			return False
		else:
			assignment_doc = frappe.get_doc(
				"Assignment Submission",
				{"assignment": assignment, "member": frappe.session.user},
			)
			assignment_doc.lesson = lesson
			assignment_doc.course_schedule = frappe.db.get_value("Course Lesson", lesson, "course_sc")
			assignment_doc.save(ignore_permissions=True)
	return True


def get_discussion_progress(lesson):
	from seminary.seminary.utils import _discussion_meets_participation

	lesson_details = frappe.db.get_value("Course Lesson", lesson, ["body", "content", "course_sc"], as_dict=1)
	discussions = []

	if lesson_details.content:
		content = json.loads(lesson_details.content)

		for block in content.get("blocks", []):
			block_type = block.get("type")
			block_data = block.get("data", {})

			if block_type == "discussion":
				discussion_id = block_data.get("discussion")
			elif block_type == "discussionActivity":
				discussion_id = block_data.get("discussionID") or block_data.get("discussion")
			else:
				discussion_id = None

			if discussion_id:
				discussions.append(discussion_id)

	elif lesson_details.body:
		macros = find_macros(lesson_details.body)
		discussions = [value for name, value in macros if name == "Discussion"]

	for discussion in discussions:
		if not _discussion_meets_participation(frappe.session.user, discussion, lesson_details.course_sc):
			return False
	return True


@frappe.whitelist()
def get_lesson_info(chapter):
	return frappe.db.get_value("Course Schedule Chapter", chapter, "course")
