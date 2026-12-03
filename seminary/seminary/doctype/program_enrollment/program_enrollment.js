// Copyright (c) 2016, Frappe and contributors
// For license information, please see license.txt

frappe.ui.form.on("Program Enrollment", {
	onload: function (frm) {
		frm.set_query("program", function () {
			frm.set_query("course", "courses", function () {
				return {
					query: "seminary.seminary.doctype.program_enrollment.program_enrollment.get_program_courses",
					filters: {
						program: frm.doc.program,
					},
				};
			});
		});
		frm.set_query("emphasis_track", "emphases", function () {
			return {
				query: "seminary.seminary.doctype.program_enrollment.program_enrollment.get_emphasis",
				filters: {
					program: frm.doc.program,
				},
			};
		});
	},
	on_save: function (frm) {
		// Payer rows are owned by the billing app; with none active there are no
		// payer rows, so skip the payer build entirely. Saving brings fees added to
		// the program since into the enrollment's payer rows.
		if (!frappe.boot.billing_app) return;
		frm.call("get_payers")
			.fail(() => {
				frappe.msgprint("Error adding payers");
			})
			.then(() => {
				frm.reload_doc();
			});
	},
	refresh(frm) {
		// Restrict the graduation-requirement choice dropdowns to the options the
		// library item actually allows (the backend re-validates on save — see
		// graduation.apply_sgr_choices). Scoped per row by its source GRI.
		frm.set_query("chosen_option", "graduation_requirements", function (doc, cdt, cdn) {
			const row = locals[cdt][cdn];
			return {
				query: "seminary.seminary.graduation.get_choose_option_items",
				filters: { grad_requirement_item: row.grad_requirement_item },
			};
		});
		frm.set_query("chosen_project_type", "graduation_requirements", function (doc, cdt, cdn) {
			const row = locals[cdt][cdn];
			return {
				query: "seminary.seminary.graduation.get_allowed_culm_types",
				filters: { grad_requirement_item: row.grad_requirement_item },
			};
		});

		// Leveling (ADR 058): profile picker scoped to this program (or global),
		// and the gating-assessment picker restricted to Manual Verification GRIs.
		frm.set_query("leveling_profile", () => ({
			filters: [
				["disabled", "=", 0],
				["program", "in", [frm.doc.program, ""]],
			],
		}));
		frm.set_query("gating_assessment", "leveling", () => ({
			filters: { requirement_type: "Manual Verification" },
		}));

		render_cohort_mentors(frm);

		if (frm.doc.docstatus === 1) {
			// The Payers (billing) view is an oikonomos-only doctype; hide the
			// button on a Frappe-only seminary.
			if (frappe.boot.versions.oikonomos) {
				frm.add_custom_button(__("Payers for this Program"), function () {
					frappe.set_route("Form", "Payers Fee Category PE", frm.doc.name);
				}).css({
					color: "white",
					background: "#0d3049",
					"font-weight": "700",
					"border-radius": "5px",
					padding: "5px 10px",
					"margin-right": "10px",
				});
			}

			frm.add_custom_button(__("View Full Audit"), function () {
				show_full_audit(frm);
			});

			if (frappe.model.can_create("Academic Standing")) {
				frm.add_custom_button(
					__("Record Standing"),
					function () {
						const suggested = {
							"Probation due": "Probation",
							"Suspension due": "Suspension",
							"Good standing due": "Good Standing",
						}[frm.doc.standing_flag];
						frappe.new_doc("Academic Standing", {
							program_enrollment: frm.doc.name,
							academic_term: frm.doc.standing_flag_term || undefined,
							standing: suggested || undefined,
						});
					},
					__("Actions")
				);
			}

			frm.add_custom_button(
				__("Schedule Required Event"),
				function () {
					schedule_requirement_event(frm);
				},
				__("Graduation")
			);

			// Leveling / advanced standing (ADR 058)
			frm.add_custom_button(
				__("Apply Leveling Profile"),
				function () {
					apply_leveling_profile(frm);
				},
				__("Leveling")
			);
			frm.add_custom_button(
				__("Resolve Leveling Plan"),
				function () {
					frappe
						.call({
							method: "seminary.seminary.leveling.resolve_leveling_plan",
							args: { program_enrollment: frm.doc.name },
						})
						.then(() => frm.reload_doc());
				},
				__("Leveling")
			);

			// Program-status lifecycle actions (see program_status.py / ADR 030)
			const TERMINAL = ["Withdrawn", "Dismissed", "Graduated", "Transferred"];
			const status = frm.doc.status || "Active";

			if (!TERMINAL.includes(status)) {
				frm.add_custom_button(
					__("Separate / Withdraw from Program"),
					function () {
						separate_from_program(frm);
					},
					__("Status")
				);
			}
			if (status === "Active") {
				frm.add_custom_button(
					__("Place on Leave of Absence"),
					function () {
						place_on_leave(frm);
					},
					__("Status")
				);
			}
			// Send Grades moves the term; this is the registrar's exception
			// (decisions/084 §4).
			if (
				!TERMINAL.includes(status) &&
				frappe.user.has_role(["Registrar", "Seminary Manager", "System Manager"])
			) {
				frm.add_custom_button(
					__("Change Term"),
					function () {
						change_term(frm);
					},
					__("Status")
				);
			}
			if (status === "Leave of Absence") {
				frm.add_custom_button(
					__("Return from Leave"),
					function () {
						frappe.call({
							method: "seminary.seminary.program_status.return_from_leave_action",
							args: { program_enrollment: frm.doc.name },
							freeze: true,
							callback: () => frm.reload_doc(),
						});
					},
					__("Status")
				);
			}
		}

		// Populate inline audit summary
		if (frm.doc.program && frm.doc.docstatus === 1) {
			frappe.call({
				method: "seminary.seminary.api.get_program_audit",
				args: { program_enrollment: frm.doc.name },
				callback: function (r) {
					if (r.message) {
						render_audit_summary(frm, r.message);
						maybe_add_alumni_button(frm, r.message);
					}
				},
			});
		}
	},
});

