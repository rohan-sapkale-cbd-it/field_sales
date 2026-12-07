from __future__ import annotations

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, time_diff_in_seconds


def compute_prospect_status(
	latest_outcome: str | None,
	latest_stage: str | None,
	is_qualified: bool,
	meetings_held: int,
) -> str:
	"""Mirror Prospecting List column N status derivation rules."""
	if latest_outcome:
		outcome_flags = frappe.db.get_value(
			"Field Sales Outcome",
			latest_outcome,
			["is_won", "is_lost", "is_on_hold"],
			as_dict=True,
		)
	else:
		outcome_flags = None

	if (outcome_flags and cint(outcome_flags.is_won)) or latest_outcome == "Order Closed" or latest_stage == "Closed Won":
		return "Won"
	if (
		(outcome_flags and cint(outcome_flags.is_lost))
		or latest_stage == "Closed Lost"
		or latest_outcome in ("Not Interested", "Using Another Solution")
	):
		return "Lost"
	if latest_stage == "Negotiation":
		return "Negotiation"
	if latest_stage in ("Proposal Sent", "Demo Scheduled", "Demo Done"):
		return "Demo / Proposal"
	if is_qualified:
		return "Qualified"
	if (outcome_flags and cint(outcome_flags.is_on_hold)) or latest_outcome == "Revisit Requested":
		return "On Hold"
	if cint(meetings_held) > 0:
		return "Contacted"
	return "New"


def sync_prospect_from_visits(prospect_name: str | None) -> None:
	"""Recompute Prospect rollup fields directly from its chronological Field Visit Log history."""
	if not prospect_name or not frappe.db.exists("Prospect", prospect_name):
		return

	visits = frappe.get_all(
		"Field Visit Log",
		filters={"prospect": prospect_name},
		fields=[
			"name",
			"visit_date",
			"field_executive",
			"visit_status",
			"outcome",
			"product_discussed",
			"potential_need",
			"qualified_lead",
			"opportunity_stage",
			"next_action",
			"follow_up_date",
			"remarks",
			"area_route",
			"city",
			"state",
			"contact_person",
			"designation",
			"phone",
			"email",
			"industry",
			"lead_source",
			"creation",
		],
		order_by="visit_date asc, creation asc",
	)

	prospect = frappe.get_doc("Prospect", prospect_name)
	if not visits:
		prospect.total_visits = 0
		prospect.meetings_held = 0
		prospect.latest_outcome = None
		prospect.latest_stage = "Prospecting"
		prospect.is_qualified_lead = 0
		prospect.status = "New"
		prospect.next_action = None
		prospect.next_action_date = None
		prospect.last_contact_date = None
		prospect.save(ignore_permissions=True)
		return

	latest = visits[-1]
	first = visits[0]

	total_visits = len(visits)
	meetings_held = sum(1 for v in visits if v.visit_status == "Met")
	latest_stage = latest.opportunity_stage or "Prospecting"
	is_qualified = bool(cint(latest.qualified_lead))

	prospect.total_visits = total_visits
	prospect.meetings_held = meetings_held
	prospect.last_contact_date = latest.visit_date
	prospect.latest_stage = latest_stage
	prospect.latest_outcome = latest.outcome
	prospect.is_qualified_lead = 1 if is_qualified else 0
	prospect.status = compute_prospect_status(
		latest.outcome, latest_stage, is_qualified, meetings_held
	)
	prospect.next_action = latest.next_action
	prospect.next_action_date = latest.follow_up_date
	prospect.remarks = latest.remarks
	prospect.owner_executive = latest.field_executive

	if latest.product_discussed:
		prospect.potential_need = (
			latest.potential_need
			or frappe.db.get_value("Item", latest.product_discussed, "product_need")
			or prospect.potential_need
		)

	# Keep core Prospect profile populated if initially blank (matches Prospecting List first-row lookup)
	if not prospect.industry and first.industry:
		prospect.industry = first.industry
	if not prospect.territory and first.area_route:
		prospect.territory = first.area_route
	if not prospect.city and first.city:
		prospect.city = first.city
	if not prospect.state and first.state:
		prospect.state = first.state
	if not prospect.utm_source and first.lead_source:
		prospect.utm_source = first.lead_source
	if not prospect.decision_maker and first.contact_person:
		prospect.decision_maker = first.contact_person
	if not prospect.designation and first.designation:
		prospect.designation = first.designation
	if not prospect.phone and first.phone:
		prospect.phone = first.phone
	if not prospect.email and first.email:
		prospect.email = first.email

	# Link ERPNext User owner if configured on Field Sales Settings
	exec_user = frappe.db.get_value(
		"Field Sales Executive",
		{"parent": "Field Sales Settings", "executive_name": latest.field_executive},
		"user",
	)
	if exec_user:
		prospect.prospect_owner = exec_user

	prospect.save(ignore_permissions=True)


