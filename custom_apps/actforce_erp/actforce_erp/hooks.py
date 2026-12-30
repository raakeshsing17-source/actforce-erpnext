app_name = "actforce_erp"
app_title = "Actforce ERP"
app_logo_url = "/assets/actforce_erp/images/actforce-logo.jpg"
boot_session = "actforce_erp.branding.apply_desk_brand"
app_publisher = "Actforce Engineers Pvt Ltd"
app_description = "Manufacturing enquiry and drawing workflow"
app_email = "dev@example.invalid"
app_license = "mit"

before_install = "actforce_erp.setup.ensure_roles"
after_install = "actforce_erp.setup.install"
before_migrate = "actforce_erp.setup.ensure_roles"
after_migrate = "actforce_erp.setup.after_migrate"

doc_events = {
    "Quotation": {"validate": "actforce_erp.workflow.validate_quotation"},
    "Sales Order": {"validate": "actforce_erp.workflow.validate_sales_order"},
    "Purchase Order": {
        "validate": "actforce_erp.workflow.validate_purchase_order",
        "on_submit": "actforce_erp.workflow.purchase_order_submitted",
    },
    "File": {"validate": "actforce_erp.workflow.validate_drawing_file",
             "on_trash": "actforce_erp.workflow.protect_drawing_file"},
}

doctype_js = {
    "Communication": "public/js/communication_enquiry.js",
    "Customer": "public/js/customer_gstin.js",
    "Quotation": "public/js/quotation_costing.js",
    "Sales Order": "public/js/sales_order_proforma.js",
}

permission_query_conditions = {
    "Employee": "actforce_erp.hr_permissions.employee_query",
    "Salary Slip": "actforce_erp.hr_permissions.salary_slip_query",
    "Attendance": "actforce_erp.hr_permissions.attendance_query",
    "Employee Checkin": "actforce_erp.hr_permissions.employee_checkin_query",
    "Leave Application": "actforce_erp.hr_permissions.leave_application_query",
    "File": "actforce_erp.hr_permissions.employee_file_query",
}

has_permission = {
    "Employee": "actforce_erp.hr_permissions.employee_permission",
    "Salary Slip": "actforce_erp.hr_permissions.salary_slip_permission",
    "Attendance": "actforce_erp.hr_permissions.attendance_permission",
    "Employee Checkin": "actforce_erp.hr_permissions.employee_checkin_permission",
    "Leave Application": "actforce_erp.hr_permissions.leave_application_permission",
    "File": "actforce_erp.hr_permissions.employee_file_permission",
}

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "actforce_erp",
# 		"logo": "/assets/actforce_erp/logo.png",
# 		"title": "Actforce ERP",
# 		"route": "/actforce_erp",
# 		"has_permission": "actforce_erp.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `actforce_erp/dock/actforce_erp/actforce_erp.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/actforce_erp/css/actforce_erp.css"
# app_include_js = "/assets/actforce_erp/js/actforce_erp.js"

# include js, css files in header of web template
web_include_css = "/assets/actforce_erp/css/actforce-brand.css"
# web_include_js = "/assets/actforce_erp/js/actforce_erp.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "actforce_erp/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "actforce_erp/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "actforce_erp.utils.jinja_methods",
# 	"filters": "actforce_erp.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "actforce_erp.install.before_install"
# after_install = "actforce_erp.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "actforce_erp.uninstall.before_uninstall"
# after_uninstall = "actforce_erp.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "actforce_erp.utils.before_app_install"
# after_app_install = "actforce_erp.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "actforce_erp.utils.before_app_uninstall"
# after_app_uninstall = "actforce_erp.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "actforce_erp.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "actforce_erp.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "actforce_erp.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["actforce_erp.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"actforce_erp.tasks.all"
# 	],
# 	"daily": [
# 		"actforce_erp.tasks.daily"
# 	],
# 	"hourly": [
# 		"actforce_erp.tasks.hourly"
# 	],
# 	"weekly": [
# 		"actforce_erp.tasks.weekly"
# 	],
# 	"monthly": [
# 		"actforce_erp.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "actforce_erp.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "actforce_erp.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "actforce_erp.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "actforce_erp.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["actforce_erp.utils.before_request"]
# after_request = ["actforce_erp.utils.after_request"]

# Job Events
# ----------
# before_job = ["actforce_erp.utils.before_job"]
# after_job = ["actforce_erp.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"actforce_erp.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