function maybe_add_alumni_button(frm, audit) {
	if (!audit.graduation_eligible) return;

	frm.add_custom_button(
		__("Mark as Alumni"),
		function () {
			frappe.confirm(
				__("Create an Alumni Profile for {0} and grant them the Alumni role?", [
					frm.doc.student_name,
				]),
				function () {
					frappe.call({
						method: "seminary.alumni.api.mark_as_alumni",
						args: { program_enrollment: frm.doc.name },
						freeze: true,
						freeze_message: __("Creating alumni profile..."),
						callback: function (r) {
							if (!r.message) return;
							if (r.message.already_existed) {
								frappe.msgprint({
									title: __("Already an Alumnus"),
									message: __("This student already has an alumni profile."),
									indicator: "orange",
								});
							} else {
								frappe.show_alert({
									message: __("Alumni profile created."),
									indicator: "green",
								});
							}
							frappe.set_route("Form", "Alumni Profile", r.message.name);
						},
					});
				}
			);
		},
		__("Graduation")
	);
}

function render_audit_summary(frm, audit) {
	let pct = audit.effective_credits_required
		? Math.round((audit.credits_earned / audit.effective_credits_required) * 100)
		: 0;
	pct = Math.min(pct, 100);

	// Card style shared across all summary cards
	let card =
		'style="border:1px solid #e5e7eb;border-radius:8px;padding:12px 16px;background:#fff;min-width:180px"';
	let bar_bg = 'style="background:#e5e7eb;border-radius:4px;height:8px;margin-top:6px"';

	function progress_bar(percent, color) {
		return (
			"<div " +
			bar_bg +
			">" +
			'<div style="background:' +
			(color || "#4b5563") +
			";border-radius:4px;height:8px;width:" +
			percent +
			'%"></div>' +
			"</div>"
		);
	}

	// Graduation eligibility banner
	let grad_bg = audit.graduation_eligible ? "#f0fdf4" : "#fff7ed";
	let grad_color = audit.graduation_eligible ? "#16a34a" : "#ea580c";
	let grad_text = audit.graduation_eligible
		? __("Eligible for Graduation")
		: __("Not Yet Eligible for Graduation");

	let html = '<div style="padding:8px 0">';
	html +=
		'<div style="padding:8px 12px;border-radius:6px;margin-bottom:12px;font-weight:600;color:' +
		grad_color +
		";background:" +
		grad_bg +
		'">' +
		grad_text +
		(audit.catalog_year
			? ' <span style="font-weight:400;color:#6b7280">· ' +
			  audit_catalog_html(audit) +
			  "</span>"
			: "") +
		audit_blocking_html(audit) +
		"</div>";

	// Cards row
	html += '<div style="display:flex;flex-wrap:wrap;gap:12px;margin-bottom:12px">';

	// Program Credits card
	if (audit.program_type === "Credits-based") {
		html +=
			"<div " +
			card +
			">" +
			'<div style="font-size:12px;color:#6b7280;margin-bottom:2px">' +
			__("Program Credits") +
			"</div>" +
			'<div style="font-size:18px;font-weight:700;color:#1f2937">' +
			audit.credits_earned +
			" / " +
			audit.effective_credits_required +
			"</div>" +
			progress_bar(pct) +
			(audit.transfer_credits_earned
				? '<div style="margin-top:4px;font-size:11px;color:#6b7280">' +
				  __("{0} of them transfer credits", [audit.transfer_credits_earned]) +
				  "</div>"
				: "") +
			"</div>";
	}

	// Terms card
	if (audit.program_type === "Time-based") {
		let termPct = audit.terms_required
			? Math.min(Math.round((audit.current_term / audit.terms_required) * 100), 100)
			: 0;
		html +=
			"<div " +
			card +
			">" +
			'<div style="font-size:12px;color:#6b7280;margin-bottom:2px">' +
			__("Term Progress") +
			"</div>" +
			'<div style="font-size:18px;font-weight:700;color:#1f2937">' +
			__("Term") +
			" " +
			audit.current_term +
			" " +
			__("of") +
			" " +
			audit.terms_required +
			"</div>" +
			progress_bar(termPct) +
			"</div>";
	}

	// Emphasis cards
	(audit.emphases || []).forEach(function (emph) {
		let ePct = emph.credits_required
			? Math.min(Math.round((emph.credits_capped / emph.credits_required) * 100), 100)
			: 0;
		html +=
			"<div " +
			card +
			">" +
			'<div style="font-size:12px;color:#6b7280;margin-bottom:2px">' +
			emph.track_name +
			"</div>" +
			'<div style="font-size:18px;font-weight:700;color:#1f2937">' +
			emph.credits_capped +
			" / " +
			emph.credits_required;
		if (emph.max_credits > 0) {
			html +=
				' <span style="font-size:11px;color:#9ca3af;font-weight:400">(' +
				__("cap") +
				": " +
				emph.max_credits +
				")</span>";
		}
		html += "</div>" + progress_bar(ePct);
		if (emph.mandatory_remaining.length) {
			html +=
				'<div style="margin-top:4px;font-size:11px;color:#ea580c">' +
				__("Remaining") +
				": " +
				emph.mandatory_remaining.join(", ") +
				"</div>";
		}
		html += "</div>";
	});

	// Elective Credits card
	let elec_earned = audit.elective_credits_earned != null ? audit.elective_credits_earned : 0;
	let elec_needed = audit.elective_credits_needed != null ? audit.elective_credits_needed : "—";
	html +=
		"<div " +
		card +
		">" +
		'<div style="font-size:12px;color:#6b7280;margin-bottom:2px">' +
		__("Elective Credits") +
		"</div>" +
		'<div style="font-size:18px;font-weight:700;color:#1f2937">' +
		elec_earned +
		" / " +
		elec_needed +
		"</div></div>";

	// Limits card (decisions/117 §3)
	if (audit.limits && audit.limits.length) {
		html +=
			"<div " +
			card +
			">" +
			'<div style="font-size:12px;color:#6b7280;margin-bottom:2px">' +
			__("Limits") +
			"</div>";
		audit.limits.forEach(function (limit) {
			html +=
				'<div style="display:flex;justify-content:space-between;gap:12px;font-size:12px">' +
				"<span>" +
				audit_esc(limit.label) +
				'</span><span style="font-weight:600;color:' +
				audit_limit_color(limit) +
				'" title="' +
				audit_esc(limit.detail || "") +
				'">' +
				audit_esc(audit_limit_value(limit)) +
				"</span></div>";
		});
		html += "</div>";
	}

	html += "</div>"; // close cards row
	html += "</div>";
	frm.fields_dict.audit_summary.$wrapper.html(html);
}

