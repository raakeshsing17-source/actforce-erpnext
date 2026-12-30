"""Keep the ERPNext desk entry usable under the site's Actforce identity."""

ACTFORCE_LOGO = "/assets/actforce_erp/images/actforce-logo.jpg"


def apply_desk_brand(bootinfo):
	for app in bootinfo.get("app_data") or []:
		if app.get("app_name") == "erpnext":
			app["app_title"] = "Actforce ERP"
			app["app_logo_url"] = ACTFORCE_LOGO
