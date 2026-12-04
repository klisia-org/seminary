# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Links that open one record without an account (decisions/124 §3, 128 §4).

A token is `<record name>_<secret>`. Only sha256 hashes of secrets are stored,
in the record's `token_hashes` field, one per line, and the last `KEEP` stay
valid, so a reminder (which carries a new link) does not break the link in the
first email. A wrong, old or cleared token opens nothing, and callers answer
every such case the same way, so a link can't be used to learn which records
exist.
"""

import hashlib
import hmac

import frappe
from frappe.utils import cstr

KEEP = 3


def hash_secret(secret):
	return hashlib.sha256(cstr(secret).encode()).hexdigest()


def issue(doc, keep_old=True):
	"""A new link for the record. Earlier links stay valid unless keep_old is False."""
	secret = frappe.generate_hash(length=40)
	hashes = [h for h in cstr(doc.token_hashes).split() if h] if keep_old else []
	hashes = ([*hashes, hash_secret(secret)])[-KEEP:]
	doc.db_set("token_hashes", "\n".join(hashes), update_modified=False)
	return f"{doc.name}_{secret}"


def clear(doc):
	doc.db_set("token_hashes", None, update_modified=False)


def matches(token, stored_hashes):
	"""The record name a token names, when its secret is one of the stored hashes."""
	name, _sep, secret = cstr(token).strip().partition("_")
	if not (name and secret and stored_hashes):
		return None
	digest = hash_secret(secret)
	if any(hmac.compare_digest(digest, h) for h in cstr(stored_hashes).split() if h):
		return name
	return None


def record_name(token):
	return cstr(token).strip().partition("_")[0]


def digest(token):
	"""A hash of the token's secret, safe to keep in a readable dedupe key."""
	return hash_secret(cstr(token).partition("_")[2])