class FieldVisitLog(Document):
	"""Master Field Visit entry; drives Prospecting List rollups and Dash Data metrics."""

	def validate(self):
		self._sync_company_and_executive()
		self._sync_time_spent()
		self._sync_product_need()
		self._resolve_prospect_link()

	def before_save(self):
		self._ensure_prospect_exists()

	def on_update(self):
		sync_prospect_from_visits(self.prospect)

	def on_trash(self):
		prospect_name = self.prospect
		if prospect_name:
			# Defer sync until after deletion commits inside the same tx
			frappe.db.set_value("Field Visit Log", self.name, "prospect", None, update_modified=False)
			sync_prospect_from_visits(prospect_name)

	def _sync_company_and_executive(self):
		if not self.company:
			self.company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
				"Global Defaults", "default_company"
			)
		if self.field_executive and not self.employee:
			emp = frappe.db.get_value(
				"Field Sales Executive",
				{"parent": "Field Sales Settings", "executive_name": self.field_executive},
				"employee",
			)
			if emp:
				self.employee = emp

	def _sync_time_spent(self):
		if self.check_in_time and self.check_out_time and cint(self.time_spent_min) <= 0:
			diff_sec = time_diff_in_seconds(str(self.check_out_time), str(self.check_in_time))
			if diff_sec > 0:
				self.time_spent_min = round(diff_sec / 60)

	def _sync_product_need(self):
		if self.product_discussed:
			self.potential_need = (
				frappe.db.get_value("Item", self.product_discussed, "product_need") or ""
			)

	def _resolve_prospect_link(self):
		if self.prospect and not self.prospect_name:
			self.prospect_name = frappe.db.get_value("Prospect", self.prospect, "company_name") or self.prospect
		elif not self.prospect and self.prospect_name:
			existing = frappe.db.get_value("Prospect", {"company_name": self.prospect_name}, "name")
			if existing:
				self.prospect = existing

	def _ensure_prospect_exists(self):
		if self.prospect:
			return
		if not self.prospect_name:
			frappe.throw(_("Prospect Name is required."))

		existing = frappe.db.get_value("Prospect", {"company_name": self.prospect_name}, "name")
		if existing:
			self.prospect = existing
			return

		p = frappe.get_doc(
			{
				"doctype": "Prospect",
				"company_name": self.prospect_name,
				"company": self.company,
				"industry": self.industry,
				"territory": self.area_route,
				"city": self.city,
				"state": self.state,
				"utm_source": self.lead_source,
				"decision_maker": self.contact_person,
				"designation": self.designation,
				"phone": self.phone,
				"email": self.email,
				"owner_executive": self.field_executive,
				"status": "New",
				"latest_stage": self.opportunity_stage or "Prospecting",
			}
		)
		p.insert(ignore_permissions=True)
		self.prospect = p.name


@frappe.whitelist()
def get_field_sales_executives() -> list[str]:
	"""Return active executive names configured in Field Sales Settings."""
	rows = frappe.get_all(
		"Field Sales Executive",
		filters={"parent": "Field Sales Settings", "active": 1},
		fields=["executive_name"],
		order_by="idx asc",
	)
	return [r.executive_name for r in rows if r.executive_name]


@frappe.whitelist()
def get_prospect_prefill(prospect: str) -> dict:
	"""Return Prospect details to prefill a Visit Log form when an existing Prospect is picked."""
	if not prospect or not frappe.db.exists("Prospect", prospect):
		return {}
	return frappe.db.get_value(
		"Prospect",
		prospect,
		[
			"company_name",
			"industry",
			"territory",
			"city",
			"state",
			"state_zone",
			"utm_source",
			"decision_maker",
			"designation",
			"phone",
			"email",
		],
		as_dict=True,
	) or {}
