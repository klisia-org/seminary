// Copyright (c) 2015, Frappe Technologies and contributors
// For license information, please see license.txt

frappe.ui.form.on("Program", {
	setup: function (frm) {
		frm.set_query("program_level", function () {
			return { filters: { docstatus: 1 } };
		});
		// A program is owned (optionally) by a Program Committee.
		frm.set_query("academic_unit", function () {
			return { filters: { is_active: 1, unit_type: "Program Committee" } };
		});
		// Applications are reviewed by a Program Admissions unit (decisions/112 §1a).
		frm.set_query("admissions_unit", function () {
			return { filters: { is_active: 1, unit_type: "Program Admissions" } };
		});
		// Each list offers only its own questions (decisions/128 §1).
		frm.set_query("question", "application_questions", function () {
			return { filters: { is_active: 1, used_for: "Application" } };
		});
		frm.set_query("question", "reference_questions", function () {
			return { filters: { is_active: 1, used_for: "Reference" } };
		});
		// A competency-based program may only contain courses that use the
		// framework's grading scale (ADR 065). The eligible set depends on this
		// program's framework, which link_filters cannot express, so the picker
		// is narrowed here and Program.validate enforces it on save.
		frm.set_query("course", "courses", function () {
			if (!frm.doc.competency_framework) return {};
			return {
				query: "seminary.seminary.doctype.program.program.get_competency_courses",
				filters: { competency_framework: frm.doc.competency_framework },
			};
		});
	},
	refresh: function (frm) {
		// Draw advisors for enrollments that have none; never automatic (decisions/127 §4).
		if (
			!frm.is_new() &&
			frm.doc.academic_unit &&
			frappe.user.has_role([
				"Registrar",
				"Program Chair",
				"Seminary Manager",
				"System Manager",
			])
		) {
			frm.add_custom_button(
				__("Assign Advisors"),
				() =>
					frappe.confirm(
						__(
							"Give an academic advisor from {0} to every active student in this program who has none?",
							[frm.doc.academic_unit]
						),
						() =>
							frappe
								.call({
									method: "seminary.seminary.advising.assign_advisors",
									args: { program: frm.doc.name },
									freeze: true,
								})
								.then((r) => {
									const m = r.message || {};
									frappe.msgprint(
										m.without
											? __(
													"{0} students got an advisor. {1} still have none: no one in the unit has room.",
													[m.assigned, m.without]
											  )
											: __("{0} students got an advisor.", [m.assigned])
									);
								})
					),
				__("Actions")
			);
		}
		// The rubric reviewers score applications with (decisions/112 §4).
		if (!frm.is_new() && frappe.model.can_create("Rubric")) {
			frm.add_custom_button(
				__("Edit Review Rubric"),
				() =>
					frappe
						.call("seminary.seminary.admissions.edit_review_rubric", {
							program: frm.doc.name,
						})
						.then((r) => r.message && frappe.set_route("Form", "Rubric", r.message)),
				__("Application")
			);
		}
		sync_pacing_options(frm);
		show_catalog_years(frm);
		frm.set_query("program_track", "pgm_courses_track", function () {
			return {
				query: "seminary.seminary.doctype.program.program.get_program_tracks",
				filters: { program: frm.doc.name },
			};
		});
		frm.set_query("fallback_emphasis", function () {
			return {
				query: "seminary.seminary.doctype.program.program.get_program_tracks",
				filters: { program: frm.doc.name },
			};
		});

		if (frm.doc.pgm_pgmtracks && frm.doc.pgm_pgmtracks.length) {
			frm.add_custom_button(__("Check Track Credits"), function () {
				check_track_credits(frm);
			});
		}

		if (frm.doc.program_type === "Time-based" && (frm.doc.courses || []).length) {
			frm.add_custom_button(__("Check Term Courses & Credits"), function () {
				check_term_courses(frm);
			});
		}

		// Show only when the program has at least one mandatory-on-enrollment course.
		let has_reqonenroll = (frm.doc.courses || []).some(
			(pc) => pc.pgm_course_reqonenroll && !pc.disabled
		);
		if (!frm.is_new() && has_reqonenroll) {
			frm.add_custom_button(
				__("Apply Mandatory-on-Enrollment to Active Students"),
				function () {
					frappe.confirm(
						__(
							"Push currently-flagged mandatory-on-enrollment courses to all active enrollments and auto-enroll where an offering is open. This is append-only and cannot remove existing snapshot entries. Continue?"
						),
						function () {
							frappe.call({
								method: "seminary.seminary.doctype.program.program.apply_required_on_enroll",
								args: { program: frm.doc.name },
								freeze: true,
								freeze_message: __(
									"Applying mandatory-on-enrollment requirements…"
								),
								callback: function (r) {
									if (r.message) {
										let m = r.message;
										frappe.msgprint({
											title: __("Backfill Complete"),
											indicator: "green",
											message: __(
												"Active enrollments: {0}<br>Snapshots updated: {1}<br>Flagged courses: {2}",
												[
													m.active_enrollments,
													m.snapshots_updated,
													m.flagged_courses,
												]
											),
										});
									}
								},
							});
						}
					);
				},
				__("Actions")
			);
		}
	},
});

