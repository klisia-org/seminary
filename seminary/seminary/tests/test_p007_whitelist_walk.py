# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# See license.txt
"""p007 §2.10 / p008a G6: every whitelisted function **in the app** is
classified, and the classification is enforced.

p005a A06-3: this walk used to name nine modules holding 148 of the app's ~460
whitelisted functions, so its guarantee did not reach 312 endpoints — and every
finding in p005a §4.1/§4.2 but one lived in that blind spot. The walk now
discovers every module under ``seminary.`` and requires each endpoint to be
classified.

Endpoints not yet triaged sit in ``PENDING_CLASSIFICATION`` with
``MAX_PENDING`` as a ratchet: the count may only go down, so the debt is
explicit, enforced, and cannot grow. A NEW endpoint is never pending — it has to
be classified before the branch is green, which is the property that matters.

* ``STAFF_ONLY``: a Student receives ``PermissionError``; a user holding the
  school roles is not stopped by the gate (any other exception is a missing
  fixture).
* ``STUDENT_ALLOWED``: a student may call it; those that take a target are
  checked in ``test_p007_docperms`` / the potestas matrix, not here.
* ``GUEST_ALLOWED``: reachable without a session.

A whitelisted function that appears in none of the lists fails the suite, so a
new endpoint has to be classified before the branch is green.
"""

import inspect

import frappe
from frappe.tests import IntegrationTestCase

from seminary.seminary.tests.identity_cleanup import IdentityCleanup
from seminary.seminary.tests.test_p006_api import _make_user

# Modules whose endpoints have been triaged. Everything discovered outside these
# is allowed to sit in PENDING_CLASSIFICATION until its module is reviewed.
REVIEWED_MODULES = (
	"seminary.seminary.api",
	"seminary.seminary.utils",
	"seminary.seminary.doctype.quiz.quiz",
	"seminary.seminary.doctype.exam_submission.exam_submission",
	"seminary.seminary.doctype.assignment_submission.assignment_submission",
	"seminary.seminary.doctype.withdrawal_request.withdrawal_request",
	"seminary.seminary.student_standing",
	"seminary.seminary.doctype.student_attendance_tool.student_attendance_tool",
	"seminary.seminary.doctype.culminating_project.culminating_project",
	"seminary.seminary.disciplinary",
	# --- p008a G6: triaged endpoint by endpoint against the probe in
	# scripts/p008a_validation/probe_pending.py
	"seminary.alumni.api",
	"seminary.api.folder_upload",
	"seminary.demo",
	"seminary.partner.api",
	"seminary.partner.doctype.internship_application.internship_application",
	"seminary.partner.internship_api",
	"seminary.partner.internship_portal",
	"seminary.partner.portal",
	"seminary.partner.queries",
	"seminary.seminary.address_verification",
	"seminary.seminary.attendance",
	"seminary.seminary.calendar",
	"seminary.seminary.cbe",
	"seminary.seminary.cbe_api",
	"seminary.seminary.cbe_overview",
	"seminary.seminary.chapel",
	"seminary.seminary.comms",
	"seminary.seminary.course_checkin",
	"seminary.seminary.course_students",
	"seminary.seminary.course_pack.export",
	"seminary.seminary.course_pack.import_",
	"seminary.seminary.dashboard_chart_source.students_per_current_courses.students_per_current_courses",
	"seminary.seminary.discipleship.api",
	"seminary.seminary.discipleship.feed_api",
	"seminary.seminary.discipleship.meetings",
	"seminary.seminary.discipleship.moderation",
	"seminary.seminary.discipleship.planner",
	"seminary.seminary.discipleship.reading_plan_pack",
	"seminary.seminary.discipleship.reading_plans",
	"seminary.seminary.requirements",
	"seminary.seminary.application_form",
	"seminary.seminary.admissions",
	"seminary.seminary.discipleship.scripture",
	"seminary.seminary.oral",
	"seminary.seminary.oral_exams",
	"seminary.seminary.oral_activities",
	"seminary.seminary.feedback_activities",
	"seminary.seminary.oral_defense",
	"seminary.seminary.doctype.academic_term.academic_term",
	"seminary.seminary.doctype.course.course",
	"seminary.seminary.doctype.course_competency.course_competency",
	"seminary.seminary.doctype.course_folder.course_folder",
	"seminary.seminary.doctype.course_lesson.course_lesson",
	"seminary.seminary.doctype.partner_seminary_course_equivalence.partner_seminary_course_equivalence",
	"seminary.seminary.doctype.program.program",
	"seminary.seminary.doctype.question.question",
	"seminary.seminary.doctype.recommendation_letter.recommendation_letter",
	"seminary.seminary.doctype.seminary_help_entry.seminary_help_entry",
	"seminary.seminary.doctype.seminary_lesson_note.seminary_lesson_note",
	"seminary.seminary.doctype.seminary_settings.seminary_settings",
	"seminary.seminary.doctype.term_admission.term_admission",
	"seminary.seminary.discussion_threads",
	"seminary.seminary.events",
	"seminary.seminary.faculty",
	"seminary.seminary.graduation",
	"seminary.seminary.instructor_load",
	"seminary.seminary.integrations.bible",
	"seminary.seminary.integrations.geocoding",
	"seminary.seminary.integrations.pexels",
	"seminary.seminary.lesson_media",
	"seminary.seminary.leveling",
	"seminary.seminary.program_status",
	"seminary.seminary.scholarship",
	"seminary.seminary.telegram_adapter",
	"seminary.seminary.telemetry",
	"seminary.seminary.web_form.student_applicant.student_applicant",
	"seminary.seminary.withdrawal",
	"seminary.seminary.caption_files",
	"seminary.seminary.references",
	"seminary.seminary.video_stream",
	"seminary.storage.api",
	"seminary.storage.direct",
	"seminary.workspace_i18n",
	"seminary.workspace_save_fix",
	# privatedocs p030 §2-§5: directory information, releases, disclosures, record requests.
	"seminary.privacy",
)

GUEST_ALLOWED = {
	"seminary.seminary.api.get_translations",
	"seminary.seminary.api.get_user_info",
	"seminary.seminary.api.get_school_abbr_logo",
	"seminary.seminary.api.get_application_payment_url",
	"seminary.seminary.api.get_default_phone_country",
	"seminary.seminary.api.active_term",
	# --- found by the widened walk (p008a G6); each verified in p005a §4.2 A06-6
	# token-gated (secrets.token_hex(32), compare_digest since p008a G3b); the token is the whole control
	"seminary.seminary.calendar.course_ics",
	# decisions/101 §4.6: the same guard per cohort -- a token from
	# secrets.token_urlsafe(24) under compare_digest, @rate_limit 120/3600s
	"seminary.seminary.discipleship.meetings.cohort_ics",
	# inbound provider callback, shared secret under compare_digest
	"seminary.seminary.comms.webhook",
	# @rate_limit 60/60s ip_based; billable upstream
	"seminary.seminary.integrations.geocoding.suggest_addresses",
	# @rate_limit 30/60s ip_based; billable upstream
	"seminary.seminary.integrations.geocoding.resolve_address",
	# recommendation-letter token + 90-day expiry
	"seminary.seminary.recommender.get_request",
	# same token; p005a A06-6: no rate limit, creates File docs -- Phase 3
	"seminary.seminary.recommender.upload_attachment",
	# same token; only accepts an attachment upload_attachment made for that letter
	"seminary.seminary.recommender.submit_letter",
	# p031: HMAC-signed Person + 90-day expiry under compare_digest; consent only,
	# never addresses; @rate_limit ip_based
	"seminary.seminary.preference_link.get_link_preferences",
	"seminary.seminary.preference_link.update_link_preferences",
	# p031: emails a link only to the primary email on file and answers the same
	# either way; @rate_limit 10/3600s per IP and 3/3600s per address
	"seminary.seminary.preference_link.request_link",
	# p038: what a public form renders for its spam checks -- a hidden field's name, a signed time,
	# a captcha's public site key; nothing about records. @rate_limit 60/60s ip_based
	"seminary.public_forms.get_guard",
	# @rate_limit 60/60s ip_based; static rules, says nothing about records on file
	"seminary.seminary.tax_ids.get_tax_id_rule",
	# @rate_limit 30/60s ip_based; format check only
	"seminary.seminary.tax_ids.check_tax_id",
	# @rate_limit 300/3600s ip_based; the document types a program's public form
	# asks for -- configuration, nothing about any person (decisions/091 §10)
	"seminary.seminary.requirements.application_documents",
	# @rate_limit 300/3600s ip_based; a program's application questions and the
	# text of the agreements its form asks to sign -- configuration (decisions/111)
	"seminary.seminary.application_form.application_questions",
	"seminary.seminary.requirements.application_agreements",
	# @rate_limit 300/3600s ip_based; whether a program charges an application fee,
	# takes waiver requests, and its open discount window -- configuration (decisions/113)
	"seminary.seminary.application_fee.form_options",
	# @rate_limit 60/3600s ip_based; answers only a token signed by the app that sent the
	# applicant the link (hmac under compare_digest), with APPLICANT_PREFILL_FIELDS only
	"seminary.seminary.api.applicant_prefill",
	# @rate_limit 5/3600s ip_based; only creates registrar ToDos from what was typed, and
	# answers the same whoever asks, so it says nothing about records on file (decisions/118 §1)
	"seminary.seminary.returning.request_access",
	# resolves through a readable File row; content-hash keys are not enumerable (p004)
	"seminary.storage.api.download_file",
	# @rate_limit 30/3600s ip_based; the emailed random key under compare_digest is the
	# authorization, and it expires (decisions/119 §5)
	"seminary.seminary.transcripts.download",
	# decisions/124 §3: the referee's emailed token under lookup(), @rate_limit 20/3600s
	# keyed on the token, so guessing tokens buys nothing
	"seminary.seminary.references.submit",
	"seminary.seminary.references.decline",
	# decisions/124 §6: the application's access key under compare_digest, @rate_limit
	# 20/3600s ip_based, and only while the application is still asking for references
	"seminary.seminary.references.change_referee",
	# decisions/128 §4: the feedback contact's emailed token under lookup(),
	# @rate_limit 20/3600s keyed on the token, and only until the close date.
	"seminary.seminary.feedback_activities.submit",
	"seminary.seminary.feedback_activities.decline",
}

