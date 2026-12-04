// Copyright (c) 2026, Murilo Melo and contributors
// For license information, please see license.txt

// The Audience recipient type offers the groups installed apps declare (privatedocs p034).
frappe.ui.form.on("Communication Trigger", {
	onload(frm) {
		frappe
			.call("seminary.seminary.communication_triggers.audience_options")
			.then(({ message }) => {
				const grid = frm.fields_dict.recipients.grid;
				grid.update_docfield_property(
					"audience",
					"options",
					(message || []).map((row) => ({ value: row.value, label: row.label }))
				);
			});
	},
});
