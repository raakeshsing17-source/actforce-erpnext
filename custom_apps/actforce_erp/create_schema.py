"""Generate the four Actforce DocType definitions in this app."""

import json
from pathlib import Path

ROOT = Path(__file__).parent / "actforce_erp" / "actforce_erp" / "doctype"


def field(name, label, kind="Data", **kwargs):
    return {"fieldname": name, "label": label, "fieldtype": kind, **kwargs}


def permission(role, **kwargs):
    return {"role": role, "read": 1, "select": 1, **kwargs}


FULL = {"write": 1, "create": 1, "delete": 1, "report": 1, "export": 1, "print": 1, "email": 1}
EDIT = {"write": 1, "create": 1, "report": 1, "export": 1, "print": 1}
READ = {"report": 1, "print": 1}


def create(name, fields, permissions=None, **kwargs):
    slug = name.lower().replace(" ", "_")
    directory = ROOT / slug
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "__init__.py").touch()
    document = {
        "doctype": "DocType", "name": name, "module": "Actforce ERP",
        "fields": fields, "field_order": [item["fieldname"] for item in fields],
        "engine": "InnoDB", "track_changes": 1,
        "permissions": permissions or [], **kwargs,
    }
    (directory / f"{slug}.json").write_text(json.dumps(document, indent=1) + "\n")


create("Actforce Enquiry", [
    field("naming_series", "Series", "Select", options="ENQ-.YYYY.-.#####", default="ENQ-.YYYY.-.#####", reqd=1, hidden=1),
    field("company", "Company", "Link", options="Company", reqd=1, in_list_view=1),
    field("received_on", "Received On", "Date", reqd=1, default="Today", in_list_view=1, in_standard_filter=1),
    field("customer", "Customer", "Link", options="Customer", reqd=1, in_list_view=1, in_standard_filter=1),
    field("contact", "Contact Person", "Link", options="Contact"),
    field("email", "Email", "Data", options="Email"),
    field("phone", "Phone", "Data", options="Phone"),
    field("source", "Source", "Select", options="Email\nWhatsApp\nPhone\nWebsite\nReferral\nOther", in_standard_filter=1),
    field("customer_reference", "Customer Reference", in_list_view=1, in_standard_filter=1),
    field("assigned_employee", "Assigned Employee", "Link", options="Employee", in_standard_filter=1),
    field("priority", "Priority", "Select", options="Low\nMedium\nHigh\nUrgent", default="Medium", in_standard_filter=1),
    field("quotation_due", "Quotation Due", "Date"),
    field("delivery_due", "Required Delivery", "Date"),
    field("status", "Status", "Select", options="New\nUnder Review\nAwaiting Technical Information\nCosting\nReady for Quotation\nQuotation Submitted\nAwaiting Customer Response\nFollow-up Required\nWon\nLost\nOn Hold", default="New", in_list_view=1, in_standard_filter=1),
    field("next_follow_up", "Next Follow-up", "Date", in_list_view=1, in_standard_filter=1),
    field("internal_remarks", "Internal Remarks", "Small Text"),
    field("parts", "Parts", "Table", options="Actforce Enquiry Part", reqd=1),
    field("follow_ups", "Follow-ups", "Table", options="Actforce Enquiry Follow Up"),
    field("accepted_quotation", "Accepted Quotation", "Link", options="Quotation", read_only=1),
    field("customer_po_number", "Customer PO Number", read_only=1),
    field("customer_po_file", "Customer PO File", "Attach", read_only=1),
    field("acceptance_date", "Acceptance Date", "Date", read_only=1),
    field("accepted_by", "Accepted By", "Link", options="User", read_only=1),
    field("sales_order", "Sales Order", "Link", options="Sales Order", read_only=1),
], [
    permission("System Manager", **FULL), permission("Sales Manager", **FULL),
    permission("Sales User", **EDIT),
    permission("Actforce Technical User", write=1, report=1, export=1, print=1),
    permission("Actforce Enquiry Reader", **READ),
], autoname="naming_series:", title_field="customer", search_fields="customer,customer_reference,status", sort_field="modified", sort_order="DESC", allow_import=1)

create("Actforce Enquiry Part", [
    field("part_number", "Part Number", in_list_view=1),
    field("part_name", "Part Name / Description", in_list_view=1),
    field("drawing_number", "Drawing Number", in_list_view=1),
    field("drawing_revision", "Current Drawing Revision", read_only=1),
    field("material_grade", "Material Grade"),
    field("thickness", "Thickness (mm)", "Float"),
    field("dimensions", "Dimensions"),
    field("quantity", "Required Quantity", "Float", reqd=1, default="1", in_list_view=1),
    field("uom", "UOM", "Link", options="UOM"),
    field("operations", "Required Operations", "Small Text"),
    field("technical_requirements", "Special Technical Requirements", "Text"),
    field("delivery_due", "Required Delivery", "Date"),
    field("technical_notes", "Internal Technical Notes", "Text"),
], istable=1, editable_grid=1, search_fields="part_number,part_name,drawing_number", title_field="part_number")

create("Actforce Enquiry Follow Up", [
    field("communication_date", "Communication Date", "Datetime", default="Now", in_list_view=1),
    field("owner_user", "Follow-up Owner", "Link", options="User", in_list_view=1),
    field("channel", "Channel", "Select", options="Email\nWhatsApp\nPhone\nMeeting\nOther", in_list_view=1),
    field("summary", "Discussion Summary", "Small Text", reqd=1, in_list_view=1),
    field("customer_feedback", "Customer Feedback", "Small Text"),
    field("next_action", "Next Action", "Small Text"),
    field("next_follow_up", "Next Follow-up", "Date", in_list_view=1),
], istable=1, editable_grid=1)

create("Actforce Drawing", [
    field("naming_series", "Series", "Select", options="DRW-.YYYY.-.#####", default="DRW-.YYYY.-.#####", hidden=1),
    field("enquiry", "Enquiry", "Link", options="Actforce Enquiry", reqd=1, in_list_view=1, in_standard_filter=1),
    field("enquiry_part", "Enquiry Part", "Link", options="Actforce Enquiry Part", reqd=1),
    field("customer", "Customer", "Link", options="Customer", read_only=1, in_list_view=1),
    field("part_number", "Part Number", read_only=1, in_list_view=1),
    field("drawing_number", "Drawing Number", reqd=1, in_list_view=1, in_standard_filter=1),
    field("revision", "Revision", reqd=1, in_list_view=1, in_standard_filter=1),
    field("document_type", "Document Type", "Select", options="Drawing\nSpecification\nCustomer PO\nOther", default="Drawing"),
    field("file_url", "Private File", "Attach"),
    field("is_current", "Current Revision", "Check", default="0", in_list_view=1),
    field("review_status", "Review Status", "Select", options="Pending Review\nApproved\nRejected", default="Pending Review", in_standard_filter=1),
    field("uploaded_at", "Uploaded At", "Datetime", read_only=1),
    field("uploaded_by", "Uploaded By", "Link", options="User", read_only=1),
    field("notes", "Notes", "Small Text"),
], [
    permission("System Manager", **FULL), permission("Sales Manager", **FULL),
    permission("Sales User", **EDIT), permission("Actforce Technical User", **EDIT),
    permission("Actforce Enquiry Reader", **READ),
], autoname="naming_series:", search_fields="enquiry,customer,part_number,drawing_number,revision", sort_field="creation", sort_order="DESC", make_attachments_public=0)
