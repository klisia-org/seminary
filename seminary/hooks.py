from frappe import _

from . import __version__ as app_version

app_name = "seminary"
app_title = "Seminary"
app_publisher = "Klisia / SeminaryERP"
app_description = "Seminary Management System"
app_icon = "SeminaryERP_tile.png"
app_logo_url = "/assets/seminary/images/SeminaryERP_tile.png"
source_link = "https://github.com/klisia-org/seminary"
app_color = "#0D3049"
app_email = "support@seminaryerp.org"
app_license = "mit"
app_home = "/desk/seminary"

# Seminary runs on the Frappe framework alone. Billing/payments/ERPNext
# integration lives in the optional `oikonomos` bridge app (which depends on
# both seminary and erpnext). Seminary never requires erpnext.
required_apps = []

# Financial backend (oikonomos decoupling). Seminary routes all billing facts /
# side effects through `seminary.seminary.financial.backend.get_financial_backend`,
# which resolves whatever app registers `seminary_financial_backend` (the
# oikonomos bridge does) or falls back to NullFinancialBackend on a Frappe-only
# install. Seminary itself never registers a backend.

# Include app in Apps Screen
# --------------------------
add_to_apps_screen = [
	{
		"name": "seminary",
		"logo": "/assets/seminary/images/SeminaryERP_tile.png",  # Update this path to your custom app's logo
		"title": "Seminary ERP",
		"route": "/desk/seminary",
	}
]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
app_include_css = [
	"assets/seminary/css/seminary.css",
	# Styles for the Local Notes panel rendered by seminary_help.js.
	"assets/seminary/css/seminary_help.css",
]
# **The `.bundle.js` suffix is load-bearing, not a naming convention.**
# `bundled_asset()` (frappe/utils/jinja_globals.py) rewrites an entry to its
# content-hashed build output *only* when the name contains `.bundle.`. Any
# other path is emitted verbatim — no hash, no `?v=` — so a browser keeps
# serving whatever it cached, forever, and `bench build` has nothing to bump.
# That is not theoretical: a Desk tab went on calling a whitelisted method for
# hours after the method had been deleted from this app, because it was still
# running the previous day's copy of the address autocomplete.
#
# So: a file listed here is named `*.bundle.js`, lives in `public/js/`, and is
# referenced by bare basename (esbuild picks up every `*.bundle.js` there and
# `assets.json` maps the basename to the hashed URL).
app_include_js = [
	"login_redirect.bundle.js",
	# Address autocomplete, shared by the Person form and the public
	# application form (ADR 068 §7). No API key reaches the browser: the
	# predictions come from our own whitelisted endpoints, so this is inert
	# only when Address Geocoding Settings is disabled.
	"address_autocomplete.bundle.js",
	# The Location surface that sits on top of it — the summary of the last
	# lookup, the on-demand button, and the form wiring — shared by the Person
	# and Partner Organization forms, which differ only in which Link field
	# holds the postal country.
	"geo_location.bundle.js",
	# The tax-ID field's label, mask and shape check, shared by Person, Student
	# Applicant, Partner Organization and the public application form (ADR 071).
	# Country-agnostic: it renders whatever rule `tax_ids.py` hands it, so a new
	# country is one Python entry and no change here.
	"tax_id.bundle.js",
	"seminary_help.bundle.js",
	# Fills a Frappe gap: a DocType's `documentation` link is rendered only in
	# list-view empty-state, never in form view. Adds a form-header Help icon.
	# Registry: docs/frappe-workarounds.md (#5).
	"seminary_doc_link.bundle.js",
	# Guards an upstream Frappe bug: Script Reports with a ref_doctype crash on
	# render when the client meta lacks `masked_fields`.
	# Registry: docs/frappe-workarounds.md (#1); see project_frappe_quirks.md.
	"masked_fields_report_guard.bundle.js",
]
# app_include_js = "/assets/seminary/js/seminary.js"
# app_include_js = "seminary/public/js/global_seminary.js"

# include js, css files in header of web template
# Public website branding (website_brand.css) is injected with an mtime-based
# cache-buster by seminary.overrides.update_website_context — a raw web_include_css
# path gets no ?v= and is cached indefinitely, which breaks color/style updates
# (ADR 061).
# web_include_js = "/assets/seminary/js/seminary.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "seminary/public/scss/website"

# website
update_website_context = ["seminary.overrides.update_website_context"]

website_route_rules = [
	{
		"from_route": "/program",
		"to_route": "Program",
		"defaults": {"my-account-header.title": "Programs"},
	},
	{"from_route": "/seminary", "to_route": "seminary"},
	{"from_route": "/seminary/<path:app_path>", "to_route": "seminary"},
	# decisions/124 §3: a referee's link, no account needed.
	{"from_route": "/reference/<token>", "to_route": "reference"},
	# decisions/128 §4: a feedback contact's link, no account needed.
	{"from_route": "/feedback/<token>", "to_route": "feedback"},
]

# Recommendation requests sent before the link moved under /seminary keep working.
website_redirects = [
	{
		"source": r"/recommender-form/(.+)",
		"target": r"/seminary/recommender-form/\1",
		"forward_query_parameters": True,
	},
]

# treeviews = ["Assessment Group"]

calendars = [
	"Course Schedule",
]

standard_portal_menu_items = [
	# The "Financials" portal item (references the ERPNext Sales Invoice doctype)
	# is contributed by the oikonomos bridge.
	{
		"title": "Alumni",
		"route": "/seminary/alumni",
		"reference_doctype": "Alumni Profile",
		"role": "Alumni",
	},
]

default_roles = [
	{
		"role": "Student Applicant",
		"doctype": "Student Applicant",
		"email_field": "student_email_id",
	},
	{
		"role": "Alumni",
		"doctype": "Alumni Profile",
		"email_field": "email",
	},
]


global_search_doctypes = {
	"Seminary": [
		{"doctype": "Term Admission", "index": 1},
		{"doctype": "Program", "index": 2},
		{"doctype": "Course", "index": 3},
		{"doctype": "Instructor", "index": 4},
		{"doctype": "Student", "index": 5},
		{"doctype": "Grading Scale", "index": 7},
		{"doctype": "Assessment Criteria", "index": 8},
		{"doctype": "Course Schedule", "index": 9},
		{"doctype": "Student Attendance", "index": 10},
		{"doctype": "Announcement", "index": 11},
		{"doctype": "Student Log", "index": 12},
		{"doctype": "Room", "index": 13},
		{"doctype": "Program Enrollment", "index": 15},
		{"doctype": "Course Enrollment Individual", "index": 16},
		{"doctype": "Quiz", "index": 17},
		{"doctype": "Question", "index": 18},
		{"doctype": "Course Activity", "index": 19},
		{"doctype": "Quiz Activity", "index": 20},
		{"doctype": "Academic Term", "index": 21},
		{"doctype": "Academic Year", "index": 22},
		{"doctype": "Withdrawal Request", "index": 23},
		{"doctype": "Alumni Profile", "index": 24},
	]
}

# fixed route to seminary setup
domains = {
	"Seminary": "seminary.seminary.setup",
}
# include js, css files in header of web form
webform_include_js = {
	"Student Applicant": [
		# Read from disk and inlined into the form's own script, so this one is
		# always current regardless of the bundling above.
		"public/js/address_autocomplete.bundle.js",
		"public/js/tax_id.bundle.js",
		"public/js/student_applicant_webform.js",
	]
}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# Customer / Item Price form customizations are ERPNext-facing and live in the
# oikonomos bridge (oikonomos/public/js/{customer,item_price}.js).
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# A logged-in user's `/`: the public home page when Website Settings has one
# (093a); otherwise Frappe falls through to the role pages below.
get_website_user_home_page = "seminary.seminary.public_website.user_home_page"