STUDENT_ALLOWED = {
	# Whether the Fees page may show Pay buttons: a yes or no, about the site, not a person.
	"seminary.seminary.api.get_online_payments_ready",
	# decisions/101a: refuse Guest, and with a lesson check that the viewer may watch it
	"seminary.seminary.video_stream.play",
	"seminary.seminary.video_stream.download",
	# privatedocs p029 §6: each checks read permission on the submission or assignment.
	"seminary.seminary.video_submissions.video_limits",
	"seminary.seminary.video_submissions.video_of",
	# privatedocs p028: slots other apps fill. Each reads the section's content rule
	# (or the quiz's read permission) before asking any hook; empty with no app.
	"seminary.seminary.extensions.course_tabs",
	"seminary.seminary.extensions.lesson_panels",
	"seminary.seminary.extensions.question_panels",
	"seminary.seminary.extensions.enrollment_notice",
	# privatedocs p030: the caller's own directory items, releases, disclosures and
	# record requests, resolved from the session's Student and never from an
	# argument; anyone else gets empty lists or a refusal. record_choices lists only
	# the caller's own records of the kind asked for. Covered by test_p030_records.
	"seminary.privacy.my_directory_items",
	"seminary.privacy.set_my_directory_item",
	"seminary.privacy.my_records",
	"seminary.privacy.record_choices",
	"seminary.privacy.open_record_request",
	# decisions/119: the caller's own Incompletes and transcript requests, resolved
	# from the session's Student; anyone else gets an empty answer or a refusal.
	"seminary.seminary.incompletes.my_incompletes",
	# p007 §8.1: the caller's own enrolled, unpublished sections; nothing else.
	"seminary.seminary.utils.get_unopened_courses",
	"seminary.seminary.transcripts.my_requests",
	"seminary.seminary.transcripts.new_request",
	# decisions/118 §1: the caller's own Person, nothing else; Guest gets {}
	"seminary.seminary.returning.signed_in_prefill",
	# decisions/100d-a §9: the caller's own time zone, read and set on their
	# own User only; nothing about anyone else.
	"seminary.seminary.time_zones.report",
	"seminary.seminary.time_zones.set_my_time_zone",
	"seminary.seminary.time_zones.my_time_zone",
	# decisions/093: whether the public website is on -- one site-wide flag the
	# Website Branding form reads to hide options; nothing about any person.
	"seminary.seminary.doctype.website_branding.website_branding.public_website_enabled",
	# Oral recordings (decisions/100). start_recording asks the record's own
	# resolver whether this user may record it now (an unregistered doctype is
	# refused); the other three act only on a recording the caller opened and
	# that is still open. Covered by test_adr100_oral_core.
	"seminary.seminary.oral.start_recording",
	"seminary.seminary.oral.upload_chunk",
	"seminary.seminary.oral.received_chunks",
	"seminary.seminary.oral.finish_recording",
	# get_recording reads through Oral Recording's own has_permission (the
	# students on it, the section's staff), one message for missing and
	# refused; my_oral_state answers only the submission's owner (100a).
	"seminary.seminary.oral.get_recording",
	"seminary.seminary.oral_exams.my_oral_state",
	# Oral activities (decisions/100b). upload_recording asks the same resolver
	# as start_recording, and the activity must allow uploads; link_speaker
	# reads through the recording's has_permission and the record's labelling
	# rule; my_state and submit act only for the student on the roster or on
	# the recording. Covered by test_adr100b_oral_activities.
	"seminary.seminary.oral.upload_recording",
	"seminary.seminary.oral.link_speaker",
	"seminary.seminary.oral_activities.my_state",
	"seminary.seminary.oral_activities.submit",
	"seminary.seminary.oral_activities.gradeable",
	# Feedback from others (decisions/128 §3): the session student on the
	# section's roster, and only on their own submission and requests. Never a
	# contact's answers. Covered by test_adr128_feedback_activities.
	"seminary.seminary.feedback_activities.my_state",
	"seminary.seminary.feedback_activities.send",
	"seminary.seminary.feedback_activities.add_contact",
	"seminary.seminary.feedback_activities.change_contact",
	"seminary.seminary.feedback_activities.gradeable",
	# Oral defense (decisions/100c): the student's own submission only, by
	# member; a question is revealed only when asked. Covered by
	# test_adr100c_oral_defense.
	"seminary.seminary.oral_defense.my_defense",
	"seminary.seminary.oral_defense.start",
	"seminary.seminary.oral_defense.next_question",
	"seminary.seminary.oral_defense.answer_in_writing",
	# SCORM (p009). All five are the student's own player talking about the
	# student's own launch. `launch` runs `require_enrolled` on the section --
	# the same gate every other course read uses -- and the other four take a
	# launch token that is bound to `(user, package, chapter)` and is checked
	# against `frappe.session.user` before anything is read or written, so a
	# caller cannot name someone else's attempt with them.
	"seminary.scorm.launch.launch",
	"seminary.scorm.launch.heartbeat",
	"seminary.scorm.launch.end",
	"seminary.scorm.runtime.commit",
	"seminary.scorm.runtime.state",
	# LTI (decisions/110). Both run `require_content_reader` on the lesson's
	# section; `start` then needs a launch role there (a student on the active
	# roster, or the section's staff) and an open chapter, and mints a hint for
	# the session user only. Covered by test_lti.
	"seminary.lti.launch.start",
	"seminary.lti.launch.lesson_launch_info",
	# lesson discussions: whoever reads the lesson posts; own-reply rules inside
	"seminary.seminary.api.reply_to_discussion_submission",
	# decisions/097: the caller's own read state, after require_enrolled
	"seminary.seminary.discussion_threads.mark_discussion_seen",
	"seminary.seminary.utils.create_discussion_topic",
	"seminary.seminary.utils.add_discussion_reply",
	"seminary.seminary.utils.edit_discussion_reply",
	"seminary.seminary.utils.delete_discussion_reply",
	# api.py — session-scoped, no target, or scoped by p007 §2.5
	"seminary.seminary.api.get_student_group",
	"seminary.seminary.api.get_student_groups_simple",
	"seminary.seminary.api.get_discussion_submissions",
	"seminary.seminary.api.get_user_discussion_submission",
	"seminary.seminary.api.get_user_discussion_replies",
	"seminary.seminary.api.add_grading_comment",
	"seminary.seminary.api.get_grading_comments",
	"seminary.seminary.api.get_discussion_dashboard",
	"seminary.seminary.api.get_enabled_languages",
	"seminary.seminary.api.set_user_language",
	"seminary.seminary.api.get_file_info",
	"seminary.seminary.api.get_instructor_info",
	"seminary.seminary.api.save_student_profile",
	"seminary.seminary.api.save_instructor_profile",
	"seminary.seminary.api.get_student_programs",
	"seminary.seminary.api.course_enroll",
	"seminary.seminary.api.get_student_enrollments_for_term",
	"seminary.seminary.api.cancel_draft_enrollment",
	"seminary.seminary.api.cancel_unpaid_enrollment",
	"seminary.seminary.api.get_program_audit",
	"seminary.seminary.api.create_graduation_request",
	"seminary.seminary.api.get_pe_unpaid_invoices",
	"seminary.seminary.api.get_available_courses_categorized",
	"seminary.seminary.api.get_student_invoices",
	"seminary.seminary.api.courses_for_student",
	"seminary.seminary.api.get_pgmenrollments",
	"seminary.seminary.api.mark_lesson_progress",
	"seminary.seminary.api.get_student_info",
	"seminary.seminary.api.get_announcements",
	"seminary.seminary.api.GradeableDiscussion",
	"seminary.seminary.api.GradeableQuiz",
	"seminary.seminary.api.GradeableExam",
	"seminary.seminary.api.GradeableAssignment",
	"seminary.seminary.api.get_submission_comments",
	"seminary.seminary.api.update_submission_comment",
	"seminary.seminary.api.delete_submission_comment",
	"seminary.seminary.api.get_invoice_payment_url",
	"seminary.seminary.api.get_student_balance_payment_url",
	"seminary.seminary.api.get_student_partial_balance_payment_url",
	# utils.py
	"seminary.seminary.utils.get_courses_for_student",
	"seminary.seminary.utils.get_courses",
	"seminary.seminary.utils.get_instructors",
	"seminary.seminary.utils.get_instructor",
	"seminary.seminary.utils.get_course_outline",
	"seminary.seminary.utils.get_course_title",
	"seminary.seminary.utils.get_course_details",
	"seminary.seminary.utils.get_roster",
	"seminary.seminary.utils.get_lesson",
	"seminary.seminary.utils.get_question_details",
	"seminary.seminary.utils.get_all_questions_details",
	"seminary.seminary.utils.get_assessments",
	"seminary.seminary.utils.get_assessment_due_date",
	"seminary.seminary.utils.get_student_course_status",
	"seminary.seminary.utils.get_discussion_topics",
	"seminary.seminary.utils.get_discussion_replies",
	"seminary.seminary.utils.ensure_single_topic",
	"seminary.seminary.utils.get_missingassessments",
	# quiz.py (taking a quiz)
	"seminary.seminary.doctype.quiz.quiz.quiz_summary",
	"seminary.seminary.doctype.quiz.quiz.get_last_submission",
	"seminary.seminary.doctype.quiz.quiz.check_answer",
	# exam / assignment submission (own work)
	"seminary.seminary.doctype.exam_submission.exam_submission.save_exam_draft",
	"seminary.seminary.doctype.exam_submission.exam_submission.submit_exam",
	"seminary.seminary.doctype.exam_submission.exam_submission.get_exam_grading_comments",
	"seminary.seminary.doctype.exam_submission.exam_submission.add_exam_grading_comment",
	"seminary.seminary.doctype.assignment_submission.assignment_submission.upload_assignment",
	"seminary.seminary.doctype.assignment_submission.assignment_submission.get_assignment",
	# The session student's own dates, behind require_enrolled (decisions/082).
	"seminary.seminary.deadlines.get_my_dates",
	# The session student's own meetings and due dates; refuses a non-student (decisions/127).
	"seminary.seminary.student_schedule.get_my_schedule",
	# The rubric a student reads on an activity they can read, and their own
	# levels on their own graded submission (decisions/095).
	"seminary.seminary.rubrics.get_student_view",
	# decisions/120: behind require_enrolled and the session's own Student;
	# save_review also checks reviewer == caller.
	"seminary.seminary.peer_reviews.get_panel",
	"seminary.seminary.peer_reviews.join_group",
	"seminary.seminary.peer_reviews.leave_group",
	"seminary.seminary.peer_reviews.start_group",
	"seminary.seminary.peer_reviews.choose_topic",
	"seminary.seminary.peer_reviews.save_review",
	"seminary.seminary.peer_reviews.take_extra_review",
	"seminary.seminary.peer_reviews.save_ratings",
	"seminary.seminary.peer_reviews.my_todos",
}

