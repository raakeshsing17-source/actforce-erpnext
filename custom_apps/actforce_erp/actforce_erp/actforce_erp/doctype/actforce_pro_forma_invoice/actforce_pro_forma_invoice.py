"""A non-accounting commercial snapshot of a submitted quotation or order."""

import html
import re

import frappe
from frappe.model.document import Document
from frappe.utils import flt, getdate


MONEY_FIELDS = (
    "conversion_rate", "total", "net_total", "discount_amount",
    "total_taxes_and_charges", "grand_total", "rounded_total",
)
IDENTITY_FIELDS = (
    "company", "source_type", "source_document", "quotation", "sales_order",
    "actforce_enquiry", "party_type", "party_name", "currency",
)
ITEM_FIELDS = (
    "source_item_row", "item_code", "item_name", "description", "qty",
    "uom", "rate", "discount_percentage", "amount", "net_amount",
)
TAX_FIELDS = ("description", "rate", "tax_amount", "total")


def _plain_address(value):
    value = re.sub(r"<br\s*/?>", "\n", value or "", flags=re.I)
    value = re.sub(r"<[^>]+>", "", value)
    return html.unescape(value).strip()


def _party_defaults(party_type, party_name):
    if party_type not in ("Customer", "Lead") or not party_name:
        return {}
    frappe.has_permission(party_type, "read", party_name, throw=True)
    party = frappe.get_doc(party_type, party_name)
    result = {
        "customer_name": party.get("customer_name") or party.get("lead_name") or party_name,
        "contact_email": party.get("email_id") or "",
        "billing_address": "",
        "shipping_address": "",
    }
    if party_type == "Customer":
        linked = frappe.get_all("Dynamic Link", filters={
            "parenttype": "Address", "link_doctype": "Customer", "link_name": party_name,
        }, pluck="parent")
        if party.get("customer_primary_address"):
            linked.append(party.customer_primary_address)
        linked = list(dict.fromkeys(linked))
        addresses = frappe.get_all("Address", filters={"name": ["in", linked]},
                                   fields=["name", "is_primary_address", "is_shipping_address"],
                                   order_by="is_primary_address desc, modified desc") if linked else []
        readable = [row for row in addresses if frappe.has_permission("Address", "read", row.name)]
        billing_name = party.get("customer_primary_address")
        if billing_name not in {row.name for row in readable}:
            billing_name = readable[0].name if readable else None
        shipping_name = next((row.name for row in readable if row.is_shipping_address), billing_name)
        for field, address_name in (("billing_address", billing_name), ("shipping_address", shipping_name)):
            if address_name:
                address = frappe.get_doc("Address", address_name)
                address_text = address.get("address_display") or "\n".join(
                    str(address.get(key)) for key in
                    ("address_line1", "address_line2", "city", "state", "pincode", "country")
                    if address.get(key)
                )
                result[field] = _plain_address(address_text)
    return result


@frappe.whitelist()
def get_party_defaults(party_type, party_name):
    """Fill manual pro forma contact details after a user selects a party."""
    return _party_defaults(party_type, party_name)


@frappe.whitelist()
def get_manual_defaults():
    company = frappe.db.get_single_value("Global Defaults", "default_company")
    return {"company": company,
            "currency": frappe.db.get_value("Company", company, "default_currency") if company else None}