# website user home page (by Role) — works for Website Users only
role_home_page = {
	"Student": "/seminary/courses",
	"Alumni": "/seminary/alumni",
	"Partner": "/seminary/partner",
}

# Authentication hooks
after_login = "seminary.seminary.auth.redirect_student_on_login"


# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
jinja = {
	"methods": [
		"seminary.seminary.utils.get_lesson_count",
		"seminary.seminary.utils.get_instructors",
		"seminary.seminary.utils.get_lesson_index",
		"seminary.seminary.utils.get_lesson_url",
		"seminary.page_renderers.get_profile_url",
		"seminary.seminary.utils.is_instructor",
		"seminary.seminary.credits.format_credits",
	],
	"filters": [],
}

## Markdown Macros for Lessons
seminary_markdown_macro_renderers = {
	"YouTubeVideo": "seminary.plugins.youtube_video_renderer",
	"Video": "seminary.plugins.video_renderer",
	"Embed": "seminary.plugins.embed_renderer",
	"Audio": "seminary.plugins.audio_renderer",
	"PDF": "seminary.plugins.pdf_renderer",
}

# Installation
# ------------

after_install = "seminary.install.after_install"
after_migrate = "seminary.install.after_migrate"

# Desk drops workspace blocks whose app is missing or not in use (aretenic
# decision 051). Every app's boot_session runs, so koinonia's copy is harmless.
# Partner and Alumni hold doctypes but no navigation: their records are listed in Seminary's
# sidebars, so neither module gets a computed sidebar of its own (decision 088a §1).
code_only_modules = {"Partner": ["Seminary"], "Alumni": ["Seminary"]}

# Setup progress (privatedocs p024): each app returns its group of setup steps.
setup_steps = ["seminary.setup_steps.setup_steps"]

boot_session = [
	"seminary.desk_nav.boot_session",
	"seminary.seminary.financial.desk.boot_session",
	# Last, so it sees the rows the hooks above added.
	"seminary.seminary.sidebar_workspaces.boot_session",
]
# The Asaas checkout asks the payments app for a CPF it already knows, so the
# payer confirms the one on their Person instead of typing it (ADR 071).
payer_tax_id = "seminary.seminary.tax_ids.payer_tax_id"

desk_block_gates = {
	"Getting Started SeminaryERP": {
		"shortcut:6. Set up billing": "seminary.seminary.financial.actions.has_financial_backend",
	},
	"Registrar": {
		"custom_block:Registrar - Regenerate Current-Term Invoices": (
			"seminary.seminary.financial.actions.can_regenerate_current_term_charges"
		),
	},
}

# Uninstallation
# ------------

# before_uninstall = "seminary.uninstall.before_uninstall"
# after_uninstall = "seminary.uninstall.after_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