STAFF_ONLY = {
	# decisions/127 §4: require_registrar.
	"seminary.seminary.advising.assign_advisors",
	# privatedocs p029 §8: instructors and school roles only.
	"seminary.seminary.captions.caption_requests",
	"seminary.seminary.captions.request_captions",
	# seminary 102c: the same editor gate (instructors, moderators, school roles), then
	# read permission on the caption File
	"seminary.seminary.caption_files.caption_cues",
	"seminary.seminary.caption_files.save_caption_cues",
	# the same editor gate, then write permission on the Course Lesson
	"seminary.seminary.caption_files.make_transcript",
	# decisions/124 §7: admissions.is_staff()
	"seminary.seminary.references.resend",
	"seminary.seminary.references.record_received",
	"seminary.seminary.references.waive",
	# decisions/120: require_grader, then the section's GRADE capability.
	"seminary.seminary.peer_reviews.get_manage",
	"seminary.seminary.peer_reviews.save_group",
	"seminary.seminary.peer_reviews.move_member",
	"seminary.seminary.peer_reviews.delete_group",
	"seminary.seminary.peer_reviews.make_groups",
	"seminary.seminary.peer_reviews.save_topics",
	"seminary.seminary.peer_reviews.assign_topic",
	"seminary.seminary.peer_reviews.draw_topics",
	"seminary.seminary.peer_reviews.set_windows",
	"seminary.seminary.peer_reviews.open_now",
	"seminary.seminary.peer_reviews.release_now",
	"seminary.seminary.peer_reviews.assign_review",
	"seminary.seminary.peer_reviews.remove_review",
	"seminary.seminary.peer_reviews.moderate_review",
	"seminary.seminary.peer_reviews.extend_for_group",
	"seminary.seminary.peer_reviews.get_grading",
	"seminary.seminary.peer_reviews.set_separate_grade",
	"seminary.seminary.peer_reviews.set_review_credit",
	# decisions/116 §5: the chapel roll, Chaplain or school staff.
	"seminary.seminary.chapel.get_roll",
	"seminary.seminary.chapel.save_roll",
	"seminary.seminary.chapel.search_contacts",
	# decisions/100 §5: require_grader.
	"seminary.seminary.oral.step_choices",
	# decisions/100b: require_grader, then the section's own staff.
	"seminary.seminary.oral_activities.section_summary",
	"seminary.seminary.oral_activities.get_submission",
	"seminary.seminary.oral_activities.save_grade",
	# privatedocs p034: Communication Trigger's read DocPerm (Seminary Manager,
	# Registrar, Program Chair); returns only the audience list, no records.
	"seminary.seminary.communication_triggers.audience_options",
	# decisions/128 §5-§7: require_grader; reads need the section's staff or the
	# student's evaluator, writes the section's GRADE capability.
	"seminary.seminary.feedback_activities.section_summary",
	"seminary.seminary.feedback_activities.get_submission",
	"seminary.seminary.feedback_activities.save_grade",
	"seminary.seminary.feedback_activities.save_debrief",
	"seminary.seminary.feedback_activities.extend_close",
	"seminary.seminary.feedback_activities.record_received",
	"seminary.seminary.feedback_activities.cancel_request",
	"seminary.seminary.feedback_activities.resend",
	"seminary.seminary.feedback_activities.feedback_questions",
	"seminary.seminary.feedback_activities.create_question",
	# decisions/100c: require_grader, then the submission's section staff.
	"seminary.seminary.oral_defense.get_defense",
	"seminary.seminary.oral_defense.save_question",
	"seminary.seminary.oral_defense.delete_question",
	"seminary.seminary.oral_defense.release",
	"seminary.seminary.school_meetings.provider_names",
	"seminary.seminary.oral_groups.cancel_meeting",
	"seminary.seminary.oral_groups.configure_state",
	"seminary.seminary.oral_groups.create_meetings",
	"seminary.seminary.oral_groups.move_meeting",
	"seminary.seminary.oral_groups.move_student",
	"seminary.seminary.oral_groups.propose_groups",
	"seminary.seminary.oral_groups.suggest",
	"seminary.seminary.oral_meetings.attendance_suggestions",
	"seminary.seminary.oral_meetings.cancel_capture",
	"seminary.seminary.oral_meetings.capture_options",
	"seminary.seminary.oral_meetings.confirm_capture",
	"seminary.seminary.oral_meetings.get_capture",
	"seminary.seminary.oral_meetings.list_captures",
	"seminary.seminary.oral_meetings.schedule_capture",
	"seminary.seminary.school_meetings.retry",
	# Setup progress (privatedocs p024): `can_open` refuses anyone outside the
	# group's roles (Registrar, Seminary Manager for "Seminary").
	"seminary.setup_progress.get_progress",
	# Rubrics (decisions/095): the editor needs write on the activity, grading
	# needs require_grader + require_course_staff, a rubric's content needs its
	# own read permission.
	"seminary.seminary.rubrics.copy_candidates",
	"seminary.seminary.rubrics.get_editor",
	"seminary.seminary.rubrics.get_grading",
	"seminary.seminary.rubrics.get_rubric",
	"seminary.seminary.rubrics.remove_rubric",
	"seminary.seminary.rubrics.save_rubric",
	"seminary.seminary.rubrics.save_scores",
	# Duplicate Persons (privatedocs p022): Possible Duplicate's read permission
	# first, then who may merge the pair.
	"seminary.seminary.duplicates.merge",
	"seminary.seminary.duplicates.merge_preview",
	"seminary.seminary.duplicates.not_the_same",
	"seminary.seminary.cbe_overview.get_cbe_overview",
	# The Students tab: the section's teaching staff only (privatedocs p015).
	"seminary.seminary.course_students.get_course_students",
	# --- SCORM (p009 S10/S11). The grade mapping is a write capability into a
	# section's gradebook, and the selftest reaches object storage and the
	# network, so both are staff. `_lesson_context` gates before it reports
	# anything about the lesson, which is why a Student gets PermissionError
	# here rather than "no such lesson".
	"seminary.scorm.grades.criteria_for_lesson",
	"seminary.scorm.grades.set_criteria",
	"seminary.scorm.selftest.run",
	# --- LTI (decisions/110). The grade mapping is the SCORM one's twin; the
	# tool list and content selection need *Edits course content* on the
	# section; rotating keys and starting a registration are site settings.
	"seminary.lti.grades.criteria_for_lesson",
	"seminary.lti.grades.set_criteria",
	"seminary.lti.launch.tools_for_lessons",
	"seminary.lti.launch.start_deep_link",
	"seminary.lti.keys.rotate",
	"seminary.lti.registration.start_registration",
	# --- Course migration (decisions/108) and lesson history (109). Each checks
	# the caller's role before it looks the record up, so a student is refused
	# before the answer says whether it exists. import_course and
	# export_common_cartridge: Program Chair, Seminary Manager or Registrar,
	# then write (import) or read (export) on the section; the lesson history:
	# write on Course Lesson, then on the lesson itself.
	"seminary.seminary.lms_migration.importer.import_course",
	"seminary.seminary.lms_migration.export_cc.export_common_cartridge",
	"seminary.seminary.lesson_history.get_lesson_history",
	"seminary.seminary.lesson_history.get_lesson_version",
	# --- Billing actions routed to the active billing app (aretenic decision
	# 051 §3). `frappe.only_for` Registrar / Seminary Manager before anything.
	"seminary.seminary.financial.actions.regenerate_current_term_charges",
	"seminary.seminary.financial.actions.open_financial_setup",
	# Funding report default dates: the roles that open Sources of Funding or
	# koinonia's Giving by Source.
	"seminary.seminary.financial.funding.current_fiscal_year",
	# --- seminary.seminary.disciplinary (p008a G6): staff or a course instructor.
	# compute_occurrence_number / preview_recommendation / suggest_actions gated
	# here (p005a A01-16); the rest were already gated.
	"seminary.seminary.disciplinary.compute_occurrence_number",
	"seminary.seminary.disciplinary.list_portal_reasons",
	"seminary.seminary.disciplinary.preview_recommendation",
	"seminary.seminary.disciplinary.record_incident_action",
	"seminary.seminary.disciplinary.report_incident",
	"seminary.seminary.disciplinary.suggest_actions",
	# api.py
	"seminary.seminary.api.get_student_groups",
	"seminary.seminary.api.get_discussion_submission_summary",
	"seminary.seminary.api.save_discussion_submission_grade",
	"seminary.seminary.api.get_quiz_dashboard",
	"seminary.seminary.api.get_exam_dashboard",
	"seminary.seminary.api.get_assignment_dashboard",
	"seminary.seminary.api.save_course",
	"seminary.seminary.api.get_virtual_meetings",
	"seminary.seminary.api.add_virtual_meeting",
	"seminary.seminary.api.remove_virtual_meeting",
	"seminary.seminary.progression.change_term",
	"seminary.seminary.doctype.bulk_course_enrollment.bulk_course_enrollment.new_run",
	"seminary.seminary.doctype.bulk_course_enrollment.bulk_course_enrollment.get_students",
	"seminary.seminary.doctype.bulk_course_enrollment.bulk_course_enrollment.get_courses",
	"seminary.seminary.doctype.bulk_course_enrollment.bulk_course_enrollment.enroll",
	"seminary.seminary.api.check_schedule_conflicts",
	"seminary.seminary.api.resolve_schedule_conflict",
	"seminary.seminary.api.enroll_student",
	"seminary.seminary.api.mark_attendance",
	"seminary.seminary.api.get_course_schedule_events",
	"seminary.seminary.api.save_course_assessment",
	"seminary.seminary.api.insert_cs_assessment",
	"seminary.seminary.api.get_course_rosters",
	"seminary.seminary.api.grade_thisstudent",
	"seminary.seminary.api.fgrade_this_std",
	"seminary.seminary.api.fail_for_absence",
	"seminary.seminary.api.undo_fail_for_absence",
	"seminary.seminary.api.send_selected_grades",
	"seminary.seminary.api.send_grades",
	"seminary.seminary.api.course_event",
	"seminary.seminary.api.upsert_chapter",
	"seminary.seminary.api.delete_chapter",
	"seminary.seminary.api.delete_lesson",
	"seminary.seminary.api.delete_documents",
	"seminary.seminary.api.update_lesson_index",
	"seminary.seminary.api.update_chapter_index",
	"seminary.seminary.api.add_submission_comment",
	"seminary.seminary.api.preview_announcement_recipients",
	"seminary.seminary.api.generate_announcement_labels",
	"seminary.seminary.api.announcement_letters_pdf",
	"seminary.seminary.api.preview_announcement_letter",
	"seminary.seminary.api.room_search",
	"seminary.seminary.api.run_plagiarism_check",
	"seminary.seminary.api.get_plagiarism_result",
	"seminary.seminary.api.get_plagiarism_match_detail",
	# utils.py
	"seminary.seminary.utils.get_timezones",
	"seminary.seminary.utils.get_all_users",
	"seminary.seminary.utils.get_lesson_creation_details",
	"seminary.seminary.utils.get_gradebook",
	"seminary.seminary.utils.missing_exams",
	"seminary.seminary.utils.get_course_exams",
	"seminary.seminary.utils.get_course_meetingdates",
	"seminary.seminary.utils.get_assessments_tograde",
	"seminary.seminary.utils.get_student_groups",
	"seminary.seminary.utils.create_student_group",
	# controllers
	"seminary.seminary.doctype.exam_submission.exam_submission.save_exam_grade",
	"seminary.seminary.doctype.exam_submission.exam_submission.save_exam_comment",
	"seminary.seminary.doctype.assignment_submission.assignment_submission.grade_assignment",
	"seminary.seminary.doctype.withdrawal_request.withdrawal_request.initiate_program_separation",
	"seminary.seminary.student_standing.lift_hold",
	"seminary.seminary.doctype.student_attendance_tool.student_attendance_tool.get_student_attendance_records",
	"seminary.seminary.doctype.culminating_project.culminating_project.resnapshot_milestones",
	# --- Absences over the limit at Send Grades (ADR 081). The first two use
	# the Send Grades gate; the third is the registrar's, as fail_for_absence.
	"seminary.seminary.absence_decisions.absence_decisions_needed",
	"seminary.seminary.absence_decisions.record_absence_decisions",
	"seminary.seminary.absence_decisions.keep_grade_despite_absences",
	# --- Due dates and late deductions (decisions/082): the gradebook's gate,
	# course staff with the registrar, checked before any lookup.
	"seminary.seminary.deadlines.get_deadline_settings",
	"seminary.seminary.deadlines.save_late_policy",
	"seminary.seminary.deadlines.save_override",
	"seminary.seminary.deadlines.delete_override",
	# --- Chapter release (decisions/107): the same gate as 082's overrides.
	"seminary.seminary.content_release.get_release_options",
	"seminary.seminary.content_release.get_chapter_overrides",
	"seminary.seminary.content_release.save_chapter_override",
	"seminary.seminary.content_release.delete_chapter_override",
	"seminary.seminary.deadlines.set_late_adjustment",
	"seminary.seminary.deadlines.get_student_dates",
	"seminary.seminary.deadlines.excused_due",
	# --- Categories and excuses (decisions/096): the same gate, before any
	# lookup or write.
	"seminary.seminary.gradebook_weights.get_categories",
	"seminary.seminary.gradebook_weights.set_excused",
	# --- Catalog years (decisions/115): read or create on Program Graduation
	# Requirement, before any lookup.
	"seminary.seminary.catalog_year.compare",
	"seminary.seminary.catalog_year.new_catalog_year",
	"seminary.seminary.catalog_year.program_course_query",
	"seminary.seminary.catalog_year.program_status",
	# --- The lesson library (decisions/122): teaching staff only, before any
	# lookup; placing and detaching then also need the section's content action.
	"seminary.seminary.library.place",
	"seminary.seminary.library.detach",
	"seminary.seminary.library.shared_query",
	"seminary.seminary.library.search",
	"seminary.seminary.library.get",
	"seminary.seminary.library.save",
	"seminary.seminary.library.my_chapters",
	# privatedocs p030 §3, §5: Registrar, Seminary Manager or System Manager.
	"seminary.privacy.release_bases",
	"seminary.privacy.decide_record_request",
}

