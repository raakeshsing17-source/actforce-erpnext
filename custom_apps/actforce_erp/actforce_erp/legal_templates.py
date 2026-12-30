"""One-time import of the reviewed, editable Actforce legal draft pack."""

from pathlib import Path

import frappe
from frappe.utils.file_manager import save_file


TEMPLATE_NAMES = (
    "customer_manufacturing_supply_agreement.docx",
    "mutual_confidentiality_drawing_use_agreement.docx",
    "supplier_purchase_quality_agreement.docx",
    "quotation_order_acceptance_form.docx",
    "drawing_revision_change_order.docx",
    "customer_supplied_material_job_work_record.docx",
    "LEGAL_REVIEW_NOTES.md",
)


def attach_to_company(directory="/tmp/actforce_legal_templates"):
    """Attach private draft files to the existing Actforce Company without duplicates."""
    company = frappe.db.get_value(
        "Company", {"actforce_cin": "U72900MH2021PTC353959"}, "name"
    )
    if not company:
        frappe.throw("Actforce Company with confirmed CIN was not found")

    source = Path(directory)
    attached_files = frappe.get_all(
        "File",
        filters={
            "attached_to_doctype": "Company",
            "attached_to_name": company,
            "is_private": 1,
        },
        fields=["name", "file_name"],
    )
    result = []
    for filename in TEMPLATE_NAMES:
        content = (source / filename).read_bytes()
        stem, suffix = filename.rsplit(".", 1)
        existing = next(
            (
                item.name
                for item in attached_files
                if item.file_name.startswith(stem) and item.file_name.endswith("." + suffix)
            ),
            None,
        )
        if existing:
            stored = frappe.get_doc("File", existing).get_content()
            if isinstance(stored, str):
                stored = stored.encode("utf-8")
            if stored == content:
                result.append((filename, "already current", existing))
                continue
        file_doc = save_file(filename, content, "Company", company, is_private=1)
        if existing:
            frappe.get_doc("File", existing).delete(ignore_permissions=True)
        result.append((filename, "updated" if existing else "attached", file_doc.name))
    frappe.db.commit()
    return result
