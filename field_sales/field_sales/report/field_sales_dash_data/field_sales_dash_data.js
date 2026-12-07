frappe.query_reports["Field Sales Dash Data"] = {
	filters: [
		{
			fieldname: "start_date",
			label: __("Report Start Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "end_date",
			label: __("Report End Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "as_of_date",
			label: __("As-of Date"),
			fieldtype: "Date",
		},
		{
			fieldname: "executive",
			label: __("Executive"),
			fieldtype: "Data",
			default: "All Team",
		},
	],
};