def _source_snapshot(source_type, source_name):
    if source_type not in ("Quotation", "Sales Order") or not source_name:
        frappe.throw("Choose a submitted Quotation or Sales Order")
    source = frappe.get_doc(source_type, source_name)
    if source_type == "Quotation":
        if source.quotation_to not in ("Lead", "Customer"):
            frappe.throw("This pro forma flow supports Quotations for a Lead or Customer")
        party_type, party_name = source.quotation_to, source.party_name
        quotation, sales_order = source.name, None
        linked_enquiry = source.get("actforce_enquiry")
        valid_till = source.valid_till
        customer_name = source.customer_name or source.party_name
        billing_address = source.get("address_display")
    else:
        party_type, party_name = "Customer", source.customer
        linked_quotes = {row.prevdoc_docname for row in source.items if row.prevdoc_docname}
        quotation = linked_quotes.pop() if len(linked_quotes) == 1 else None
        sales_order = source.name
        linked_enquiry = source.get("actforce_enquiry")
        valid_till = None
        customer_name = source.customer_name or source.customer
        billing_address = source.get("address_display") or source.get("customer_address")
    if not party_name:
        frappe.throw("The source document has no customer or prospect")
    party_defaults = _party_defaults(party_type, party_name)
    fields = {
        "company": source.company,
        "source_type": source_type,
        "source_document": source_name,
        "quotation": quotation,
        "sales_order": sales_order,
        "actforce_enquiry": linked_enquiry,
        "party_type": party_type,
        "party_name": party_name,
        "customer_name": customer_name or party_defaults.get("customer_name"),
        "contact_email": source.get("contact_email") or party_defaults.get("contact_email"),
        "billing_address": _plain_address(billing_address) or party_defaults.get("billing_address"),
        "shipping_address": _plain_address(source.get("shipping_address")) or party_defaults.get("shipping_address"),
        "currency": source.currency,
        "conversion_rate": source.conversion_rate,
        "total": source.total,
        "net_total": source.net_total,
        "discount_amount": source.discount_amount,
        "total_taxes_and_charges": source.total_taxes_and_charges,
        "grand_total": source.grand_total,
        "rounded_total": source.rounded_total,
    }
    items = [{
        "source_item_row": row.name,
        "item_code": row.item_code,
        "item_name": row.item_name,
        "description": row.description,
        "qty": row.qty,
        "uom": row.uom,
        "rate": row.rate,
        "discount_percentage": row.discount_percentage,
        "amount": row.amount,
        "net_amount": row.net_amount,
    } for row in source.items]
    taxes = [{
        "description": row.description or row.account_head,
        "rate": row.rate,
        "tax_amount": row.tax_amount,
        "total": row.total,
    } for row in source.taxes]
    return source, fields, items, taxes, valid_till


def _matches(actual, expected, keys):
    for key in keys:
        a, b = actual.get(key), expected.get(key)
        if key in MONEY_FIELDS or key in ("qty", "rate", "discount_percentage", "amount", "net_amount", "tax_amount", "total"):
            if abs(flt(a) - flt(b)) > 0.000001:
                return False
        elif (a or "") != (b or ""):
            return False
    return True


