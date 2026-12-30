import frappe
from frappe.model.document import Document


class ActforceAttendanceKiosk(Document):
    def validate(self):
        if self.enabled:
            if not self.kiosk_user or not self.shift_location:
                frappe.throw("A kiosk user and shift location are required before enabling the kiosk.")
            location = frappe.get_doc("Shift Location", self.shift_location)
            if not location.checkin_radius or not location.latitude or not location.longitude:
                frappe.throw("Set a positive radius and coordinates on the Shift Location first.")
            if not frappe.db.exists("Has Role", {"parent": self.kiosk_user, "role": "Actforce Kiosk Operator"}):
                frappe.throw("Assign the Actforce Kiosk Operator role to the kiosk user first.")
            user = frappe.get_doc("User", self.kiosk_user)
            if user.user_type != "Website User" or not user.enabled:
                frappe.throw("The kiosk login must be an enabled Website User.")
            if {role.role for role in user.roles} & {"System Manager", "HR Manager", "Payroll Manager"}:
                frappe.throw("Use a dedicated kiosk login without administrator or HR roles.")
