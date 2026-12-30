import frappe
from pathlib import Path
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def ensure_roles():
    for name in ("Actforce Technical User", "Actforce Enquiry Reader", "Actforce Kiosk Operator"):
        if not frappe.db.exists("Role", name):
            frappe.get_doc({"doctype": "Role", "role_name": name, "desk_access": 0 if name == "Actforce Kiosk Operator" else 1}).insert(
                ignore_permissions=True
            )


def install():
    ensure_roles()
    ensure_custom_fields()
    ensure_quotation_permissions()
    ensure_quotation_print_format()
    ensure_order_print_formats()
    ensure_sales_invoice_print_format()
    ensure_other_print_formats()
    ensure_salary_slip_print_format()
    ensure_pro_forma_print_format()
    ensure_official_letterhead_email()
    from actforce_erp.hrms_setup import ensure_hrms_configuration
    ensure_hrms_configuration()


def after_migrate():
    ensure_roles()
    ensure_custom_fields()
    ensure_quotation_print_format()
    ensure_order_print_formats()
    ensure_sales_invoice_print_format()
    ensure_other_print_formats()
    ensure_salary_slip_print_format()
    ensure_pro_forma_print_format()
    ensure_official_letterhead_email()
    from actforce_erp.hrms_setup import ensure_hrms_configuration
    ensure_hrms_configuration()


def ensure_official_letterhead_email():
    name = "Actforce Official Letterhead"
    if not frappe.db.exists("Letter Head", name):
        return
    letterhead = frappe.get_doc("Letter Head", name)
    changed = False
    centered_content = '''<div style="font-family:Arial,sans-serif;color:#111;padding:0 2mm 2mm 2mm;border-bottom:2px solid #111;text-align:center;">
<table align="center" style="width:auto !important;min-width:0 !important;max-width:none !important;margin:0 auto;border-collapse:collapse;table-layout:auto;"><tr>
<td style="width:auto;padding:0 4mm 0 0;border:0;vertical-align:middle;"><img src="/files/actforce-letterhead-symbol571966.jpg" alt="Actforce logo" style="display:block;width:12mm;height:auto;max-height:12mm;object-fit:contain;"></td>
<td style="width:auto;padding:0;border:0;vertical-align:middle;text-align:left;font-size:17pt;font-weight:bold;line-height:1.1;white-space:nowrap;">ActForce Engineers Private Limited</td>
</tr></table>
</div>'''
    if "actforce-letterhead-symbol571966.jpg" in (letterhead.content or "") and letterhead.content != centered_content:
        letterhead.content = centered_content
        changed = True
    for field in ("content", "footer"):
        value = letterhead.get(field) or ""
        revised = value.replace("actforceinfo@gmail.com", "sales@actforce.in")
        if revised != value:
            letterhead.set(field, revised)
            changed = True
    if changed:
        letterhead.save(ignore_permissions=True)


def ensure_pro_forma_print_format():
    """Install the non-tax pro forma layout without changing invoice formats."""
    doctype = "Actforce Pro Forma Invoice"
    if not frappe.db.exists("DocType", doctype):
        return
    name = "Actforce Pro Forma Invoice"
    html = (Path(__file__).parent / "templates" / "print_formats" / "actforce_pro_forma_invoice.html").read_text(encoding="utf-8")
    if not frappe.db.exists("Print Format", name):
        frappe.get_doc({
            "doctype": "Print Format", "name": name, "doc_type": doctype,
            "print_format_for": "DocType", "module": "Actforce ERP", "standard": "No",
            "custom_format": 1, "print_format_type": "Jinja", "pdf_generator": "wkhtmltopdf",
            "html": html, "disabled": 0,
        }).insert(ignore_permissions=True)
    else:
        current = frappe.get_doc("Print Format", name)
        if current.html != html:
            current.html = html
            current.save(ignore_permissions=True)
    existing = frappe.db.get_value("Property Setter", {
        "doc_type": doctype, "property": "default_print_format",
    }, "name")
    if not existing:
        frappe.make_property_setter({
            "doctype_or_field": "DocType", "doctype": doctype,
            "property": "default_print_format", "value": name,
        })