function show_full_audit(frm) {
	frappe.call({
		method: "seminary.seminary.api.get_program_audit",
		args: { program_enrollment: frm.doc.name },
		callback: function (r) {
			if (!r.message) return;
			let audit = r.message;

			// The school's letter head comes rendered with the audit (Jinja and all).
			Promise.resolve(audit.letterhead || "").then(function (letterhead_html) {
				let today = frappe.datetime.nowdate();
				let html = '<div id="audit-print-content">';

				if (letterhead_html) {
					// An image letter head is scaled to the page, never cropped.
					html +=
						'<div class="audit-letterhead" style="margin-bottom:12px">' +
						letterhead_html +
						"</div>";
				}

				// Header with student info
				html +=
					'<div style="margin-bottom:12px">' +
					'<h3 style="margin:0">' +
					__("Program Audit") +
					": " +
					(audit.student_name || "") +
					"</h3>" +
					'<p style="margin:2px 0;color:#666">' +
					__("Program") +
					": " +
					audit.program +
					(audit.catalog_year ? " | " + audit_catalog_html(audit) : "") +
					" | " +
					__("Generated on") +
					": " +
					today +
					"</p>" +
					"</div>";

				// Graduation status
				let grad_color = audit.graduation_eligible ? "#16a34a" : "#ea580c";
				let grad_text = audit.graduation_eligible
					? __("Eligible for Graduation")
					: __("Not Yet Eligible for Graduation");
				html +=
					'<div style="margin-bottom:12px;padding:8px 12px;border-radius:4px;font-weight:bold;color:' +
					grad_color +
					";background:" +
					(audit.graduation_eligible ? "#f0fdf4" : "#fff7ed") +
					'">' +
					grad_text +
					audit_blocking_html(audit) +
					"</div>";

				// Credits summary
				if (audit.program_type === "Credits-based") {
					html +=
						"<p><strong>" +
						__("Credits") +
						":</strong> " +
						audit.credits_earned +
						" / " +
						audit.effective_credits_required +
						(audit.transfer_credits_earned
							? " (" +
							  __("{0} of them transfer credits", [audit.transfer_credits_earned]) +
							  ")"
							: "") +
						"</p>";
				}
				if (audit.program_type === "Time-based") {
					html +=
						"<p><strong>" +
						__("Term") +
						":</strong> " +
						audit.current_term +
						" / " +
						audit.terms_required +
						"</p>";
				}

				// Program mandatory courses table
				if (audit.mandatory_courses && audit.mandatory_courses.length) {
					html += "<h4>" + __("Program Requirements") + "</h4>";
					html +=
						'<table class="table table-bordered table-condensed">' +
						"<thead><tr><th>" +
						__("Course") +
						"</th><th>" +
						__("Credits") +
						"</th>" +
						"<th>" +
						__("Status") +
						"</th><th>" +
						__("Grade") +
						"</th></tr></thead><tbody>";

					audit.mandatory_courses.forEach(function (mc) {
						let color =
							mc.status === "Completed"
								? "green"
								: mc.status === "In Progress"
								? "orange"
								: "gray";
						html +=
							"<tr><td>" +
							(mc.course_name || mc.course) +
							"</td>" +
							"<td>" +
							(mc.credits || "") +
							"</td>" +
							'<td style="color:' +
							color +
							';font-weight:bold">' +
							mc.status +
							audit_transfer_note(mc.transfer) +
							"</td>" +
							"<td>" +
							(mc.grade_code || "") +
							"</td></tr>";
					});
					html += "</tbody></table>";
				}

				// Emphasis details with track mandatory courses
				(audit.emphases || []).forEach(function (emph) {
					html += "<h4>" + __("Track Requirements") + ": " + emph.track_name + "</h4>";
					html +=
						'<p style="font-size:11px;color:#999;font-style:italic">' +
						__(
							"Courses mandatory for both the program and this emphasis are shown here only."
						) +
						"</p>";
					html +=
						"<p>" +
						__("Credits") +
						": " +
						emph.credits_capped +
						" / " +
						emph.credits_required;
					if (emph.max_credits > 0)
						html += " (" + __("cap") + ": " + emph.max_credits + ")";
					html += "</p>";

					if (emph.mandatory_courses && emph.mandatory_courses.length) {
						html +=
							'<table class="table table-bordered table-condensed">' +
							"<thead><tr><th>" +
							__("Course") +
							"</th><th>" +
							__("Credits") +
							"</th>" +
							"<th>" +
							__("Status") +
							"</th><th>" +
							__("Grade") +
							"</th></tr></thead><tbody>";
						emph.mandatory_courses.forEach(function (mc) {
							let color =
								mc.status === "Completed"
									? "green"
									: mc.status === "In Progress"
									? "orange"
									: "gray";
							html +=
								"<tr><td>" +
								(mc.course_name || mc.course) +
								"</td>" +
								"<td>" +
								(mc.credits || "") +
								"</td>" +
								'<td style="color:' +
								color +
								';font-weight:bold">' +
								mc.status +
								audit_transfer_note(mc.transfer) +
								"</td>" +
								"<td>" +
								(mc.grade_code || "") +
								"</td></tr>";
						});
						html += "</tbody></table>";
					}
				});

				// Elective Credits
				let elec_earned =
					audit.elective_credits_earned != null ? audit.elective_credits_earned : 0;
				let elec_needed =
					audit.elective_credits_needed != null ? audit.elective_credits_needed : "—";
				html += "<h4>" + __("Elective Credits") + "</h4>";
				html += "<p>" + elec_earned + " / " + elec_needed + "</p>";

				// Limits, leveling and other courses (decisions/117 §2, §3, §5)
				html += audit_extra_tables_html(audit);

				// Graduation Requirements (non-course evidence: letters, theses, manual verifications)
				let grad_reqs = audit.graduation_requirements || [];
				if (grad_reqs.length) {
					// Suppress umbrella rows here — they appear in the Choices table above;
					// the chosen option's own (spawned) row carries the actual requirement.
					let active_reqs = grad_reqs.filter(
						(r) => r.active && r.requirement_type !== "Choose Option"
					);
					let pending_reqs = grad_reqs.filter(
						(r) => !r.active && r.requirement_type !== "Choose Option"
					);
					let status_color = function (status) {
						if (status === "Fulfilled") return "green";
						if (status === "Waived") return "#2563eb";
						if (status === "Submitted") return "#d97706";
						if (status === "In Progress") return "orange";
						if (status === "Failed") return "#dc2626";
						return "gray";
					};

					html += "<h4>" + __("Graduation Requirements") + "</h4>";
					if (audit.expected_graduation_date) {
						html +=
							'<p style="font-size:11px;color:#999;font-style:italic">' +
							__("Expected graduation") +
							": " +
							audit.expected_graduation_date +
							"</p>";
					}

					// Choices summary: 'Choose Option' umbrellas + multi-type culminating projects.
					let choice_reqs = grad_reqs.filter(function (r) {
						return r.has_choice;
					});
					if (choice_reqs.length) {
						html +=
							'<p style="font-weight:600;margin:8px 0 2px">' +
							__("Choices of Graduation Requirements") +
							"</p>";
						html +=
							'<table class="table table-bordered table-condensed">' +
							"<thead><tr><th>" +
							__("Requirement") +
							"</th><th>" +
							__("Choice") +
							"</th>" +
							"<th>" +
							__("Selected") +
							"</th></tr></thead><tbody>";
						choice_reqs.forEach(function (r) {
							let scolor = r.choice_pending ? "#ea580c" : "#16a34a";
							let stext = r.choice_pending ? __("Pending") : __("Made");
							let sel = r.choice_pending ? "—" : r.chosen_label || "—";
							html +=
								"<tr><td>" +
								(r.requirement_name || r.name) +
								"</td>" +
								'<td style="color:' +
								scolor +
								';font-weight:bold">' +
								stext +
								"</td>" +
								"<td>" +
								sel +
								"</td></tr>";
						});
						html += "</tbody></table>";
						// Label the table below only when a Choices table precedes it.
						html +=
							'<p style="font-weight:600;margin:8px 0 2px">' +
							__("Actual Graduation Requirements") +
							"</p>";
					}

					if (active_reqs.length) {
						html +=
							'<table class="table table-bordered table-condensed">' +
							"<thead><tr>" +
							"<th>" +
							__("Requirement") +
							"</th>" +
							"<th>" +
							__("Type") +
							"</th>" +
							"<th>" +
							__("Status") +
							"</th>" +
							"<th>" +
							__("Mandatory") +
							"</th>" +
							"<th>" +
							__("Due Date") +
							"</th>" +
							"<th>" +
							__("Linked Document") +
							"</th>" +
							"</tr></thead><tbody>";
						active_reqs.forEach(function (req) {
							html +=
								"<tr>" +
								"<td>" +
								(req.requirement_name || req.name) +
								(req.link_doctype === "Culminating Project" &&
								req.chosen_project_type
									? " (" + req.chosen_project_type + ")"
									: "") +
								(req.waived ? " <em>(" + __("waived") + ")</em>" : "") +
								(req.ordination_track
									? '<div style="font-size:11px;color:#6b7280">' +
									  __("Ordination: {0}", [audit_esc(req.ordination_track)]) +
									  "</div>"
									: "") +
								"</td>" +
								"<td>" +
								(req.requirement_type || "—") +
								"</td>" +
								'<td style="color:' +
								status_color(req.status) +
								';font-weight:bold">' +
								(req.status || "—") +
								"</td>" +
								"<td>" +
								(req.mandatory ? __("Yes") : __("No")) +
								"</td>" +
								"<td>" +
								(req.due_date || "—") +
								"</td>" +
								"<td>" +
								(req.linked_doc || "—") +
								"</td>" +
								"</tr>";
						});
						html += "</tbody></table>";
					}

					if (pending_reqs.length) {
						html +=
							'<p style="font-size:11px;color:#666;margin-top:8px"><strong>' +
							__("Pending requirements not yet active") +
							" (" +
							pending_reqs.length +
							")</strong></p>";
						html += '<ul style="font-size:11px;color:#666;margin:0 0 12px 16px">';
						pending_reqs.forEach(function (req) {
							html +=
								"<li>" +
								(req.requirement_name || req.name) +
								(req.due_date ? " — " + __("due") + " " + req.due_date : "") +
								"</li>";
						});
						html += "</ul>";
					}
				}

				// Disclaimer
				html +=
					'<p style="margin-top:16px;font-size:11px;color:#999;font-style:italic">' +
					(audit.disclaimer || "") +
					"</p>";

				html += "</div>";

				let d = new frappe.ui.Dialog({
					title: __("Full Program Audit"),
					size: "large",
					primary_action_label: __("Print"),
					primary_action: function () {
						let w = window.open("", "_blank");
						w.document.write(
							"<html><head><title>" +
								__("Program Audit") +
								" - " +
								(audit.student_name || "") +
								"</title>" +
								"<style>body{font-family:sans-serif;padding:20px;font-size:13px}" +
								"table{border-collapse:collapse;width:100%;margin-bottom:12px}" +
								"th,td{border:1px solid #ddd;padding:6px 8px;text-align:left}" +
								"th{background:#f5f5f5;font-weight:600}" +
								"h3,h4{margin:8px 0}" +
								".audit-letterhead img{max-width:100%!important;height:auto!important}</style></head><body>" +
								document.getElementById("audit-print-content").innerHTML +
								"</body></html>"
						);
						w.document.close();
						w.print();
					},
				});
				// A student at the registrar's desk (decisions/119 §5): an official copy
				// requested, or the unofficial one printed, from here.
				d.add_custom_action(__("Request Official Transcript"), function () {
					d.hide();
					frappe.new_doc("Transcript Request", {
						student: frm.doc.student,
						program_enrollment: frm.doc.name,
					});
				});
				d.add_custom_action(__("Print Unofficial Transcript"), function () {
					window.open(
						"/api/method/seminary.seminary.transcripts.unofficial?" +
							new URLSearchParams({
								student: frm.doc.student,
								program_enrollment: frm.doc.name,
							}).toString()
					);
				});
				d.$body.html(
					"<style>.audit-letterhead img{max-width:100%;height:auto}</style>" + html
				);
				d.show();
			});
		},
	});
}