# Whitelisted functions in the walked modules that are neither student-facing
# nor a plain staff gate: they carry their own ownership rule (the culminating
# project's student/advisor checks) and are covered by their own test module.
OWN_RULE = (
	{
		# decisions/120 §5: the review's reviewer or the section's staff;
		# download also lets the authors read a released marked-up file.
		# Covered by test_adr120_group_work.
		"seminary.seminary.peer_reviews.get_review",
		"seminary.seminary.peer_reviews.download",
		# decisions/112: each resolves the applicant, review or program and checks
		# its own rule (has_permission on the record, reviewer == caller, staff for
		# withdraw); covered by test_adr111_112_admissions.
		"seminary.seminary.admissions.check_now",
		"seminary.seminary.admissions.edit_review_rubric",
		"seminary.seminary.admissions.form_state",
		"seminary.seminary.admissions.recuse",
		"seminary.seminary.admissions.review_panel",
		"seminary.seminary.admissions.save_review_scores",
		"seminary.seminary.admissions.submit_review",
		# decisions/113 §5: the admissions chair or staff (may_decide_waiver);
		# covered by test_decisions113_fee_waivers.
		"seminary.seminary.application_fee.decide_waiver",
		"seminary.seminary.admissions.withdraw",
		# decisions/112: staff only, and read on the applicant; covered by
		# test_adr111_112_admissions.
		"seminary.seminary.admissions.applicant_page_link",
		# disciplinary: these two carry their own rule rather than a throw -- an
		# unauthorized caller gets [] (fail-closed, no leak), so they are not
		# STAFF_ONLY in this test's "must raise PermissionError" sense.
		"seminary.seminary.disciplinary.list_course_enrollments",
		"seminary.seminary.disciplinary.list_pending_incidents",
	}
	| {
		# decisions/100 §5-§6: the section's staff of the recording's own
		# section, resolved from the recording; covered by test_adr100a.
		"seminary.seminary.oral.add_moment",
		"seminary.seminary.oral.set_moment_state",
	}
	| {
		# decisions/119: grading staff of the section mark, clear and send an
		# Incomplete; the student asks for, and the owner withdraws, an extension;
		# only Registrar/Seminary Manager decide it, issue or waive a transcript and
		# approve a grade change (a Program Chair is refused, so not STAFF_ONLY); the
		# student or staff read and cancel their own transcript. Covered by
		# test_adr119_final_grades.
		"seminary.seminary.incompletes." + n
		for n in (
			"mark_incomplete",
			"clear_incomplete",
			"send_incomplete_grade",
			"request_extension",
			"approve_extension",
			"decline_extension",
			"withdraw_extension",
		)
	}
	| {"seminary.seminary.grade_changes." + n for n in ("approve", "reject", "withdraw")}
	| {
		# privatedocs p030 §5: the request's own student or the registrar, resolved
		# from the request (an unknown name is DoesNotExist for everyone, so not
		# STAFF_ONLY). Covered by test_p030_records.
		"seminary.privacy.withdraw_record_request",
	}
	| {
		"seminary.seminary.transcripts." + n
		for n in ("unofficial", "issue", "waive_fee", "recheck", "cancel_request")
	}
	| {
		# decisions/098: the student, their mentor or a decider requests; the
		# registrar, a Seminary Manager or the program's own chair decides --
		# a chair of another program is refused, so not STAFF_ONLY. Covered by
		# test_adr098_requirement_exceptions.
		"seminary.seminary.exceptions." + n
		for n in ("request", "decide", "withdraw", "revoke", "substitute_options")
	}
	| {
		"seminary.seminary.doctype.culminating_project.culminating_project." + n
		for n in (
			"record_signoff",
			"add_committee_member",
			"add_submission",
			"assign_advisor",
			"create_milestone_event",
			"enroll_in_project_course",
			"get_culminating_project",
			"get_my_culminating_projects",
			"remove_committee_member",
			"review_submission",
			"save_abstract",
		)
	}
	| {
		# Course folder files: `_ensure_folder_permission` applies the course folder
		# scope rule and refuses an unknown folder with PermissionError for everybody,
		# so a fabricated target proves nothing. Exercised against real sections in
		# test_course_folder (test_api_scope_rule, test_api_home_is_closed_to_students).
		"seminary.api.folder_upload." + n
		for n in (
			"create_subfolder",
			"delete_file",
			"download_folder",
			"get_files_in_folder",
			"move_file",
			"rename_file",
			"upload_folder",
			"upload_to_folder",
		)
	}
)

# ---------------------------------------------------------------------------
# p008a G6 triage (2026-09-19). The widened walk left 291 endpoints parked in
# PENDING_CLASSIFICATION. Each was called, as a Student and as a user holding
# Program Chair + Registrar + Seminary Manager, by
# ``scripts/p008a_validation/probe_pending.py``; the four sets below record what
# actually happened, not what a gate appeared to say. Three endpoints left the
# whitelist entirely (no caller anywhere, no gate: exam_activity.exam_summary,
# assignment_activity.save_assignment, seminary.utils.create_student_groups) and
# four gained one. What remains pending is a single coherent piece of work --
# whitelisted DOCUMENT methods, the p008a G10 class -- and nothing else.
# ---------------------------------------------------------------------------