def ensure_salary_slip_print_format():
    """Use the shared letterhead with a compact, private payroll breakdown."""
    if not frappe.db.exists("DocType", "Salary Slip"):
        return
    name = "Actforce Salary Slip"
    html = (Path(__file__).parent / "templates" / "print_formats" / "actforce_salary_slip.html").read_text(encoding="utf-8")
    if not frappe.db.exists("Print Format", name):
        frappe.get_doc({
            "doctype": "Print Format", "name": name, "doc_type": "Salary Slip",
            "print_format_for": "DocType", "module": "Actforce ERP", "standard": "No",
            "custom_format": 1, "print_format_type": "Jinja", "pdf_generator": "wkhtmltopdf",
            "html": html, "disabled": 0,
        }).insert(ignore_permissions=True)
    else:
        current = frappe.get_doc("Print Format", name)
        if current.html != html:
            current.html = html
            current.save(ignore_permissions=True)
    existing = frappe.db.get_value(
        "Property Setter", {"doc_type": "Salary Slip", "property": "default_print_format"},
        ["name", "value"], as_dict=True,
    )
    if existing and existing.value != name:
        frappe.db.set_value("Property Setter", existing.name, "value", name)
        frappe.clear_cache(doctype="Salary Slip")
    elif not existing:
        frappe.make_property_setter({
            "doctype_or_field": "DocType", "doctype": "Salary Slip",
            "property": "default_print_format", "value": name,
        })


def ensure_other_print_formats():
    formats = {
        "Purchase Invoice": "actforce_purchase_invoice.html",
        "Delivery Note": "actforce_stock_note.html",
        "Purchase Receipt": "actforce_stock_note.html",
    }
    for doctype, filename in formats.items():
        name = f"Actforce {doctype}"
        html = (Path(__file__).parent / "templates" / "print_formats" / filename).read_text(
            encoding="utf-8"
        )
        if not frappe.db.exists("Print Format", name):
            frappe.get_doc({
                "doctype": "Print Format", "name": name, "doc_type": doctype,
                "print_format_for": "DocType", "module": "Actforce ERP", "standard": "No",
                "custom_format": 1, "print_format_type": "Jinja", "pdf_generator": "wkhtmltopdf",
                "html": html, "disabled": 0,
            }).insert(ignore_permissions=True)
        else:
            current = frappe.get_doc("Print Format", name)
            if current.html != html:
                current.html = html
                current.save(ignore_permissions=True)
        existing = frappe.db.get_value(
            "Property Setter", {"doc_type": doctype, "property": "default_print_format"},
            ["name", "value", "is_system_generated"], as_dict=True,
        )
        if existing and existing.is_system_generated and existing.value == f"{doctype} Classic":
            frappe.db.set_value("Property Setter", existing.name, "value", name)
            frappe.clear_cache(doctype=doctype)
        elif not existing:
            frappe.make_property_setter({
                "doctype_or_field": "DocType", "doctype": doctype,
                "property": "default_print_format", "value": name,
            })


def ensure_sales_invoice_print_format():
    name = "Actforce Sales Invoice"
    doctype = "Sales Invoice"
    html = (Path(__file__).parent / "templates" / "print_formats" / "actforce_sales_invoice.html").read_text(
        encoding="utf-8"
    )
    if not frappe.db.exists("Print Format", name):
        frappe.get_doc({
            "doctype": "Print Format", "name": name, "doc_type": doctype,
            "print_format_for": "DocType", "module": "Actforce ERP", "standard": "No",
            "custom_format": 1, "print_format_type": "Jinja", "pdf_generator": "wkhtmltopdf",
            "html": html, "disabled": 0,
        }).insert(ignore_permissions=True)
    else:
        current = frappe.get_doc("Print Format", name)
        if current.html != html:
            current.html = html
            current.save(ignore_permissions=True)
    existing = frappe.db.get_value(
        "Property Setter", {"doc_type": doctype, "property": "default_print_format"},
        ["name", "value", "is_system_generated"], as_dict=True,
    )
    if existing and existing.is_system_generated and existing.value == "Sales Invoice Classic":
        frappe.db.set_value("Property Setter", existing.name, "value", name)
        frappe.clear_cache(doctype=doctype)
    elif not existing:
        frappe.make_property_setter({
            "doctype_or_field": "DocType", "doctype": doctype,
            "property": "default_print_format", "value": name,
        })


