import frappe

from seminary.seminary.api import get_application_payment_url


def get_context(context):
	"""Render the post-application thank-you page with the Application fee
	payment options. Reached via a redirect from the Student Applicant web
	form (after_save) with `?applicant=<name>` in the query string."""
	context.no_cache = 1
	context.title = frappe._("Application received")

	applicant_name = (frappe.form_dict.get("applicant") or "").strip()
	# The applicant's `access_key`, carried through the web form's redirect.
	# Without it a guest could reach any applicant's payment link by guessing
	# docnames (ADR 068 phase 3).
	key = (frappe.form_dict.get("key") or "").strip()
	context.applicant_name = applicant_name
	context.payment_data = None
	context.invalid_link = False
	context.waiver_pending = False

	context.application = None
	context.references = []
	if applicant_name:
		# Status and conditions, never the reviews (decisions/112 §9).
		from seminary.seminary.admissions import public_status

		context.application = public_status(applicant_name, key)
		# Each referee's status, never the reference (decisions/124 §5-6).
		context.references = []
		if context.application:
			from seminary.seminary import references

			context.references = references.for_applicant(applicant_name, key)
			context.access_key = key
			context.relations = [
				r
				for r in frappe.get_meta("Student Applicant Reference")
				.get_field("relation")
				.options.split("\n")
				if r
			]
		# While a fee waiver is being decided there is nothing to pay yet (decisions/113 §5).
		context.waiver_pending = bool(
			context.application and context.application.fee_waiver_status == "Requested"
		)
		if context.waiver_pending:
			return context
		try:
			context.payment_data = get_application_payment_url(applicant_name, key)
		except frappe.PermissionError:
			# Expected: a stale, mistyped or guessed link. One generic page for
			# "no such applicant" and "wrong key" alike (p005 A10-2). This used
			# to fall into the bare `except` below and write a full traceback to
			# Error Log, so hitting the URL in a loop filled the log -- a guest
			# could do it (p005 A10-1). Counting the denial is Phase 3 (A09-1,
			# the `seminary.security` logger).
			frappe.clear_last_message()
			context.invalid_link = True
		except frappe.RateLimitExceededError:
			# Too many tries on this applicant: the same page as a bad link, no log row.
			frappe.clear_last_message()
			context.invalid_link = True
		except frappe.ValidationError:
			# A financial backend refusing (no fee set up, missing account). Worth a log
			# row for staff; anything unexpected is left to Frappe's own error page.
			frappe.log_error(title="applicant_payment.get_context")
			frappe.clear_last_message()
			context.invalid_link = True
	elif frappe.form_dict.get("applicant") is not None:
		context.invalid_link = True

	return context
