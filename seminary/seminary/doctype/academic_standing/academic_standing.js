// Copyright (c) 2026, Klisia / SeminaryERP and contributors
// For license information, please see license.txt

frappe.ui.form.on("Academic Standing", {
	setup(frm) {
		frm.set_query("program_enrollment", () => ({ filters: { docstatus: 1 } }));
	},
});
