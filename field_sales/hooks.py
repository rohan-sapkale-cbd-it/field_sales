app_name = "field_sales"
app_title = "Field Sales"
app_publisher = "CBD IT Solutions"
app_description = "Field Sales Executive Visit Activity & Pipeline Dashboard Module"
app_email = "support@cbdit.local"
app_license = "mit"

after_install = "field_sales.setup.install.after_install"
after_migrate = "field_sales.setup.install.after_migrate"

doc_events = {
	"Prospect": {
		"validate": "field_sales.field_sales.dash_data.on_prospect_validate",
	},
	"Lead": {
		"validate": "field_sales.field_sales.dash_data.on_lead_validate",
	},
}
