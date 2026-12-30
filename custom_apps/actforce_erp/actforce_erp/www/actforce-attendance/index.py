import frappe
from frappe import _


no_cache = 1


def get_context(context):
    if frappe.session.user == "Guest":
        frappe.redirect("/login?redirect-to=/actforce-attendance")
    roles = set(frappe.get_roles())
    manager = bool(roles & {"System Manager", "HR Manager"})
    if not manager and "Actforce Kiosk Operator" not in roles:
        frappe.throw(_("This page is for the attendance kiosk or HR manager."), frappe.PermissionError)
    context.no_header = True
    context.no_footer = True
    context.is_manager = manager
    context.kiosk_name = frappe.db.get_value(
        "Actforce Attendance Kiosk", {"kiosk_user": frappe.session.user, "enabled": 1}, "name"
    ) or ""
    context.title = "Actforce Attendance"