# Refuse a Student and admit school staff. Executed by
# test_staff_only_refuses_student_and_admits_chair, minus NOT_EXECUTED below.
G6_STAFF_ONLY = {
	# seminary.seminary.requirements (decisions/091): require_registrar first;
	# countersign then also needs the template's countersign role.
	"seminary.seminary.requirements.accept_document",
	"seminary.seminary.requirements.add_missing_requirements",
	"seminary.seminary.requirements.countersign",
	"seminary.seminary.requirements.reject_document",
	"seminary.seminary.requirements.unwaive_requirement",
	"seminary.seminary.requirements.waive_requirement",
	# seminary.alumni.api
	"seminary.alumni.api.mark_as_alumni",
	# seminary.demo
	"seminary.demo.install_demo",
	"seminary.demo.remove_demo",
	# seminary.partner.doctype.internship_application.internship_application
	"seminary.partner.doctype.internship_application.internship_application.enroll_in_internship_course",
	# seminary.seminary.attendance
	"seminary.seminary.attendance.get_course_attendance_standings",
	# seminary.seminary.cbe_api
	"seminary.seminary.cbe_api.get_activity_grading_panel",
	"seminary.seminary.cbe_api.get_assessment_review",
	"seminary.seminary.cbe_api.get_cbe_gradebook",
	"seminary.seminary.cbe_api.get_competency_profile",
	"seminary.seminary.cbe_api.get_competency_roster",
	"seminary.seminary.cbe_api.get_mentor_assessments_due",
	"seminary.seminary.cbe_api.get_student_competency_detail",
	"seminary.seminary.cbe_api.review_development_plan",
	"seminary.seminary.cbe_api.save_activity_grade",
	"seminary.seminary.cbe_api.save_assessment_competency_config",
	"seminary.seminary.cbe_api.save_mentor_assessment",
	"seminary.seminary.cbe_api.set_result_override",
	# seminary.seminary.comms
	"seminary.seminary.comms.compose_communication",
	"seminary.seminary.comms.reply_in_conversation",
	# seminary.seminary.course_pack.import_
	"seminary.seminary.course_pack.import_.import_course_pack",
	# seminary.seminary.dashboard_chart_source.students_per_current_courses.students_per_current_courses
	"seminary.seminary.dashboard_chart_source.students_per_current_courses.students_per_current_courses.get",
	# seminary.seminary.discipleship.api
	"seminary.seminary.discipleship.api.cohort_members",
	"seminary.seminary.discipleship.api.cohort_placement_status",
	"seminary.seminary.discipleship.api.cohort_seed_preview",
	"seminary.seminary.discipleship.api.create_cohort",
	"seminary.seminary.discipleship.api.create_cohorts_from_student_groups",
	"seminary.seminary.discipleship.api.invite_member",
	"seminary.seminary.discipleship.api.place_student_in_cohort",
	"seminary.seminary.discipleship.api.reassign_leader",
	"seminary.seminary.discipleship.api.search_invitable_alumni",
	"seminary.seminary.discipleship.api.split_cohort",
	# seminary.seminary.discipleship.moderation
	"seminary.seminary.discipleship.moderation.moderate_comment",
	# seminary.seminary.doctype.course_folder.course_folder
	"seminary.seminary.doctype.course_folder.course_folder.list_embeddable_folders",
	# seminary.seminary.doctype.course_schedule.course_schedule
	"seminary.seminary.doctype.course_schedule.course_schedule.cancel_course",
	# seminary.seminary.doctype.instructor.instructor
	"seminary.seminary.doctype.instructor.instructor.update_instructorlog",
	# seminary.seminary.doctype.partner_seminary_course_equivalence.partner_seminary_course_equivalence
	"seminary.seminary.doctype.partner_seminary_course_equivalence.partner_seminary_course_equivalence.create_legacy_integration",
	# seminary.seminary.doctype.program.program
	"seminary.seminary.doctype.program.program.apply_required_on_enroll",
	# seminary.seminary.doctype.seminary_settings.seminary_settings
	"seminary.seminary.doctype.seminary_settings.seminary_settings.check_payments_app",
	"seminary.seminary.doctype.seminary_settings.seminary_settings.financial_backend_choices",
	# seminary.seminary.events
	"seminary.seminary.events.create_cohort_event",
	"seminary.seminary.events.create_requirement_event",
	"seminary.seminary.events.get_cohort_candidates",
	"seminary.seminary.events.get_per_student_event_requirements",
	# seminary.seminary.graduation
	"seminary.seminary.graduation.cancel_orphan_requirement",
	"seminary.seminary.graduation.resnapshot",
	"seminary.seminary.graduation.withdraw_orphan_requirement",
	# seminary.seminary.integrations.bible
	"seminary.seminary.integrations.bible.get_bible_name",
	"seminary.seminary.integrations.bible.list_bibles",
	"seminary.seminary.integrations.bible.test_connection",
	# seminary.seminary.integrations.geocoding
	"seminary.seminary.integrations.geocoding.geocode_now",
	# seminary.seminary.integrations.pexels
	"seminary.seminary.integrations.pexels.download_photo",
	"seminary.seminary.integrations.pexels.search_photos",
	"seminary.seminary.integrations.pexels.test_connection",
	# seminary.seminary.program_status
	"seminary.seminary.program_status.place_on_leave",
	"seminary.seminary.program_status.return_from_leave_action",
	# seminary.seminary.telegram_adapter
	"seminary.seminary.telegram_adapter.register_webhook",
	# seminary.storage.api
	"seminary.storage.api.selftest",
}

# STAFF_ONLY by their gate, but never called by this test. Two reasons, and
# each entry says which:
#
# 1. **Calling it would do something.** Install or wipe demo data, write to
#    object storage, create submitted equivalences for the whole catalogue, or
#    spend a third-party API call.
# 2. **The probe cannot tell the gate from the answer.** An endpoint that
#    refuses an unknown target with `PermissionError` -- deliberately, so that
#    it cannot be used to probe which records exist -- refuses the synthetic
#    `ZZT-no-such` docname for *everybody*, including the chair. The positive
#    half of this test is unprovable with a fabricated target, and weakening the
#    endpoint to make it provable would be the disclosure the endpoint avoids.
#    Those entries name the suite that exercises the gate against real fixtures.
#
# The gate is read here, not run -- the one place in this contract where that is
# true, and the reason each entry carries the gate it relies on.
NOT_EXECUTED = {
	# (1) seminary.scorm.selftest -- `frappe.only_for("System Manager")`; writes
	# a probe object to the bucket and makes three outbound HTTPS requests.
	"seminary.scorm.selftest.run",
	# (2) seminary.scorm.grades -- `require_course_staff` on the lesson's own
	# section, reached through `_lesson_context`, which refuses an unresolvable
	# lesson with PermissionError rather than DoesNotExistError so that it
	# cannot be used to probe which lessons exist. Both halves of the gate are
	# exercised against a real section, roster and criterion in
	# `test_p009_mapping` -- including the rule this walk could not reach at
	# all: a criterion belonging to a *different* section is refused.
	"seminary.scorm.grades.criteria_for_lesson",
	"seminary.scorm.grades.set_criteria",
	# (3) seminary.lti.grades -- the same gate as (2), through `_staff_lesson`;
	# exercised in `test_lti`. seminary.lti.launch.start_deep_link --
	# `require_section_capability(CONTENT)` on the chapter's section, and an
	# unresolvable chapter is refused with PermissionError for everybody (reason
	# 2); exercised in `test_lti`. seminary.lti.keys.rotate --
	# `frappe.only_for("System Manager")`, and calling it rotates the site's
	# signing key (reason 1). seminary.lti.registration.start_registration --
	# `frappe.only_for(System Manager, Seminary Manager)`, so a Program Chair is
	# refused by design; exercised in `test_lti`.
	"seminary.lti.grades.criteria_for_lesson",
	"seminary.lti.grades.set_criteria",
	"seminary.lti.launch.start_deep_link",
	"seminary.lti.keys.rotate",
	"seminary.lti.registration.start_registration",
	# seminary.demo
	"seminary.demo.install_demo",
	"seminary.demo.remove_demo",
	# seminary.seminary.doctype.partner_seminary_course_equivalence.partner_seminary_course_equivalence
	"seminary.seminary.doctype.partner_seminary_course_equivalence.partner_seminary_course_equivalence.create_legacy_integration",
	# seminary.seminary.doctype.seminary_settings.seminary_settings
	"seminary.seminary.doctype.seminary_settings.seminary_settings.check_payments_app",
	"seminary.seminary.doctype.seminary_settings.seminary_settings.financial_backend_choices",
	# seminary.seminary.integrations.bible
	"seminary.seminary.integrations.bible.get_bible_name",
	"seminary.seminary.integrations.bible.list_bibles",
	"seminary.seminary.integrations.bible.test_connection",
	# seminary.seminary.integrations.geocoding
	"seminary.seminary.integrations.geocoding.geocode_now",
	# seminary.seminary.integrations.pexels
	"seminary.seminary.integrations.pexels.download_photo",
	"seminary.seminary.integrations.pexels.search_photos",
	"seminary.seminary.integrations.pexels.test_connection",
	# seminary.seminary.telegram_adapter
	"seminary.seminary.telegram_adapter.register_webhook",
	# seminary.storage.api
	"seminary.storage.api.selftest",
}

# The partner portal and the alumni directory: an audience that is neither a
# student nor school staff (a Partner Organization's own contacts, an alumnus).
# Both a Student and a Program Chair are refused, so they cannot be STAFF_ONLY
# in this test's sense -- but the half that matters here, that a Student is
# refused, is executed by test_portal_only_refuses_student.
PORTAL_ONLY = {
	# seminary.alumni.api
	"seminary.alumni.api.directory_search",
	"seminary.alumni.api.get_directory_profile",
	"seminary.alumni.api.send_directory_message",
	# seminary.partner.api
	"seminary.partner.api.create_partner_organization",
	"seminary.partner.api.discard_draft",
	"seminary.partner.api.get_my_organizations",
	"seminary.partner.api.get_partner_directory",
	"seminary.partner.api.get_partner_organization",
	"seminary.partner.api.withdraw_application",
	# seminary.partner.internship_api
	"seminary.partner.internship_api.apply_to_internship",
	"seminary.partner.internship_api.discard_draft",
	"seminary.partner.internship_api.get_feedback",
	"seminary.partner.internship_api.get_my_internship",
	"seminary.partner.internship_api.list_hours",
	"seminary.partner.internship_api.log_hours",
	"seminary.partner.internship_api.submit_feedback",
	"seminary.partner.internship_api.withdraw_application",
	# seminary.partner.internship_portal
	"seminary.partner.internship_portal.add_hours",
	"seminary.partner.internship_portal.get_internship_application",
	"seminary.partner.internship_portal.get_internship_posting",
	"seminary.partner.internship_portal.get_org_supervisors",
	"seminary.partner.internship_portal.get_supervisor_evaluation",
	"seminary.partner.internship_portal.list_hours",
	"seminary.partner.internship_portal.list_internship_applications",
	"seminary.partner.internship_portal.list_internship_postings",
	"seminary.partner.internship_portal.list_internship_types",
	"seminary.partner.internship_portal.list_placements",
	"seminary.partner.internship_portal.list_requirements",
	"seminary.partner.internship_portal.save_internship_posting",
	"seminary.partner.internship_portal.save_placement",
	"seminary.partner.internship_portal.save_requirement_partner",
	"seminary.partner.internship_portal.save_supervisor_evaluation",
	"seminary.partner.internship_portal.set_internship_application_status",
	"seminary.partner.internship_portal.terminate_placement",
	"seminary.partner.internship_portal.verify_hours",
	# seminary.partner.portal
	"seminary.partner.portal.create_contact",
	"seminary.partner.portal.get_application",
	"seminary.partner.portal.get_job_posting",
	"seminary.partner.portal.get_my_org",
	"seminary.partner.portal.get_people",
	"seminary.partner.portal.get_skill_tags",
	"seminary.partner.portal.leave_organization",
	"seminary.partner.portal.list_applications",
	"seminary.partner.portal.list_job_postings",
	"seminary.partner.portal.list_locations",
	"seminary.partner.portal.save_contact_log",
	"seminary.partner.portal.save_job_posting",
	"seminary.partner.portal.save_location",
	"seminary.partner.portal.save_review",
	"seminary.partner.portal.set_application_status",
	"seminary.partner.portal.set_contact_status",
	"seminary.partner.portal.update_org",
	"seminary.partner.portal.update_my_contact",
	# seminary.seminary.discipleship.api
	"seminary.seminary.discipleship.api.create_my_cohort",
}