notification_config = "seminary.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
	# Pairs with the `has_permission` below. It was the only unpaired
	# registration of the 41: the second gate applied to opening a plagiarism
	# result and not to listing them (p010 H16, p005a A06-5).
	"Plagiarism Check Result": "seminary.seminary.plagiarism.permissions.get_permission_query_conditions",
	"Instructor": "seminary.seminary.doctype.instructor.instructor.get_permission_query_conditions",
	# p008a G8: the list must not show a folder a per-document read would deny.
	"Course Folder": "seminary.seminary.doctype.course_folder.course_folder.get_permission_query_conditions",
	# Competency assessments and results carry a student's own account of their
	# formation; the list view must not become a way to read a classmate's.
	"Competency Assessment": "seminary.seminary.doctype.competency_assessment.competency_assessment.get_permission_query_conditions",
	"Activity Competency Grade": "seminary.seminary.doctype.activity_competency_grade.activity_competency_grade.get_permission_query_conditions",
	"Competency Result": "seminary.seminary.doctype.competency_result.competency_result.get_permission_query_conditions",
	"Personal Development Plan": "seminary.seminary.doctype.personal_development_plan.personal_development_plan.get_permission_query_conditions",
	"Personal Development Note": "seminary.seminary.doctype.personal_development_note.personal_development_note.get_permission_query_conditions",
	"Diploma": "seminary.seminary.doctype.diploma.diploma.get_permission_query_conditions",
	"Communication Log": "seminary.seminary.communication_log_permissions.get_permission_query_conditions",
	# decisions/091: a person reads their own; school roles read all.
	"Person Document": "seminary.seminary.requirements.person_document_query",
	"Person Requirement": "seminary.seminary.requirements.person_requirement_query",
	# decisions/098: a Program Chair lists only the programs they direct.
	"Requirement Exception": "seminary.seminary.exceptions.query",
	"Signed Agreement": "seminary.seminary.requirements.signed_agreement_query",
	# decisions/111 §5: a person reads their own education; school roles read all.
	"Person Education": "seminary.seminary.doctype.person_education.person_education.get_permission_query_conditions",
	# decisions/112 §3-5: reviewers read the applications they review, and the
	# others' reviews only after their own; directors decide their programs.
	"Student Applicant": "seminary.seminary.admissions.applicant_query",
	"Application Review": "seminary.seminary.admissions.review_query",
	"Admission Decision": "seminary.seminary.admissions.decision_query",
	# decisions/124 §8: references are read by the application's reviewers and deciders.
	"Reference Request": "seminary.seminary.references.query",
	# decisions/128 §7: the section's instructors and the student's evaluators.
	"Feedback Request": "seminary.seminary.feedback_activities.query",
	"Feedback Activity Submission": "seminary.seminary.student_permissions.query_feedback_activity_submission",
	"Partner Organization": "seminary.partner.permissions.org_query",
	"Partner Organization Location": "seminary.partner.permissions.location_query",
	"Partner Job Opening": "seminary.partner.permissions.opening_query",
	"Partner Job Application": "seminary.partner.permissions.application_query",
	"Internship Position": "seminary.partner.permissions.internship_position_query",
	"Internship Application": "seminary.partner.permissions.internship_application_query",
	"Internship Placement": "seminary.partner.permissions.internship_placement_query",
	"Internship Hours Log": "seminary.partner.permissions.internship_hours_log_query",
	"Internship Requirement": "seminary.partner.permissions.internship_requirement_query",
	"Internship Supervisor Evaluation": "seminary.partner.permissions.internship_supervisor_evaluation_query",
	"Cohort": "seminary.seminary.discipleship.permissions.cohort_query",
	"Cohort Membership": "seminary.seminary.discipleship.permissions.membership_query",
	"Cohort Post": "seminary.seminary.discipleship.permissions.post_query",
	"Cohort Post Comment": "seminary.seminary.discipleship.permissions.comment_query",
	"Cohort Post Reaction": "seminary.seminary.discipleship.permissions.reaction_query",
	# ADR 087: leaders see every plan; members see the plans their cohorts run.
	"Reading Plan": "seminary.seminary.discipleship.reading_plans.plan_query",
	"Cohort Reading Plan": "seminary.seminary.discipleship.reading_plans.run_query",
	"Reading Plan Progress": "seminary.seminary.discipleship.reading_plans.progress_query",
	"Cohort Content Flag": "seminary.seminary.discipleship.permissions.flag_query",
	"Cohort Meeting": "seminary.seminary.discipleship.permissions.meeting_query",
	"Cohort Meeting Vote": "seminary.seminary.discipleship.permissions.vote_query",
	# p007 §2.2 / §2.8: student-keyed rows and instructor tiers, one factory.
	"Student": "seminary.seminary.student_permissions.query_student",
	"Scheduled Course Roster": "seminary.seminary.student_permissions.query_scheduled_course_roster",
	"Course Enrollment Individual": "seminary.seminary.student_permissions.query_course_enrollment_individual",
	"Exam Submission": "seminary.seminary.student_permissions.query_exam_submission",
	"Assignment Submission": "seminary.seminary.student_permissions.query_assignment_submission",
	"Discussion Submission": "seminary.seminary.student_permissions.query_discussion_submission",
	"Oral Activity Submission": "seminary.seminary.student_permissions.query_oral_activity_submission",
	"Quiz Submission": "seminary.seminary.student_permissions.query_quiz_submission",
	"Course Schedule Progress": "seminary.seminary.student_permissions.query_course_schedule_progress",
	"SCORM Attempt": "seminary.seminary.student_permissions.query_scorm_attempt",
	"Withdrawal Request": "seminary.seminary.student_permissions.query_withdrawal_request",
	"Graduation Request": "seminary.seminary.student_permissions.query_graduation_request",
	"Recommendation Letter": "seminary.seminary.student_permissions.query_recommendation_letter",
	"Culminating Project": "seminary.seminary.student_permissions.query_culminating_project",
	"Chapel Attendance": "seminary.seminary.student_permissions.query_chapel_attendance",
	"Course Schedule": "seminary.seminary.student_permissions.query_course_schedule",
	"Course Schedule Chapter": "seminary.seminary.student_permissions.query_course_schedule_chapter",
	"Course Lesson": "seminary.seminary.student_permissions.query_course_lesson",
	"Student Attendance": "seminary.seminary.student_permissions.query_student_attendance",
	"Student Due Date Override": "seminary.seminary.student_permissions.query_student_due_date_override",
	"Incomplete Extension Request": "seminary.seminary.student_permissions.query_incomplete_extension_request",
	"Grade Change Request": "seminary.seminary.student_permissions.query_grade_change_request",
	"Transcript Request": "seminary.seminary.student_permissions.query_transcript_request",
	"Disciplinary Incident": "seminary.seminary.student_permissions.query_disciplinary_incident",
	"Student Log": "seminary.seminary.student_permissions.query_student_log",
	"Program Enrollment": "seminary.seminary.student_permissions.query_program_enrollment",
	"Student Chapter Release Override": "seminary.seminary.student_permissions.query_student_chapter_release_override",
	"Records Release": "seminary.seminary.student_permissions.query_records_release",
	"Disclosure Log": "seminary.seminary.student_permissions.query_disclosure_log",
	"Student Record Request": "seminary.seminary.student_permissions.query_student_record_request",
	"Oral Recording": "seminary.seminary.oral.get_permission_query_conditions",
	"Oral Defense Question": "seminary.seminary.oral_defense.get_permission_query_conditions",
	"Oral Moment": "seminary.seminary.student_permissions.query_oral_moment",
	"Oral Step Result": "seminary.seminary.student_permissions.query_oral_step_result",
	# An alumnus reads only their own profile; the directory has its own opt-in.
	"Alumni Profile": "seminary.alumni.doctype.alumni_profile.alumni_profile.get_permission_query_conditions",
}
# Instructors can only see their own records
# Students can only see Sales Invoices where custom_student matches their own Student record
# Students can only see their own Diplomas
has_permission = {
	"Library Lesson": "seminary.seminary.library.has_permission",
	"Alumni Profile": "seminary.alumni.doctype.alumni_profile.alumni_profile.has_permission",
	"Instructor": "seminary.seminary.doctype.instructor.instructor.has_permission",
	"Course Folder": "seminary.seminary.doctype.course_folder.course_folder.has_permission",
	"Competency Assessment": "seminary.seminary.doctype.competency_assessment.competency_assessment.has_permission",
	"Activity Competency Grade": "seminary.seminary.doctype.activity_competency_grade.activity_competency_grade.has_permission",
	"Competency Result": "seminary.seminary.doctype.competency_result.competency_result.has_permission",
	"Personal Development Plan": "seminary.seminary.doctype.personal_development_plan.personal_development_plan.has_permission",
	"Personal Development Note": "seminary.seminary.doctype.personal_development_note.personal_development_note.has_permission",
	"Diploma": "seminary.seminary.doctype.diploma.diploma.has_permission",
	"Communication Log": "seminary.seminary.communication_log_permissions.has_permission",
	"Person Document": "seminary.seminary.requirements.person_document_has",
	"Person Requirement": "seminary.seminary.requirements.person_requirement_has",
	"Requirement Exception": "seminary.seminary.exceptions.has_permission",
	"Signed Agreement": "seminary.seminary.requirements.signed_agreement_has",
	"Person Education": "seminary.seminary.doctype.person_education.person_education.has_permission",
	"Student Applicant": "seminary.seminary.admissions.applicant_has",
	"Application Review": "seminary.seminary.admissions.review_has",
	"Admission Decision": "seminary.seminary.admissions.decision_has",
	"Reference Request": "seminary.seminary.references.has_permission",
	"Feedback Request": "seminary.seminary.feedback_activities.has_permission",
	"Feedback Activity Submission": "seminary.seminary.student_permissions.has_permission_feedback_activity_submission",
	"Plagiarism Check Result": "seminary.seminary.plagiarism.permissions.has_permission",
	"Partner Organization": "seminary.partner.permissions.org_has",
	"Partner Organization Location": "seminary.partner.permissions.location_has",
	"Partner Job Opening": "seminary.partner.permissions.opening_has",
	"Partner Job Application": "seminary.partner.permissions.application_has",
	"Internship Position": "seminary.partner.permissions.internship_position_has",
	"Internship Application": "seminary.partner.permissions.internship_application_has",
	"Internship Placement": "seminary.partner.permissions.internship_placement_has",
	"Internship Hours Log": "seminary.partner.permissions.internship_hours_log_has",
	"Internship Requirement": "seminary.partner.permissions.internship_requirement_has",
	"Internship Supervisor Evaluation": "seminary.partner.permissions.internship_supervisor_evaluation_has",
	"Cohort": "seminary.seminary.discipleship.permissions.cohort_has",
	"Cohort Membership": "seminary.seminary.discipleship.permissions.membership_has",
	"Cohort Post": "seminary.seminary.discipleship.permissions.post_has",
	"Cohort Post Comment": "seminary.seminary.discipleship.permissions.comment_has",
	"Cohort Post Reaction": "seminary.seminary.discipleship.permissions.reaction_has",
	"Reading Plan": "seminary.seminary.discipleship.reading_plans.plan_has",
	"Cohort Reading Plan": "seminary.seminary.discipleship.reading_plans.run_has",
	"Reading Plan Progress": "seminary.seminary.discipleship.reading_plans.progress_has",
	"Cohort Content Flag": "seminary.seminary.discipleship.permissions.flag_has",
	"Cohort Meeting": "seminary.seminary.discipleship.permissions.meeting_has",
	"Cohort Meeting Vote": "seminary.seminary.discipleship.permissions.vote_has",
	# p007 §2.2 / §2.8
	"Student": "seminary.seminary.student_permissions.has_permission_student",
	"Scheduled Course Roster": "seminary.seminary.student_permissions.has_permission_scheduled_course_roster",
	"Course Enrollment Individual": "seminary.seminary.student_permissions.has_permission_course_enrollment_individual",
	"Exam Submission": "seminary.seminary.student_permissions.has_permission_exam_submission",
	"Assignment Submission": "seminary.seminary.student_permissions.has_permission_assignment_submission",
	"Discussion Submission": "seminary.seminary.student_permissions.has_permission_discussion_submission",
	"Oral Activity Submission": "seminary.seminary.student_permissions.has_permission_oral_activity_submission",
	"Quiz Submission": "seminary.seminary.student_permissions.has_permission_quiz_submission",
	"Course Schedule Progress": "seminary.seminary.student_permissions.has_permission_course_schedule_progress",
	"SCORM Attempt": "seminary.seminary.student_permissions.has_permission_scorm_attempt",
	"Withdrawal Request": "seminary.seminary.student_permissions.has_permission_withdrawal_request",
	"Graduation Request": "seminary.seminary.student_permissions.has_permission_graduation_request",
	"Recommendation Letter": "seminary.seminary.student_permissions.has_permission_recommendation_letter",
	"Culminating Project": "seminary.seminary.student_permissions.has_permission_culminating_project",
	"Chapel Attendance": "seminary.seminary.student_permissions.has_permission_chapel_attendance",
	"Course Schedule": "seminary.seminary.student_permissions.has_permission_course_schedule",
	"Course Schedule Chapter": "seminary.seminary.student_permissions.has_permission_course_schedule_chapter",
	"Course Lesson": "seminary.seminary.student_permissions.has_permission_course_lesson",
	"Student Attendance": "seminary.seminary.student_permissions.has_permission_student_attendance",
	"Student Due Date Override": "seminary.seminary.student_permissions.has_permission_student_due_date_override",
	"Incomplete Extension Request": "seminary.seminary.student_permissions.has_permission_incomplete_extension_request",
	"Grade Change Request": "seminary.seminary.student_permissions.has_permission_grade_change_request",
	"Transcript Request": "seminary.seminary.student_permissions.has_permission_transcript_request",
	"Disciplinary Incident": "seminary.seminary.student_permissions.has_permission_disciplinary_incident",
	"Student Log": "seminary.seminary.student_permissions.has_permission_student_log",
	"Program Enrollment": "seminary.seminary.student_permissions.has_permission_program_enrollment",
	"Student Chapter Release Override": "seminary.seminary.student_permissions.has_permission_student_chapter_release_override",
	"Records Release": "seminary.seminary.student_permissions.has_permission_records_release",
	"Disclosure Log": "seminary.seminary.student_permissions.has_permission_disclosure_log",
	"Student Record Request": "seminary.seminary.student_permissions.has_permission_student_record_request",
	"Oral Recording": "seminary.seminary.oral.has_permission",
	"Oral Defense Question": "seminary.seminary.oral_defense.has_permission",
	"Oral Moment": "seminary.seminary.student_permissions.has_permission_oral_moment",
	"Oral Step Result": "seminary.seminary.student_permissions.has_permission_oral_step_result",
}

