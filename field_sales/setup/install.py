import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.utils import getdate, today

PRODUCT_NEED_OPTIONS = "\n".join(
	[
		"",
		"New TallyPrime Licence",
		"Upgrade / TSS Renewal",
		"Multi-user / Server",
		"Tally on Cloud",
		"Customisation / Integration",
		"GST / Compliance",
		"Add-on Modules",
		"Training",
		"Others",
	]
)

PROSPECT_STATUS_OPTIONS = "\n".join(
	[
		"",
		"New",
		"Contacted",
		"Qualified",
		"Demo / Proposal",
		"Negotiation",
		"Won",
		"Lost",
		"On Hold",
	]
)

PRIORITY_OPTIONS = "\nHigh\nMedium\nLow"

FOLLOWUP_ALERT_OPTIONS = "\n".join(
	[
		"",
		"Overdue",
		"Due Today",
		"Due This Week",
		"Scheduled",
		"No follow-up set",
		"Closed",
	]
)


def get_missing_custom_fields_spec() -> dict[str, list[dict]]:
	"""Define ONLY the missing Dash Data fields on existing ERPNext DocTypes."""
	return {
		"Sales Stage": [
			{
				"fieldname": "stage_points",
				"label": "Stage Points",
				"fieldtype": "Int",
				"default": "0",
				"insert_after": "stage_name",
				"in_list_view": 1,
				"description": "Priority score points contributed by this pipeline stage.",
			},
			{
				"fieldname": "stage_order",
				"label": "Stage Order",
				"fieldtype": "Int",
				"default": "0",
				"insert_after": "stage_points",
			},
		],
		"Territory": [
			{
				"fieldname": "is_field_sales_region",
				"label": "Is Field Sales Region",
				"fieldtype": "Check",
				"default": "0",
				"insert_after": "is_group",
			},
			{
				"fieldname": "region_sort_order",
				"label": "Region Sort Order",
				"fieldtype": "Int",
				"default": "0",
				"insert_after": "is_field_sales_region",
			},
		],
		"Item": [
			{
				"fieldname": "field_sales_section",
				"label": "Field Sales",
				"fieldtype": "Section Break",
				"insert_after": "description",
			},
			{
				"fieldname": "is_field_sales_product",
				"label": "Include in Field Sales Products",
				"fieldtype": "Check",
				"default": "0",
				"insert_after": "field_sales_section",
			},
			{
				"fieldname": "product_need",
				"label": "Potential Product Need",
				"fieldtype": "Select",
				"options": PRODUCT_NEED_OPTIONS,
				"insert_after": "is_field_sales_product",
			},
			{
				"fieldname": "product_sort_order",
				"label": "Product Sort Order",
				"fieldtype": "Int",
				"default": "0",
				"insert_after": "product_need",
			},
		],
		"Prospect": [
			{
				"fieldname": "prospect_id",
				"label": "Prospect ID",
				"fieldtype": "Data",
				"read_only": 1,
				"insert_after": "company_name",
			},
			{
				"fieldname": "status",
				"label": "Prospect Status",
				"fieldtype": "Select",
				"options": PROSPECT_STATUS_OPTIONS,
				"default": "New",
				"insert_after": "prospect_id",
				"in_list_view": 1,
			},
			{
				"fieldname": "priority",
				"label": "Priority",
				"fieldtype": "Select",
				"options": PRIORITY_OPTIONS,
				"default": "Low",
				"insert_after": "status",
				"in_list_view": 1,
			},
			{
				"fieldname": "priority_score",
				"label": "Priority Score",
				"fieldtype": "Float",
				"precision": "2",
				"default": "0",
				"read_only": 1,
				"insert_after": "priority",
			},
			{
				"fieldname": "latest_stage",
				"label": "Latest Pipeline Stage",
				"fieldtype": "Link",
				"options": "Sales Stage",
				"insert_after": "priority_score",
			},
			{
				"fieldname": "latest_outcome",
				"label": "Latest Visit Outcome",
				"fieldtype": "Link",
				"options": "Field Sales Outcome",
				"read_only": 1,
				"insert_after": "latest_stage",
			},
			{
				"fieldname": "is_qualified_lead",
				"label": "Qualified Lead?",
				"fieldtype": "Check",
				"default": "0",
				"read_only": 1,
				"insert_after": "latest_outcome",
			},
			{
				"fieldname": "owner_executive",
				"label": "Owner (Executive)",
				"fieldtype": "Data",
				"insert_after": "prospect_owner",
			},
			{
				"fieldname": "utm_source",
				"label": "Lead Source",
				"fieldtype": "Link",
				"options": "UTM Source",
				"insert_after": "industry",
			},
			{
				"fieldname": "potential_need",
				"label": "Potential Need",
				"fieldtype": "Data",
				"insert_after": "market_segment",
			},
			{
				"fieldname": "field_location_section",
				"label": "Field Sales Location & Decision Maker",
				"fieldtype": "Section Break",
				"insert_after": "territory",
			},
			{
				"fieldname": "city",
				"label": "City",
				"fieldtype": "Data",
				"insert_after": "field_location_section",
			},
			{
				"fieldname": "state",
				"label": "State",
				"fieldtype": "Link",
				"options": "Field Sales State Zone",
				"insert_after": "city",
			},
			{
				"fieldname": "state_zone",
				"label": "Region / Zone",
				"fieldtype": "Data",
				"fetch_from": "state.state_zone",
				"read_only": 1,
				"insert_after": "state",
			},
			{
				"fieldname": "field_contact_col",
				"fieldtype": "Column Break",
				"insert_after": "state_zone",
			},
			{
				"fieldname": "decision_maker",
				"label": "Decision-Maker",
				"fieldtype": "Data",
				"insert_after": "field_contact_col",
			},
			{
				"fieldname": "designation",
				"label": "Designation",
				"fieldtype": "Data",
				"insert_after": "decision_maker",
			},
			{
				"fieldname": "phone",
				"label": "Phone",
				"fieldtype": "Data",
				"options": "Phone",
				"insert_after": "designation",
			},
			{
				"fieldname": "email",
				"label": "Email",
				"fieldtype": "Data",
				"options": "Email",
				"insert_after": "phone",
			},
			{
				"fieldname": "field_tracking_section",
				"label": "Follow-up & Visit Rollup",
				"fieldtype": "Section Break",
				"insert_after": "prospect_owner",
			},
			{
				"fieldname": "last_contact_date",
				"label": "Last Contact Date",
				"fieldtype": "Date",
				"insert_after": "field_tracking_section",
			},
			{
				"fieldname": "next_action",
				"label": "Next Action",
				"fieldtype": "Data",
				"insert_after": "last_contact_date",
			},
			{
				"fieldname": "next_action_date",
				"label": "Next Action Date",
				"fieldtype": "Date",
				"insert_after": "next_action",
			},
			{
				"fieldname": "remarks",
				"label": "Latest Remarks",
				"fieldtype": "Small Text",
				"insert_after": "next_action_date",
			},
			{
				"fieldname": "field_tracking_col",
				"fieldtype": "Column Break",
				"insert_after": "next_action_date",
			},
			{
				"fieldname": "follow_up_alert",
				"label": "Follow-up Alert",
				"fieldtype": "Select",
				"options": FOLLOWUP_ALERT_OPTIONS,
				"read_only": 1,
				"insert_after": "field_tracking_col",
			},
			{
				"fieldname": "total_visits",
				"label": "Total Visits",
				"fieldtype": "Int",
				"default": "0",
				"read_only": 1,
				"insert_after": "follow_up_alert",
			},
			{
				"fieldname": "meetings_held",
				"label": "Meetings Held",
				"fieldtype": "Int",
				"default": "0",
				"read_only": 1,
				"insert_after": "total_visits",
			},
		],
		"Lead": [
			{
				"fieldname": "field_sales_section",
				"label": "Field Sales Scoring & Follow-up",
				"fieldtype": "Section Break",
				"insert_after": "qualification_status",
			},
			{
				"fieldname": "priority",
				"label": "Priority",
				"fieldtype": "Select",
				"options": PRIORITY_OPTIONS,
				"insert_after": "field_sales_section",
			},
			{
				"fieldname": "priority_score",
				"label": "Priority Score",
				"fieldtype": "Float",
				"precision": "2",
				"default": "0",
				"read_only": 1,
				"insert_after": "priority",
			},
			{
				"fieldname": "potential_need",
				"label": "Potential Need",
				"fieldtype": "Data",
				"insert_after": "priority_score",
			},
			{
				"fieldname": "field_sales_col",
				"fieldtype": "Column Break",
				"insert_after": "potential_need",
			},
			{
				"fieldname": "next_action",
				"label": "Next Action",
				"fieldtype": "Data",
				"insert_after": "field_sales_col",
			},
			{
				"fieldname": "next_action_date",
				"label": "Next Action Date",
				"fieldtype": "Date",
				"insert_after": "next_action",
			},
			{
				"fieldname": "remarks",
				"label": "Latest Remarks",
				"fieldtype": "Small Text",
				"insert_after": "next_action_date",
			},
			{
				"fieldname": "follow_up_alert",
				"label": "Follow-up Alert",
				"fieldtype": "Select",
				"options": FOLLOWUP_ALERT_OPTIONS,
				"read_only": 1,
				"insert_after": "next_action_date",
			},
		],
		"Opportunity": [
			{
				"fieldname": "field_sales_section",
				"label": "Field Sales Metrics",
				"fieldtype": "Section Break",
				"insert_after": "sales_stage",
			},
			{
				"fieldname": "demo_given",
				"label": "Demo Given?",
				"fieldtype": "Check",
				"default": "0",
				"insert_after": "field_sales_section",
			},
			{
				"fieldname": "quote_value",
				"label": "Quote Value (INR)",
				"fieldtype": "Currency",
				"insert_after": "demo_given",
			},
			{
				"fieldname": "order_value",
				"label": "Order Value (INR)",
				"fieldtype": "Currency",
				"insert_after": "quote_value",
			},
			{
				"fieldname": "field_opp_col",
				"fieldtype": "Column Break",
				"insert_after": "order_value",
			},
			{
				"fieldname": "next_action",
				"label": "Next Action",
				"fieldtype": "Data",
				"insert_after": "field_opp_col",
			},
			{
				"fieldname": "next_action_date",
				"label": "Follow-up Date",
				"fieldtype": "Date",
				"insert_after": "next_action",
			},
		],
	}


