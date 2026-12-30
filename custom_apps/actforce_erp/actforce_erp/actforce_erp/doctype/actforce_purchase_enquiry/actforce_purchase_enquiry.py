"""Compare prospective suppliers before creating a permanent Supplier master."""

import frappe
from frappe.model.document import Document
from frappe.utils import cint, flt, today


def _manager(enquiry):
    if frappe.session.user != "Administrator" and not ({"Purchase Manager", "System Manager"} & set(frappe.get_roles())):
        frappe.throw("Only a Purchase Manager can select or convert a supplier", frappe.PermissionError)
    frappe.has_permission("Actforce Purchase Enquiry", "write", enquiry, throw=True)


class ActforcePurchaseEnquiry(Document):
    def before_validate(self):
        if not self.company:
            self.company = frappe.db.get_single_value("Global Defaults", "default_company")
        for offer in self.offers:
            if offer.offer_status == "Received":
                qty = flt(offer.quoted_qty or self.quantity)
                base = qty * flt(offer.unit_price)
                offer.estimated_total = round(
                    base * (1 + flt(offer.tax_percent) / 100)
                    + flt(offer.freight) + flt(offer.other_charges), 2,
                )
            else:
                offer.estimated_total = 0

    def validate(self):
        if flt(self.quantity) <= 0:
            frappe.throw("Required quantity must be positive")
        if self.material_request:
            source = frappe.get_doc("Material Request", self.material_request)
            if source.company != self.company:
                frappe.throw("Material Request belongs to a different Company")
            if self.item_code and not any(row.item_code == self.item_code for row in source.items):
                frappe.throw("Item is not on the chosen Material Request")
        for offer in self.offers:
            if not (offer.supplier_name or "").strip():
                frappe.throw("Enter the name of each prospective supplier")
            if offer.offer_status == "Received" and (flt(offer.quoted_qty or self.quantity) <= 0 or flt(offer.unit_price) < 0):
                frappe.throw("Received offers need a positive quantity and nonnegative unit price")
        selected = [row for row in self.offers if row.selected]
        if len(selected) > 1 or (self.selected_offer and (len(selected) != 1 or selected[0].name != self.selected_offer)):
            frappe.throw("Only the chosen offer may be selected")
        if self.status in ("Selected", "Ordered") and not self.selected_offer:
            frappe.throw("Select an offer before marking the enquiry selected or ordered")
        old = self.get_doc_before_save()
        if old and not self.flags.actforce_manager_action:
            protected = ("selected_offer", "selection_reason", "selected_on", "selected_by", "purchase_order")
            if any(self.get(key) != old.get(key) for key in protected):
                frappe.throw("Use the Purchase Manager action to change the selection or order link")
            old_rows = {row.name: row for row in old.offers}
            for row in self.offers:
                prior = old_rows.get(row.name)
                if prior and any(row.get(key) != prior.get(key) for key in (
                    "selected", "supplier", "supplier_quotation", "converted_on", "converted_by",
                )):
                    frappe.throw("Use the Purchase Manager action to approve a supplier or link its quotation")
                if prior and prior.selected and any(row.get(key) != prior.get(key) for key in (
                    "supplier_name", "email", "phone", "gstin", "offer_status", "quoted_qty",
                    "unit_price", "tax_percent", "freight", "other_charges", "payment_terms",
                    "delivery_terms", "lead_time_days", "valid_till", "minimum_order_qty",
                    "technical_compliant", "certifications",
                )):
                    frappe.throw("Selected offer terms are retained for history; add a new offer for a revision")


@frappe.whitelist()
def select_offer(enquiry, offer_row, reason):
    _manager(enquiry)
    if not (reason or "").strip():
        frappe.throw("Record the reason for selection, including technical and commercial review")
    doc = frappe.get_doc("Actforce Purchase Enquiry", enquiry)
    chosen = next((row for row in doc.offers if row.name == offer_row), None)
    if not chosen or chosen.offer_status != "Received":
        frappe.throw("Choose a received supplier offer")
    if doc.purchase_order:
        frappe.throw("An order is already linked; the selected offer cannot change")
    for row in doc.offers:
        row.selected = int(row.name == chosen.name)
    doc.selected_offer = chosen.name
    doc.selection_reason = reason.strip()
    doc.selected_on = today()
    doc.selected_by = frappe.session.user
    doc.status = "Selected"
    doc.flags.actforce_manager_action = True
    doc.save()
    return chosen.name


