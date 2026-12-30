"""Small, repeatable Actforce HR defaults. Employee pay and leave remain individual decisions."""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


COMPANY = "Actforce Engineers Pvt Ltd"


def ensure_hrms_configuration():
    if "hrms" not in frappe.get_installed_apps():
        return

    _limit_employee_self_service()
    _ensure_attendance_kiosk()

    for title in (
        "Technician",
        "Operations Executive",
        "HR Executive",
        "Finance and Accounts Executive",
        "Sales and Marketing Executive",
        "Trainee",
    ):
        if not frappe.db.exists("Designation", title):
            frappe.get_doc({"doctype": "Designation", "designation_name": title}).insert(
                ignore_permissions=True
            )

    for title, abbreviation in (
        ("Performance Incentive", "AFINC"),
        ("Discretionary Bonus", "AFBON"),
        ("Other Allowance", "AFOTH"),
    ):
        if not frappe.db.exists("Salary Component", title):
            frappe.get_doc(
                {
                    "doctype": "Salary Component",
                    "salary_component": title,
                    "salary_component_abbr": abbreviation,
                    "type": "Earning",
                }
            ).insert(ignore_permissions=True)

    _ensure_appointment_template()
    _ensure_boarding_template(
        "Employee Onboarding Template",
        "Actforce Standard Onboarding",
        (
            ("Verify identity and joining details", "HR User"),
            ("Record department, designation and reporting manager", "HR User"),
            ("Issue and retain reviewed employment documents", "HR Manager"),
            ("Record approved salary structure and leave policy", "HR Manager"),
            ("Create linked employee self-service account", "System Manager"),
            ("Assign company policies and record acknowledgements", "HR User"),
        ),
    )
    _ensure_boarding_template(
        "Employee Separation Template",
        "Actforce Standard Separation",
        (
            ("Record resignation or separation decision and notice", "HR Manager"),
            ("Complete work handover and asset return", "HR User"),
            ("Review final attendance, leave and payroll", "HR Manager"),
            ("Prepare and approve full and final settlement", "HR Manager"),
            ("Disable the employee user account on exit", "System Manager"),
            ("Issue reviewed experience and relieving documents", "HR Manager"),
        ),
    )


def _ensure_attendance_kiosk():
    if not frappe.db.get_single_value("HR Settings", "allow_geolocation_tracking"):
        frappe.db.set_single_value("HR Settings", "allow_geolocation_tracking", 1)
    create_custom_fields({"Employee": [
        {"fieldname": "actforce_kiosk_pin_hash", "label": "Kiosk PIN Hash", "fieldtype": "Data",
         "insert_after": "attendance_device_id", "hidden": 1, "no_copy": 1, "print_hide": 1,
         "permlevel": 1},
        {"fieldname": "actforce_face_descriptor", "label": "Face Matching Template", "fieldtype": "Long Text",
         "insert_after": "actforce_kiosk_pin_hash", "hidden": 1, "no_copy": 1, "print_hide": 1,
         "permlevel": 1},
    ]}, update=True)
    location_name = "Steelfab Industries Unit 2"
    if not frappe.db.exists("Shift Location", location_name):
        frappe.get_doc({
            "doctype": "Shift Location", "location_name": location_name,
            "checkin_radius": 500,
        }).insert(ignore_permissions=True)
    if frappe.db.exists("DocType", "Actforce Attendance Kiosk") and not frappe.db.exists(
        "Actforce Attendance Kiosk", location_name
    ):
        frappe.get_doc({
            "doctype": "Actforce Attendance Kiosk", "kiosk_name": location_name,
            "enabled": 0, "shift_location": location_name, "maximum_accuracy_meters": 150,
        }).insert(ignore_permissions=True)


def _limit_employee_self_service():
    """The native ESS type may edit Employee; Actforce requires HR-only edits."""
    if not frappe.db.exists("User Type", "Employee Self Service"):
        return
    user_type = frappe.get_doc("User Type", "Employee Self Service")
    changed = False
    for row in user_type.user_doctypes:
        if row.document_type == "Employee" and row.write:
            row.write = 0
            changed = True
    if not any(row.document_type == "Attendance" for row in user_type.user_doctypes):
        user_type.append("user_doctypes", {"document_type": "Attendance", "read": 1})
        changed = True
    if changed:
        user_type.flags.ignore_links = True
        user_type.save(ignore_permissions=True)


def _ensure_appointment_template():
    title = "Actforce General Appointment Draft"
    if frappe.db.exists("Appointment Letter Template", title):
        return
    doc = frappe.get_doc(
        {
            "doctype": "Appointment Letter Template",
            "template_name": title,
            "introduction": (
                "Actforce Engineers Pvt Ltd offers the position recorded in the approved job offer. "
                "Complete and review the individual terms below before issue or signature."
            ),
            "terms": [
                {"title": "Position and reporting", "description": "Designation, department, work location, reporting manager and joining date: [complete from approved offer]."},
                {"title": "Compensation", "description": "Fixed pay, variable pay, payment frequency and any benefits: [attach approved compensation schedule]."},
                {"title": "Working arrangements", "description": "Hours, weekly rest, attendance method, probation and notice terms: [insert approved terms after legal review]."},
                {"title": "Leave and statutory benefits", "description": "Apply the current company policy and statutory entitlements for this employee and establishment; attach the approved policy."},
                {"title": "Confidentiality and work product", "description": "Attach the reviewed, position-appropriate confidentiality and intellectual-property agreement if applicable."},
            ],
            "closing_notes": "Draft template. Obtain authorised company and employee acceptance after legal and payroll review.",
        }
    )
    doc.insert(ignore_permissions=True)


def _ensure_boarding_template(doctype, title, activities):
    if frappe.db.exists(doctype, {"title": title, "company": COMPANY}):
        return
    frappe.get_doc(
        {
            "doctype": doctype,
            "title": title,
            "company": COMPANY,
            "activities": [
                {"activity_name": activity, "role": role, "description": activity}
                for activity, role in activities
            ],
        }
    ).insert(ignore_permissions=True)