# A student may call these. Most are self-scoped (their own inbox, their own
# addresses, their own cohort, their own application); the rest are catalogue or
# reference data. Which rows they may see is asserted in test_p007_docperms and
# the potestas matrix, not here.
G6_STUDENT_ALLOWED = {
	# seminary.alumni.api
	"seminary.alumni.api.get_my_profile",
	"seminary.alumni.api.update_profile",
	# seminary.partner.api
	"seminary.partner.api.apply_to_job",
	"seminary.partner.api.get_apply_context",
	"seminary.partner.api.get_job_opening",
	"seminary.partner.api.get_job_openings",
	"seminary.partner.api.get_my_applications",
	"seminary.partner.api.get_my_career_profile",
	"seminary.partner.api.get_partner_types",
	"seminary.partner.api.list_skill_tags",
	"seminary.partner.api.update_my_career_profile",
	# seminary.partner.internship_api
	"seminary.partner.internship_api.delete_hours",
	"seminary.partner.internship_api.get_internship",
	"seminary.partner.internship_api.get_internships",
	"seminary.partner.internship_api.get_my_internships",
	"seminary.partner.internship_api.save_requirement_student",
	# seminary.seminary.address_verification
	"seminary.seminary.address_verification.request_verification",
	# seminary.seminary.calendar
	"seminary.seminary.calendar.get_calendar_instructions",
	# seminary.seminary.cbe_api
	"seminary.seminary.cbe_api.delete_development_note",
	"seminary.seminary.cbe_api.get_competency_context",
	"seminary.seminary.cbe_api.get_competency_review",
	"seminary.seminary.cbe_api.get_competency_transcript",
	"seminary.seminary.cbe_api.get_development_arc",
	"seminary.seminary.cbe_api.get_development_notes",
	"seminary.seminary.cbe_api.get_development_plan",
	"seminary.seminary.cbe_api.get_my_formation",
	"seminary.seminary.cbe_api.get_outline_competencies",
	"seminary.seminary.cbe_api.get_reflection_block",
	"seminary.seminary.cbe_api.get_review_news",
	"seminary.seminary.cbe_api.mark_review_seen",
	"seminary.seminary.cbe_api.get_self_assessment",
	"seminary.seminary.cbe_api.get_student_competency_overview",
	"seminary.seminary.cbe_api.save_development_note",
	"seminary.seminary.cbe_api.save_development_plan",
	"seminary.seminary.cbe_api.save_self_assessment",
	# seminary.seminary.chapel
	"seminary.seminary.chapel.check_in",
	"seminary.seminary.chapel.get_chapel_status",
	# seminary.seminary.comms
	"seminary.seminary.comms.add_my_address",
	"seminary.seminary.comms.contact_instructor",
	"seminary.seminary.comms.delete_my_address",
	"seminary.seminary.comms.get_conversation",
	"seminary.seminary.comms.get_inbox_conversations",
	"seminary.seminary.comms.get_inbox_unread_count",
	"seminary.seminary.comms.get_my_communication_preferences",
	"seminary.seminary.comms.get_my_inbox",
	"seminary.seminary.comms.get_my_messaging_scope",
	"seminary.seminary.comms.get_my_unread_count",
	"seminary.seminary.comms.get_person_timeline",
	"seminary.seminary.comms.mark_all_inbox_read",
	"seminary.seminary.comms.mark_conversation_read",
	"seminary.seminary.comms.mark_inbox_read",
	"seminary.seminary.comms.reply_portal_message",
	"seminary.seminary.comms.send_portal_message",
	"seminary.seminary.comms.set_address_sharing",
	"seminary.seminary.comms.update_my_address",
	"seminary.seminary.comms.update_my_communication_preferences",
	# seminary.seminary.course_checkin
	"seminary.seminary.course_checkin.course_check_in",
	"seminary.seminary.course_checkin.ensure_meeting_checkin_code",
	"seminary.seminary.course_checkin.get_course_checkin_context",
	"seminary.seminary.course_checkin.get_open_course_checkins",
	# seminary.seminary.discipleship.api
	"seminary.seminary.discipleship.api.accept_invite",
	"seminary.seminary.discipleship.api.can_broadcast",
	"seminary.seminary.discipleship.api.decline_invite",
	"seminary.seminary.discipleship.api.leave_cohort",
	"seminary.seminary.discipleship.api.my_communities",
	"seminary.seminary.discipleship.api.my_pending_invites",
	"seminary.seminary.discipleship.api.remove_member",
	"seminary.seminary.discipleship.api.set_cohort_status",
	# seminary.seminary.discipleship.feed_api
	"seminary.seminary.discipleship.feed_api.add_comment",
	# decisions/101: counts over get_list, so the visibility clause applies;
	# the summary is the caller's own cohorts.
	"seminary.seminary.discipleship.feed_api.channel_counts",
	"seminary.seminary.discipleship.feed_api.community_summary",
	"seminary.seminary.discipleship.feed_api.create_post",
	"seminary.seminary.discipleship.feed_api.delete_comment",
	"seminary.seminary.discipleship.feed_api.delete_post",
	"seminary.seminary.discipleship.feed_api.edit_comment",
	"seminary.seminary.discipleship.feed_api.edit_post",
	"seminary.seminary.discipleship.feed_api.get_thread",
	"seminary.seminary.discipleship.feed_api.link_post",
	"seminary.seminary.discipleship.feed_api.list_channels",
	"seminary.seminary.discipleship.feed_api.list_feed",
	"seminary.seminary.discipleship.feed_api.list_reaction_types",
	"seminary.seminary.discipleship.feed_api.mark_prayer_answered",
	"seminary.seminary.discipleship.feed_api.mark_seen",
	"seminary.seminary.discipleship.feed_api.my_cohorts_list",
	"seminary.seminary.discipleship.feed_api.posts_for_passage",
	"seminary.seminary.discipleship.feed_api.related_posts",
	"seminary.seminary.discipleship.feed_api.reopen_prayer",
	"seminary.seminary.discipleship.feed_api.search_posts",
	"seminary.seminary.discipleship.feed_api.search_recipients",
	# decisions/101 §5.6: counts over get_list; unreadable-only topics hidden.
	"seminary.seminary.discipleship.feed_api.suggest_topics",
	"seminary.seminary.discipleship.feed_api.toggle_reaction",
	"seminary.seminary.discipleship.feed_api.toggle_save",
	"seminary.seminary.discipleship.feed_api.unlink_post",
	"seminary.seminary.discipleship.feed_api.unread_counts",
	# seminary.seminary.discipleship.meetings (decisions/101 §4). Members read
	# and vote; leaders poll, schedule, move, cancel and take attendance. Each
	# checks membership or leadership itself; test_adr101_community covers it.
	"seminary.seminary.discipleship.meetings.calendar_feed_url",
	"seminary.seminary.discipleship.meetings.cancel_meeting",
	"seminary.seminary.discipleship.meetings.choose_option",
	"seminary.seminary.discipleship.meetings.cohort_meetings",
	"seminary.seminary.discipleship.meetings.create_poll",
	"seminary.seminary.discipleship.meetings.mark_attendance",
	"seminary.seminary.discipleship.meetings.move_meeting",
	"seminary.seminary.discipleship.meetings.schedule",
	"seminary.seminary.discipleship.meetings.vote",
	# seminary.seminary.discipleship.moderation
	"seminary.seminary.discipleship.moderation.flag_content",
	"seminary.seminary.discipleship.moderation.resolve_flag",
	"seminary.seminary.discipleship.moderation.set_post_status",
	# seminary.seminary.discipleship.reading_plan_pack / reading_plans (ADR 087).
	# A student may lead or join a cohort. Each checks its own rule: authoring
	# needs a live cohort's leadership (or staff), a run needs leadership of
	# that cohort, marks need active membership, reads need the cohort to be
	# visible. test_adr087_reading_plans covers each refusal.
	"seminary.seminary.discipleship.reading_plan_pack.export_plan",
	"seminary.seminary.discipleship.reading_plan_pack.import_plan",
	"seminary.seminary.discipleship.reading_plans.bible_books",
	"seminary.seminary.discipleship.reading_plans.delete_plan",
	"seminary.seminary.discipleship.reading_plans.discussion_draft",
	"seminary.seminary.discipleship.reading_plans.duplicate_plan",
	"seminary.seminary.discipleship.reading_plans.get_plan",
	"seminary.seminary.discipleship.reading_plans.get_run",
	"seminary.seminary.discipleship.reading_plans.list_plans",
	"seminary.seminary.discipleship.reading_plans.mark_step",
	"seminary.seminary.discipleship.reading_plans.my_reading_plans",
	"seminary.seminary.discipleship.reading_plans.run_progress",
	"seminary.seminary.discipleship.reading_plans.save_plan",
	"seminary.seminary.discipleship.reading_plans.start_plan",
	"seminary.seminary.discipleship.reading_plans.update_run",
	# seminary.seminary.requirements (decisions/091). The caller's own rows only:
	# each finds the session's Person and refuses a row that is not theirs
	# (`_own_row`); an upload must be a File the caller uploaded and nobody has
	# attached. test_adr091_requirements covers each refusal.
	"seminary.seminary.requirements.agreement_preview",
	"seminary.seminary.requirements.my_requirements",
	"seminary.seminary.requirements.sign_agreement",
	"seminary.seminary.requirements.upload_document",
	# seminary.seminary.discipleship.scripture
	"seminary.seminary.discipleship.scripture.all_books",
	"seminary.seminary.discipleship.scripture.posts_in_range",
	"seminary.seminary.discipleship.scripture.scripture_books",
	"seminary.seminary.discipleship.scripture.scripture_chapters",
	"seminary.seminary.discipleship.scripture.scripture_verses",
	# seminary.seminary.doctype.academic_term.academic_term
	"seminary.seminary.doctype.academic_term.academic_term.get_academic_year_context",
	# seminary.seminary.doctype.course_competency.course_competency
	"seminary.seminary.doctype.course_competency.course_competency.get_course_dimensions",
	# seminary.seminary.doctype.course_lesson.course_lesson
	"seminary.seminary.doctype.course_lesson.course_lesson.get_lesson_info",
	"seminary.seminary.doctype.course_lesson.course_lesson.save_progress",
	# seminary.seminary.doctype.seminary_help_entry.seminary_help_entry
	"seminary.seminary.doctype.seminary_help_entry.seminary_help_entry.get_help_entry",
	# seminary.seminary.doctype.seminary_lesson_note.seminary_lesson_note
	"seminary.seminary.doctype.seminary_lesson_note.seminary_lesson_note.get_note",
	# seminary.seminary.graduation
	"seminary.seminary.graduation.choose_project_type",
	"seminary.seminary.graduation.choose_requirement_option",
	"seminary.seminary.graduation.start_culminating_project",
	"seminary.seminary.graduation.start_recommendation_letter",
	"seminary.seminary.graduation.submit_student_evidence",
	# seminary.seminary.integrations.bible
	"seminary.seminary.integrations.bible.get_available_bibles_for_user",
	"seminary.seminary.integrations.bible.lookup",
	"seminary.seminary.integrations.bible.passage_text",
	"seminary.seminary.integrations.bible.set_user_bible",
	# seminary.seminary.lesson_media
	"seminary.seminary.lesson_media.get_upload_limits",
	# seminary.seminary.scholarship
	"seminary.seminary.scholarship.apply_for_scholarship",
	"seminary.seminary.scholarship.get_available_scholarships",
	"seminary.seminary.scholarship.get_student_scholarship",
	# seminary.seminary.telegram_adapter
	"seminary.seminary.telegram_adapter.get_my_telegram_link",
	# seminary.seminary.telemetry
	"seminary.seminary.telemetry.get_posthog_settings",
	# seminary.seminary.web_push (decisions/121): the caller's own devices only;
	# removing another user's device is refused.
	"seminary.seminary.web_push.get_my_push_settings",
	"seminary.seminary.web_push.remove_device",
	"seminary.seminary.web_push.send_test_notification",
	"seminary.seminary.web_push.subscribe",
	# seminary.seminary.withdrawal
	"seminary.seminary.withdrawal.calculate_dynamic_date",
	"seminary.seminary.withdrawal.get_withdrawal_rule_for_date",
	# seminary.storage.direct
	"seminary.storage.direct.presign_upload",
	# privatedocs p029 §4: refused unless the assignment is a Video one the caller may read.
	"seminary.storage.direct.start_multipart",
}

