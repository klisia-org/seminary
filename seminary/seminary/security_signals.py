# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Security signals (privatedocs p030 §8).

Reads what Frappe and `security_log` already write and tells someone. Nothing
is blocked: a signal is a message, never a refusal.

## Kinds

The kind strings are a contract with the apps registered under the
`seminary_security_signal` hook; do not rename them.

- `bulk_export` -- Access Log rows (exports, prints, report downloads) per user
  in the last hour above Seminary Settings › *Export alert threshold*.
- `failed_logins` -- failed sign-ins (Activity Log, operation Login, status
  Failed) per user in the last hour above *Failed sign-in alert threshold*.
- `privileged_role` -- a user given System Manager or a staff role of p030 §1.
- `api_key` -- an API key or secret generated for a user.
- `two_factor_off` -- System Settings two-factor turned off, a staff role's
  two-factor flag cleared, or Seminary Settings › *Require two-factor sign-in
  for staff* turned off.

p030 also names "recorded denials per user above a threshold". The denial
counter in `security_log` is one redis integer per day and *kind*; it records
the actor only in the log line, not in anything that can be counted back per
user. That signal is not built rather than adding a second store for it.

## Delivery

`deliver(kind, summary, details)` calls every function named in the
`seminary_security_signal` hook as `fn(kind, summary, details) -> bool`. If no
handler is registered, or none returns True (a raise counts as False), the
signal is mailed to the site's enabled System Managers other than Administrator.
Every signal is also written to the `seminary.security` log.

## Why event kinds are enqueued, not queued for the scan

The three event kinds are detected in doc events and handed to the background
queue with `enqueue_after_commit`: the job exists only if the change that
raised it was committed, so a save that rolls back sends nothing, and no table
or cache list is needed to hold them until the hourly scan. The cost is that a
signal is lost if the queue itself is down, which also stops the scan.

## Dedupe

The hourly kinds remember, per kind, user and clock hour, that they were sent
(a cache key that outlives the hour), so a second run in the same hour does not
repeat them. Event kinds are one signal per event and are not deduplicated.
"""

from __future__ import annotations

import json
from datetime import timedelta

import frappe
from frappe import _
from frappe.query_builder.functions import Count
from frappe.utils import cint, escape_html, now_datetime

from seminary.seminary import security_log
from seminary.seminary.two_factor import STAFF_ROLES, SYNC_FLAG

HOOK = "seminary_security_signal"

BULK_EXPORT = "bulk_export"
PRIVILEGED_ROLE = "privileged_role"
API_KEY = "api_key"  # pragma: allowlist secret -- a signal kind, not a key
TWO_FACTOR_OFF = "two_factor_off"
FAILED_LOGINS = "failed_logins"
KINDS = (BULK_EXPORT, PRIVILEGED_ROLE, API_KEY, TWO_FACTOR_OFF, FAILED_LOGINS)

#: Roles whose grant is a signal: System Manager and the staff roles of p030 §1.
PRIVILEGED_ROLES = frozenset(STAFF_ROLES) | {"System Manager"}

DEFAULT_THRESHOLDS = {"export_alert_threshold": 50, "failed_login_alert_threshold": 10}

SENT_PREFIX = "seminary:security:signal_sent"
SENT_TTL = 2 * 60 * 60

_API_KEY_FLAG = "seminary_api_key_issued"  # pragma: allowlist secret -- a flag name


# ---------------------------------------------------------------- delivery


def deliver(kind: str, summary: str, details: dict | None = None) -> bool:
	"""Hand one signal to the registered handlers, or mail it. True when someone got it."""
	details = details or {}
	_log(kind, summary, details)
	delivered = False
	for path in frappe.get_hooks(HOOK):
		try:
			if frappe.get_attr(path)(kind, summary, details) is True:
				delivered = True
		except Exception:
			frappe.log_error(title=f"Security signal handler {path} failed")
	if delivered:
		return True
	return _mail(kind, summary, details)


def _log(kind: str, summary: str, details: dict) -> None:
	try:
		entry = {"signal": kind, "summary": summary}
		entry.update(security_log._safe_context(details))
		security_log.logger().warning(json.dumps(entry, default=str, sort_keys=True))
	except Exception:  # nosec B110 -- a log line must never stop the signal
		pass


def system_managers() -> list[str]:
	"""Enabled System Manager users, never Administrator or Guest."""
	holders = frappe.get_all(
		"Has Role",
		filters={
			"parenttype": "User",
			"role": "System Manager",
			"parent": ["not in", ["Administrator", "Guest"]],
		},
		pluck="parent",
		distinct=True,
	)
	if not holders:
		return []
	return frappe.get_all("User", filters={"name": ["in", holders], "enabled": 1}, pluck="name")


def _mail(kind: str, summary: str, details: dict) -> bool:
	recipients = system_managers()
	if not recipients:
		security_log.logger().warning(
			json.dumps({"signal": kind, "undelivered": "no System Manager to mail"}, sort_keys=True)
		)
		return False
	rows = "".join(
		f"<li>{escape_html(str(name))}: {escape_html(str(value))}</li>"
		for name, value in security_log._safe_context(details).items()
	)
	message = (
		f"<p>{escape_html(summary)}</p><ul>{rows}</ul><p>"
		+ escape_html(
			_(
				"This is a notice from the hourly security check. Nothing was blocked. If you did not "
				"expect it, check who did this and when."
			)
		)
		+ "</p>"
	)
	frappe.sendmail(
		recipients=recipients,
		subject=_("Security notice: {0}").format(summary),
		message=message,
	)
	return True


# ---------------------------------------------------------------- hourly scan


def scan() -> None:
	"""Hourly: exports and failed sign-ins per user in the last hour above their thresholds."""
	now = now_datetime()
	since = now - timedelta(hours=1)
	settings = frappe.get_single("Seminary Settings")

	threshold = _threshold(settings, "export_alert_threshold")
	if threshold > 0:
		for row in _counts_by_user("Access Log", since, threshold):
			_send_once(
				BULK_EXPORT,
				row.user,
				now,
				_("{0} exported or printed {1} times in the last hour").format(row.user, row.n),
				{"user": row.user, "count": row.n, "threshold": threshold, "since": str(since)},
			)

	threshold = _threshold(settings, "failed_login_alert_threshold")
	if threshold > 0:
		for row in _counts_by_user("Activity Log", since, threshold, failed_logins=True):
			_send_once(
				FAILED_LOGINS,
				row.user,
				now,
				_("{0} failed to sign in {1} times in the last hour").format(row.user, row.n),
				{"user": row.user, "count": row.n, "threshold": threshold, "since": str(since)},
			)


def _threshold(settings, fieldname: str) -> int:
	"""The saved threshold; the field's default when the site never saved one. 0 is off."""
	value = settings.get(fieldname)
	if value is None:
		return DEFAULT_THRESHOLDS[fieldname]
	return cint(value)