# DocType Class
# ---------------
# Override standard doctype classes


override_doctype_class = {
	# Payment Request (ERPNext doctype) is overridden by the oikonomos bridge.
	# Frappe gap: webform_include_js is only wired for standard web forms.
	# Frappe workaround — registry: docs/frappe-workarounds.md (#4).
	"Web Form": "seminary.seminary.overrides.web_form.SeminaryWebForm",
	# Frappe gap: there is no read seam for file content — File.get_content()
	# open()s a filesystem path, so an object-storage-backed file cannot be read
	# through any hook. The subclass overrides that one method and delegates to
	# super() for every non-offloaded file, so it is a no-op unless a storage
	# backend is configured. See privatedocs/p004.
	"File": "seminary.storage.overrides.SeminaryFile",
}


# Object storage (privatedocs/p004)
# ---------------------------------
# Large media is offloaded to object storage; everything else stays on disk.
# These are Frappe's only write-side file seams, and both are called with two
# different signatures — seminary.storage.hooks dispatches on the call form and
# delegates every non-offloaded branch to the exact upstream default. With no
# app registering `seminary_storage_backend`, `should_offload` is always False
# and file handling is byte-identical to a stock install.
write_file = "seminary.storage.hooks.write_file"
delete_file_data_content = "seminary.storage.hooks.delete_file_data_content"


# Document Events
# ---------------
# Hook on document methods and events

