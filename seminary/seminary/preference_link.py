# Copyright (c) 2026, Murilo Melo and contributors
# For license information, please see license.txt
"""A link to change someone's communication preferences without signing in (p031).

Most people the school writes to (donors, alumni, inquirers) have no login, so any
email can carry `preferences_url(person)`. The token names one Person and an expiry
and is signed with the site's encryption key, so nothing is stored and a link cannot
be altered to reach someone else. It is a bearer credential: anyone holding the email
can use it, so it only changes consent, never addresses, and expires.
"""

import base64
import datetime
import hashlib
import hmac
import time

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import get_url
from frappe.utils.password import get_encryption_key

from seminary.seminary import comms

LINK_DAYS = 90
ROUTE = "/seminary/preference-link"
SOURCE = "link"


def _b64(raw: bytes) -> str:
	return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _unb64(text: str) -> bytes:
	return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def _sign(payload: str) -> str:
	key = get_encryption_key().encode()
	return _b64(hmac.new(key, f"preference-link:{payload}".encode(), hashlib.sha256).digest())


def make_token(person: str, days: int = LINK_DAYS) -> str:
	payload = f"{person}|{int(time.time()) + days * 86400}"
	return f"{_b64(payload.encode())}.{_sign(payload)}"


def preferences_url(person: str) -> str:
	"""The absolute link to put in an email to this Person."""
	return get_url(f"{ROUTE}?token={make_token(person)}")


def person_from_token(token: str | None) -> str:
	"""The Person a valid, unexpired token names. A malformed, tampered or expired
	token and a deleted Person fail alike, so the endpoint reveals nothing."""
	invalid = _("This link is invalid or has expired.")
	try:
		encoded, signature = (token or "").split(".", 1)
		payload = _unb64(encoded).decode()
		person, expires = payload.rsplit("|", 1)
		expires = int(expires)
	except Exception:
		frappe.throw(invalid, frappe.PermissionError)
	if not hmac.compare_digest(signature, _sign(payload)) or expires < time.time():
		frappe.throw(invalid, frappe.PermissionError)
	if not frappe.db.exists("Person", person):
		frappe.throw(invalid, frappe.PermissionError)
	return person


def _view(person_name: str, token: str) -> dict:
	person = frappe.get_doc("Person", person_name)
	expires = int(_unb64(token.split(".", 1)[0]).decode().rsplit("|", 1)[1])
	return {
		"first_name": person.first_name or person.full_name,
		"channels": frappe.get_all(
			"Communication Channel", filters={"enabled": 1}, pluck="name", order_by="creation asc"
		),
		"categories": list(comms.PREF_CATEGORIES),
		"consents": {f"{r.channel}::{r.category}": r.status for r in person.consents},
		"recorded": comms.recorded_consents(person),
		"expires_on": datetime.date.fromtimestamp(expires).isoformat(),
	}


# Guest by design: the signed token is checked first; rate-limited per address.
@frappe.whitelist(allow_guest=True)  # nosemgrep
@rate_limit(limit=60, seconds=3600)
def get_link_preferences(token: str):
	return _view(person_from_token(token), token)


# Guest by design: the signed token is checked first; rate-limited per address.
@frappe.whitelist(allow_guest=True, methods=["POST"])  # nosemgrep
@rate_limit(limit=30, seconds=3600)
def update_link_preferences(token: str, consents=None):
	"""consents: [{channel, category, status}]. Emergency is always delivered, so
	it is not offered and is ignored here."""
	person_name = person_from_token(token)
	if isinstance(consents, str):
		consents = frappe.parse_json(consents)
	consents = [c for c in consents or [] if c.get("category") != "Emergency"]
	person = frappe.get_doc("Person", person_name)
	comms.apply_consents(person, consents, source=SOURCE)
	person.save(ignore_permissions=True)
	return _view(person_name, token)


# Guest by design: it only ever emails the address already on record, and says the
# same thing whether or not one matched. Rate-limited per address and per email.
@frappe.whitelist(allow_guest=True, methods=["POST"])  # nosemgrep
@rate_limit(limit=10, seconds=3600)
@rate_limit(key="email", limit=3, seconds=3600, ip_based=False)
def request_link(email: str):
	"""Email a fresh preferences link to the Person whose primary email this is."""
	from seminary.public_forms import check

	if not check("preference-link"):
		return
	email = (email or "").strip().lower()
	person = email and frappe.db.get_value("Person", {"primary_email": email}, "name")
	if person:
		comms.send_message(
			channel=comms.EMAIL_CHANNEL,
			person=person,
			to_address=email,
			category="Transactional",
			subject=_("Your communication preferences"),
			message='<p>{0}</p><p><a href="{1}">{2}</a></p><p>{3}</p>'.format(
				_("Use this link to choose what we may send you, and where."),
				preferences_url(person),
				_("Choose what we send you"),
				_(
					"The link works for {0} days. If you did not ask for it, you can ignore this email."
				).format(LINK_DAYS),
			),
			dedupe_key=f"preference-link:{person}:{frappe.utils.today()}",
		)
	return {"sent": True}
