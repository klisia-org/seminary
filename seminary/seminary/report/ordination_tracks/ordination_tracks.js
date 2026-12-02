// Copyright (c) 2026, Klisia / SeminaryERP and contributors
// For license information, please see license.txt

frappe.query_reports["Ordination Tracks"] = {
	onload(report) {
		report.get_filter("denomination").df.get_query = () => ({
			filters: { partner_type: "Denomination" },
		});
	},
};
