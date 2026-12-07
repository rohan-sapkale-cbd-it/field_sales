from __future__ import annotations

import frappe
from frappe.utils import add_days, cint, flt, formatdate, getdate, today

TALLY_SEGMENTS = [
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

TALLY_STAGES = [
	"Prospecting",
	"Demo Scheduled",
	"Demo Done",
	"Proposal Sent",
	"Negotiation",
	"Closed Won",
	"Closed Lost",
]

PROSPECT_STATUSES = [
	"New",
	"Contacted",
	"Qualified",
	"Demo / Proposal",
	"Negotiation",
	"Won",
	"Lost",
	"On Hold",
]

TALLY_LEAD_SOURCES = [
	"Referral",
	"Cold Visit",
	"Walk-in",
	"Tally Event / Webinar",
	"Website Enquiry",
	"Existing Customer",
	"Social Media",
	"Partner Network",
]


def _excel_weekly_off_to_python_weekday(weekly_off_value: str | int | None) -> int:
	if not weekly_off_value:
		return 6
	try:
		idx = cint(str(weekly_off_value).split("-")[0].strip())
	except Exception:
		idx = 1
	return (idx - 2) % 7 if 1 <= idx <= 7 else 6


def get_settings_cached() -> frappe._dict:
	settings = frappe.get_single("Field Sales Settings")
	return settings


def compute_follow_up_alert(
	status: str | None, next_action_date: str | None, as_of_date: str | None = None
) -> str:
	"""Mirror Prospecting List column X follow-up alert logic."""
	if (status or "") in ("Won", "Lost", "Converted", "Do Not Contact"):
		return "Closed"
	if not next_action_date:
		return "No follow-up set"

	ref_date = getdate(as_of_date) if as_of_date else getdate(get_settings_cached().effective_as_of_date or today())
	due = getdate(next_action_date)
	if due < ref_date:
		return "Overdue"
	if due == ref_date:
		return "Due Today"
	if due <= add_days(ref_date, 7):
		return "Due This Week"
	return "Scheduled"


def compute_priority_score(
	status: str | None = None,
	latest_stage: str | None = None,
	latest_outcome: str | None = None,
	is_qualified: bool = False,
	meetings_held: int = 0,
	settings: frappe._dict | None = None,
) -> tuple[float, str]:
	"""Mirror Prospecting List columns W (Priority Score) & M (Priority)."""
	if (status or "") in ("Won", "Lost"):
		return 0.0, "Low"

	cfg = settings or get_settings_cached()
	stage_pts = cint(frappe.db.get_value("Sales Stage", latest_stage, "stage_points")) if latest_stage else 0
	outcome_pts = (
		cint(frappe.db.get_value("Field Sales Outcome", latest_outcome, "outcome_points"))
		if latest_outcome
		else 0
	)
	qual_pts = cint(cfg.qualified_lead_points or 10) if (is_qualified or status == "Qualified") else 0
	visit_pts = min(
		cint(cfg.max_met_visit_points or 10),
		cint(cfg.points_per_met_visit or 2) * cint(meetings_held),
	)
	score = float(stage_pts + outcome_pts + qual_pts + visit_pts)

	high_min = cint(cfg.high_priority_min_score or 60)
	med_min = cint(cfg.medium_priority_min_score or 25)
	if score >= high_min:
		tier = "High"
	elif score >= med_min:
		tier = "Medium"
	else:
		tier = "Low"
	return score, tier


def on_prospect_validate(doc, method=None):
	"""Keep Prospect ID, Priority Score, Priority, and Follow-up Alert synced."""
	if not doc.get("prospect_id"):
		count = frappe.db.count("Prospect") + 1
		doc.prospect_id = f"P-{count:03d}"

	cfg = get_settings_cached()
	score, tier = compute_priority_score(
		status=doc.get("status"),
		latest_stage=doc.get("latest_stage"),
		latest_outcome=doc.get("latest_outcome"),
		is_qualified=bool(cint(doc.get("is_qualified_lead")) or doc.get("status") == "Qualified"),
		meetings_held=cint(doc.get("meetings_held")),
		settings=cfg,
	)
	doc.priority_score = score
	doc.priority = tier
	doc.follow_up_alert = compute_follow_up_alert(
		doc.get("status"),
		doc.get("next_action_date"),
		cfg.effective_as_of_date,
	)


def on_lead_validate(doc, method=None):
	"""Keep Lead Priority Score, Priority, and Follow-up Alert synced."""
	cfg = get_settings_cached()
	closed_status = "Won" if doc.status == "Converted" else ("Lost" if doc.status == "Do Not Contact" else None)
	score, tier = compute_priority_score(
		status=closed_status,
		is_qualified=(doc.get("qualification_status") == "Qualified"),
		settings=cfg,
	)
	if doc.priority_score != score:
		doc.priority_score = score
	if not doc.priority:
		doc.priority = tier
	doc.follow_up_alert = compute_follow_up_alert(
		closed_status or doc.status,
		doc.get("next_action_date"),
		cfg.effective_as_of_date,
	)


def _has_visit_log() -> bool:
	return bool(frappe.db.exists("DocType", "Field Visit Log"))


def _get_visit_rows(start_date, end_date, executive: str | None = None) -> list[frappe._dict]:
	"""Read visit rows if Field Visit Log DocType exists; returns empty list during Dash Data phase."""
	if not _has_visit_log():
		return []
	filters: dict = {"visit_date": ["between", [start_date, end_date]]}
	if executive and executive != "All Team":
		filters["field_executive"] = executive
	return frappe.get_all(
		"Field Visit Log",
		filters=filters,
		fields=[
			"name",
			"visit_date",
			"field_executive",
			"prospect",
			"prospect_name",
			"visit_type",
			"visit_status",
			"time_spent_min",
			"outcome",
			"qualified_lead",
			"opportunity_progressed",
			"opportunity_stage",
			"follow_up_date",
			"km_travelled",
			"quote_value",
			"order_value",
			"travel_expense",
			"demo_given",
		],
	)


@frappe.whitelist()
def get_dash_data(
	start_date: str | None = None,
	end_date: str | None = None,
	as_of_date: str | None = None,
	executive: str | None = None,
) -> dict:
	"""Compute complete Dash Data dataset mirroring the Dash Data and Dashboard workbook sheets."""
	cfg = get_settings_cached()
	p_start = getdate(start_date or cfg.report_start_date or getdate(today()).replace(day=1))
	p_end = getdate(end_date) if end_date else add_days(p_start, 29)
	eff_as_of = getdate(as_of_date or cfg.as_of_date_override or today())

	off_weekday = _excel_weekly_off_to_python_weekday(cfg.weekly_off_day)
	total_days = max(1, (p_end - p_start).days + 1)
	dates = [add_days(p_start, idx) for idx in range(total_days)]
	working_days = sum(1 for d in dates if d.weekday() != off_weekday)

	active_execs = [
		row.executive_name for row in (cfg.executives or []) if cint(row.active) and row.executive_name
	]
	team_size = len(active_execs)

	visit_rows = _get_visit_rows(p_start, p_end, executive)
	visits_by_date: dict = {}
	for v in visit_rows:
		visits_by_date.setdefault(getdate(v.visit_date), []).append(v)

	# 1. Day-wise 30-day series (Dash Data rows 4..33)
	daily_series = []
	for idx, d in enumerate(dates, start=1):
		day_visits = visits_by_date.get(d, [])
		attempted = len(day_visits)
		met = sum(1 for v in day_visits if v.visit_status == "Met")
		qualified = sum(1 for v in day_visits if cint(v.qualified_lead) or v.qualified_lead == "Yes")
		opps_prog = sum(
			1 for v in day_visits if cint(v.opportunity_progressed) or v.opportunity_progressed == "Yes"
		)
		orders = sum(1 for v in day_visits if v.outcome == "Order Closed")
		talk_min = sum(flt(v.time_spent_min) for v in day_visits if v.visit_status == "Met")
		km = sum(flt(v.km_travelled) for v in day_visits)
		daily_series.append(
			{
				"day": idx,
				"date": str(d),
				"label": formatdate(d, "dd-MMM"),
				"attempted": attempted,
				"met": met,
				"meet_rate": (met / attempted) if attempted else 0.0,
				"qualified": qualified,
				"opps_progressed": opps_prog,
				"orders": orders,
				"talk_min": talk_min,
				"km": km,
			}
		)

	total_attempted = sum(r["attempted"] for r in daily_series)
	total_met = sum(r["met"] for r in daily_series)
	total_qualified = sum(r["qualified"] for r in daily_series)
	total_opps_prog = sum(r["opps_progressed"] for r in daily_series)
	total_orders_closed = sum(r["orders"] for r in daily_series)
	total_talk_min = sum(r["talk_min"] for r in daily_series)
	total_km = sum(flt(v.km_travelled) for v in visit_rows)
	total_expenses = sum(flt(v.travel_expense) for v in visit_rows)
	total_demos = sum(1 for v in visit_rows if cint(v.demo_given) or v.demo_given == "Yes")
	total_followups_sched = sum(1 for v in visit_rows if v.follow_up_date)

	# Financial totals from Visit Log + fallback/rollups from ERPNext Quotations & Sales Orders in period
	visit_quote_val = sum(flt(v.quote_value) for v in visit_rows)
	visit_order_val = sum(flt(v.order_value) for v in visit_rows)
	erp_quote_val = flt(
		frappe.db.sql(
			"""SELECT COALESCE(SUM(base_grand_total), 0) FROM `tabQuotation`
			WHERE docstatus < 2 AND transaction_date BETWEEN %s AND %s""",
			(p_start, p_end),
		)[0][0]
	)
	erp_order_val = flt(
		frappe.db.sql(
			"""SELECT COALESCE(SUM(base_grand_total), 0) FROM `tabSales Order`
			WHERE docstatus = 1 AND transaction_date BETWEEN %s AND %s""",
			(p_start, p_end),
		)[0][0]
	)
	quote_value = visit_quote_val if visit_quote_val > 0 else erp_quote_val
	order_value = visit_order_val if visit_order_val > 0 else erp_order_val

	# 2. Prospecting List rollups (from Prospect DocType)
	prospects = frappe.get_all(
		"Prospect",
		fields=[
			"name",
			"prospect_id",
			"company_name",
			"industry",
			"territory",
			"city",
			"state",
			"state_zone",
			"utm_source",
			"status",
			"priority",
			"priority_score",
			"latest_stage",
			"next_action",
			"next_action_date",
			"follow_up_alert",
			"prospect_owner",
			"owner_executive",
			"total_visits",
			"meetings_held",
		],
		order_by="priority_score desc, creation asc",
	)

	unique_prospects = len(prospects)
	prospects_won = sum(1 for p in prospects if p.status == "Won")
	prospects_lost = sum(1 for p in prospects if p.status == "Lost")
	active_pipeline = sum(
		1 for p in prospects if p.status in ("Qualified", "Demo / Proposal", "Negotiation")
	)

	followups_overdue = 0
	due_today = 0
	due_this_week = 0
	for p in prospects:
		alert = compute_follow_up_alert(p.status, p.next_action_date, eff_as_of)
		p["computed_alert"] = alert
		if alert == "Overdue":
			followups_overdue += 1
		elif alert == "Due Today":
			due_today += 1
		elif alert == "Due This Week":
			due_this_week += 1

	high_priority_open = sum(
		1 for p in prospects if p.priority == "High" and p.status not in ("Won", "Lost")
	)

	# Targets
	effective_team_for_target = 1 if (executive and executive != "All Team") else team_size
	period_target_attempted = cint(cfg.target_visits_attempted) * effective_team_for_target * working_days
	period_target_met = cint(cfg.target_meetings_held) * effective_team_for_target * working_days
	period_target_qualified = cint(cfg.target_qualified_leads) * effective_team_for_target * working_days
	period_target_opps = cint(cfg.target_opps_progressed) * effective_team_for_target * working_days
	period_target_followups = (
		cint(cfg.target_followups_scheduled) * effective_team_for_target * working_days
	)

	kpis = {
		"visits_attempted": total_attempted,
		"meetings_held": total_met,
		"meet_rate": (total_met / total_attempted) if total_attempted else 0.0,
		"meeting_time_hrs": total_talk_min / 60.0,
		"avg_talk_min_per_meeting": (total_talk_min / total_met) if total_met else 0.0,
		"qualified_leads": total_qualified,
		"qualified_pct_of_met": (total_qualified / total_met) if total_met else 0.0,
		"opps_progressed": total_opps_prog,
		"orders_closed": total_orders_closed,
		"unique_prospects": unique_prospects,
		"period_target_attempted": period_target_attempted,
		"working_days": working_days,
		"target_achievement": (total_attempted / period_target_attempted) if period_target_attempted else 0.0,
		"avg_visits_per_working_day": (total_attempted / working_days) if working_days else 0.0,
		"prospects_won": prospects_won,
		"prospects_lost": prospects_lost,
		"win_rate": (prospects_won / (prospects_won + prospects_lost))
		if (prospects_won + prospects_lost)
		else 0.0,
		"active_pipeline": active_pipeline,
		"followups_overdue": followups_overdue,
		"due_today": due_today,
		"due_this_week": due_this_week,
		"high_priority_open": high_priority_open,
		"order_value": order_value,
		"km_travelled": total_km,
		"km_per_visit": (total_km / total_attempted) if total_attempted else 0.0,
		"quote_value": quote_value,
		"expenses": total_expenses,
		"demos_given": total_demos,
	}

	# 3. Breakdowns
	outcome_names = [
		o.name for o in frappe.get_all("Field Sales Outcome", fields=["name"], order_by="sort_order asc")
	]
	outcomes = [
		{"outcome": name, "count": sum(1 for v in visit_rows if v.outcome == name)}
		for name in outcome_names
	]

	pipeline_stage = [
		{
			"stage": st,
			"prospects": sum(1 for p in prospects if (p.latest_stage or "Prospecting") == st),
		}
		for st in TALLY_STAGES
	]

	prospect_status = [
		{"status": st, "prospects": sum(1 for p in prospects if (p.status or "New") == st)}
		for st in PROSPECT_STATUSES
	]

	priority_breakdown = [
		{"priority": pr, "prospects": sum(1 for p in prospects if (p.priority or "Low") == pr)}
		for pr in ("High", "Medium", "Low")
	]

	segment_breakdown = [
		{
			"segment": seg,
			"total": sum(1 for p in prospects if p.industry == seg),
			"won": sum(1 for p in prospects if p.industry == seg and p.status == "Won"),
		}
		for seg in TALLY_SEGMENTS
	]

	region_rows = frappe.get_all(
		"Territory",
		filters={"is_field_sales_region": 1},
		fields=["name"],
		order_by="region_sort_order asc, name asc",
	)
	region_names = [r.name for r in region_rows] or [
		"Raipur City",
		"Raipur Village",
		"Naya Raipur",
		"Kumhari",
		"Baloda Bazar",
		"Bhilai",
	]
	region_breakdown = [
		{
			"region": reg,
			"total": sum(1 for p in prospects if p.territory == reg),
			"won": sum(1 for p in prospects if p.territory == reg and p.status == "Won"),
		}
		for reg in region_names
	]

	lead_source_breakdown = [
		{
			"lead_source": src,
			"total": sum(1 for p in prospects if p.utm_source == src),
			"won": sum(1 for p in prospects if p.utm_source == src and p.status == "Won"),
		}
		for src in TALLY_LEAD_SOURCES
	]

	# 4. Period Target vs Actual
	def _target_row(metric: str, target: int, actual: int) -> dict:
		pct = (actual / target) if target else 0.0
		status_label = "Target Met" if pct >= 1.0 else ("Near Target" if pct >= 0.75 else "Below Target")
		return {
			"metric": metric,
			"period_target": target,
			"actual": actual,
			"achievement_pct": pct,
			"status": status_label,
		}

	target_vs_actual = [
		_target_row("Visits Attempted", period_target_attempted, total_attempted),
		_target_row("Meetings Held", period_target_met, total_met),
		_target_row("Qualified Leads", period_target_qualified, total_qualified),
		_target_row("Opportunities Progressed", period_target_opps, total_opps_prog),
		_target_row("Follow-ups Scheduled", period_target_followups, total_followups_sched),
	]

	# 5. Consultant Leaderboard
	leaderboard = []
	for exec_name in active_execs:
		ev = [v for v in visit_rows if v.field_executive == exec_name]
		e_att = len(ev)
		e_met = sum(1 for v in ev if v.visit_status == "Met")
		e_qual = sum(1 for v in ev if cint(v.qualified_lead) or v.qualified_lead == "Yes")
		e_opps = sum(1 for v in ev if cint(v.opportunity_progressed) or v.opportunity_progressed == "Yes")
		e_ord = sum(1 for v in ev if v.outcome == "Order Closed")
		e_talk = sum(flt(v.time_spent_min) for v in ev if v.visit_status == "Met") / 60.0
		e_new = sum(1 for v in ev if v.visit_type == "New Visit")
		leaderboard.append(
			{
				"executive": exec_name,
				"attempted": e_att,
				"met": e_met,
				"meet_rate": (e_met / e_att) if e_att else 0.0,
				"qualified": e_qual,
				"opps_progressed": e_opps,
				"orders": e_ord,
				"talk_hrs": e_talk,
				"new_visits": e_new,
			}
		)

	# 6. Hot Prospects Top 10 (open prospects with score >= 1)
	open_scored = [
		p for p in prospects if p.status not in ("Won", "Lost") and flt(p.priority_score) >= 1
	]
	open_scored.sort(key=lambda x: flt(x.priority_score), reverse=True)
	hot_prospects = [
		{
			"rank": idx,
			"name": p.name,
			"prospect_id": p.prospect_id,
			"company": p.company_name,
			"segment": p.industry,
			"city": p.city,
			"status": p.status,
			"priority": p.priority,
			"score": flt(p.priority_score),
			"next_action": p.next_action,
			"next_date": str(p.next_action_date) if p.next_action_date else "",
			"follow_up_alert": p.get("computed_alert"),
			"owner": p.get("owner_executive") or p.prospect_owner,
		}
		for idx, p in enumerate(open_scored[:10], start=1)
	]

	return {
		"meta": {
			"report_start_date": str(p_start),
			"report_end_date": str(p_end),
			"effective_as_of_date": str(eff_as_of),
			"reporting_manager": cfg.reporting_manager,
			"territory": cfg.territory,
			"partner_team_name": cfg.partner_team_name,
			"team_size": team_size,
			"working_days": working_days,
			"visit_log_active": _has_visit_log(),
		},
		"kpis": kpis,
		"daily_series": daily_series,
		"breakdowns": {
			"outcomes": outcomes,
			"pipeline_stage": pipeline_stage,
			"prospect_status": prospect_status,
			"priority": priority_breakdown,
			"segment": segment_breakdown,
			"region": region_breakdown,
			"lead_source": lead_source_breakdown,
		},
		"target_vs_actual": target_vs_actual,
		"consultant_leaderboard": leaderboard,
		"hot_prospects": hot_prospects,
	}