frappe.ui.form.on("Program Course", {
	courses_add: function (frm) {
		frm.fields_dict["courses"].grid.get_field("course").get_query = function (doc) {
			var courses_list = [];
			$.each(doc.courses, function (idx, val) {
				if (val.course) courses_list.push(val.course);
			});
			return { filters: [["Course", "name", "not in", courses_list]] };
		};
	},
	course: function (frm, cdt, cdn) {
		// Auto-populate credits from Course default when course is selected and credits is empty
		let row = locals[cdt][cdn];
		if (row.course && !row.pgmcourse_credits) {
			frappe.db.get_value("Course", row.course, "course_credits", function (r) {
				if (r && r.course_credits) {
					frappe.model.set_value(cdt, cdn, "pgmcourse_credits", r.course_credits);
				}
			});
		}
	},
});

frappe.ui.form.on("Program Track Courses", {
	pgm_courses_track_add: function (frm) {
		frm.fields_dict["pgm_courses_track"].grid.get_field("program_track_course").get_query =
			function () {
				let program_courses = (frm.doc.courses || [])
					.map((pc) => pc.course)
					.filter(Boolean);
				return { filters: [["Course", "name", "in", program_courses]] };
			};
	},
});

// Update form based on program_type: if program_type = 'Time-based' show terms_complete and hide credits_complete; if program_type = 'Credit-based' show credits_complete and hide terms_complete
//frappe.ui.form.on('Program', 'program_type', function(frm) {
//	if (frm.doc.program_type == 'Time-based') {
//		frm.toggle_display('terms_complete', true);
//		frm.toggle_display('credits_complete', false);
//	} else if (frm.doc.program_type == 'Credit-based') {
//		frm.toggle_display('credits_complete', true);
//		frm.toggle_display('terms_complete', true);
//	}
// });

// Update label of terms_complete based on program_type; if program_type = 'Time-based' label = 'Terms to Complete (Will be used to auto-enroll passing students)'; if program_type = 'Credit-based' label terms_complete as 'Suggested # terms to complete (will only be used for statistical purposes)' and label credits_complete = 'Minimum # of Credits to Graduate'
frappe.ui.form.on("Program", "program_type", function (frm) {
	if (frm.doc.is_ongoing) return;
	if (frm.doc.program_type == "Time-based") {
		frm.set_df_property(
			"terms_complete",
			"label",
			"Terms to Complete (Will be used to auto-enroll passing students)"
		);
	} else if (frm.doc.program_type == "Credit-based") {
		frm.set_df_property(
			"terms_complete",
			"label",
			"Suggested # terms to complete (will only be used for statistical purposes)"
		);
		frm.set_df_property("credits_complete", "label", "Minimum # of Credits to Graduate");
		frm.reload();
	}
});

// Credits are fractional (decisions/123): 3 shows as 3, 1.5 as 1.5.
function format_credits(value) {
	return String(flt(value, 2));
}