def _counts_by_user(doctype: str, since, threshold: int, failed_logins: bool = False) -> list:
	table = frappe.qb.DocType(doctype)
	query = (
		frappe.qb.from_(table)
		.select(table.user, Count("*").as_("n"))
		.where(table.creation >= since)
		.where(table.user.isnotnull())
		.groupby(table.user)
		.having(Count("*") > threshold)
	)
	if failed_logins:
		query = query.where(table.operation == "Login").where(table.status == "Failed")
	return query.run(as_dict=True)


def _send_once(kind: str, user: str, now, summary: str, details: dict) -> bool:
	key = f"{SENT_PREFIX}:{kind}:{user}:{now.strftime('%Y-%m-%d %H')}"
	if frappe.cache.get_value(key):
		return False
	frappe.cache.set_value(key, 1, expires_in_sec=SENT_TTL)
	deliver(kind, summary, details)
	return True


# ---------------------------------------------------------------- doc events


def _emit(kind: str, summary: str, details: dict) -> None:
	"""Send after the current transaction commits; nothing if it rolls back."""
	if frappe.flags.in_install or frappe.flags.in_migrate or frappe.flags.in_setup_wizard:
		return
	_enqueue(kind, summary, details)


def _enqueue(kind: str, summary: str, details: dict) -> None:
	# Other suites create staff users and commit; their signals would be mailed
	# to the test site's System Managers. The tests of this module patch this.
	if frappe.in_test:
		return
	frappe.enqueue(
		"seminary.seminary.security_signals.deliver",
		queue="short",
		enqueue_after_commit=True,
		kind=kind,
		summary=summary,
		details=details,
	)


def _actor() -> str:
	return frappe.session.user if getattr(frappe.local, "session", None) else "unknown"


def on_user_validate(doc, method=None) -> None:
	"""Note a freshly generated API secret before Frappe masks it on save."""
	secret = doc.get("api_secret")
	if secret and not doc.is_dummy_password(secret):
		doc.flags[_API_KEY_FLAG] = True


def on_user_update(doc, method=None) -> None:
	# A new user had no roles. Not the doc before save: the welcome mail's db_set
	# during the insert loads it from the row just written, roles and all.
	before = None if doc.flags.in_insert else doc.get_doc_before_save()
	had = {r.role for r in (before.get("roles") or [])} if before else set()
	granted = sorted(({r.role for r in doc.get("roles") or []} & PRIVILEGED_ROLES) - had)
	if granted and doc.name not in ("Administrator", "Guest"):
		_emit(
			PRIVILEGED_ROLE,
			_("{0} was given the role {1}").format(doc.name, ", ".join(granted)),
			{"user": doc.name, "roles": ", ".join(granted), "by": _actor()},
		)
	if doc.flags.get(_API_KEY_FLAG):
		doc.flags[_API_KEY_FLAG] = False
		_emit(
			API_KEY,
			_("An API key was issued for {0}").format(doc.name),
			{"user": doc.name, "by": _actor()},
		)


def _turned_off(doc, fieldname: str) -> bool:
	"""On before the save, off after it. A first save (nothing before) is not a change."""
	before = doc.get_doc_before_save()
	return before is not None and bool(cint(before.get(fieldname))) and not cint(doc.get(fieldname))


def on_role_update(doc, method=None) -> None:
	if frappe.flags.get(SYNC_FLAG) or doc.name not in STAFF_ROLES:
		return
	if _turned_off(doc, "two_factor_auth"):
		_emit(
			TWO_FACTOR_OFF,
			_("Two-factor sign-in is no longer asked of the role {0}").format(doc.name),
			{"setting": f"Role {doc.name}", "by": _actor()},
		)


def on_system_settings_update(doc, method=None) -> None:
	if _turned_off(doc, "enable_two_factor_auth"):
		_emit(
			TWO_FACTOR_OFF,
			_("Two-factor sign-in was turned off in System Settings"),
			{"setting": "System Settings", "by": _actor()},
		)


def on_seminary_settings_update(doc, method=None) -> None:
	if _turned_off(doc, "require_two_factor_for_staff"):
		_emit(
			TWO_FACTOR_OFF,
			_("Two-factor sign-in for staff was turned off in Seminary Settings"),
			{"setting": "Seminary Settings", "by": _actor()},
		)
