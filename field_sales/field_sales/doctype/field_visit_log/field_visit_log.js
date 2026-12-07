frappe.ui.form.on("Field Visit Log", {
	setup(frm) {
		frm.set_query("area_route", () => ({
			filters: { is_field_sales_region: 1 },
		}));
		frm.set_query("product_discussed", () => ({
			filters: { is_field_sales_product: 1 },
		}));
	},

	refresh(frm) {
		frappe.call({
			method: "field_sales.field_sales.doctype.field_visit_log.field_visit_log.get_field_sales_executives",
			callback(r) {
				if (r.message && r.message.length) {
					frm.set_df_property(
						"field_executive",
						"description",
						__("Active Team: {0}", [r.message.join(", ")])
					);
				}
			},
		});
	},

	prospect(frm) {
		if (!frm.doc.prospect) return;
		frappe.call({
			method: "field_sales.field_sales.doctype.field_visit_log.field_visit_log.get_prospect_prefill",
			args: { prospect: frm.doc.prospect },
			callback(r) {
				const d = r.message || {};
				const map = {
					prospect_name: d.company_name,
					industry: d.industry,
					area_route: d.territory,
					city: d.city,
					state: d.state,
					lead_source: d.utm_source,
					contact_person: d.decision_maker,
					designation: d.designation,
					phone: d.phone,
					email: d.email,
				};
				Object.entries(map).forEach(([field, val]) => {
					if (val) frm.set_value(field, val);
				});
			},
		});
	},

	check_in_time(frm) {
		frm.trigger("recalculate_time_spent");
	},

	check_out_time(frm) {
		frm.trigger("recalculate_time_spent");
	},

	recalculate_time_spent(frm) {
		if (!frm.doc.check_in_time || !frm.doc.check_out_time) return;
		const start = moment(frm.doc.check_in_time, "HH:mm:ss");
		const end = moment(frm.doc.check_out_time, "HH:mm:ss");
		const diff = Math.round(end.diff(start, "minutes"));
		if (diff > 0) {
			frm.set_value("time_spent_min", diff);
		}
	},
});