function check_track_credits(frm) {
	// Build a map of course -> credits from Program Course child table (pgmcourse_credits)
	let course_credits = {};
	(frm.doc.courses || []).forEach(function (pc) {
		if (pc.course) {
			course_credits[pc.course] = flt(pc.pgmcourse_credits, 2);
		}
	});

	// Build a map of track -> total available credits from Program Track Courses
	let track_totals = {};
	(frm.doc.pgm_courses_track || []).forEach(function (ptc) {
		if (!ptc.program_track || !ptc.program_track_course) return;
		if (!track_totals[ptc.program_track]) {
			track_totals[ptc.program_track] = 0;
		}
		let credits = course_credits[ptc.program_track_course];
		if (credits === undefined) {
			// Course is in track but not in Program Courses table — skip
			return;
		}
		track_totals[ptc.program_track] += credits;
	});

	// Compare against each track's requirements
	let rows = "";
	let all_ok = true;
	(frm.doc.pgm_pgmtracks || []).forEach(function (track) {
		let required = flt(track.addcredits, 2);
		let ceiling = flt(track.max_credits, 2);
		let available = flt(track_totals[track.name], 2);
		let status, color;

		if (available >= required) {
			status = "OK";
			color = "green";
		} else {
			status = "Short by " + format_credits(required - available);
			color = "red";
			all_ok = false;
		}

		let ceiling_note = "";
		if (ceiling > 0 && available > ceiling) {
			ceiling_note = " (capped at " + format_credits(ceiling) + ")";
		}

		rows +=
			"<tr>" +
			"<td>" +
			track.track_name +
			"</td>" +
			'<td style="text-align:right">' +
			format_credits(required) +
			"</td>" +
			'<td style="text-align:right">' +
			format_credits(available) +
			ceiling_note +
			"</td>" +
			'<td style="text-align:right;color:' +
			color +
			';font-weight:bold">' +
			status +
			"</td>" +
			"</tr>";
	});

	let html =
		'<table class="table table-bordered table-condensed">' +
		"<thead><tr>" +
		"<th>" +
		__("Track") +
		"</th>" +
		'<th style="text-align:right">' +
		__("Required") +
		"</th>" +
		'<th style="text-align:right">' +
		__("Available") +
		"</th>" +
		'<th style="text-align:right">' +
		__("Status") +
		"</th>" +
		"</tr></thead>" +
		"<tbody>" +
		rows +
		"</tbody>" +
		"</table>";

	if (all_ok) {
		html +=
			'<p style="color:green;font-weight:bold">' +
			__("All tracks have sufficient courses.") +
			"</p>";
	}

	frappe.msgprint({
		title: __("Track Credit Sufficiency"),
		message: html,
		indicator: all_ok ? "green" : "orange",
		wide: true,
	});
}

function check_term_courses(frm) {
	// Group non-disabled Program Courses by course_term and total credits.
	// Mirrors check_track_credits, but for the Time-based curriculum shape.
	// Reflects the (possibly unsaved) grid rows. Courses with no term land in
	// an "Unassigned" bucket — those never auto-enroll, so they are the signal
	// the registrar most needs to see.
	const UNASSIGNED = "__unassigned__";
	let terms = {};
	(frm.doc.courses || []).forEach(function (pc) {
		if (pc.disabled || !pc.course) return;
		let term = cint(pc.course_term);
		let key = term ? term : UNASSIGNED;
		if (!terms[key]) {
			terms[key] = { courses: [], count: 0, credits: 0 };
		}
		let credits = flt(pc.pgmcourse_credits, 2);
		terms[key].courses.push({
			course: pc.course,
			course_name: pc.course_name || pc.course,
			credits: credits,
		});
		terms[key].count += 1;
		terms[key].credits += credits;
	});

	// Numeric terms ascending, Unassigned last.
	let keys = Object.keys(terms)
		.filter((k) => k !== UNASSIGNED)
		.map(Number)
		.sort((a, b) => a - b)
		.map(String);
	if (terms[UNASSIGNED]) keys.push(UNASSIGNED);

	let total_courses = 0;
	let total_credits = 0;
	let body = "";
	keys.forEach(function (key) {
		let t = terms[key];
		let label = key === UNASSIGNED ? __("Unassigned") : __("Term {0}", [key]);
		body +=
			'<tr style="background:#f5f5f5;font-weight:bold">' +
			'<td colspan="3">' +
			label +
			"</td></tr>";
		t.courses.forEach(function (c) {
			body +=
				"<tr>" +
				"<td>" +
				c.course +
				"</td>" +
				"<td>" +
				frappe.utils.escape_html(c.course_name) +
				"</td>" +
				'<td style="text-align:right">' +
				format_credits(c.credits) +
				"</td>" +
				"</tr>";
		});
		body +=
			'<tr style="font-style:italic">' +
			'<td colspan="2" style="text-align:right">' +
			__("{0} course(s)", [t.count]) +
			"</td>" +
			'<td style="text-align:right">' +
			format_credits(t.credits) +
			"</td></tr>";
		total_courses += t.count;
		total_credits += t.credits;
	});

	let html =
		'<table class="table table-bordered table-condensed">' +
		"<thead><tr>" +
		"<th>" +
		__("Course") +
		"</th>" +
		"<th>" +
		__("Course Name") +
		"</th>" +
		'<th style="text-align:right">' +
		__("Credits") +
		"</th>" +
		"</tr></thead>" +
		"<tbody>" +
		body +
		"</tbody>" +
		'<tfoot><tr style="font-weight:bold">' +
		'<td colspan="2" style="text-align:right">' +
		__("Total: {0} course(s)", [total_courses]) +
		"</td>" +
		'<td style="text-align:right">' +
		format_credits(total_credits) +
		"</td>" +
		"</tr></tfoot>" +
		"</table>";

	if (terms[UNASSIGNED]) {
		html +=
			'<p style="color:#b45309">' +
			__('Courses under "Unassigned" have no Term number and will not be auto-enrolled.') +
			"</p>";
	}

	frappe.msgprint({
		title: __("Term Courses & Credits"),
		message: html,
		wide: true,
	});
}

