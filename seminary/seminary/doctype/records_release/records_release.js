// Copyright (c) 2026, Klisia / SeminaryERP and contributors
// For license information, please see license.txt
// privatedocs p030 §3: the basis list is Student consent plus what other apps add.

frappe.ui.form.on("Records Release", {
	onload(frm) {
		frappe.call("seminary.privacy.release_bases").then((r) => {
			frm.set_df_property("basis", "options", r.message || []);
		});
	},
});