def ensure_order_print_formats():
    html = (Path(__file__).parent / "templates" / "print_formats" / "actforce_order.html").read_text(
        encoding="utf-8"
    )
    for doctype in ("Sales Order", "Purchase Order"):
        name = f"Actforce {doctype}"
        if not frappe.db.exists("Print Format", name):
            frappe.get_doc({
                "doctype": "Print Format", "name": name, "doc_type": doctype,
                "print_format_for": "DocType", "module": "Actforce ERP", "standard": "No",
                "custom_format": 1, "print_format_type": "Jinja", "pdf_generator": "wkhtmltopdf",
                "html": html, "disabled": 0,
            }).insert(ignore_permissions=True)
        else:
            current = frappe.get_doc("Print Format", name)
            if current.html != html:
                current.html = html
                current.save(ignore_permissions=True)
        existing = frappe.db.get_value(
            "Property Setter", {"doc_type": doctype, "property": "default_print_format"},
            ["name", "value", "is_system_generated"], as_dict=True,
        )
        if existing and existing.is_system_generated and existing.value == f"{doctype} Classic":
            frappe.db.set_value("Property Setter", existing.name, "value", name)
            frappe.clear_cache(doctype=doctype)
        elif not existing:
            frappe.make_property_setter({
                "doctype_or_field": "DocType", "doctype": doctype,
                "property": "default_print_format", "value": name,
            })


def ensure_quotation_print_format():
    name = "Actforce Quotation"
    html = (Path(__file__).parent / "templates" / "print_formats" / "actforce_quotation.html").read_text(
        encoding="utf-8"
    )
    if not frappe.db.exists("Print Format", name):
        frappe.get_doc({
            "doctype": "Print Format", "name": name, "doc_type": "Quotation",
            "print_format_for": "DocType", "module": "Actforce ERP", "standard": "No",
            "custom_format": 1, "print_format_type": "Jinja", "pdf_generator": "wkhtmltopdf",
            "html": html, "disabled": 0,
        }).insert(ignore_permissions=True)
    else:
        current = frappe.get_doc("Print Format", name)
        if current.html != html:
            current.html = html
            current.save(ignore_permissions=True)
    existing = frappe.db.get_value(
        "Property Setter", {"doc_type": "Quotation", "property": "default_print_format"},
        ["name", "value", "is_system_generated"], as_dict=True,
    )
    if existing and existing.value == "Quotation Classic" and existing.is_system_generated:
        frappe.db.set_value("Property Setter", existing.name, "value", name)
        frappe.clear_cache(doctype="Quotation")
    elif not existing:
        frappe.make_property_setter({
            "doctype_or_field": "DocType", "doctype": "Quotation",
            "property": "default_print_format", "value": name,
        })