// Self-paced is for Credits-based programs only (decisions/084 §8): a Time-based
// program moves students by terms. The picker offers only what the program may
// hold, so the rule shows while the registrar edits, not after a failed save.
function sync_pacing_options(frm) {
	const time_based = frm.doc.program_type === "Time-based";
	frm.set_df_property(
		"pacing_mode",
		"options",
		time_based ? ["", "Cohort-paced"] : ["", "Cohort-paced", "Self-paced"]
	);
	if (time_based && frm.doc.pacing_mode === "Self-paced") {
		frm.set_value("pacing_mode", "Cohort-paced");
		frappe.show_alert({
			message: __(
				"Self-paced is available only in Credits-based programs, so Pacing Mode is now Cohort-paced."
			),
			indicator: "orange",
		});
	}
}

frappe.ui.form.on("Program", {
	program_type: sync_pacing_options,
	competency_framework: sync_pacing_options,
	// Staff enrolling students makes the registrar's verification of
	// student-made enrollments moot, and auto-enrollment needs staff enrollment.
	staff_enroll_only: function (frm) {
		if (frm.doc.staff_enroll_only) {
			frm.set_value("registrar_block_cei", 0);
		} else {
			frm.set_value("auto_enroll_next_term", 0);
		}
	},
});

// decisions/091 §4: rules are copied when an enrollment is submitted; this adds
// the ones an active enrollment is still missing.
frappe.ui.form.on("Program", {
	add_missing_requirements: function (frm) {
		if (frm.is_dirty()) {
			frappe.msgprint(__("Save the program first."));
			return;
		}
		frappe
			.call({
				method: "seminary.seminary.requirements.add_missing_requirements",
				args: { program: frm.doc.name },
				freeze: true,
			})
			.then((r) => {
				frappe.show_alert({
					message: __("{0} requirement(s) added to active enrollments.", [
						r.message || 0,
					]),
					indicator: "green",
				});
			});
	},
});

// Catalog years (decisions/115): drafting the next one, and what the form
// says about the program's catalogs.
function show_catalog_years(frm) {
	if (frm.is_new() || frm.doc.is_ongoing) return;
	if (frappe.model.can_create("Program Graduation Requirement")) {
		frm.add_custom_button(__("New Catalog Year"), () =>
			frappe
				.call("seminary.seminary.catalog_year.new_catalog_year", { program: frm.doc.name })
				.then(
					(r) =>
						r.message &&
						frappe.set_route("Form", "Program Graduation Requirement", r.message)
				)
		);
	}
	frappe
		.call("seminary.seminary.catalog_year.program_status", { program: frm.doc.name })
		.then(({ message }) => {
			if (!message || frm.doc.name !== frm.docname) return;
			const esc = frappe.utils.escape_html;
			const link = (name, label) =>
				`<a href="/app/program-graduation-requirement/${encodeURIComponent(name)}">${esc(
					label || name
				)}</a>`;
			if (message.pending.length) {
				const next = message.pending[0];
				const text =
					next.workflow_state === "Draft"
						? __(
								"Catalog year {0} is being drafted. Course changes made here will be replaced when it takes effect.",
								[link(next.name, next.catalog_year)]
						  )
						: __(
								"Catalog year {0} takes effect when {1} starts. Course changes made here will be replaced then.",
								[
									link(next.name, next.catalog_year),
									esc(next.academic_term_from || ""),
								]
						  );
				frm.dashboard.set_headline_alert(text, "blue");
			} else if (!message.active) {
				frm.dashboard.set_headline_alert(
					__(
						"This program has no catalog year yet. Use New Catalog Year before enrolling students or publishing it."
					),
					"orange"
				);
			} else if (message.differences.length) {
				const items = message.differences.map((d) => `<li>${esc(d)}</li>`).join("");
				frm.dashboard.set_headline_alert(
					`${__(
						"The program differs from its catalog year {0}. Students keep their catalog; publish the change with New Catalog Year.",
						[link(message.active.name, message.active.catalog_year)]
					)}<ul class="mt-2 mb-0">${items}</ul>`,
					"yellow"
				);
			}
		});
}
