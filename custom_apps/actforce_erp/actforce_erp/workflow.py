import frappe

from actforce_erp.actforce_erp.doctype.actforce_drawing.actforce_drawing import ALLOWED_SUFFIXES

from pathlib import Path


def validate_quotation(doc, method=None):
    if not doc.actforce_enquiry:
        return
    enquiry = frappe.get_doc("Actforce Enquiry", doc.actforce_enquiry)
    if not (
        doc.quotation_to == "Customer" and doc.party_name == enquiry.customer
        or doc.quotation_to == "Lead" and doc.party_name == enquiry.lead
    ):
        frappe.throw("Quotation party must match the linked enquiry Customer or Lead")
    if doc.amended_from and not doc.actforce_revision_reason:
        frappe.throw("A reason is required for a revised quotation")
    for row in doc.items:
        if not row.actforce_enquiry_part or not row.actforce_drawing:
            frappe.throw(f"Quotation row {row.idx} needs an enquiry part and drawing revision")
        part = frappe.db.get_value("Actforce Enquiry Part", row.actforce_enquiry_part, "parent")
        drawing = frappe.get_doc("Actforce Drawing", row.actforce_drawing)
        if part != enquiry.name or drawing.enquiry_part != row.actforce_enquiry_part or drawing.enquiry != enquiry.name:
            frappe.throw(f"Quotation row {row.idx} drawing does not belong to this enquiry part")
        if not drawing.file_url:
            frappe.throw(f"Quotation row {row.idx} drawing has no uploaded file")
        # Snapshot the explicitly selected drawing on this draft or amendment.
        # The previous submitted quotation keeps its own unchanged row values.
        row.actforce_drawing_number = drawing.drawing_number
        row.actforce_drawing_revision = drawing.revision
        if row.actforce_cost_sheet:
            sheet = frappe.get_doc("Actforce Cost Sheet", row.actforce_cost_sheet)
            if doc.amended_from and sheet.quotation == doc.amended_from:
                # Standard amendment copying can carry child custom fields even
                # with no_copy set. The old cost sheet belongs to the old offer.
                row.actforce_cost_sheet = None
                row.actforce_costed_unit_rate = None
                continue
            if sheet.quotation != doc.name or sheet.quotation_item_row != row.name:
                frappe.throw(f"Quotation row {row.idx} cost sheet belongs to another quotation row")
            if abs(float(sheet.quantity) - float(row.qty)) > 0.000001:
                frappe.throw(f"Quotation row {row.idx} quantity differs from its cost sheet; recost this quantity")
            row.actforce_costed_unit_rate = sheet.calculated_unit_rate
        else:
            row.actforce_costed_unit_rate = None


def validate_sales_order(doc, method=None):
    enquiries = set()
    for row in doc.items:
        if row.prevdoc_docname:
            enquiry = frappe.db.get_value("Quotation", row.prevdoc_docname, "actforce_enquiry")
            if enquiry:
                enquiries.add(enquiry)
    if len(enquiries) > 1:
        frappe.throw("One Sales Order cannot combine different Actforce enquiries")
    if enquiries:
        enquiry = enquiries.pop()
        if doc.actforce_enquiry and doc.actforce_enquiry != enquiry:
            frappe.throw("Sales Order enquiry does not match its Quotation")
        doc.actforce_enquiry = enquiry


def validate_purchase_order(doc, method=None):
    enquiries = set()
    for row in doc.items:
        if row.supplier_quotation:
            enquiry = frappe.db.get_value("Supplier Quotation", row.supplier_quotation, "actforce_purchase_enquiry")
            if enquiry:
                enquiries.add(enquiry)
    if len(enquiries) > 1:
        frappe.throw("One Purchase Order cannot combine different Actforce purchase enquiries")
    if enquiries:
        enquiry = enquiries.pop()
        purchase_enquiry = frappe.get_doc("Actforce Purchase Enquiry", enquiry)
        selected = next((r for r in purchase_enquiry.offers if r.name == purchase_enquiry.selected_offer), None)
        if not selected or selected.supplier != doc.supplier:
            frappe.throw("Purchase Order Supplier differs from the selected Actforce offer")
        if doc.actforce_purchase_enquiry and doc.actforce_purchase_enquiry != enquiry:
            frappe.throw("Purchase Order enquiry differs from its Supplier Quotation")
        doc.actforce_purchase_enquiry = enquiry
    elif doc.actforce_purchase_enquiry:
        frappe.throw("Link the selected Supplier Quotation before setting an Actforce purchase enquiry")


def purchase_order_submitted(doc, method=None):
    if not doc.actforce_purchase_enquiry:
        return
    current = frappe.db.get_value("Actforce Purchase Enquiry", doc.actforce_purchase_enquiry, "purchase_order")
    if current and current != doc.name:
        frappe.throw("This purchase enquiry is already linked to another Purchase Order")
    frappe.db.set_value("Actforce Purchase Enquiry", doc.actforce_purchase_enquiry,
                        {"purchase_order": doc.name, "status": "Ordered"})


def protect_drawing_file(doc, method=None):
    if doc.attached_to_doctype == "Actforce Drawing":
        frappe.throw("Drawing files are retained for revision history; create a new revision instead")


def validate_drawing_file(doc, method=None):
    if doc.attached_to_doctype != "Actforce Drawing":
        return
    if not doc.is_private:
        frappe.throw("Customer drawing attachments must be private")
    if Path(doc.file_name or "").suffix.lower() not in ALLOWED_SUFFIXES:
        frappe.throw("Unsupported drawing/document file type")