doc_events = {
	# Person.is_staff follows the user's roles and enabled state (decisions/085).
	"User": {
		# A freshly generated API secret is visible only before Frappe masks it
		# on save (privatedocs p030 §8).
		"validate": "seminary.seminary.security_signals.on_user_validate",
		"on_update": [
			"seminary.seminary.staff.on_user_update",
			# A staff role or System Manager granted, an API key issued (p030 §8).
			"seminary.seminary.security_signals.on_user_update",
		],
	},
	# Two-factor turned off for a staff role or the whole site (p030 §8).
	"Role": {"on_update": "seminary.seminary.security_signals.on_role_update"},
	"System Settings": {"on_update": "seminary.seminary.security_signals.on_system_settings_update"},
	"Person": {
		"on_update": [
			"seminary.seminary.staff.on_person_update",
			"seminary.seminary.person.on_person_update",
		]
	},
	"Academic Term": {
		"on_update": "seminary.tasks.refresh_term_flags_on_save",
	},
	"File": {
		"validate": [
			# Per-role upload caps (privatedocs/p004). Nests *under* Frappe's
			# global max_file_size, which save_file has already enforced.
			"seminary.storage.limits.enforce_upload_limits",
			# Hard size ceiling for in-platform lesson recordings (the client-side
			# length cap can be bypassed). Scoped to recorder output by filename
			# prefix, and tighter still than any role cap.
			"seminary.seminary.lesson_media.enforce_recording_limits",
		],
	},
	"Course Enrollment Individual": {
		"on_update_after_submit": "seminary.seminary.cei_lifecycle.on_workflow_update",
	},
	# A lesson row inserted on its own (the lesson form, the importers) lands
	# last; a chapter's closing reflection lesson must stay last (ADR 079).
	"Course Schedule Lesson Reference": {
		"after_insert": "seminary.seminary.cbe_reflection.on_lesson_reference_insert",
	},
	# Competency roll-ups (ADR 065). An activity grade feeds the existing
	# gradebook cell, so everything downstream of Course Assess Results Detail
	# keeps working without competency awareness.
	"Activity Competency Grade": {
		"on_update": "seminary.seminary.cbe.on_activity_grade_update",
	},
	"Competency Assessment": {
		"on_update": "seminary.seminary.cbe.on_assessment_update",
	},
	"Program Enrollment": {
		# Payer-row construction (oikonomos.financial.payers.get_payers) is owned
		# by the oikonomos bridge (Program Enrollment before_submit). A Frappe-only
		# seminary just fulfills required enrollments — no billing.
		"on_submit": [
			"seminary.seminary.required_enrollment.fulfill_for_program_enrollment_hook",
			# The program's agreements and documents (decisions/091 §4).
			"seminary.seminary.requirements.on_program_enrollment_submit",
		],
	},
	"Instructor": {
		"on_update": "seminary.seminary.requirements.on_instructor_update",
	},
	# The lesson library (decisions/122): placement rules, required lessons and
	# freezing a section's placed lessons when it closes.
	"Library Lesson": {
		"validate": "seminary.seminary.library.validate_library_lesson",
		"on_update": "seminary.seminary.library.on_library_lesson_update",
	},
	"Library Lesson Requirement": {
		"on_update": "seminary.seminary.library.on_requirement_update",
		"on_trash": "seminary.seminary.library.on_requirement_trash",
	},
	"Course Lesson": {
		"validate": "seminary.seminary.library.validate_course_lesson",
		"on_trash": "seminary.seminary.library.guard_course_lesson_trash",
	},
	# A chapter joins its section's outline through its reference row; that is when
	# the section can take its required library lessons.
	"Course Schedule Chapter Reference": {
		"after_insert": "seminary.seminary.library.on_chapter_reference_insert",
	},
	"Course Schedule": {
		# A warning, never a block (decisions/091 §9).
		"validate": "seminary.seminary.requirements.warn_course_schedule_instructors",
		"on_update": [
			"seminary.seminary.library.freeze_on_close",
			"seminary.seminary.required_enrollment.on_course_schedule_update",
			# A section opening enrolls students who advanced into its course
			# (decisions/084 §6).
			"seminary.seminary.progression.on_course_schedule_update",
		],
		"after_insert": [
			"seminary.seminary.required_enrollment.on_course_schedule_insert",
			"seminary.seminary.progression.on_course_schedule_insert",
		],
	},
	"Scheduled Course Assess Criteria": {
		"on_update": [
			"seminary.seminary.api.update_card",
			"seminary.seminary.deadlines.on_row_update",
			# After update_card: categories, drops and excuses (decisions/096).
			"seminary.seminary.gradebook_weights.on_row_update",
		],
	},
	# Cut-offs and late timestamps (decisions/082) are checked in validate, so
	# every path a student can reach -- portal endpoints and frappe.client --
	# meets them.
	# before_insert on every submission: content gating (ADR 065, decisions/107)
	# has to refuse the submission itself, not only hide the activity in the outline.
	"Quiz Submission": {
		"before_insert": "seminary.seminary.content_release.assert_activity_unlocked",
		"validate": "seminary.seminary.deadlines.guard_submission",
		"on_update": "seminary.seminary.api.quizresult_to_card",
	},
	"Assignment Submission": {
		"before_insert": "seminary.seminary.content_release.assert_activity_unlocked",
		"validate": "seminary.seminary.deadlines.guard_submission",
		"on_update": [
			"seminary.seminary.api.quizresult_to_card",
			"seminary.seminary.plagiarism.service.on_submission_update",
			"seminary.seminary.oral_defense.on_submission_update",
			# One submission, a record per member; new work joins peer review (decisions/120).
			"seminary.seminary.group_work.propagate",
			"seminary.seminary.peer_reviews.on_submission_update",
			# A video becomes the submission's Oral Recording (privatedocs p029 §5).
			"seminary.seminary.video_submissions.on_submission_update",
		],
		"on_trash": "seminary.seminary.video_submissions.on_submission_trash",
	},
	"Exam Submission": {
		"before_insert": "seminary.seminary.content_release.assert_activity_unlocked",
		"validate": "seminary.seminary.deadlines.guard_submission",
		"on_update": "seminary.seminary.api.quizresult_to_card",
	},
	"Discussion Submission": {
		"on_update": "seminary.seminary.api.quizresult_to_card",
		"validate": "seminary.seminary.deadlines.guard_submission",
		"before_insert": [
			"seminary.seminary.content_release.assert_activity_unlocked",
			"seminary.seminary.api.sanitize_submission",
		],
		"before_save": "seminary.seminary.api.sanitize_submission",
	},
	# decisions/128 §6: the gradebook cell, or an excuse when not graded.
	"Feedback Activity Submission": {
		"on_update": "seminary.seminary.feedback_activities.to_card",
		"before_insert": "seminary.seminary.content_release.assert_activity_unlocked",
	},
	"Oral Activity Submission": {
		"on_update": [
			"seminary.seminary.api.quizresult_to_card",
			"seminary.seminary.group_work.propagate",
			"seminary.seminary.peer_reviews.on_submission_update",
		],
		"validate": "seminary.seminary.deadlines.guard_submission",
		"before_insert": "seminary.seminary.content_release.assert_activity_unlocked",
	},
	"Discussion Submission Replies": {
		"before_insert": "seminary.seminary.api.sanitize_reply",
		"before_save": "seminary.seminary.api.sanitize_reply",
	},
	"Withdrawal Request": {
		"on_update_after_submit": "seminary.seminary.withdrawal.on_withdrawal_workflow_update",
	},
	"Disciplinary Incident": {
		"on_update": "seminary.seminary.disciplinary.on_incident_update",
	},
	"Course Assess Results Detail": {
		# A sent grade is frozen whatever the path (decisions/119 §2).
		"validate": "seminary.seminary.grade_changes.assert_card_not_frozen",
		"on_update": [
			"seminary.seminary.cs_lifecycle.maybe_advance_to_grading",
			"seminary.seminary.gradebook_weights.on_card_update",
		],
	},
	"Scheduled Course Roster": {
		"on_update": [
			"seminary.seminary.cs_lifecycle.maybe_advance_to_grading_from_roster",
			"seminary.seminary.gradebook_weights.on_roster_update",
		],
	},
	# Billing documents (Sales Invoice, Payment Entry) belong entirely to the
	# financial backend: the bridge (oikonomos) subscribes to them from its own
	# hooks.py and calls seminary's academic advancement entry points
	# (cei_lifecycle.react_to_cei_payment / graduation_request_lifecycle.
	# react_to_gr_payment). Seminary never names an ERPNext billing doctype, so a
	# different backend (e.g. a QBO bridge) could drive the same academic flow.
	"Seminary Settings": {
		"validate": "seminary.seminary.overrides.seminary_settings.validate",
		"on_update": [
			"seminary.seminary.overrides.seminary_settings.on_update",
			"seminary.seminary.security_signals.on_seminary_settings_update",
		],
	},
	# Salary Slip (instructor payroll) is owned by the oikonomos bridge — it
	# subscribes to Salary Slip's lifecycle from its own hooks.py.
	"Graduation Requirement Item": {
		"on_update": "seminary.seminary.graduation.invalidate_linked_doctype_cache",
		"on_trash": "seminary.seminary.graduation.invalidate_linked_doctype_cache",
	},
	# Reflect attendance on a category Event back onto the Student Graduation
	# Requirement snapshot (cohort = fulfil all on Completed; per-student =
	# fulfil those attending). Cheap short-circuit for non-category events.
	"Event": {
		"on_update": "seminary.seminary.events.reflect_event_attendance",
	},
	# Student self check-in: recompute the student's count-based Chapel
	# Attendance graduation requirement(s) on each check-in / removal.
	# (Chapel's own Event mirroring lives in the Chapel controller's lifecycle
	# methods, so it needs no doc_events entry.)
	# (decisions/116: a roll or an Excused mark changes the record, and a chapel
	# confirmed, moved or removed changes every percentage's base.)
	"Chapel Attendance": {
		"on_update": "seminary.seminary.formation_attendance.on_chapel_attendance",
		# after_delete: on_trash runs while the record still counts.
		"after_delete": "seminary.seminary.formation_attendance.on_chapel_attendance",
	},
	"Chapel": {
		"on_update": "seminary.seminary.formation_attendance.on_chapel_change",
		"after_delete": "seminary.seminary.formation_attendance.on_chapel_change",
	},
	# A leader's roll counts toward formation requirements (decisions/116).
	"Cohort Meeting": {
		"on_update": "seminary.seminary.formation_attendance.on_cohort_meeting",
	},
	# Recompute the student's per-course attendance standing (absence tally,
	# limit, alert level + once-per-crossing notifications) on every change.
	"Student Attendance": {
		"after_insert": "seminary.seminary.attendance.recompute_for_attendance",
		"on_update": "seminary.seminary.attendance.recompute_for_attendance",
		"on_trash": "seminary.seminary.attendance.recompute_for_attendance",
	},
	# Re-level affected attendance standings when a program's max absence %
	# changes (the Auto per-student limit is derived from it).
	"Program": {
		"on_update": [
			"seminary.seminary.attendance.recompute_on_program_update",
			# A course bound to a competency programme after its sections were
			# created: they get their reflection lessons now (ADR 079).
			"seminary.seminary.cbe_reflection.on_program_update",
		],
	},
	# Soft integration with koinonia (optional app): mirror the canonical
	# Donor.person link onto the read-only Person.donor field. Fires only when a
	# Donor doc is saved, i.e. only when koinonia is installed, so the
	# dependency stays one-directional -- giving never imports seminary.
	"Donor": {
		"on_update": "seminary.seminary.integrations.giving.on_donor_update",
		"on_trash": "seminary.seminary.integrations.giving.on_donor_trash",
	},
	# Wildcard hook reflects linked-document status changes back onto the
	# student's graduation requirement snapshot. Cheap short-circuit when the
	# doc's doctype isn't a registered Linked Document target.
	"Academic Unit Membership": {
		"after_delete": "seminary.seminary.file_policy.on_membership_gone",
	},
	"*": {
		# Fills the snapshot fields declared in `person_fields.SNAPSHOTS`
		# (ADR 068 §3) — a person's name as it stood when the record was
		# written, never re-derived afterwards. Hung off the wildcard rather
		# than five controllers so that declaring a new snapshot needs no
		# controller edit; it is an O(1) dict miss for every other doctype.
		"before_validate": [
			"seminary.seminary.person_fields.capture_snapshots",
			# Every rich-text field on every doctype (p008 F6, p005 A05-1b).
			# Frappe's own save-time sanitiser is bypassed for most content --
			# `_sanitize_content` omits `always_sanitize`, and `sanitize_html`
			# returns the value unchanged when BeautifulSoup finds no element --
			# so staff-authored HTML reached the database raw, including
			# `Program.program_description`, which renders on the public site.
			# Measured before it was wired up: of 137 rich values on potestas,
			# 13 change, all of them the same p005a XSS probe losing its
			# smuggled `<!---->`. JSON-in-a-Text-field is skipped by shape.
			"seminary.seminary.content_safety.sanitize_rich_text",
		],
		# URL scheme allow-list (p008 F7, p005 A05-2 rows 9-10).
		# `frappe.utils.validate_url` accepts `javascript:` unless it is told
		# which schemes are valid, and no caller in this app told it. Typed
		# `Data(options="URL")` fields are picked up automatically; the rest are
		# named in `url_policy.URL_FIELDS`. Only changed values are checked on an
		# existing document, so a value stored before this cannot block an
		# unrelated edit. Measured on potestas first: 0 of 4 stored values
		# would be refused.
		"validate": [
			"seminary.seminary.url_policy.validate_urls",
			# Attach fields (p008 F16, p005a A02-8). Frappe's own attach step
			# takes any *unattached* File matching the URL and binds it to the
			# caller's document with no permission check, so naming a guessed
			# `/private/files/...` was a way to gain read on it through your own
			# record. Refused here, at validate, because that is the only point
			# the association can be refused rather than undone.
			"seminary.seminary.file_policy.guard_attach_fields",
		],
		"on_update": [
			"seminary.seminary.communication_triggers.process",
			# File privacy (p007 §8.2): keeps registered web images in step
			# with their host and attaches files embedded in lesson content
			# and submissions. Dict misses for every other doctype.
			"seminary.seminary.file_policy.on_host_update",
		],
		"on_update_after_submit": [
			"seminary.seminary.graduation.reflect_linked_doc_status",
			"seminary.seminary.communication_triggers.process",
		],
		"on_submit": "seminary.seminary.communication_triggers.process",
		"on_cancel": "seminary.seminary.communication_triggers.process",
	},
}

