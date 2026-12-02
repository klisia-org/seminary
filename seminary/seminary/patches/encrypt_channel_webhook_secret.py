"""Move a Channel Provider Account's `webhook_secret` out of the plain-text Extra
Settings JSON into the encrypted Webhook Secret field (security review Low,
2026-11-30). Telegram's secret already moved in migrate_channel_provider_settings.

Written at the database level so an account whose provider adapter is no longer
installed (which would fail `validate`) is still cleaned. Idempotent.
"""

import frappe
from frappe.utils.password import set_encrypted_password

from seminary.seminary.doctype.channel_provider_account.channel_provider_account import (
	GENERIC_WEBHOOK_SECRET,
	config_fields,
	pop_json_webhook_secret,
)

DOCTYPE = "Channel Provider Account"


def execute():
	if not frappe.db.has_column(DOCTYPE, "webhook_secret"):
		return
	for row in frappe.get_all(
		DOCTYPE,
		filters={"settings": ("like", "%webhook_secret%")},
		fields=["name", "provider", "settings", "webhook_secret"],
	):
		if GENERIC_WEBHOOK_SECRET not in config_fields(row.provider):
			continue
		secret, settings = pop_json_webhook_secret(row.settings)
		if secret is None:
			continue
		values = {"settings": settings}
		if not row.webhook_secret:
			set_encrypted_password(DOCTYPE, row.name, secret, "webhook_secret")
			values["webhook_secret"] = "*" * len(secret)
		frappe.db.set_value(DOCTYPE, row.name, values, update_modified=False)
