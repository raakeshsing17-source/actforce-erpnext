import frappe
from frappe.model.document import Document


class ActforceEnquiry(Document):
    def before_validate(self):
        if not self.company:
            self.company = frappe.db.get_single_value("Global Defaults", "default_company")
        if not self.customer and not self.lead and self.prospect_name:
            self.lead = _create_or_find_lead(self)
        if self.lead:
            lead = frappe.db.get_value("Lead", self.lead, ["lead_name", "company_name", "email_id", "mobile_no"], as_dict=True)
            if not lead:
                frappe.throw("Prospect Lead no longer exists")
            self.prospect_name = self.prospect_name or lead.lead_name
            self.prospect_company = self.prospect_company or lead.company_name
            self.email = self.email or lead.email_id
            self.phone = self.phone or lead.mobile_no
        elif self.customer and not self.prospect_name:
            self.prospect_name = frappe.db.get_value("Customer", self.customer, "customer_name")
        if self.follow_ups:
            latest = max(self.follow_ups, key=lambda row: row.communication_date or "")
            if latest.next_follow_up:
                self.next_follow_up = latest.next_follow_up

    def validate(self):
        if not (self.customer or self.lead):
            frappe.throw("Choose a Customer or enter a prospect name to create a Lead")
        if not self.parts:
            frappe.throw("Add at least one part to the enquiry")
        seen = set()
        for part in self.parts:
            if part.quantity is None or part.quantity <= 0:
                frappe.throw("Each part must have a positive required quantity")
            if part.part_number:
                key = part.part_number.strip().casefold()
                if key in seen:
                    frappe.throw("Part numbers must be unique within an enquiry")
                seen.add(key)
        if self.status == "Won" and not (self.accepted_quotation and self.sales_order and self.customer_po_number):
            frappe.throw("Confirm the accepted quotation, customer PO and Sales Order before marking Won")
        if self.status == "Lost" and not self.lost_reason:
            frappe.throw("Choose a reason before marking this enquiry Lost")
        old = self.get_doc_before_save()
        if old:
            removed = {row.name for row in old.parts} - {row.name for row in self.parts}
            for part_name in removed:
                if frappe.db.exists("Actforce Drawing", {"enquiry_part": part_name}) or frappe.db.exists(
                    "Quotation Item", {"actforce_enquiry_part": part_name}
                ):
                    frappe.throw("A part with drawings or quotations cannot be removed")


def _create_or_find_lead(enquiry):
    """A Lead is a prospect record, not a permanent Customer master."""
    if not frappe.has_permission("Lead", "create"):
        frappe.throw("Not permitted to create a prospect Lead", frappe.PermissionError)
    if enquiry.email:
        existing_customers = frappe.get_all("Customer", filters={"email_id": enquiry.email}, pluck="name")
        if existing_customers:
            frappe.throw("A Customer already uses this email; review the Customer before creating a new Lead")
        matching = frappe.get_all("Lead", filters={"email_id": enquiry.email}, pluck="name")
        if len(matching) == 1:
            return matching[0]
        if len(matching) > 1:
            frappe.throw("Multiple Leads use this email; choose the correct Lead manually")
    lead = frappe.get_doc({
        "doctype": "Lead", "lead_name": enquiry.prospect_name.strip(),
        "company_name": enquiry.prospect_company or "",
        "email_id": enquiry.email or "", "mobile_no": enquiry.phone or "",
    })
    lead.insert()
    return lead.name


def _require_sales_manager(enquiry):
    if frappe.session.user != "Administrator" and not ({"Sales Manager", "System Manager"} & set(frappe.get_roles())):
        frappe.throw("Only a Sales Manager can convert or confirm an enquiry", frappe.PermissionError)
    frappe.has_permission("Actforce Enquiry", "write", enquiry, throw=True)


def _customer_matches(doc):
    matches = set()
    if doc.lead:
        matches.update(frappe.get_all("Customer", filters={"lead_name": doc.lead}, pluck="name"))
    for name in (doc.prospect_company, doc.prospect_name):
        if name:
            matches.update(frappe.get_all("Customer", filters={"customer_name": name}, pluck="name"))
    if doc.email:
        matches.update(frappe.get_all("Customer", filters={"email_id": doc.email}, pluck="name"))
    if doc.prospect_gstin:
        addresses = frappe.get_all("Address", filters={"gstin": doc.prospect_gstin}, pluck="name")
        for address in addresses:
            matches.update(frappe.get_all("Dynamic Link", filters={
                "parenttype": "Address", "parent": address, "link_doctype": "Customer",
            }, pluck="link_name"))
    return sorted(matches)


@frappe.whitelist()
def customer_matches(enquiry):
    _require_sales_manager(enquiry)
    return _customer_matches(frappe.get_doc("Actforce Enquiry", enquiry))