function separate_from_program(frm) {
	const d = new frappe.ui.Dialog({
		title: __("Separate from Program"),
		fields: [
			{
				fieldname: "withdrawal_reason",
				fieldtype: "Link",
				options: "Withdrawal Reasons",
				label: __("Withdrawal Reason"),
				reqd: 1,
			},
			{
				fieldname: "timing",
				fieldtype: "Select",
				label: __("Timing"),
				options: "Immediate\nEnd of Current Term\nSpecific Date",
				default: "Immediate",
			},
			{
				fieldname: "effective_date",
				fieldtype: "Date",
				label: __("Effective Date"),
				default: frappe.datetime.get_today(),
				depends_on: "eval:doc.timing=='Specific Date'",
			},
			{ fieldname: "comment", fieldtype: "Small Text", label: __("Comment") },
		],
		primary_action_label: __("Create Separation Request"),
		primary_action(values) {
			frappe.call({
				method: "seminary.seminary.doctype.withdrawal_request.withdrawal_request.initiate_program_separation",
				args: {
					program_enrollment: frm.doc.name,
					withdrawal_reason: values.withdrawal_reason,
					effective_date: values.effective_date,
					timing: values.timing,
					comment: values.comment,
				},
				freeze: true,
				callback: function (r) {
					d.hide();
					if (r.message) {
						frappe.set_route("Form", "Withdrawal Request", r.message);
					}
				},
			});
		},
	});
	d.show();
}