# Carry their own rule and fail closed WITHOUT raising: an unauthorized caller
# gets an empty list, None, or a refusal from the DocPerm on the save rather
# than a gate. Recorded, not executed -- "returns nothing" is not a property
# this test can assert generically.
G6_OWN_RULE = {
	# seminary.partner.portal
	"seminary.partner.portal.list_my_orgs",
	# seminary.partner.queries
	"seminary.partner.queries.org_contact_person_query",
	# seminary.seminary.cbe
	"seminary.seminary.cbe.enrollment_mentor_panel",
	# seminary.seminary.cbe_api
	"seminary.seminary.cbe_api.get_competency_worklist",
	"seminary.seminary.cbe_api.get_mentees",
	# seminary.seminary.course_pack.export
	"seminary.seminary.course_pack.export.export_course_pack",
	# seminary.seminary.discipleship.api
	"seminary.seminary.discipleship.api.broadcast_to_leaders",
	"seminary.seminary.discipleship.api.resend_invite",
	# seminary.seminary.discipleship.moderation
	"seminary.seminary.discipleship.moderation.can_moderate",
	"seminary.seminary.discipleship.moderation.list_flags",
	# seminary.seminary.discipleship.planner
	"seminary.seminary.discipleship.planner.build_proposal",
	"seminary.seminary.discipleship.planner.create_cohorts",
	"seminary.seminary.discipleship.planner.plannable_types",
	"seminary.seminary.discipleship.planner.planner_setup",
	"seminary.seminary.discipleship.planner.readiness_detail",
	# seminary.seminary.doctype.course.course
	"seminary.seminary.doctype.course.course.add_course_to_programs",
	"seminary.seminary.doctype.course.course.bulk_add_courses_to_program",
	"seminary.seminary.doctype.course.course.get_programs_without_course",
	# seminary.seminary.doctype.course_folder.course_folder
	"seminary.seminary.doctype.course_folder.course_folder.folder_context",
	# seminary.seminary.doctype.course_schedule.course_schedule
	"seminary.seminary.doctype.course_schedule.course_schedule.bulk_close_enrollment",
	# seminary.seminary.doctype.program.program
	"seminary.seminary.doctype.program.program.get_competency_courses",
	"seminary.seminary.doctype.program.program.get_program_tracks",
	# seminary.seminary.doctype.program_enrollment.program_enrollment
	"seminary.seminary.doctype.program_enrollment.program_enrollment.get_emphasis",
	"seminary.seminary.doctype.program_enrollment.program_enrollment.get_program_courses",
	# seminary.seminary.doctype.question.question
	"seminary.seminary.doctype.question.question.refresh_scripture_text",
	"seminary.seminary.doctype.question.question.replace_matching_items",
	# decisions/106: the Question's DocPerm refuses the save.
	"seminary.seminary.doctype.question.question.save_question",
	# seminary.seminary.qti
	# decisions/106: write permission on the quiz or exam, and only the
	# uploader's own File.
	"seminary.seminary.qti.import_questions",
	# seminary.seminary.doctype.recommendation_letter.recommendation_letter
	"seminary.seminary.doctype.recommendation_letter.recommendation_letter.regenerate_token",
	# seminary.seminary.doctype.term_admission.term_admission
	"seminary.seminary.doctype.term_admission.term_admission.refresh_programs",
	# seminary.seminary.faculty
	"seminary.seminary.faculty.capability_holders",
	"seminary.seminary.faculty.get_my_faculty_worklist",
	"seminary.seminary.faculty.get_unit_roster",
	"seminary.seminary.faculty.instructors_in_unit",
	"seminary.seminary.faculty.person_org_footprint",
	# seminary.seminary.graduation
	"seminary.seminary.graduation.get_allowed_culm_types",
	"seminary.seminary.graduation.get_choose_option_items",
	"seminary.seminary.graduation.mark_sgr_verified",
	"seminary.seminary.graduation.waive_sgr",
	# seminary.seminary.instructor_load
	"seminary.seminary.instructor_load.instructor_commitments",
	# seminary.seminary.leveling
	"seminary.seminary.leveling.apply_leveling_profile",
	"seminary.seminary.leveling.mark_placement_scored",
	"seminary.seminary.leveling.resolve_leveling_plan",
	# seminary.seminary.web_form.student_applicant.student_applicant
	"seminary.seminary.web_form.student_applicant.student_applicant.get_context",
	# seminary.storage.direct
	"seminary.storage.direct.register_upload",
	# privatedocs p029 §4: the upload's pending record is bound to the user who started it.
	"seminary.storage.direct.abort_multipart",
	"seminary.storage.direct.complete_multipart",
	"seminary.storage.direct.presign_part",
	# privatedocs p029 §8: only the requester or a school role reads a request.
	"seminary.seminary.captions.caption_request",
	# seminary.workspace_i18n
	"seminary.workspace_i18n.get_desktop_page",
	"seminary.workspace_i18n.get_workspace_sidebar_items",
	# seminary.workspace_save_fix
	"seminary.workspace_save_fix.save_page",
}

STAFF_ONLY |= G6_STAFF_ONLY
STUDENT_ALLOWED |= G6_STUDENT_ALLOWED
OWN_RULE |= G6_OWN_RULE


# What the G6 triage did NOT settle: whitelisted DOCUMENT methods. They reach
# the caller through ``run_doc_method``, which admits on READ of the document
# alone, so the sets above -- built by calling a module function and watching for
# PermissionError -- say nothing useful about them. p008a G10 fixed four of these
# by hand; these twenty are the rest of that class and want the same treatment:
# each must gate itself, and each needs a fixture to prove it.
#
# This is debt, not an allow-list: MAX_PENDING is a ratchet, and
# test_reviewed_modules_have_no_pending stops a reviewed module regrowing it.
PENDING_CLASSIFICATION = {
	# seminary.seminary.doctype.address_geocoding_settings.address_geocoding_settings
	"seminary.seminary.doctype.address_geocoding_settings.address_geocoding_settings.test_connection",
	# seminary.seminary.doctype.course_enrollment_individual.course_enrollment_individual
	"seminary.seminary.doctype.course_enrollment_individual.course_enrollment_individual.get_credits",
	"seminary.seminary.doctype.course_enrollment_individual.course_enrollment_individual.get_credits2",
	"seminary.seminary.doctype.course_enrollment_individual.course_enrollment_individual.get_inv_data_ce",
	# seminary.seminary.doctype.course_schedule.course_schedule
	"seminary.seminary.doctype.course_schedule.course_schedule.change_room",
	"seminary.seminary.doctype.course_schedule.course_schedule.import_template",
	"seminary.seminary.doctype.course_schedule.course_schedule.regenerate_token",
	"seminary.seminary.doctype.course_schedule.course_schedule.schedule_dates",
	"seminary.seminary.doctype.course_schedule.course_schedule.validate",
	# seminary.seminary.doctype.partner_transcript_import_batch.partner_transcript_import_batch
	"seminary.seminary.doctype.partner_transcript_import_batch.partner_transcript_import_batch.dry_run",
	"seminary.seminary.doctype.partner_transcript_import_batch.partner_transcript_import_batch.get_import_options",
	# seminary.seminary.doctype.person_import_batch.person_import_batch
	"seminary.seminary.doctype.person_import_batch.person_import_batch.download_template",
	"seminary.seminary.doctype.person_import_batch.person_import_batch.dry_run",
	"seminary.seminary.doctype.person_import_batch.person_import_batch.load_from_csv",
	# seminary.seminary.doctype.program_enrollment.program_enrollment
	"seminary.seminary.doctype.program_enrollment.program_enrollment.get_payers",
	# seminary.seminary.doctype.scheduled_course_roster.scheduled_course_roster
	"seminary.seminary.doctype.scheduled_course_roster.scheduled_course_roster.validate",
	"seminary.seminary.doctype.scheduled_course_roster.scheduled_course_roster.validate_score",
	# seminary.seminary.doctype.student.student
	"seminary.seminary.doctype.student.student.get_pgmenrollments",
}
MAX_PENDING = 20

