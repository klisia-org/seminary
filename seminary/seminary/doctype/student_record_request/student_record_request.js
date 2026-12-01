// Copyright (c) 2026, Klisia / SeminaryERP and contributors
// For license information, please see license.txt
// privatedocs p030 §5: the registrar answers within 45 days; the student or the registrar withdraws.

frappe.ui.form.on("Student Record Request", {
	setup(frm) {
		frm.set_query("record_doctype", () => ({
			filters: {
				name: [
					"in",
					[
						"Student",
						"Program Enrollment",
						"Scheduled Course Roster",
						"Student Attendance",
						"Chapel Attendance",
						"Disciplinary Incident",
						"Student Log",
						"Transcript Request",
						"Recommendation Letter",
						"Graduation Request",
						"Withdrawal Request",
					],
				],
			},
		}));
	},
	refresh(frm) {
		if (frm.is_new() || frm.doc.status !== "Open") return;
		const registrar = ["Registrar", "Seminary Manager", "System Manager"].some((r) =>
			frappe.user_roles.includes(r)
		);
		if (!registrar) return;
		frm.add_custom_button(__("Decide"), () => {
			const options =
				frm.doc.kind === "Amend"
					? ["Granted", "Amended", "Refused"]
					: ["Granted", "Refused"];
			frappe.prompt(
				[
					{
						fieldname: "decision",
						fieldtype: "Select",
						label: __("Decision"),
						options: options,
						reqd: 1,
					},
					{
						fieldname: "answer",
						fieldtype: "Small Text",
						label: __("Answer to the student"),
						reqd: 1,
					},
				],
				(v) =>
					frappe
						.call("seminary.privacy.decide_record_request", {
							name: frm.doc.name,
							decision: v.decision,
							answer: v.answer,
						})
						.then(() => frm.reload_doc()),
				__("Answer the Request")
			);
		});
		frm.add_custom_button(__("Withdraw"), () =>
			frappe
				.call("seminary.privacy.withdraw_record_request", { name: frm.doc.name })
				.then(() => frm.reload_doc())
		);
	},
});