class ActforceProFormaInvoice(Document):
    def before_validate(self):
        if not self.prepared_by:
            self.prepared_by = frappe.session.user
        if self.source_type == "Manual":
            self._prepare_manual()

    def _prepare_manual(self):
        if not self.company:
            self.company = frappe.db.get_single_value("Global Defaults", "default_company")
        if not self.company:
            frappe.throw("Choose a Company before saving the pro forma")
        company_currency = frappe.db.get_value("Company", self.company, "default_currency")
        self.currency = self.currency or company_currency
        if self.currency != company_currency:
            frappe.throw("Manual pro formas currently use the Company's default currency")
        self.conversion_rate = 1
        if self.party_type in ("Customer", "Lead") and self.party_name:
            defaults = _party_defaults(self.party_type, self.party_name)
            for key, value in defaults.items():
                if not self.get(key):
                    self.set(key, value)
        if not self.items:
            frappe.throw("Add at least one item to the pro forma")
        running_total = 0
        for row in self.items:
            if row.item_code:
                item = frappe.get_doc("Item", row.item_code)
                row.item_name = row.item_name or item.item_name
                row.description = row.description or item.description
                row.uom = row.uom or item.stock_uom
            if not row.item_name or not row.uom or flt(row.qty) <= 0 or flt(row.rate) < 0:
                frappe.throw("Each item needs a name, UOM, positive quantity and non-negative rate")
            if not 0 <= flt(row.discount_percentage) <= 100:
                frappe.throw("Item discount must be between 0 and 100 percent")
            row.amount = flt(flt(row.qty) * flt(row.rate) *
                             (1 - flt(row.discount_percentage) / 100), 2)
            row.net_amount = row.amount
            running_total += row.amount
        self.total = flt(running_total, 2)
        if flt(self.discount_amount) < 0 or flt(self.discount_amount) > self.total:
            frappe.throw("Additional discount must be between zero and the subtotal")
        self.net_total = flt(self.total - flt(self.discount_amount), 2)
        running_total = self.net_total
        for tax in self.taxes:
            if not tax.description or not 0 <= flt(tax.rate) <= 100:
                frappe.throw("Each tax or charge needs a description and a rate from 0 to 100 percent")
            tax.tax_amount = flt(self.net_total * flt(tax.rate) / 100, 2)
            running_total += tax.tax_amount
            tax.total = flt(running_total, 2)
        self.total_taxes_and_charges = flt(running_total - self.net_total, 2)
        self.grand_total = flt(running_total, 2)
        self.rounded_total = self.grand_total

    def validate(self):
        old = self.get_doc_before_save()
        if old and old.source_type != self.source_type:
            frappe.throw("The pro forma source type cannot be changed after saving")
        if self.source_type == "Manual":
            if self.source_document or self.quotation or self.sales_order:
                frappe.throw("Manual pro formas cannot claim a source quotation or order")
            if self.party_type not in ("Customer", "Lead", "Prospect"):
                frappe.throw("Choose Customer, Lead or Prospect")
            if self.party_type == "Prospect":
                if self.party_name:
                    frappe.throw("Enter the prospect's display name without a party link")
            elif not self.party_name:
                frappe.throw("Select the Customer or Lead")
            if not self.customer_name:
                frappe.throw("Enter the customer or prospect name")
        else:
            source, expected, items, taxes, _ = _source_snapshot(self.source_type, self.source_document)
            if source.docstatus not in (0, 1):
                frappe.throw("The source document is cancelled")
            if source.docstatus == 0 and self.source_type != "Quotation":
                frappe.throw("Only a draft Quotation can create a draft Pro Forma Invoice")
            if source.docstatus != 1 and self.docstatus == 1:
                frappe.throw("Submit the source Quotation before issuing its Pro Forma Invoice")
            if not _matches(self, expected, IDENTITY_FIELDS + MONEY_FIELDS):
                frappe.throw("Source, party, item or amount details differ from the submitted document")
            if len(self.items) != len(items) or len(self.taxes) != len(taxes):
                frappe.throw("Pro forma line or tax count differs from its source")
            for actual, expected_item in zip(self.items, items):
                if not _matches(actual, expected_item, ITEM_FIELDS):
                    frappe.throw("Pro forma item differs from its source")
            for actual, expected_tax in zip(self.taxes, taxes):
                if not _matches(actual, expected_tax, TAX_FIELDS):
                    frappe.throw("Pro forma tax differs from its source")
        if self.valid_till and getdate(self.valid_till) < getdate(self.transaction_date):
            frappe.throw("Valid Till cannot precede the pro forma date")

    def before_submit(self):
        if self.source_type in ("Quotation", "Sales Order"):
            source = frappe.get_doc(self.source_type, self.source_document)
            if source.docstatus != 1:
                frappe.throw("Submit the source document before issuing its Pro Forma Invoice")


def _make(source_type, source_name):
    if not frappe.has_permission("Actforce Pro Forma Invoice", "create"):
        frappe.throw("Not permitted to prepare a pro forma", frappe.PermissionError)
    if not frappe.has_permission(source_type, "read", source_name):
        frappe.throw("Not permitted to read the source document", frappe.PermissionError)
    source, fields, items, taxes, valid_till = _source_snapshot(source_type, source_name)
    if source.docstatus != 1 and not (source_type == "Quotation" and source.docstatus == 0):
        frappe.throw("Choose a saved draft or submitted Quotation, or a submitted Sales Order")
    doc = frappe.get_doc({
        "doctype": "Actforce Pro Forma Invoice", **fields,
        "valid_till": valid_till,
        "transaction_date": frappe.utils.today(),
        "payment_terms": source.get("payment_terms_template") or "",
        "delivery_terms": str(source.get("delivery_date") or ""),
        "terms": source.get("terms") or "",
        "prepared_by": frappe.session.user,
        "items": items, "taxes": taxes,
    })
    # Frappe's client assigns the temporary name and initializes form details
    # when a mapped document is marked as local. Without this flag it routes
    # to the list instead of opening the prefilled form.
    doc.set("__islocal", 1)
    doc.set("__unsaved", 1)
    return doc


@frappe.whitelist()
def make_from_quotation(source_name):
    return _make("Quotation", source_name)


@frappe.whitelist()
def make_from_sales_order(source_name):
    return _make("Sales Order", source_name)