# Modules that do not import cleanly outside a request context. Their endpoints
# are therefore invisible to the walk; keep the list at zero-growth.
KNOWN_IMPORT_FAILURES: set[str] = set()

# Arguments that must not be a bare string for the call to reach the gate.
KWARG_OVERRIDES = {
	# Only the assessment child rows are deletable through it.
	"seminary.seminary.api.delete_documents": {"doctype": "Quiz Question", "documents": "[]"},
	"seminary.seminary.api.mark_attendance": {
		"students_present": "[]",
		"students_absent": "[]",
		"course_schedule": "ZZT-no-such-cs",
	},
	"seminary.seminary.api.send_grades": {"doc": '{"name": "ZZT-no-such-cs"}'},
	# An unknown group is refused before the role gate; name a real one.
	"seminary.setup_progress.get_progress": {"group": "Seminary"},
	"seminary.seminary.absence_decisions.record_absence_decisions": {"decisions": "[]"},
	"seminary.seminary.deadlines.save_override": {"data": "{}"},
	"seminary.seminary.content_release.save_chapter_override": {"data": "{}"},
	"seminary.seminary.deadlines.save_late_policy": {"policy": "{}"},
	"seminary.seminary.deadlines.excused_due": {"students": "[]", "date": "2026-01-01"},
	# An invalid status is refused before the org gate is reached.
	"seminary.partner.portal.set_contact_status": {"status": "Active"},
	"seminary.seminary.api.save_discussion_submission_grade": {"grade": 1.0},
	"seminary.seminary.api.add_submission_comment": {"comment": "x"},
	"seminary.seminary.doctype.exam_submission.exam_submission.add_exam_grading_comment": {"comment": "x"},
	"seminary.seminary.api.insert_cs_assessment": {"criteria": {"parent": "ZZT-x"}},
	"seminary.seminary.api.save_course_assessment": {"assessment_data": "[]"},
	"seminary.seminary.catalog_year.program_course_query": {
		"doctype": "Course",
		"txt": "",
		"searchfield": "name",
		"start": 0,
		"page_len": 5,
		"filters": {},
	},
	"seminary.seminary.library.shared_query": {
		"doctype": "Quiz",
		"txt": "",
		"searchfield": "name",
		"start": 0,
		"page_len": 5,
		"filters": {},
	},
	"seminary.seminary.api.room_search": {
		"doctype": "Room",
		"txt": "",
		"searchfield": "name",
		"start": 0,
		"page_len": 5,
		"filters": {},
	},
}


def _import_every_seminary_module():
	"""A function is only in ``frappe.whitelisted`` once its module is imported,
	so discovery means importing the app. Test modules are skipped (they import
	this one). Import failures are returned rather than raised: a module that
	cannot be imported registers nothing, and the caller asserts the list is the
	one we know about."""
	import importlib
	import pkgutil

	import seminary

	failures = []
	for info in pkgutil.walk_packages(seminary.__path__, prefix="seminary."):
		name = info.name
		leaf = name.rsplit(".", 1)[-1]
		if ".tests" in name or leaf.startswith("test_"):
			continue
		try:
			importlib.import_module(name)
		except Exception as e:
			failures.append((name, type(e).__name__))
	return failures


def _walk():
	_import_every_seminary_module()
	found = {}
	for fn in frappe.whitelisted:
		mod = getattr(fn, "__module__", "") or ""
		if mod.startswith("seminary."):
			found[f"{mod}.{fn.__name__}"] = fn
	return found


def _dummy_kwargs(fn, dotted):
	kwargs = {}
	sig = inspect.signature(fn)
	for name, param in sig.parameters.items():
		if param.kind in (param.VAR_POSITIONAL, param.VAR_KEYWORD):
			continue
		if param.default is inspect.Parameter.empty:
			kwargs[name] = "ZZT-no-such"
	kwargs.update(KWARG_OVERRIDES.get(dotted, {}))
	return kwargs


class TestP007WhitelistWalk(IdentityCleanup, IntegrationTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.student = _make_user("Student", "walk-student")
		# The positive half runs as a user holding every school role, so a
		# registrar-only gate (term roll, separation) is not what stops them.
		cls.chair = _make_user("Program Chair", "walk-chair")
		frappe.get_doc("User", cls.chair).add_roles("Registrar", "Seminary Manager")
		cls.found = _walk()

	def setUp(self):
		frappe.set_user("Administrator")

	def tearDown(self):
		frappe.set_user("Administrator")

	def test_every_endpoint_is_classified(self):
		classified = GUEST_ALLOWED | STUDENT_ALLOWED | STAFF_ONLY | OWN_RULE | PORTAL_ONLY
		missing = sorted(set(self.found) - classified - PENDING_CLASSIFICATION)
		self.assertEqual(
			missing,
			[],
			"unclassified whitelisted functions (classify them, or add the "
			"module to PENDING_CLASSIFICATION with MAX_PENDING raised — which "
			"the ratchet below forbids): %s" % missing,
		)
		stale = sorted(classified - set(self.found))
		self.assertEqual(stale, [], "classified but not whitelisted: %s" % stale)

	def test_pending_only_shrinks(self):
		"""The triage debt is a ratchet. MAX_PENDING may be lowered as modules
		are reviewed; raising it is the thing this test exists to prevent."""
		live = PENDING_CLASSIFICATION & set(self.found)
		self.assertLessEqual(
			len(live),
			MAX_PENDING,
			"PENDING_CLASSIFICATION grew to %d (max %d). A new endpoint must be "
			"classified, not parked." % (len(live), MAX_PENDING),
		)
		gone = sorted(PENDING_CLASSIFICATION - set(self.found))
		self.assertEqual(gone, [], "pending entries that are no longer whitelisted: %s" % gone)

	def test_reviewed_modules_have_no_pending(self):
		"""A module counts as reviewed only when none of its endpoints is
		parked. This is what stops a reviewed module quietly regrowing debt."""
		leaked = sorted(d for d in PENDING_CLASSIFICATION if d.rsplit(".", 1)[0] in REVIEWED_MODULES)
		self.assertEqual(leaked, [], "pending in a reviewed module: %s" % leaked)

	def test_module_import_failures_are_known(self):
		"""Discovery is only as good as the import sweep. A module that stops
		importing would silently drop its endpoints out of the contract."""
		failures = _import_every_seminary_module()
		self.assertEqual(
			sorted(n for n, _ in failures),
			sorted(KNOWN_IMPORT_FAILURES),
			"seminary modules that no longer import: %s" % (failures,),
		)
		overlap = (
			(GUEST_ALLOWED & STUDENT_ALLOWED)
			| (GUEST_ALLOWED & STAFF_ONLY)
			| (STUDENT_ALLOWED & STAFF_ONLY)
			| (STUDENT_ALLOWED & PORTAL_ONLY)
			| (STAFF_ONLY & PORTAL_ONLY)
			| (OWN_RULE & PORTAL_ONLY)
		)
		self.assertEqual(overlap, set())
		self.assertEqual(
			NOT_EXECUTED - STAFF_ONLY,
			set(),
			"NOT_EXECUTED is a subset of STAFF_ONLY: it says which of them are "
			"not called, not a bucket of its own.",
		)

	def test_guest_list_matches_allow_guest(self):
		guest = {dotted for dotted, fn in self.found.items() if fn in frappe.guest_methods}
		self.assertEqual(guest, GUEST_ALLOWED)

	def test_staff_only_refuses_student_and_admits_chair(self):
		for dotted in sorted(STAFF_ONLY - NOT_EXECUTED):
			fn = self.found[dotted]
			kwargs = _dummy_kwargs(fn, dotted)
			frappe.set_user(self.student)
			with self.subTest(fn=dotted, who="student"):
				with self.assertRaises(frappe.PermissionError):
					fn(**kwargs)
			frappe.set_user(self.chair)
			with self.subTest(fn=dotted, who="chair"):
				try:
					fn(**kwargs)
				except frappe.PermissionError as e:
					self.fail("Program Chair refused by the gate: %s" % e)
				except Exception as e:
					# A missing fixture is expected; only the gate is under test.
					self.assertNotIsInstance(e, frappe.PermissionError)
			frappe.set_user("Administrator")

	def test_portal_only_refuses_student(self):
		"""The partner portal and the alumni directory answer to their own
		audience. School staff are refused too, so only the Student half is
		assertable here -- but that half is the one a student could reach."""
		frappe.set_user(self.student)
		try:
			for dotted in sorted(PORTAL_ONLY):
				fn = self.found[dotted]
				with self.subTest(fn=dotted):
					with self.assertRaises(frappe.PermissionError):
						fn(**_dummy_kwargs(fn, dotted))
		finally:
			frappe.set_user("Administrator")

	def test_guest_is_refused_everywhere_else(self):
		frappe.set_user("Guest")
		for dotted in sorted(set(self.found) - GUEST_ALLOWED):
			self.assertNotIn(self.found[dotted], frappe.guest_methods, dotted)
