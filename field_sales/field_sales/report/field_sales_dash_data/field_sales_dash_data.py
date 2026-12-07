from __future__ import annotations

import frappe
from frappe import _

from field_sales.field_sales.dash_data import get_dash_data


def execute(filters: dict | None = None):
	filters = filters or {}
	data = get_dash_data(
		start_date=filters.get("start_date"),
		end_date=filters.get("end_date"),
		as_of_date=filters.get("as_of_date"),
		executive=filters.get("executive"),
	)

	columns = [
		{"fieldname": "day", "label": _("Day"), "fieldtype": "Int", "width": 65},
		{"fieldname": "date", "label": _("Date"), "fieldtype": "Date", "width": 105},
		{"fieldname": "label", "label": _("Label"), "fieldtype": "Data", "width": 85},
		{"fieldname": "attempted", "label": _("Attempted"), "fieldtype": "Int", "width": 95},
		{"fieldname": "met", "label": _("Met"), "fieldtype": "Int", "width": 75},
		{"fieldname": "meet_rate_pct", "label": _("Meet Rate (%)"), "fieldtype": "Percent", "width": 110},
		{"fieldname": "qualified", "label": _("Qualified"), "fieldtype": "Int", "width": 95},
		{"fieldname": "opps_progressed", "label": _("Opps Progressed"), "fieldtype": "Int", "width": 130},
		{"fieldname": "orders", "label": _("Orders"), "fieldtype": "Int", "width": 80},
		{"fieldname": "talk_min", "label": _("Talk Min"), "fieldtype": "Float", "precision": 1, "width": 95},
		{"fieldname": "km", "label": _("Km"), "fieldtype": "Float", "precision": 1, "width": 85},
	]

	rows = [
		{
			**row,
			"meet_rate_pct": round(row["meet_rate"] * 100.0, 1),
		}
		for row in data["daily_series"]
	]

	kpis = data["kpis"]
	report_summary = [
		{"value": kpis["visits_attempted"], "label": _("Visits Attempted"), "datatype": "Int"},
		{"value": kpis["period_target_attempted"], "label": _("Period Target (Attempted)"), "datatype": "Int"},
		{"value": kpis["meetings_held"], "label": _("Meetings Held"), "datatype": "Int"},
		{"value": round(kpis["meet_rate"] * 100.0, 1), "label": _("Meet Rate %"), "datatype": "Percent"},
		{"value": kpis["qualified_leads"], "label": _("Qualified Leads"), "datatype": "Int"},
		{"value": kpis["opps_progressed"], "label": _("Opps Progressed"), "datatype": "Int"},
		{"value": kpis["orders_closed"], "label": _("Orders Closed"), "datatype": "Int"},
		{"value": kpis["unique_prospects"], "label": _("Unique Prospects"), "datatype": "Int"},
		{"value": kpis["active_pipeline"], "label": _("Active Pipeline"), "datatype": "Int"},
		{"value": kpis["high_priority_open"], "label": _("High Priority Open"), "datatype": "Int"},
		{"value": kpis["followups_overdue"], "label": _("Follow-ups Overdue"), "datatype": "Int"},
		{"value": round(kpis["quote_value"] / 100000.0, 2), "label": _("Quotes Out (Lakh)"), "datatype": "Float"},
		{"value": round(kpis["order_value"] / 100000.0, 2), "label": _("Order Value (Lakh)"), "datatype": "Float"},
	]

	chart = {
		"data": {
			"labels": [r["label"] for r in rows],
			"datasets": [
				{"name": _("Attempted"), "values": [r["attempted"] for r in rows]},
				{"name": _("Met"), "values": [r["met"] for r in rows]},
				{"name": _("Qualified"), "values": [r["qualified"] for r in rows]},
			],
		},
		"type": "bar",
	}

	return columns, rows, None, chart, report_summary
