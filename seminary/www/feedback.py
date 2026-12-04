import frappe

from seminary.seminary import feedback_activities


def get_context(context):
	"""A feedback contact's page (decisions/128 §4), reached from the link in their email.

	Guest-reachable on purpose: contacts are church members, supervisors and
	friends with no account. The token is the authorization and opens one
	request. A wrong, old, expired or already used link gets the same page, so
	the page can't be used to learn which requests exist."""
	context.no_cache = 1
	context.title = frappe._("Feedback")
	context.token = (frappe.form_dict.get("token") or "").strip()
	context.request = feedback_activities.page(context.token)
	context.expires = (
		frappe.format(context.request.expires_on, "Date")
		if context.request and context.request.expires_on
		else None
	)
	return context