def _supplier_matches(row):
    matches = set(frappe.get_all("Supplier", filters={"supplier_name": row.supplier_name}, pluck="name"))
    if row.email:
        matches.update(frappe.get_all("Supplier", filters={"email_id": row.email}, pluck="name"))
    if row.gstin:
        addresses = frappe.get_all("Address", filters={"gstin": row.gstin}, pluck="name")
        for address in addresses:
            matches.update(frappe.get_all("Dynamic Link", filters={
                "parenttype": "Address", "parent": address, "link_doctype": "Supplier",
            }, pluck="link_name"))
    return sorted(matches)


@frappe.whitelist()
def supplier_matches(enquiry):
    _manager(enquiry)
    doc = frappe.get_doc("Actforce Purchase Enquiry", enquiry)
    row = next((r for r in doc.offers if r.name == doc.selected_offer), None)
    if not row:
        frappe.throw("Select an offer first")
    return _supplier_matches(row)


@frappe.whitelist()
def convert_supplier(enquiry, existing_supplier=None, confirm_new=False):
    _manager(enquiry)
    doc = frappe.get_doc("Actforce Purchase Enquiry", enquiry)
    row = next((r for r in doc.offers if r.name == doc.selected_offer), None)
    if not row:
        frappe.throw("Select an offer first")
    if row.supplier:
        return row.supplier
    matches = _supplier_matches(row)
    if existing_supplier:
        frappe.has_permission("Supplier", "read", existing_supplier, throw=True)
        if not frappe.db.exists("Supplier", existing_supplier):
            frappe.throw("Selected Supplier does not exist")
        supplier = existing_supplier
    else:
        if matches:
            frappe.throw("Possible Supplier matches: " + ", ".join(matches) + ". Link an existing Supplier or resolve the duplicate first")
        if not cint(confirm_new):
            frappe.throw("Review Supplier matches and confirm new Supplier creation")
        frappe.has_permission("Supplier", "create", throw=True)
        group = frappe.db.get_default("Supplier Group") or frappe.db.get_value(
            "Supplier Group", {"is_group": 0}, "name")
        if not group:
            frappe.throw("Configure a Supplier Group before approval")
        new_supplier = frappe.get_doc({
            "doctype": "Supplier", "supplier_name": row.supplier_name,
            "supplier_group": group, "supplier_type": "Company",
            "email_id": row.email, "mobile_no": row.phone,
        })
        new_supplier.insert()
        supplier = new_supplier.name
    row.supplier = supplier
    row.converted_on = today()
    row.converted_by = frappe.session.user
    doc.flags.actforce_manager_action = True
    doc.save()
    return supplier


@frappe.whitelist()
def create_supplier_quotation(enquiry):
    _manager(enquiry)
    doc = frappe.get_doc("Actforce Purchase Enquiry", enquiry)
    row = next((r for r in doc.offers if r.name == doc.selected_offer), None)
    if not row or not row.supplier:
        frappe.throw("Select an offer and approve or link its Supplier first")
    if row.supplier_quotation:
        return row.supplier_quotation
    if not doc.item_code:
        frappe.throw("Select an Item before creating a standard Supplier Quotation")
    frappe.has_permission("Supplier Quotation", "create", throw=True)
    quote = frappe.get_doc({
        "doctype": "Supplier Quotation", "company": doc.company,
        "supplier": row.supplier, "transaction_date": today(),
        "valid_till": row.valid_till,
        "actforce_purchase_enquiry": doc.name,
        "actforce_offer_row": row.name,
        "items": [{"item_code": doc.item_code, "qty": row.quoted_qty or doc.quantity,
                   "uom": doc.uom, "rate": row.unit_price}],
        "terms": row.payment_terms or "",
    })
    quote.insert()
    row.supplier_quotation = quote.name
    doc.flags.actforce_manager_action = True
    doc.save()
    return quote.name
