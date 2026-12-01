# Copyright (c) 2026, Klisia / SeminaryERP and contributors
# For license information, please see license.txt
"""Two-factor sign-in for staff (privatedocs p030 §1).

Seminary Settings › *Require two-factor sign-in for staff* turns Frappe's own
two-factor sign-in on and flags the staff roles of decisions/034, so every
staff user enrols an authenticator at their next sign-in. Students and other
portal roles are never flagged.

Frappe's System Settings, when `enable_two_factor_auth` goes from off to on,
flags the role *All* (`frappe.twofactor.toggle_two_factor_auth`), which would
ask every student for a second factor too. The previous value of *All* is put
back after the save, so only the staff roles below are asked.

Frappe 16 has no separate "e-mail fallback" setting: with the *OTP App* method
the authenticator's QR code link is e-mailed to the user on their first sign-in
(`frappe.twofactor.process_2fa_for_email`), which is the e-mail path there is.
"""

import frappe
from frappe.utils import cint

#: The staff roles of decisions/034. Pinned in tests/test_two_factor.py.
STAFF_ROLES = (
	"Registrar",
	"Seminary Manager",
	"Program Chair",
	"Bursar",
	"Instructor",
	"Advancement Officer",
	"Accounts User",
	"Accounts Manager",
	"System Manager",
)

METHOD = "OTP App"

#: Set while this module changes role flags itself, so the security signal for
#: a cleared role flag fires once for the setting, not once per role.
SYNC_FLAG = "seminary_two_factor_sync"


def staff_roles() -> list[str]:
	"""The staff roles that exist on this site (the Accounts roles need an accounting app)."""
	return frappe.get_all("Role", filters={"name": ["in", list(STAFF_ROLES)]}, pluck="name")


def on_settings_update(doc) -> None:
	"""Seminary Settings `on_update`: apply the setting when it changed."""
	if not doc.has_value_changed("require_two_factor_for_staff"):
		return
	if cint(doc.require_two_factor_for_staff):
		enable()
	else:
		_set_role_flags(0)


def enable() -> None:
	settings = frappe.get_single("System Settings")
	if not cint(settings.enable_two_factor_auth) or settings.two_factor_method != METHOD:
		all_flag = frappe.db.get_value("Role", "All", "two_factor_auth")
		settings.enable_two_factor_auth = 1
		settings.two_factor_method = METHOD
		settings.save(ignore_permissions=True)
		if all_flag is not None and cint(all_flag) != cint(
			frappe.db.get_value("Role", "All", "two_factor_auth")
		):
			frappe.db.set_value("Role", "All", "two_factor_auth", cint(all_flag))
	_set_role_flags(1)


def _set_role_flags(state: int) -> None:
	setattr(frappe.flags, SYNC_FLAG, True)
	try:
		for name in staff_roles():
			role = frappe.get_doc("Role", name)
			if cint(role.two_factor_auth) != state:
				role.two_factor_auth = state
				role.save(ignore_permissions=True)
	finally:
		setattr(frappe.flags, SYNC_FLAG, False)


def setup_check() -> tuple[int, int]:
	"""p024 setup step: the setting on, the system setting on, every staff role flagged."""
	roles = staff_roles()
	flagged = (
		frappe.get_all("Role", filters={"name": ["in", roles], "two_factor_auth": 1}, pluck="name")
		if roles
		else []
	)
	done = len(flagged)
	done += cint(frappe.db.get_single_value("Seminary Settings", "require_two_factor_for_staff"))
	done += cint(frappe.db.get_single_value("System Settings", "enable_two_factor_auth"))
	return done, len(roles) + 2
