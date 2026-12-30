"""Extra server-side isolation for Actforce employee self-service."""

import frappe


PRIVILEGED_HR_ROLES = {"System Manager", "HR Manager", "Payroll Manager"}


def _restricted_employee(user):
    user = user or frappe.session.user
    roles = set(frappe.get_roles(user))
    if "Employee Self Service" not in roles or roles & PRIVILEGED_HR_ROLES:
        return None
    return frappe.db.get_value("Employee", {"user_id": user}, "name") or ""


def employee_query(user=None):
    employee = _restricted_employee(user)
    if employee is None:
        return None
    if not employee:
        return "1=0"
    return f"`tabEmployee`.`name` = {frappe.db.escape(employee)}"


def employee_permission(doc, ptype=None, user=None):
    employee = _restricted_employee(user)
    if employee is None:
        return True
    return bool(employee and doc.name == employee and ptype in ("read", "print"))


def salary_slip_query(user=None):
    employee = _restricted_employee(user)
    if employee is None:
        return None
    if not employee:
        return "1=0"
    return f"`tabSalary Slip`.`employee` = {frappe.db.escape(employee)} AND `tabSalary Slip`.`docstatus` = 1"


def salary_slip_permission(doc, ptype=None, user=None):
    employee = _restricted_employee(user)
    if employee is None:
        return True
    return bool(employee and doc.employee == employee and doc.docstatus == 1 and ptype in ("read", "print"))


def attendance_query(user=None):
    employee = _restricted_employee(user)
    if employee is None:
        return None
    if not employee:
        return "1=0"
    return f"`tabAttendance`.`employee` = {frappe.db.escape(employee)}"


def attendance_permission(doc, ptype=None, user=None):
    employee = _restricted_employee(user)
    if employee is None:
        return True
    return bool(employee and doc.employee == employee and ptype in ("read", "print"))


def employee_checkin_query(user=None):
    employee = _restricted_employee(user)
    if employee is None:
        return None
    if not employee:
        return "1=0"
    return f"`tabEmployee Checkin`.`employee` = {frappe.db.escape(employee)}"


def employee_checkin_permission(doc, ptype=None, user=None):
    employee = _restricted_employee(user)
    if employee is None:
        return True
    return bool(employee and doc.employee == employee and ptype in ("read", "print"))


def leave_application_query(user=None):
    user = user or frappe.session.user
    roles = set(frappe.get_roles(user))
    if "Employee Self Service" not in roles or roles & (PRIVILEGED_HR_ROLES | {"HR User", "Leave Approver"}):
        return None
    employee = frappe.db.get_value("Employee", {"user_id": user}, "name")
    if not employee:
        return "1=0"
    return f"`tabLeave Application`.`employee` = {frappe.db.escape(employee)}"


def leave_application_permission(doc, ptype=None, user=None):
    user = user or frappe.session.user
    roles = set(frappe.get_roles(user))
    if "Employee Self Service" not in roles or roles & (PRIVILEGED_HR_ROLES | {"HR User", "Leave Approver"}):
        return True
    employee = frappe.db.get_value("Employee", {"user_id": user}, "name")
    if not employee or doc.employee != employee:
        return False
    return True  # Native HRMS still decides which actions are allowed on own requests.


SENSITIVE_FILE_PARENTS = ("Employee", "Salary Slip", "Attendance", "Employee Checkin", "Leave Application")


def employee_file_query(user=None):
    employee = _restricted_employee(user)
    if employee is None:
        return None
    if not employee:
        return "1=0"
    escaped = frappe.db.escape(employee)
    return (
        "(`tabFile`.`attached_to_doctype` IS NULL OR `tabFile`.`attached_to_doctype` NOT IN ('Employee','Salary Slip','Attendance','Employee Checkin','Leave Application')"
        f" OR (`tabFile`.`attached_to_doctype` = 'Employee' AND `tabFile`.`attached_to_name` = {escaped})"
        " OR (`tabFile`.`attached_to_doctype` = 'Salary Slip' AND `tabFile`.`attached_to_name` IN "
        f"(SELECT name FROM `tabSalary Slip` WHERE employee = {escaped} AND docstatus = 1))"
        " OR (`tabFile`.`attached_to_doctype` = 'Attendance' AND `tabFile`.`attached_to_name` IN "
        f"(SELECT name FROM `tabAttendance` WHERE employee = {escaped}))"
        " OR (`tabFile`.`attached_to_doctype` = 'Employee Checkin' AND `tabFile`.`attached_to_name` IN "
        f"(SELECT name FROM `tabEmployee Checkin` WHERE employee = {escaped}))"
        " OR (`tabFile`.`attached_to_doctype` = 'Leave Application' AND `tabFile`.`attached_to_name` IN "
        f"(SELECT name FROM `tabLeave Application` WHERE employee = {escaped})))"
    )


def employee_file_permission(doc, ptype=None, user=None):
    employee = _restricted_employee(user)
    if employee is None:
        return True
    if not employee:
        return False
    parent_type = doc.attached_to_doctype
    if parent_type not in SENSITIVE_FILE_PARENTS:
        return True
    parent_name = doc.attached_to_name
    if parent_type == "Employee":
        return bool(parent_name == employee and ptype in ("read", "print"))
    if not parent_name:
        return False
    parent_employee = frappe.db.get_value(parent_type, parent_name, "employee")
    if parent_employee != employee:
        return False
    if parent_type in ("Salary Slip", "Attendance", "Employee Checkin"):
        if parent_type == "Salary Slip" and frappe.db.get_value("Salary Slip", parent_name, "docstatus") != 1:
            return False
        return ptype in ("read", "print")
    return True  # Native permissions decide actions on own Leave Application files.