function place_on_leave(frm) {
	const d = new frappe.ui.Dialog({
		title: __("Place on Leave of Absence"),
		fields: [
			{
				fieldname: "effective_date",
				fieldtype: "Date",
				label: __("Leave Start Date"),
				default: frappe.datetime.get_today(),
				reqd: 1,
			},
			{
				fieldname: "expected_return",
				fieldtype: "Date",
				label: __("Expected Return Date"),
			},
			{
				fieldname: "max_return",
				fieldtype: "Date",
				label: __("Max Return Date"),
			},
			{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason") },
		],
		primary_action_label: __("Place on Leave"),
		primary_action(values) {
			frappe.call({
				method: "seminary.seminary.program_status.place_on_leave",
				args: {
					program_enrollment: frm.doc.name,
					effective_date: values.effective_date,
					expected_return: values.expected_return,
					max_return: values.max_return,
					reason: values.reason,
				},
				freeze: true,
				callback: function () {
					d.hide();
					frm.reload_doc();
				},
			});
		},
	});
	d.show();
}

function apply_leveling_profile(frm) {
	const d = new frappe.ui.Dialog({
		title: __("Apply Leveling Profile"),
		fields: [
			{
				fieldname: "profile",
				fieldtype: "Link",
				label: __("Leveling Profile"),
				options: "Leveling Profile",
				reqd: 1,
				get_query: () => ({
					filters: [
						["disabled", "=", 0],
						["program", "in", [frm.doc.program, ""]],
					],
				}),
			},
		],
		primary_action_label: __("Apply"),
		primary_action(values) {
			d.hide();
			frappe
				.call({
					method: "seminary.seminary.leveling.apply_leveling_profile",
					args: { program_enrollment: frm.doc.name, profile: values.profile },
				})
				.then((r) => {
					const added = (r.message && r.message.added) || 0;
					frappe.show_alert({
						message: __("Added {0} leveling row(s).", [added]),
						indicator: "green",
					});
					frm.reload_doc();
				});
		},
	});
	d.show();
}

function schedule_requirement_event(frm) {
	frappe.call({
		method: "seminary.seminary.events.get_per_student_event_requirements",
		args: { program_enrollment: frm.doc.name },
		callback: function (r) {
			const rows = r.message || [];
			if (!rows.length) {
				frappe.msgprint(
					__("No per-student event requirements are pending on this enrollment.")
				);
				return;
			}
			const d = new frappe.ui.Dialog({
				title: __("Schedule Required Event"),
				fields: [
					{
						fieldname: "sgr_name",
						fieldtype: "Select",
						label: __("Requirement"),
						reqd: 1,
						options: rows.map((row) => ({
							label:
								row.requirement_name +
								(row.due_date ? " (" + __("due") + " " + row.due_date + ")" : ""),
							value: row.sgr_name,
						})),
					},
				],
				primary_action_label: __("Create Event"),
				primary_action: function (values) {
					frappe.call({
						method: "seminary.seminary.events.create_requirement_event",
						args: {
							program_enrollment: frm.doc.name,
							sgr_name: values.sgr_name,
						},
						freeze: true,
						freeze_message: __("Creating event..."),
						callback: function (res) {
							if (res.message && res.message.event) {
								d.hide();
								frappe.set_route("Form", "Event", res.message.event);
							}
						},
					});
				},
			});
			d.show();
		},
	});
}

frappe.ui.form.on("Student Graduation Requirement", {
	chosen_option: function (frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (!row.chosen_option) return;
		// If a requirement row was already created for a previous choice, warn
		// that changing the choice will replace (delete) it on save.
		const spawned = (frm.doc.graduation_requirements || []).find(
			(r) => r.parent_choice === row.name
		);
		if (
			spawned &&
			spawned.grad_requirement_item &&
			spawned.grad_requirement_item !== row.chosen_option
		) {
			frappe.confirm(
				__(
					"This will remove the requirement already created for the previous choice ({0}) and create a new one when you save. Continue?",
					[spawned.grad_requirement_item]
				),
				() => {},
				() =>
					frappe.model.set_value(
						cdt,
						cdn,
						"chosen_option",
						spawned.grad_requirement_item
					)
			);
		}
	},
});

frappe.ui.form.on("Program Enrollment Course", {
	courses_add: function (frm) {
		frm.fields_dict["courses"].grid.get_field("course").get_query = function (doc) {
			var course_list = [];
			if (!doc.__islocal) course_list.push(doc.name);
			$.each(doc.courses, function (_idx, val) {
				if (val.course) course_list.push(val.course);
			});
			return {
				filters: [
					["Course", "name", "not in", course_list],
					["Course", "name", "in", frm.program_courses.map((e) => e.course)],
				],
			};
		};
	},
});

// Mentors that come from the student's cohort (ADR 066 §4). Derived, so there
// is nothing to edit here — the panel says where each one comes from and links
// to the cohort, which is the record that actually decides it. A student with
// no cohort mentors gets no panel rather than an empty table.
function render_cohort_mentors(frm) {
	const wrapper = frm.fields_dict.cohort_mentors_html;
	if (!wrapper) return;
	if (frm.is_new()) {
		wrapper.$wrapper.empty();
		return;
	}
	frappe.call({
		method: "seminary.seminary.cbe.enrollment_mentor_panel",
		args: { program_enrollment: frm.doc.name },
		callback: function (r) {
			const html = (r.message || {}).html || "";
			wrapper.$wrapper.html(html);
			frm.toggle_display("cohort_mentors_html", !!html);
		},
	});
}

function change_term(frm) {
	const d = new frappe.ui.Dialog({
		title: __("Change Term"),
		fields: [
			{
				fieldtype: "HTML",
				options: `<p class="text-muted small">${__(
					"Students move to the next term when their grades are sent. Change it here for exceptions, such as a student held back whom the school lets continue, or advanced standing."
				)}</p>`,
			},
			{
				fieldname: "term",
				fieldtype: "Int",
				label: __("Term"),
				reqd: 1,
				default: frm.doc.current_std_term,
			},
			{
				fieldname: "reason",
				fieldtype: "Small Text",
				label: __("Reason"),
				reqd: 1,
			},
		],
		primary_action_label: __("Change Term"),
		primary_action(values) {
			frappe
				.call({
					method: "seminary.seminary.progression.change_term",
					args: {
						program_enrollment: frm.doc.name,
						term: values.term,
						reason: values.reason,
					},
					freeze: true,
				})
				.then(() => {
					d.hide();
					frm.reload_doc();
				});
		},
	});
	d.show();
}

// decisions/117: the parts of the audit the summary and the full audit both show.
function audit_esc(value) {
	return frappe.utils.escape_html(value == null ? "" : String(value));
}

function audit_blocking_html(audit) {
	if (!audit.blocking || !audit.blocking.length) return "";
	return (
		'<ul style="margin:6px 0 0 18px;font-weight:400">' +
		audit.blocking.map((line) => "<li>" + audit_esc(line) + "</li>").join("") +
		"</ul>"
	);
}

function audit_catalog_html(audit) {
	if (!audit.catalog_year) return "";
	return __("Catalog {0}", [audit_esc(audit.catalog_year)]);
}

function audit_transfer_note(transfer) {
	if (!transfer) return "";
	let parts = [transfer.partner_name, transfer.source_course_code, transfer.source_term].filter(
		Boolean
	);
	return (
		'<div style="font-size:11px;color:#2563eb;font-weight:400">' +
		__("Transfer") +
		(parts.length ? ": " + audit_esc(parts.join(" · ")) : "") +
		"</div>"
	);
}

function audit_limit_value(limit) {
	if (limit.key === "gpa") return flt(limit.value, 2) + " / " + limit.limit;
	if (limit.key === "transfer") return limit.value + " / " + limit.limit;
	return frappe.datetime.str_to_user(limit.value);
}

function audit_limit_color(limit) {
	if (limit.state === "over") return "#dc2626";
	if (limit.state === "warn") return "#d97706";
	return "#1f2937";
}

function audit_limits_rows(audit) {
	return (audit.limits || [])
		.map(function (limit) {
			return (
				"<tr><td>" +
				audit_esc(limit.label) +
				'</td><td style="font-weight:600;color:' +
				audit_limit_color(limit) +
				'">' +
				audit_esc(audit_limit_value(limit)) +
				"</td><td>" +
				audit_esc(limit.detail || "") +
				"</td></tr>"
			);
		})
		.join("");
}

function audit_extra_tables_html(audit) {
	let html = "";
	if (audit.limits && audit.limits.length) {
		html += "<h4>" + __("Limits") + "</h4>";
		html +=
			'<table class="table table-bordered table-condensed"><tbody>' +
			audit_limits_rows(audit) +
			"</tbody></table>";
	}
	if (audit.leveling && audit.leveling.length) {
		html += "<h4>" + __("Leveling") + "</h4>";
		html +=
			'<table class="table table-bordered table-condensed"><thead><tr><th>' +
			__("Item") +
			"</th><th>" +
			__("Kind") +
			"</th><th>" +
			__("Status") +
			"</th></tr></thead><tbody>";
		audit.leveling.forEach(function (row) {
			html +=
				"<tr><td>" +
				audit_esc(row.label) +
				(row.required ? ' <span style="color:#dc2626">*</span>' : "") +
				"</td><td>" +
				__(row.kind) +
				'</td><td style="font-weight:bold;color:' +
				(row.blocking ? "#ea580c" : "inherit") +
				'">' +
				__(row.status) +
				(row.score != null ? " (" + __("Score") + ": " + row.score + ")" : "") +
				"</td></tr>";
		});
		html += "</tbody></table>";
	}
	if (audit.other_courses && audit.other_courses.length) {
		html += "<h4>" + __("Other Courses") + "</h4>";
		html +=
			'<table class="table table-bordered table-condensed"><thead><tr><th>' +
			__("Course") +
			"</th><th>" +
			__("Credits") +
			"</th><th>" +
			__("Status") +
			"</th><th>" +
			__("Grade") +
			"</th><th>" +
			__("Counts toward") +
			"</th></tr></thead><tbody>";
		audit.other_courses.forEach(function (oc) {
			let counts = oc.leveling
				? "<em>" + __("Doesn't count toward the degree") + "</em>"
				: oc.counts_toward === "Elective"
				? __("Electives")
				: audit_esc(oc.counts_toward || "—");
			html +=
				"<tr><td>" +
				audit_esc(oc.course_name) +
				audit_transfer_note(oc.transfer) +
				"</td><td>" +
				(oc.credits || "") +
				"</td><td>" +
				__(oc.status) +
				"</td><td>" +
				audit_esc(oc.grade_code || "") +
				"</td><td>" +
				counts +
				"</td></tr>";
		});
		html += "</tbody></table>";
	}
	html += audit_sections_html(audit);
	return html;
}

// Sections added through `program_audit_sections`: ordination tracks and any app's own.
function audit_sections_html(audit) {
	let html = "";
	(audit.extra_sections || []).forEach(function (section) {
		html += "<h4>" + audit_esc(section.title) + "</h4>";
		if (section.description) {
			html +=
				'<p style="font-size:11px;color:#6b7280">' +
				audit_esc(section.description) +
				"</p>";
		}
		let cols = section.columns || [__("Item"), __("Level"), __("Status")];
		html +=
			'<table class="table table-bordered table-condensed"><thead><tr>' +
			cols.map((c) => "<th>" + audit_esc(c) + "</th>").join("") +
			"</tr></thead><tbody>";
		(section.items || []).forEach(function (item) {
			let color = item.met ? "#16a34a" : item.status_theme === "orange" ? "#ea580c" : "gray";
			html +=
				"<tr><td>" +
				audit_esc(item.label) +
				(item.detail
					? '<div style="font-size:11px;color:#6b7280">' +
					  audit_esc(item.detail) +
					  "</div>"
					: "") +
				"</td><td>" +
				audit_esc(item.level || "—") +
				'</td><td style="font-weight:bold;color:' +
				color +
				'">' +
				audit_esc(item.status) +
				"</td></tr>";
		});
		html += "</tbody></table>";
	});
	return html;
}
