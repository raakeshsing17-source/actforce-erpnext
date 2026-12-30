"""Customer GST registration lookup through the installed India Compliance app."""

import re

import frappe
from frappe import _
from frappe.utils import now_datetime


GST_PORTAL_URL = "https://services.gst.gov.in/services/quicklinks/searchtxp"
GSTIN_RE = re.compile(r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")


def _get_customer(customer):
    doc = frappe.get_doc("Customer", customer)
    doc.check_permission("write")
    return doc


def _cache_key(customer, gstin):
    return f"actforce:gst-lookup:{frappe.session.user}:{customer}:{gstin}"


@frappe.whitelist()
def lookup_customer_gstin(customer: str, gstin: str):
    """Return an official-source lookup result without changing a customer record."""
    _get_customer(customer)
    gstin = (gstin or "").strip().upper()
    if not GSTIN_RE.fullmatch(gstin):
        frappe.throw(_("Enter a valid 15-character GSTIN."))

    from india_compliance.gst_india.utils import is_production_api_enabled

    if not is_production_api_enabled():
        return {
            "setup_required": True,
            "portal_url": GST_PORTAL_URL,
            "account_route": "/app/india-compliance-account",
            "settings_route": "/app/gst-settings",
        }

    from india_compliance.gst_india.utils.gstin_info import get_gstin_info

    info = get_gstin_info(gstin)
    if not info or info.get("gstin") != gstin:
        frappe.throw(_("The GST service did not confirm this GSTIN."))

    result = {
        "gstin": gstin,
        "status": info.get("status"),
        "legal_name": info.get("legal_name"),
        "trade_name": info.get("trade_name"),
        "gst_category": info.get("gst_category"),
        "address": dict(info.get("permanent_address") or {}),
        "checked_at": now_datetime().isoformat(),
    }
    if result["status"] == "Active" and result["address"].get("address_line1"):
        frappe.cache.set_value(_cache_key(customer, gstin), result, expires_in_sec=600)
    return result


@frappe.whitelist()
def apply_customer_gst_address(customer: str, gstin: str):
    """Save a user-confirmed, recently looked-up registered billing address."""
    doc = _get_customer(customer)
    if not frappe.has_permission("Address", "create"):
        frappe.throw(_("You do not have permission to create an Address."), frappe.PermissionError)

    gstin = (gstin or "").strip().upper()
    info = frappe.cache.get_value(_cache_key(customer, gstin))
    if not info or info.get("status") != "Active" or info.get("gstin") != gstin:
        frappe.throw(_("The GST lookup expired. Verify the GSTIN again before saving."))
    address_data = info.get("address") or {}
    if not address_data.get("address_line1") or not address_data.get("city"):
        frappe.throw(_("The GST service did not return a complete registered address."))

    existing = frappe.db.sql(
        """select a.name from `tabAddress` a
           join `tabDynamic Link` l on l.parent = a.name and l.parenttype = 'Address'
          where l.link_doctype = 'Customer' and l.link_name = %s and a.gstin = %s
          order by a.is_primary_address desc limit 1""",
        (customer, gstin),
        as_dict=True,
    )
    if existing:
        address = frappe.get_doc("Address", existing[0].name)
        address.check_permission("write")
        for field in ("address_line1", "address_line2", "city", "state", "pincode", "country"):
            address.set(field, address_data.get(field) or "")
        address.is_primary_address = 1
        address.save()
    else:
        address = frappe.get_doc(
            {
                "doctype": "Address",
                "address_title": info.get("legal_name") or doc.customer_name,
                "address_type": "Billing",
                "is_primary_address": 1,
                "gstin": gstin,
                "gst_category": info.get("gst_category"),
                "links": [{"link_doctype": "Customer", "link_name": customer}],
                **address_data,
            }
        )
        address.insert()

    # Address hooks refresh the linked Customer's address summary and modified time.
    doc = _get_customer(customer)
    doc.gstin = gstin
    if info.get("gst_category"):
        doc.gst_category = info["gst_category"]
    doc.customer_primary_address = address.name
    doc.save()
    frappe.cache.delete_value(_cache_key(customer, gstin))
    return {"address": address.name, "gstin": gstin}