def ensure_missing_custom_fields() -> dict[str, list[str]]:
	"""Check every DocType for existing fields and create ONLY missing custom fields."""
	spec = get_missing_custom_fields_spec()
	to_create: dict[str, list[dict]] = {}
	report: dict[str, list[str]] = {"created": [], "already_present": []}

	for dt, fields in spec.items():
		if not frappe.db.exists("DocType", dt):
			continue
		meta = frappe.get_meta(dt)
		missing_for_dt = []
		for f in fields:
			fn = f["fieldname"]
			already_on_meta = meta.has_field(fn)
			already_cf = frappe.db.exists("Custom Field", {"dt": dt, "fieldname": fn})
			if already_on_meta or already_cf:
				report["already_present"].append(f"{dt}.{fn}")
			else:
				missing_for_dt.append(f)
				report["created"].append(f"{dt}.{fn}")
		if missing_for_dt:
			to_create[dt] = missing_for_dt

	if to_create:
		create_custom_fields(to_create, update=False)
		frappe.clear_cache()

	return report


def seed_master_lists() -> None:
	"""Idempotently seed all master lists required by Dash Data & Lists."""
	# 1. Industry Type (Lists!G2:G13)
	industries = [
		"Manufacturing",
		"Trading & Distribution",
		"Retail",
		"Healthcare & Pharma",
		"Education",
		"Real Estate & Construction",
		"Logistics & Transport",
		"Hospitality",
		"Professional Services (CA/CS)",
		"Agri & Food Processing",
		"NGO / Trust",
		"Others",
	]
	for ind in industries:
		if not frappe.db.exists("Industry Type", ind):
			frappe.get_doc({"doctype": "Industry Type", "industry": ind}).insert(ignore_permissions=True)

	# 2. Sales Stage + StagePoints (Lists!F2:F8 & R2:R8)
	stages = [
		("Prospecting", 10, 1),
		("Demo Scheduled", 30, 2),
		("Demo Done", 40, 3),
		("Proposal Sent", 60, 4),
		("Negotiation", 80, 5),
		("Closed Won", 0, 6),
		("Closed Lost", 0, 7),
	]
	for stage_name, points, order in stages:
		if not frappe.db.exists("Sales Stage", stage_name):
			doc = frappe.get_doc(
				{
					"doctype": "Sales Stage",
					"stage_name": stage_name,
					"stage_points": points,
					"stage_order": order,
				}
			)
			doc.insert(ignore_permissions=True)
		else:
			frappe.db.set_value(
				"Sales Stage",
				stage_name,
				{"stage_points": points, "stage_order": order},
				update_modified=False,
			)

	# 3. Lead Source via UTM Source (Lists!I2:I9)
	lead_sources = [
		"Referral",
		"Cold Visit",
		"Walk-in",
		"Tally Event / Webinar",
		"Website Enquiry",
		"Existing Customer",
		"Social Media",
		"Partner Network",
	]
	for src in lead_sources:
		if not frappe.db.exists("UTM Source", src):
			frappe.get_doc(
				{
					"doctype": "UTM Source",
					"name": src,
					"slug": src,
					"description": f"Field Sales Lead Source: {src}",
				}
			).insert(ignore_permissions=True)

	# 4. Field Sales Outcomes + OutcomePoints (Lists!C2:C9 & S2:S9)
	outcomes = [
		("Interested - Demo Needed", 20, 1, 0, 0, 0),
		("Interested - Quote Needed", 25, 2, 0, 0, 0),
		("Follow-up Required", 8, 3, 0, 0, 0),
		("Revisit Requested", 10, 4, 0, 0, 1),
		("Not Interested", 0, 5, 0, 1, 0),
		("Using Another Solution", 0, 6, 0, 1, 0),
		("No Meeting", 0, 7, 0, 0, 0),
		("Order Closed", 0, 8, 1, 0, 0),
	]
	for name, pts, order, won, lost, hold in outcomes:
		if not frappe.db.exists("Field Sales Outcome", name):
			frappe.get_doc(
				{
					"doctype": "Field Sales Outcome",
					"outcome_name": name,
					"outcome_points": pts,
					"sort_order": order,
					"is_won": won,
					"is_lost": lost,
					"is_on_hold": hold,
				}
			).insert(ignore_permissions=True)

	# 5. State -> StateRegion Zone (Lists!O2:P36)
	state_zones = [
		("Delhi", "North"),
		("Haryana", "North"),
		("Punjab", "North"),
		("Himachal Pradesh", "North"),
		("Uttarakhand", "North"),
		("Uttar Pradesh", "North"),
		("Jammu & Kashmir", "North"),
		("Ladakh", "North"),
		("Chandigarh", "North"),
		("Rajasthan", "North"),
		("Andhra Pradesh", "South"),
		("Telangana", "South"),
		("Karnataka", "South"),
		("Kerala", "South"),
		("Tamil Nadu", "South"),
		("Puducherry", "South"),
		("West Bengal", "East"),
		("Odisha", "East"),
		("Bihar", "East"),
		("Jharkhand", "East"),
		("Andaman & Nicobar", "East"),
		("Maharashtra", "West"),
		("Gujarat", "West"),
		("Goa", "West"),
		("Dadra & Nagar Haveli and Daman & Diu", "West"),
		("Madhya Pradesh", "Central"),
		("Chhattisgarh", "Central"),
		("Assam", "North-East"),
		("Arunachal Pradesh", "North-East"),
		("Manipur", "North-East"),
		("Meghalaya", "North-East"),
		("Mizoram", "North-East"),
		("Nagaland", "North-East"),
		("Tripura", "North-East"),
		("Sikkim", "North-East"),
	]
	for st, zone in state_zones:
		if not frappe.db.exists("Field Sales State Zone", st):
			frappe.get_doc(
				{"doctype": "Field Sales State Zone", "state_name": st, "state_zone": zone}
			).insert(ignore_permissions=True)

	# 6. Regions in Territory (Lists!H2:H7 + Settings!B9 Raipur)
	parent_india = "India" if frappe.db.exists("Territory", "India") else "All Territories"
	if not frappe.db.exists("Territory", "Raipur"):
		frappe.get_doc(
			{
				"doctype": "Territory",
				"territory_name": "Raipur",
				"parent_territory": parent_india,
				"is_group": 1,
				"is_field_sales_region": 0,
			}
		).insert(ignore_permissions=True)

	regions = [
		("Raipur City", 1),
		("Raipur Village", 2),
		("Naya Raipur", 3),
		("Kumhari", 4),
		("Baloda Bazar", 5),
		("Bhilai", 6),
	]
	for reg, order in regions:
		if not frappe.db.exists("Territory", reg):
			frappe.get_doc(
				{
					"doctype": "Territory",
					"territory_name": reg,
					"parent_territory": "Raipur",
					"is_group": 0,
					"is_field_sales_region": 1,
					"region_sort_order": order,
				}
			).insert(ignore_permissions=True)
		else:
			frappe.db.set_value(
				"Territory",
				reg,
				{"is_field_sales_region": 1, "region_sort_order": order},
				update_modified=False,
			)

	# 7. Tally Products in Item (Lists!D2:D9 & Q2:Q9)
	item_group = "Services" if frappe.db.exists("Item Group", "Services") else "All Item Groups"
	uom = "Nos" if frappe.db.exists("UOM", "Nos") else frappe.db.get_value("UOM", {}, "name")
	products = [
		("TallyPrime Silver", "New TallyPrime Licence", 1),
		("TallyPrime Gold", "Multi-user / Server", 2),
		("TallyPrime Server", "Multi-user / Server", 3),
		("Tally on Cloud", "Tally on Cloud", 4),
		("TSS / Renewal", "Upgrade / TSS Renewal", 5),
		("Customisation / Integration", "Customisation / Integration", 6),
		("Add-on / Connected Services", "Add-on Modules", 7),
		("Training / Support", "Training", 8),
	]
	for item_name, need, order in products:
		if not frappe.db.exists("Item", item_name):
			frappe.get_doc(
				{
					"doctype": "Item",
					"item_code": item_name,
					"item_name": item_name,
					"item_group": item_group,
					"stock_uom": uom,
					"is_stock_item": 0,
					"is_sales_item": 1,
					"is_field_sales_product": 1,
					"product_need": need,
					"product_sort_order": order,
				}
			).insert(ignore_permissions=True)
		else:
			frappe.db.set_value(
				"Item",
				item_name,
				{"is_field_sales_product": 1, "product_need": need, "product_sort_order": order},
				update_modified=False,
			)