# Communication channel adapters (ADR 043). Other apps extend this hook with
# {provider_key: "dotted.path.AdapterClass"}; Channel Provider Account rows
# reference the keys.
communication_channel_providers = {
	"frappe-email": "seminary.seminary.comms.EmailAdapter",
	"in-app": "seminary.seminary.comms.InAppAdapter",
	"telegram": "seminary.seminary.telegram_adapter.TelegramAdapter",
	"twilio": "seminary.seminary.twilio_adapter.TwilioAdapter",
	"print": "seminary.seminary.comms.PrintAdapter",
	"web-push": "seminary.seminary.web_push.WebPushAdapter",
}

# Plagiarism provider adapters. Other apps extend this hook with
# {provider_key: "dotted.path.AdapterClass"}; Plagiarism Provider Account rows
# (external only) reference the keys. internal needs no account.
plagiarism_providers = {
	"internal": "seminary.seminary.plagiarism.internal.InternalPlagiarismAdapter",
	"external-http": "seminary.seminary.plagiarism.external.ExternalHTTPPlagiarismAdapter",
}

# Oral assessment steps (decisions/100 §4). An app provides a step with
# {"transcribe": "dotted.path", ...}; the path is called with
# (recording, step, payload), returns at once and later calls
# seminary.seminary.oral.step_done or step_failed. "questions" and "follow_up"
# (an oral defense, decisions/100c) are called directly, recording None for
# questions, and return their result. Seminary ships none.
# oral_steps = {}

# Agreement fields from other apps (decisions/091 §7). Each dotted path is called
# as fn(context, person_requirement) and adds keys to the context an Agreement
# Template renders with -- the billing bridges add fees this way. Seminary
# registers none.
# agreement_context = ["oikonomos.agreements.add_fees"]

# Other apps' records a Person can owe requirements for (decisions/092), as
# {doctype: "dotted.path"}. The path names an object with person(name),
# rules(name), label(name) and optionally active(). The app calls
# ensure_requirements itself when its record should open rows. Seminary
# registers none.
# requirement_subjects = {"Some Doctype": "some_app.requirements.SUBJECT"}

# Scheduled Tasks
# ---------------

# Security response headers (p008 F14, p005a A02-9). The app shipped none; what
# protected the site was the bench-generated nginx.conf, which is outside this
# repo, absent under `bench serve` or any other proxy, drops the whole header set
# inside `location` blocks that declare their own, and skips non-2xx/3xx -- so
# every error page was bare. CSP ships **report-only**: set `seminary_csp_enforce`
# in site_config to enforce, once the reports are clean.
# The SCORM delivery origin (privatedocs/p009 §2.2, §2.6). Registered as a page
# renderer rather than a whitelisted method because a package's relative
# references resolve against the DOCUMENT URL, so the URL has to be a real path.
# It renders only on `scorm_delivery_host`, and only for `/scorm/...`.
page_renderer = [
	"seminary.scorm.delivery.SCORMDelivery",
	# LTI 1.3 (decisions/110): the protocol fixes these URLs and their media
	# types, so they are routes, not `/api/method/...`.
	"seminary.lti.renderer.LTIRoutes",
	# The site-wide service worker at /sw.js and each portal's web manifest
	# (decisions/121 §3 and its addendum).
	"seminary.seminary.web_push.PortalPushRoutes",
]

# Web manifests for installing a portal (decisions/121 addendum §1). Other apps
# add {portal prefix: "dotted.path"} returning seminary.seminary.web_push.build_manifest(...).
portal_manifests = {"seminary": "seminary.seminary.web_push.seminary_manifest"}

# Where a device notification about a record opens (decisions/121 addendum §4).
# Each dotted path is called as fn(doctype, name, user) and returns a path on
# this site or None; the first path wins. Seminary ships none.
# push_links = []

