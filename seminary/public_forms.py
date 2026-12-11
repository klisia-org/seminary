"""Spam checks for public forms (privatedocs p038).

A public form is one anyone who has its address can post to: no sign-in and no token in a link.
Seminary keeps no checks of its own. An installed app registers them:

- `seminary_public_form_guard`: dotted paths called with `(form)`, returning a dict the page needs
  to render the checks. The dicts are merged. Keys the client understands:
  `honeypot` (the name of a hidden field a person never fills), `fields` ({name: value} posted back
  unchanged) and `captcha` ({"script", "api", "site_key", "field"}: a widget whose global `api`
  has `render(el, {sitekey, callback})`, and the field its answer is posted in).
- `seminary_public_form_check`: dotted paths called with `(form, values)`, `values` being what was
  posted. Return False to drop the post while answering as though it worked; raise to refuse it.

`form` is a short name such as "returning-student", so an app can treat forms differently. The
client half is /assets/seminary/js/public_form_guard.js, and `PublicFormGuard` in portal-shell.
"""

import frappe
from frappe.rate_limiter import rate_limit


@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep
@rate_limit(limit=60, seconds=60)
def get_guard(form: str) -> dict:
	"""What a public form's page renders for the checks. Empty when no app registers any."""
	return guard(form)


def guard(form: str) -> dict:
	out = {}
	for path in frappe.get_hooks("seminary_public_form_guard") or []:
		out.update(frappe.get_attr(path)(form=form) or {})
	return out


def check(form: str, values: dict | None = None) -> bool:
	"""True when the post may go on; False when it should be dropped as though it worked.

	Runs only for a web request: a server-side call, a job or a test calling the endpoint's function
	directly posts no form, so there is nothing to check."""
	if not getattr(frappe.local, "request", None):
		return True
	values = frappe.local.form_dict if values is None else values
	for path in frappe.get_hooks("seminary_public_form_check") or []:
		if frappe.get_attr(path)(form=form, values=values) is False:
			return False
	return True