@frappe.whitelist()
def convert_to_customer(enquiry, existing_customer=None, confirm_new=False):
    _require_sales_manager(enquiry)
    doc = frappe.get_doc("Actforce Enquiry", enquiry)
    if doc.customer:
        return doc.customer
    if not doc.lead:
        frappe.throw("Create or select a Lead before conversion")
    matches = _customer_matches(doc)
    if existing_customer:
        frappe.has_permission("Customer", "read", existing_customer, throw=True)
        if not frappe.db.exists("Customer", existing_customer):
            frappe.throw("Selected Customer does not exist")
        existing = frappe.get_doc("Customer", existing_customer)
        if not existing.lead_name:
            existing.lead_name = doc.lead
            existing.save()
        customer = existing_customer
    else:
        if matches:
            frappe.throw("Possible Customer matches: " + ", ".join(matches) + ". Select an existing Customer or review the duplicate before creating one")
        if not frappe.utils.cint(confirm_new):
            frappe.throw("Review the matching Customer list and confirm creation")
        frappe.has_permission("Customer", "create", throw=True)
        from erpnext.crm.doctype.lead.lead import make_customer

        customer_doc = make_customer(doc.lead)
        customer_doc.insert()
        customer = customer_doc.name
    doc.customer = customer
    doc.converted_on = frappe.utils.today()
    doc.converted_by = frappe.session.user
    doc.save()
    return customer


@frappe.whitelist()
def make_sales_order_for_enquiry(source_name, quotation):
    """Map the accepted Lead quotation to the explicitly approved Customer."""
    from frappe.model.mapper import get_mapped_doc
    from erpnext.selling.doctype.quotation.quotation import get_ordered_items, validate_quotation_expiry

    enquiry = source_name
    frappe.has_permission("Actforce Enquiry", "read", enquiry, throw=True)
    frappe.has_permission("Quotation", "read", quotation, throw=True)
    frappe.has_permission("Sales Order", "create", throw=True)
    enquiry_doc = frappe.get_doc("Actforce Enquiry", enquiry)
    quote = frappe.get_doc("Quotation", quotation)
    if not enquiry_doc.customer:
        frappe.throw("Approve or link a Customer before making a Sales Order")
    if quote.docstatus != 1 or quote.actforce_enquiry != enquiry:
        frappe.throw("Choose a submitted Quotation from this enquiry")
    if not (quote.quotation_to == "Lead" and quote.party_name == enquiry_doc.lead
            or quote.quotation_to == "Customer" and quote.party_name == enquiry_doc.customer):
        frappe.throw("Quotation party differs from this enquiry")
    validate_quotation_expiry(quotation)
    ordered = get_ordered_items(quotation)

    def remaining(row):
        return max(0, float(row.stock_qty or 0) - float(ordered.get(row.name, 0) or 0))

    def update_item(source, target, source_parent):
        target.stock_qty = remaining(source)
        target.qty = target.stock_qty / float(source.conversion_factor or 1)

    def finish(source, target):
        target.customer = enquiry_doc.customer
        target.customer_name = frappe.db.get_value("Customer", enquiry_doc.customer, "customer_name")
        target.actforce_enquiry = enquiry_doc.name
        target.run_method("set_missing_values")
        target.run_method("calculate_taxes_and_totals")

    mapped = get_mapped_doc("Quotation", quotation, {
        "Quotation": {"doctype": "Sales Order", "validation": {"docstatus": ["=", 1]},
                      "field_no_map": ["payment_terms_template"]},
        "Quotation Item": {"doctype": "Sales Order Item",
                           "field_map": {"parent": "prevdoc_docname", "name": "quotation_item"},
                           "postprocess": update_item,
                           "condition": lambda row: not row.is_alternative and remaining(row) > 0},
        "Sales Taxes and Charges": {"doctype": "Sales Taxes and Charges", "reset_value": True},
        "Sales Team": {"doctype": "Sales Team", "add_if_empty": True},
    }, None, finish)
    if not mapped.items:
        frappe.throw("No un-ordered quotation quantity remains")
    return mapped


@frappe.whitelist()
def confirm_order(enquiry, quotation, sales_order, customer_po_number, customer_po_file=None):
    _require_sales_manager(enquiry)
    doc = frappe.get_doc("Actforce Enquiry", enquiry)
    if doc.status == "Won":
        frappe.throw("This enquiry is already confirmed")
    quote = frappe.get_doc("Quotation", quotation)
    order = frappe.get_doc("Sales Order", sales_order)
    if quote.docstatus != 1 or order.docstatus != 1:
        frappe.throw("Quotation and Sales Order must be submitted before confirmation")
    if quote.actforce_enquiry != enquiry or not (
        quote.quotation_to == "Customer" and quote.party_name == doc.customer
        or quote.quotation_to == "Lead" and quote.party_name == doc.lead
    ):
        frappe.throw("Quotation does not belong to this enquiry's customer or Lead")
    if order.customer != doc.customer or order.actforce_enquiry != enquiry:
        frappe.throw("Sales Order does not belong to this enquiry and customer")
    if not frappe.db.exists("Sales Order Item", {"parent": order.name, "prevdoc_docname": quote.name}):
        frappe.throw("Sales Order must be created from the accepted quotation")
    if not customer_po_number:
        frappe.throw("Customer PO number is required")
    if customer_po_file:
        file = frappe.db.get_value("File", {"file_url": customer_po_file}, ["is_private", "attached_to_doctype", "attached_to_name"], as_dict=True)
        if not file or not file.is_private or file.attached_to_doctype != "Actforce Enquiry" or file.attached_to_name != enquiry:
            frappe.throw("Customer PO must be a private file attached to this enquiry")
    doc.db_set("accepted_quotation", quotation)
    doc.db_set("customer_po_number", customer_po_number)
    doc.db_set("customer_po_file", customer_po_file)
    doc.db_set("sales_order", sales_order)
    doc.db_set("acceptance_date", frappe.utils.today())
    doc.db_set("accepted_by", frappe.session.user)
    doc.db_set("status", "Won")
    return doc.name
