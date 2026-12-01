// Copyright (c) 2026, Klisia / SeminaryERP and contributors
// For license information, please see license.txt
// privatedocs p030 §4: a disclosure is never edited once logged.

frappe.ui.form.on("Disclosure Log", {
	refresh(frm) {
		if (!frm.is_new()) frm.disable_form();
	},
});
