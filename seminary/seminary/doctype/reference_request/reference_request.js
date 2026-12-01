// Copyright (c) 2026, Klisia / SeminaryERP and contributors
// For license information, please see license.txt

// Staff actions on a reference (decisions/124 §7): send the link again, record
// a reference that came by post or email, or waive it with a reason.
frappe.ui.form.on("Reference Request", {
	refresh(frm) {
		frm.disable_save();
		if (frm.is_new()) return;
		const staff = frappe.user.has_role(["Registrar", "Seminary Manager", "System Manager"]);
		if (!staff) return;
		const open = ["Requested", "Expired", "Declined"].includes(frm.doc.status);
		if (["Requested", "Expired"].includes(frm.doc.status) && frm.doc.email) {
			frm.add_custom_button(__("Send Link Again"), () =>
				frappe.confirm(
					__("Send {0} a new link? Earlier links stop working.", [frm.doc.full_name]),
					() =>
						frappe
							.call("seminary.seminary.references.resend", { name: frm.doc.name })
							.then(() => {
								frappe.show_alert({ message: __("Sent"), indicator: "green" });
								frm.reload_doc();
							})
				)
			);
		}
		if (!open) return;
		frm.add_custom_button(__("Record Received"), () => {
			const d = new frappe.ui.Dialog({
				title: __("Record a reference received by post or email"),
				fields: [
					{
						fieldname: "file_url",
						fieldtype: "Attach",
						label: __("Letter"),
					},
					{
						fieldname: "note",
						fieldtype: "Small Text",
						label: __("Note"),
						description: __("How the reference was given, if there is no letter."),
					},
				],
				primary_action_label: __("Record"),
				primary_action(values) {
					frappe
						.call("seminary.seminary.references.record_received", {
							name: frm.doc.name,
							file_url: values.file_url || null,
							note: values.note || null,
						})
						.then(() => {
							d.hide();
							frm.reload_doc();
						});
				},
			});
			d.show();
		});
		frm.add_custom_button(__("Waive"), () =>
			frappe.prompt(
				{
					fieldname: "reason",
					fieldtype: "Small Text",
					label: __("Why is this reference not needed?"),
					reqd: 1,
				},
				(values) =>
					frappe
						.call("seminary.seminary.references.waive", {
							name: frm.doc.name,
							reason: values.reason,
						})
						.then(() => frm.reload_doc()),
				__("Waive this reference"),
				__("Waive")
			)
		);
	},
});