def seed_settings() -> None:
	"""Seed Field Sales Settings defaults (matches Settings sheet)."""
	settings = frappe.get_single("Field Sales Settings")
	changed = False
	if not settings.report_start_date:
		settings.report_start_date = getdate(today()).replace(day=1)
		changed = True
	if not settings.reporting_manager:
		settings.reporting_manager = "Mr. Santosh Wadode"
		changed = True
	if not settings.territory and frappe.db.exists("Territory", "Raipur"):
		settings.territory = "Raipur"
		changed = True
	if not settings.partner_team_name:
		settings.partner_team_name = "Tally Field Sales Team"
		changed = True
	if not settings.weekly_off_day:
		settings.weekly_off_day = "1 - Sunday"
		changed = True
	if not settings.target_visits_attempted:
		settings.target_visits_attempted = 8
		settings.target_meetings_held = 6
		settings.target_qualified_leads = 3
		settings.target_opps_progressed = 2
		settings.target_followups_scheduled = 5
		changed = True
	if not settings.high_priority_min_score:
		settings.high_priority_min_score = 60
		settings.medium_priority_min_score = 25
		settings.qualified_lead_points = 10
		settings.points_per_met_visit = 2
		settings.max_met_visit_points = 10
		changed = True

	if not settings.executives:
		for exec_name in ("Sanjay", "James"):
			settings.append("executives", {"executive_name": exec_name, "active": 1})
		changed = True

	if changed:
		settings.save(ignore_permissions=True)


def after_install():
	ensure_missing_custom_fields()
	seed_master_lists()
	seed_settings()
	frappe.db.commit()


def after_migrate():
	ensure_missing_custom_fields()
	seed_master_lists()
	seed_settings()
	frappe.db.commit()