# The other half of that split, and the half that makes it real: frappe routes
# on path and ignores `Host`, so without this the whole app would answer on the
# delivery domain. There, only `/scorm/...` exists.
before_request = [
	"seminary.scorm.delivery.guard_delivery_host",
	# Frappe reads every Bearer header as its own OAuth token and refuses one it
	# does not know before routing; an LTI tool's token is ours (decisions/110 §8).
	"seminary.lti.services.take_bearer",
]

after_request = [
	"seminary.seminary.http_headers.apply_security_headers",
	# Every 403/401 that never passed through `guards` -- frappe's own
	# has_permission, a query-condition refusal, a whitelist miss. Before
	# this a successful escalation attempt left no record at all (p010 H1).
	"seminary.seminary.security_log.log_denied_response",
]

scheduler_events = {
	# 	"all": [
	# 		"seminary.tasks.all"
	# 	],
	"cron": {
		# Communication Log drainer (ADR 043): rate-limited per provider account.
		"*/5 * * * *": [
			"seminary.seminary.comms.dispatch",
			# Email notice for portal messages still unread (decisions/121 §1).
			"seminary.seminary.message_notices.send_unread_notices",
		],
		# What the meeting provider reports after a school meeting (privatedocs p027 §3).
		"*/10 * * * *": ["seminary.seminary.school_meetings.sweep"],
	},
	"daily": [
		"seminary.tasks.daily",
		# Instructors hear once a day about library lessons changed (decisions/122 §3).
		"seminary.seminary.library.notify_changes",
		"seminary.seminary.staff.daily",
		"seminary.partner.internship.activate_due_placements",
		# Content gating means a student who stops reflecting locks themselves
		# out; nothing else would surface that (ADR 065).
		"seminary.seminary.cbe.notify_stalled_self_assessments",
		# Reading plans write once to a member on the day they fall behind, and
		# close a run after its last step (ADR 087 §8).
		"seminary.seminary.discipleship.reading_plans.daily",
		# Expire documents, renew per term/year, and remind on due dates
		# (decisions/091 §5, §11).
		"seminary.seminary.requirements.daily",
		# Percentage attendance requirements: an occasion held but not attended
		# lowers the rate, and a term just ended is judged (decisions/116 §4).
		"seminary.seminary.formation_attendance.daily",
		# A scheduled catalog year takes effect when its first term starts (decisions/115 §4).
		"seminary.seminary.catalog_year.activate_due",
		# decisions/112 §2: a fee paid elsewhere completes an application.
		"seminary.seminary.admissions.daily",
		# decisions/124 §6: remind referees, and expire links nobody answered.
		"seminary.seminary.references.daily",
		# decisions/128 §2: remind feedback contacts, and expire links after the close date.
		"seminary.seminary.feedback_activities.daily",
		# A geocode that failed because the provider was down that afternoon
		# would otherwise stay missing until the address happened to change
		# again (ADR 068 §7). Retries `Failed` only, never `Unresolvable`.
		"seminary.seminary.integrations.geocoding.retry_failed_geocodes",
		# Generated Course Packs are reproducible artifacts, so they expire rather
		# than accumulate one stored copy per export (privatedocs/p004).
		"seminary.seminary.course_pack.export.cleanup_old_packs",
		# An unpack killed between writing its objects and committing its row
		# leaves bytes nobody will ever ask for. A lifecycle rule on the prefix
		# cannot do this one: the prefix is live for packages that ARE claimed,
		# and age alone does not tell them apart (privatedocs/p009 §2.13).
		"seminary.scorm.lifecycle.sweep_orphaned_packages",
		# LTI signing keys retired more than a day ago (decisions/110 §2).
		"seminary.lti.keys.purge_retired",
		# Course folder download archives are reproducible artifacts keyed by a
		# hash of the folder's contents; superseded ones are retired at build
		# time, and this expires the rest (p008 F17a).
		"seminary.api.folder_archive.cleanup_stale_archives",
		# A direct upload the user abandoned leaves an object no File row will ever
		# reference, and nothing in the database to notice it (privatedocs/p004).
		"seminary.storage.direct.sweep_pending_uploads",
		# Oral recordings (decisions/100 §8): abandoned chunks, expired audio.
		"seminary.seminary.oral.daily",
		# One human with two emails becomes two Persons; propose the pairs for
		# staff to merge or set aside (privatedocs/p022).
		"seminary.seminary.duplicates.daily",
	],
	"hourly": [
		"seminary.tasks.hourly",
		# Meeting polls: remind non-voters, tell the leader it closed (101).
		"seminary.seminary.discipleship.meetings.hourly",
		# "Chapter X is now open" once its release date passes (decisions/107 §8).
		"seminary.seminary.content_release.notify_opened_chapters",
		# Peer reviews and teammate ratings open at the due date and are
		# released when they are due (decisions/120 §5, §6).
		"seminary.seminary.peer_reviews.hourly",
		# Exports and failed sign-ins per user above their thresholds (p030 §8).
		"seminary.seminary.security_signals.scan",
	],
	# 	"weekly": [
	# 		"seminary.tasks.weekly"
	# 	],
	# 	"monthly": [
	# 		"seminary.tasks.monthly"
	# 	],
}

# Testing
# -------

# before_tests = "seminary.install.before_tests"

# Overriding Methods
# ------------------------------
#
# Workaround for Frappe v16's workspace localization gap: the workspace title
# and the JSON content blob (header text, card/chart references) are returned
# to the desk untranslated. The wrappers in `seminary.workspace_i18n`
# post-process the responses through `_()`. Remove the two entries below and
# delete `workspace_i18n.py` once upstream wires translation into these paths.
override_whitelisted_methods = {
	# Workspace i18n gap (Frappe v16). Registry: docs/frappe-workarounds.md (#3); ADR 020.
	"frappe.desk.desktop.get_desktop_page": "seminary.workspace_i18n.get_desktop_page",
	"frappe.desk.desktop.get_workspace_sidebar_items": "seminary.workspace_i18n.get_workspace_sidebar_items",
	# Frappe v16 regression: `save_page`'s guard uses AND where it needs OR,
	# so saving any public workspace is a silent no-op (the desk editor hangs
	# and edits vanish on reload). See `seminary.workspace_save_fix`.
	# Frappe workaround — registry: docs/frappe-workarounds.md (#2).
	"frappe.desk.doctype.workspace.workspace.save_page": "seminary.workspace_save_fix.save_page",
}

# Example of original commented-out form retained for reference:
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "seminary.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "seminary.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]


# User Data Protection
# --------------------

# Frappe's personal-data download and deletion requests cover a student's own
# records (privatedocs p030 §6). `filter_by` holds the user's e-mail; the
# redacted fields are the personal ones that are text, dates or images, so the
# anonymised values Frappe writes fit their columns. Links (gender, country,
# ethnic group) and selects are left as they are.
user_data_fields = [
	{
		"doctype": "Person",
		"filter_by": "primary_email",
		"redact_fields": [
			"first_name",
			"middle_name",
			"last_name",
			"full_name",
			"phonetic_name",
			"image",
			"web_bio",
			"primary_mobile",
			"preferred_application_email",
			"preferred_application_phone",
			"address_line_1",
			"address_line_2",
			"pincode",
			"city",
			"state",
			"date_of_birth",
			"tax_id",
			"resume",
		],
	},
	{
		"doctype": "Student",
		"filter_by": "student_email_id",
		"redact_fields": [
			"first_name",
			"middle_name",
			"last_name",
			"student_name",
			"student_mobile_number",
			"image",
		],
	},
	{
		"doctype": "Student Applicant",
		"filter_by": "student_email_id",
		"redact_fields": [
			"first_name",
			"middle_name",
			"last_name",
			"title",
			"image",
			"date_of_birth",
			"tax_id",
			"student_mobile_number",
			"address_line_1",
			"address_line_2",
			"city",
			"state",
			"pincode",
		],
	},
]

