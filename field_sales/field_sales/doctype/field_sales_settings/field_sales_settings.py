import frappe
from frappe.model.document import Document
from frappe.utils import add_days, cint, getdate, today


def _excel_weekly_off_to_python_weekday(weekly_off_value: str | int | None) -> int:
	"""Convert Excel WEEKDAY index ('1 - Sunday'..'7 - Saturday') to Python weekday (0=Mon..6=Sun)."""
	if not weekly_off_value:
		return 6
	try:
		excel_idx = cint(str(weekly_off_value).split("-")[0].strip())
	except Exception:
		excel_idx = 1
	if excel_idx < 1 or excel_idx > 7:
		excel_idx = 1
	return (excel_idx - 2) % 7


class FieldSalesSettings(Document):
	"""Configuration settings driving Field Sales Dash Data calculations and targets."""

	def validate(self):
		if not self.report_start_date:
			self.report_start_date = getdate(today()).replace(day=1)

		start = getdate(self.report_start_date)
		self.report_end_date = add_days(start, 29)
		self.effective_as_of_date = (
			getdate(self.as_of_date_override) if self.as_of_date_override else getdate(today())
		)

		active_execs = [row for row in (self.executives or []) if cint(row.active)]
		self.team_size = len(active_execs)

		off_weekday = _excel_weekly_off_to_python_weekday(self.weekly_off_day)
		self.working_days = sum(
			1 for offset in range(30) if add_days(start, offset).weekday() != off_weekday
		)

		multiplier = cint(self.team_size) * cint(self.working_days)
		self.period_target_attempted = cint(self.target_visits_attempted) * multiplier
		self.period_target_met = cint(self.target_meetings_held) * multiplier
		self.period_target_qualified = cint(self.target_qualified_leads) * multiplier
		self.period_target_opps_progressed = cint(self.target_opps_progressed) * multiplier
		self.period_target_followups = cint(self.target_followups_scheduled) * multiplier
