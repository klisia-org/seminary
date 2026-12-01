import frappe

from seminary.seminary import references


def get_context(context):
	"""A referee's page (decisions/124 §3), reached from the link in their email.

	Guest-reachable on purpose: referees are pastors and church leaders who
	have no account. The token is the authorization and opens one request. A
	wrong, old, expired or already used link gets the same page, so the page
	can't be used to learn which requests exist."""
	context.no_cache = 1
	context.title = frappe._("Reference")
	context.token = (frappe.form_dict.get("token") or "").strip()
	context.request = references.page(context.token)
	context.expires = (
		frappe.format(context.request.expires_on, "Date")
		if context.request and context.request.expires_on
		else None
	)
	context.letter_extensions = ",".join("." + e for e in references.LETTER_EXTENSIONS)
	return context