# Records releases (privatedocs p030 §3, §7): another app adds
# `seminary_release_bases = ["its.module.fn"]`, where fn() returns
# [{"value": ..., "label": ...}]. A Records Release may name Student consent or
# any of those. Code that sends a student's records outside the school calls
# `seminary.privacy.log_disclosure(...)`, and a page that shows a student
# outside the staff asks `seminary.privacy.may_show(student, item)`.

# Security signals (privatedocs p030 §8): another app adds
# `seminary_security_signal = ["its.module.fn"]`, called as
# fn(kind, summary, details) -> bool. With none, System Managers are mailed.

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"seminary.auth.validate"
# ]
# Export and Import Fixtures
# --------------------------
fixtures = [
	# Grading Scale is NOT fixtured: it's submittable and seminaries define their
	# own scales; a re-import would clobber edits. Seeded create-only-if-missing
	# by install.seed_grading_scale() instead.
	# Fee Category is NOT fixtured: its validate_audit() cross-checks each row
	# against Seminary Settings, so a re-import throws once a seminary changes
	# the audit setting or edits a category. Seeded create-only-if-missing by
	# install.seed_fee_categories() instead.
	# Program Level is NOT fixtured: the system's levels are seeded create-only-if-missing by
	# program_level.seed_program_levels() and protected there (p016), so a school's policy
	# edits survive migrate.
	# Instructor Category is NOT fixtured: seeded create-only-if-missing by
	# install.setup_fixtures() so seminary edits to the catalog survive migrate.
	# Assessment Criteria is NOT fixtured: seeded create-only-if-missing by
	# install.seed_assessment_criteria() so seminary edits survive migrate.
	# NOT fixtured: local_notes is per-institution user content; fixturing would
	# clobber it on every migrate (see ADR 049 / feedback on fixtures).
	"Custom HTML Block",
	# Course Cancellation Reason is NOT fixtured: seeded create-only-if-missing
	# by install.seed_course_cancellation_reasons() so seminary edits survive.
	{
		# Seminary Sales Invoice print format is owned by oikonomos.
		"dt": "Print Format",
		"filters": [["name", "in", ["Seminary Diploma"]]],
	},
	{
		"dt": "Workflow",
		"filters": [
			[
				"name",
				"in",
				[
					"Course Withdrawal",
					"Recommendation Letter Workflow",
					"Culminating Project Workflow",
					"Course Schedule Lifecycle",
					"Course Enrollment Lifecycle",
					"Graduation Request Lifecycle",
					"Program Graduation Requirement Versioning",
					"Graduation Requirement Item",
				],
			]
		],
	},
	{
		"dt": "Workflow State",
		"filters": [
			[
				"name",
				"in",
				[
					"Draft",
					"Submitted",
					"Academic Review",
					"Academically Approved",
					"Financial Review",
					"Financially Approved",
					"Completed",
					"Rejected",
					"Requested",
					"Awaiting Response",
					"Under Review",
					"Approved",
					"Resend Required",
					"Proposal Submitted",
					"Proposal Approved",
					"Drafting",
					"Revisions Required",
					"Defended",
					"Open for Enrollment",
					"Enrollment Closed",
					"Grading",
					"Closed",
					"Cancelled",
					"Awaiting Payment",
					"Withdrawn",
					"Active",
					"Superseded",
					"Scheduled",
					"Retired",
					"Waitlisted",
					"Unseated",
					"Suspended",
					"Ended",
				],
			]
		],
	},
	{
		"dt": "Workflow Action Master",
		"filters": [
			[
				"name",
				"in",
				[
					"Submit",
					"Submit & Approve Academically",
					"Submit & Conclude",
					"Approve Academically & Conclude",
					"Send for Academic Review",
					"Approve Academically",
					"Send for Financial Review",
					"Approve Financially",
					"Complete",
					"Reject",
					"Approve",
					"Mark Awaiting Response",
					"Mark Submitted",
					"Send for Review",
					"Resend Request",
					"Submit Proposal",
					"Approve Proposal",
					"Begin Drafting",
					"Request Revisions",
					"Mark Defended",
					"Open Enrollment",
					"Close Enrollment",
					"Cancel Course",
					"Begin Grading",
					"Send Grades",
					"Submit & Skip Academic Review",
					"Submit & Complete",
					"Mark as Paid",
					"Activate",
					"Send for Final Review",
					"Return for Revisions",
					"Withdraw",
					"Retire",
					"Reactivate",
					"Join Waitlist",
					"Promote",
					"Release Seat Request",
					"Grant Directly",
					"Suspend",
					"End",
				],
			]
		],
	},
]


# Translation
# --------------------------------

# Make link fields search translated document names for these DocTypes
# Recommended only for DocTypes which have limited documents with untranslated names
# For example: Role, Gender, etc.
# translated_search_doctypes = []

# decisions/112 §6: an app that decides admissions for some programs adds
# `seminary_admission_deciders = ["its.module.claim"]`; `claim(program)` returns
# {"reviewers": [user], "due_date": date, "label": str} for a program it decides.

# An app with an inquiry form adds `seminary_applicant_prefill = ["its.module.prefill"]`, where
# `prefill(token)` returns the new application's contact and program values for a signed link it
# sent, or None; and `program_inquiry_route = ["its.module.route"]`, where `route(program)` returns
# where a program page's *Request information* leads.

# The portal's Help button (AppSidebar) is shown only when an installed app registers
# `seminary_portal_help`: a dotted path to a function returning {"available": bool, "label",
# "ask", "escalate", "name", "email"}, where "ask" and "escalate" are whitelisted methods taking
# (question, route) and (log, note). Seminary registers none.

# The signed-in Communication Preferences page lists links an installed app adds through
# `seminary_preference_links`: dotted paths called with (person) and returning
# [{"label", "url", "description"}], with labels already translated (privatedocs p033). The
# signed preferences link page (p031) shows none. Seminary registers none.

# Public forms (privatedocs p038): `seminary_public_form_guard` (dotted paths called with (form),
# returning what the page renders: honeypot, signed fields, captcha) and
# `seminary_public_form_check` (dotted paths called with (form, values); False drops the post as
# though it worked, an exception refuses it). See seminary/public_forms.py. An app whose page loads
# a script from elsewhere lists its origin in `seminary_csp_script_origins`. Seminary registers none.

# A Communication Trigger recipient may be an *Audience* another app keeps (privatedocs p034):
# `seminary_trigger_audiences` are dotted paths returning [{"value", "label"}], and
# `seminary_trigger_audience_members` are dotted paths called with (value, doc) returning the
# Person names in it, or None when the value is not theirs. Seminary registers neither.

# Lecture video streaming and downloads (seminary/seminary/video_stream.py): an app that streams
# uploaded videos registers `seminary_video_streams` and `seminary_video_downloads`, dotted paths
# called after Seminary's own file and lesson checks. Seminary registers neither, and plays the
# file from storage.

# Ordination tracks (decisions/126) use the same two extension points other apps use: courses of
# a track required for graduation hold up candidacy, and each declared track gets an audit section.
completion_checks = ["seminary.seminary.ordination.completion_check"]
program_audit_sections = ["seminary.seminary.ordination.audit_sections"]