def ensure_custom_fields():
    create_custom_fields(
        {
            "Company": [
                {"fieldname": "actforce_cin", "label": "CIN", "fieldtype": "Data",
                 "insert_after": "pan", "read_only": 1},
                {"fieldname": "actforce_tan", "label": "TAN", "fieldtype": "Data",
                 "insert_after": "actforce_cin", "read_only": 1},
                {"fieldname": "actforce_stamp", "label": "Company Stamp", "fieldtype": "Attach Image",
                 "insert_after": "company_logo", "print_hide": 1},
            ],
            "Quotation": [
                {"fieldname": "actforce_enquiry", "label": "Actforce Enquiry", "fieldtype": "Link",
                 "options": "Actforce Enquiry", "insert_after": "opportunity", "in_list_view": 1},
                {"fieldname": "actforce_revision_reason", "label": "Revision Reason", "fieldtype": "Small Text",
                 "insert_after": "actforce_enquiry"},
                {"fieldname": "actforce_costing_working", "label": "Internal Costing Working",
                 "fieldtype": "Text Editor", "insert_after": "actforce_revision_reason", "print_hide": 1,
                 "description": "Save material rates, process assumptions and calculation notes here while the quotation is a draft. This field is excluded from the customer PDF."},
                {"fieldname": "actforce_customer_response", "label": "Customer Response", "fieldtype": "Select",
                 "options": "\nPending\nAccepted\nRejected", "insert_after": "actforce_costing_working",
                 "allow_on_submit": 1},
                {"fieldname": "actforce_drawing_review_required", "label": "Drawing Review Required",
                 "fieldtype": "Check", "read_only": 1, "allow_on_submit": 1,
                 "insert_after": "actforce_customer_response"},
                {"fieldname": "actforce_dispatch_from", "label": "Planned Dispatch Address",
                 "fieldtype": "Small Text", "insert_after": "shipping_address",
                 "description": "Enter the actual dispatch location if known; do not use the registered office unless goods leave from there."},
                {"fieldname": "actforce_transport_mode", "label": "Planned Mode of Transport",
                 "fieldtype": "Select", "options": "\nRoad\nRail\nAir\nSea\nCourier\nCustomer Pickup\nOther",
                 "insert_after": "actforce_dispatch_from"},
            ],
            "Quotation Item": [
                {"fieldname": "actforce_enquiry_part", "label": "Enquiry Part", "fieldtype": "Link",
                 "options": "Actforce Enquiry Part", "insert_after": "item_code"},
                {"fieldname": "actforce_drawing", "label": "Drawing Used", "fieldtype": "Link",
                 "options": "Actforce Drawing", "insert_after": "actforce_enquiry_part"},
                {"fieldname": "actforce_drawing_number", "label": "Drawing Number Used", "fieldtype": "Data",
                 "read_only": 1, "insert_after": "actforce_drawing"},
                {"fieldname": "actforce_drawing_revision", "label": "Drawing Revision Used", "fieldtype": "Data",
                 "read_only": 1, "insert_after": "actforce_drawing_number"},
                {"fieldname": "actforce_cost_sheet", "label": "Internal Cost Sheet", "fieldtype": "Link",
                 "options": "Actforce Cost Sheet", "insert_after": "actforce_drawing_revision",
                 "print_hide": 1, "no_copy": 1},
                {"fieldname": "actforce_costed_unit_rate", "label": "Costed Unit Rate", "fieldtype": "Currency",
                 "read_only": 1, "insert_after": "actforce_cost_sheet", "print_hide": 1,
                 "no_copy": 1},
            ],
            "Sales Order": [
                {"fieldname": "actforce_enquiry", "label": "Actforce Enquiry", "fieldtype": "Link",
                 "options": "Actforce Enquiry", "insert_after": "po_no", "read_only": 1},
                {"fieldname": "actforce_transport_mode", "label": "Planned Mode of Transport",
                 "fieldtype": "Select", "options": "\nRoad\nRail\nAir\nSea\nCourier\nCustomer Pickup\nOther",
                 "insert_after": "dispatch_address"},
            ],
            "Purchase Order": [
                {"fieldname": "actforce_purchase_enquiry", "label": "Actforce Purchase Enquiry",
                 "fieldtype": "Link", "options": "Actforce Purchase Enquiry",
                 "insert_after": "supplier", "read_only": 1},
                {"fieldname": "actforce_transport_mode", "label": "Planned Mode of Transport",
                 "fieldtype": "Select", "options": "\nRoad\nRail\nAir\nSea\nCourier\nCustomer Pickup\nOther",
                 "insert_after": "shipping_address_display"},
            ],
            "Supplier Quotation": [
                {"fieldname": "actforce_purchase_enquiry", "label": "Actforce Purchase Enquiry",
                 "fieldtype": "Link", "options": "Actforce Purchase Enquiry",
                 "insert_after": "supplier", "read_only": 1},
                {"fieldname": "actforce_offer_row", "label": "Selected Offer Row",
                 "fieldtype": "Data", "insert_after": "actforce_purchase_enquiry", "read_only": 1},
            ],
        },
        update=True,
    )


def ensure_quotation_permissions():
    """Make Sales User a preparer if this site has no existing Quotation overrides."""
    if frappe.db.exists("Custom DocPerm", {"parent": "Quotation"}):
        return
    from frappe.permissions import update_permission_property

    for permission_type in ("submit", "cancel", "amend", "delete"):
        update_permission_property("Quotation", "Sales User", 0, permission_type, 0)
    frappe.clear_cache(doctype="Quotation")
