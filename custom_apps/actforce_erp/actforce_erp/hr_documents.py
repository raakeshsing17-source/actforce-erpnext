"""Import reviewed HR draft templates as private Company attachments.

This never creates an Employee record or issues an employment document.
"""

from pathlib import Path

import frappe
from frappe.utils.file_manager import save_file


TEMPLATE_FILES = (
    "employment_offer_letter.docx",
    "appointment_letter.docx",
    "employment_agreement.docx",
    "confidentiality_agreement.docx",
    "intellectual_property_and_work_product_assignment_agreement.docx",
    "code_of_conduct_acknowledgement.docx",
    "employee_handbook_acknowledgement.docx",
    "it_and_information_security_policy_acknowledgement.docx",
    "probation_and_confirmation_letter.docx",
    "salary_revision_letter.docx",
    "promotion_letter.docx",
    "bonus_or_incentive_letter.docx",
    "employment_verification_letter.docx",
    "experience_certificate.docx",
    "relieving_letter.docx",
    "resignation_acceptance_letter.docx",
    "full_and_final_settlement_statement.docx",
    "position_specific_employment_schedule.docx",
)


def attach_to_hr_library(directory="/tmp/actforce_hr_templates"):
    """Upload drafts to an HR-only onboarding template and remove old Company copies."""
    company = "Actforce Engineers Pvt Ltd"
    if not frappe.db.exists("Company", company):
        frappe.throw("Existing Actforce Company was not found")
    parent_doctype = "Employee Onboarding Template"
    parent_name = frappe.db.get_value(parent_doctype, {"title": "Actforce Standard Onboarding", "company": company}, "name")
    if not parent_name:
        frappe.throw("Actforce HR onboarding template was not found")
    source = Path(directory)
    existing = frappe.get_all(
        "File",
        filters={"attached_to_doctype": parent_doctype, "attached_to_name": parent_name, "is_private": 1},
        fields=["name", "file_name"],
    )
    result = []
    for filename in TEMPLATE_FILES:
        content = (source / filename).read_bytes()
        stem, suffix = filename.rsplit(".", 1)
        old_name = next((
            row.name for row in existing
            if row.file_name.startswith(stem) and row.file_name.endswith("." + suffix)
        ), None)
        if old_name and frappe.get_doc("File", old_name).get_content() == content:
            result.append((filename, "already current"))
            continue
        file_doc = save_file(filename, content, parent_doctype, parent_name, is_private=1)
        if old_name and old_name != file_doc.name:
            frappe.delete_doc("File", old_name, ignore_permissions=True)
        result.append((filename, "updated" if old_name else "attached"))
    old_company_files = frappe.get_all("File", filters={
        "attached_to_doctype": "Company", "attached_to_name": company, "is_private": 1,
    }, fields=["name", "file_name"])
    for row in old_company_files:
        if any(row.file_name.startswith(name.rsplit(".", 1)[0]) and row.file_name.endswith(".docx") for name in TEMPLATE_FILES):
            frappe.delete_doc("File", row.name, ignore_permissions=True)
    frappe.db.commit()
    return result
