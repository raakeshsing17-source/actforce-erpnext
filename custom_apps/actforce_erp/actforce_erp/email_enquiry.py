"""Reviewed linking of native incoming Communications to Actforce enquiries.

IMAP import, attachment persistence, message IDs and outbound replies remain Frappe's
responsibility.  This module never retrieves or sends mail.
"""

from email.utils import parseaddr

import frappe
from frappe.utils import flt, getdate


def _incoming_email(name):
    comm = frappe.get_doc("Communication", name)
    frappe.has_permission("Communication", "read", doc=comm, throw=True)
    if comm.communication_type != "Communication" or comm.communication_medium != "Email" or comm.sent_or_received != "Received":
        frappe.throw("Choose a received email Communication")
    roles = set(frappe.get_roles())
    if frappe.session.user != "Administrator" and not ({"System Manager", "Super Email User"} & roles):
        if not comm.email_account or not frappe.db.exists(
            "User Email", {"parent": frappe.session.user, "email_account": comm.email_account}
        ):
            frappe.throw("This email is not in your ERPNext Email Inbox", frappe.PermissionError)
    return comm


def _linked_enquiry(comm):
    if comm.reference_doctype == "Actforce Enquiry" and comm.reference_name:
        return comm.reference_name
    for link in comm.timeline_links or []:
        if link.link_doctype == "Actforce Enquiry":
            return link.link_name


def _message_links(comm):
    """Treat copies of the same message in one mailbox as one enquiry source."""
    if not comm.message_id:
        return set()
    matches = frappe.get_all(
        "Communication",
        filters={"message_id": comm.message_id, "communication_medium": "Email", "sent_or_received": "Received"},
        fields=["name", "email_account"],
    )
    links = set()
    for match in matches:
        if match.email_account != comm.email_account:
            continue
        linked = _linked_enquiry(frappe.get_doc("Communication", match.name))
        if linked:
            links.add(linked)
    return links


@frappe.whitelist()
def suggest_customers(communication):
    """Return only exact sender-address matches that the caller may read."""
    comm = _incoming_email(communication)
    sender = parseaddr(comm.sender or "")[1].lower()
    if not sender:
        return []
    candidates = set(frappe.get_all("Customer", filters={"email_id": sender}, pluck="name"))
    contacts = frappe.get_all("Contact Email", filters={"email_id": sender}, pluck="parent")
    for contact in contacts:
        candidates.update(frappe.get_all(
            "Dynamic Link",
            filters={"parenttype": "Contact", "parent": contact, "link_doctype": "Customer"},
            pluck="link_name",
        ))
    return sorted(name for name in candidates if frappe.has_permission("Customer", "read", name))


def _link(comm, enquiry):
    frappe.has_permission("Actforce Enquiry", "write", enquiry, throw=True)
    existing = _linked_enquiry(comm)
    if existing:
        if existing == enquiry:
            return enquiry
        frappe.throw(f"This email is already linked to enquiry {existing}")
    other_links = _message_links(comm) - {enquiry}
    if other_links:
        frappe.throw("A copy of this message is already linked to another enquiry")
    # Keep a pre-existing primary reference such as a Quotation.  The timeline
    # link still makes the email visible on the enquiry.
    if not comm.reference_doctype:
        comm.reference_doctype = "Actforce Enquiry"
        comm.reference_name = enquiry
    comm.add_link("Actforce Enquiry", enquiry)
    comm.flags.skip_add_signature = True
    # Standard inbox users may read their own Communications but lack generic
    # Communication write rights.  _incoming_email checked mailbox ownership.
    comm.save(ignore_permissions=True)
    return enquiry


@frappe.whitelist()
def link_email(communication, enquiry):
    comm = _incoming_email(communication)
    if not frappe.db.exists("Actforce Enquiry", enquiry):
        frappe.throw("Enquiry does not exist")
    return _link(comm, enquiry)


@frappe.whitelist()
def create_enquiry_from_email(communication, customer=None, part_name=None, quantity=None, uom=None,
                              prospect_name=None, lead=None):
    comm = _incoming_email(communication)
    frappe.has_permission("Actforce Enquiry", "create", throw=True)
    if customer:
        frappe.has_permission("Customer", "read", customer, throw=True)
    if lead:
        frappe.has_permission("Lead", "read", lead, throw=True)
    if not part_name or not part_name.strip() or flt(quantity) <= 0:
        frappe.throw("Enter a first part description and positive quantity after reviewing the email")
    if customer and not frappe.db.exists("Customer", customer):
        frappe.throw("Customer does not exist")
    if lead and not frappe.db.exists("Lead", lead):
        frappe.throw("Lead does not exist")
    if not (customer or lead or (prospect_name and prospect_name.strip())):
        frappe.throw("Choose an existing Customer or Lead, or enter a prospect name")
    if uom and not frappe.db.exists("UOM", uom):
        frappe.throw("UOM does not exist")
    existing = _linked_enquiry(comm)
    if existing:
        frappe.throw(f"This email is already linked to enquiry {existing}")
    if _message_links(comm):
        frappe.throw("A copy of this message is already linked to an enquiry")
    company = frappe.db.get_single_value("Global Defaults", "default_company")
    if not company:
        frappe.throw("Set a default Company before creating enquiries")
    enquiry = frappe.get_doc({
        "doctype": "Actforce Enquiry", "company": company, "customer": customer,
        "lead": lead, "prospect_name": prospect_name,
        "received_on": getdate(comm.communication_date or comm.creation),
        "email": parseaddr(comm.sender or "")[1] or None, "source": "Email",
        "status": "New", "parts": [{"part_name": part_name.strip(), "quantity": flt(quantity), "uom": uom}],
    })
    enquiry.insert()
    _link(comm, enquiry.name)
    return enquiry.name
