"""Run one fictional end-to-end enquiry test on the local development site."""

import hashlib

import frappe
from frappe.utils import add_days, today
from frappe.utils.file_manager import save_file

from actforce_erp.actforce_erp.doctype.actforce_enquiry.actforce_enquiry import confirm_order
from actforce_erp.actforce_erp.report.actforce_enquiry_search.actforce_enquiry_search import execute


def _drawing(enquiry, part, number, revision, filename, content):
    drawing = frappe.get_doc({
        "doctype": "Actforce Drawing", "enquiry": enquiry.name,
        "enquiry_part": part.name, "drawing_number": number,
        "revision": revision, "document_type": "Drawing",
    }).insert(ignore_permissions=True)
    file = save_file(filename, content, "Actforce Drawing", drawing.name, is_private=1)
    drawing.file_url = file.file_url
    drawing.is_current = 1
    drawing.save(ignore_permissions=True)
    stored = frappe.get_doc("File", file.name).get_content()
    if isinstance(stored, str):
        stored = stored.encode()
    assert hashlib.sha256(stored).digest() == hashlib.sha256(content).digest()
    return drawing, file


def run():
    customer = "TEST Enquiry Customer"
    if not frappe.db.exists("Customer", customer):
        frappe.get_doc({"doctype": "Customer", "customer_name": customer,
                        "customer_type": "Company", "customer_group": "Commercial",
                        "territory": "India"}).insert(ignore_permissions=True)
    if frappe.db.exists("Actforce Enquiry", {"customer": customer}):
        raise RuntimeError("Fictional integration enquiry already exists; review before rerunning")

    enquiry = frappe.get_doc({
        "doctype": "Actforce Enquiry", "company": "Actforce Engineers Pvt Ltd",
        "received_on": today(), "customer": customer, "source": "Email",
        "customer_reference": "TEST-ENQ-PO-001", "priority": "High",
        "status": "New", "quotation_due": add_days(today(), 7),
        "parts": [
            {"part_number": "TEST-PART-A", "part_name": "Fictional laser-cut bracket",
             "drawing_number": "TEST-DWG-A", "quantity": 5, "uom": "Nos"},
            {"part_number": "TEST-PART-B", "part_name": "Fictional bent panel",
             "drawing_number": "TEST-DWG-B", "quantity": 10, "uom": "Nos"},
        ],
    }).insert(ignore_permissions=True)
    assert enquiry.name.startswith("ENQ-") and len(enquiry.parts) == 2
    part_a, part_b = enquiry.parts
    dxf_a = b"0\nSECTION\n2\nENTITIES\n0\nENDSEC\n0\nEOF\n"
    dxf_b = b"0\nSECTION\n2\nHEADER\n0\nENDSEC\n0\nEOF\n"
    drawing_a, file_a = _drawing(enquiry, part_a, "TEST-DWG-A", "A", "test-part-a-rev-a.dxf", dxf_a)
    drawing_b, file_b = _drawing(enquiry, part_b, "TEST-DWG-B", "A", "test-part-b-rev-a.dxf", dxf_b)
    assert drawing_a.file_url != drawing_b.file_url and file_a.is_private and file_b.is_private

    for search_term in (enquiry.name, customer, "TEST-PART-A", "TEST-DWG-B"):
        _, rows, *_ = execute({"search": search_term})
        assert any(row.enquiry == enquiry.name for row in rows), search_term

    quote = frappe.get_doc({
        "doctype": "Quotation", "quotation_to": "Customer", "party_name": customer,
        "company": enquiry.company, "actforce_enquiry": enquiry.name,
        "transaction_date": today(), "valid_till": add_days(today(), 30),
        "order_type": "Sales", "selling_price_list": "Standard Selling",
        "items": [
            {"item_code": "TEST-SHEET-METAL-PART", "qty": 5, "rate": 100,
             "actforce_enquiry_part": part_a.name, "actforce_drawing": drawing_a.name},
            {"item_code": "TEST-SHEET-METAL-PART", "qty": 10, "rate": 120,
             "actforce_enquiry_part": part_b.name, "actforce_drawing": drawing_b.name},
        ],
    }).insert(ignore_permissions=True)
    quote.submit()
    assert quote.items[0].actforce_drawing_revision == "A"

    drawing_a2, file_a2 = _drawing(enquiry, part_a, "TEST-DWG-A", "B", "test-part-a-rev-b.dxf", dxf_b)
    assert frappe.db.get_value("Actforce Drawing", drawing_a.name, "is_current") == 0
    assert frappe.db.get_value("Actforce Drawing", drawing_a2.name, "is_current") == 1
    assert frappe.db.get_value("Quotation", quote.name, "actforce_drawing_review_required") == 1
    assert frappe.db.get_value("File", file_a.name, "is_private") == 1

    quote.cancel()
    revised = frappe.copy_doc(quote)
    revised.amended_from = quote.name
    revised.actforce_revision_reason = "Customer supplied drawing revision B"
    revised.items[0].actforce_drawing = drawing_a2.name
    revised.items[0].actforce_drawing_number = None
    revised.items[0].actforce_drawing_revision = None
    revised.actforce_drawing_review_required = 0
    revised.insert(ignore_permissions=True)
    revised.submit()
    assert frappe.db.get_value("Quotation", quote.name, "docstatus") == 2
    assert frappe.db.get_value("Quotation Item", {"parent": quote.name, "idx": 1}, "actforce_drawing_revision") == "A"
    assert revised.items[0].actforce_drawing_revision == "B"

    enquiry = frappe.get_doc("Actforce Enquiry", enquiry.name)
    enquiry.append("follow_ups", {"owner_user": "Administrator", "channel": "Phone",
                                  "summary": "Fictional follow-up; customer requested revision B",
                                  "next_action": "Send revised quote",
                                  "next_follow_up": add_days(today(), 1)})
    enquiry.status = "Follow-up Required"
    enquiry.save(ignore_permissions=True)
    assert str(enquiry.next_follow_up) == str(add_days(today(), 1))

    from erpnext.selling.doctype.quotation.quotation import make_sales_order

    order = make_sales_order(revised.name)
    order.delivery_date = add_days(today(), 30)
    order.po_no = "TEST-CUSTOMER-PO-001"
    order.po_date = today()
    order.insert(ignore_permissions=True)
    order.submit()
    assert order.actforce_enquiry == enquiry.name
    po_file = save_file("test-customer-po.txt", b"Fictional customer purchase order for workflow test.\n",
                        "Actforce Enquiry", enquiry.name, is_private=1)
    confirm_order(enquiry.name, revised.name, order.name, order.po_no, po_file.file_url)
    assert frappe.db.get_value("Actforce Enquiry", enquiry.name, "status") == "Won"
    assert not frappe.has_permission("Actforce Drawing", "read", drawing_a.name, user="Guest")
    assert not frappe.has_permission("File", "read", file_a.name, user="Guest")
    assert frappe.db.count("Company") == 1
    assert frappe.db.count("GL Entry", {"company": enquiry.company}) == 0
    frappe.db.commit()
    print("PASS enquiry", enquiry.name, "original_quote", quote.name,
          "revised_quote", revised.name, "sales_order", order.name)


def verify_saved_workflow():
    from frappe.desk.search import search_link

    enquiry = frappe.db.get_value("Actforce Enquiry", {"customer": "TEST Enquiry Customer"}, "name")
    assert enquiry and frappe.db.get_value("Actforce Enquiry", enquiry, "status") == "Won"
    accepted_quote = frappe.db.get_value("Actforce Enquiry", enquiry, "accepted_quotation")
    sales_order = frappe.db.get_value("Actforce Enquiry", enquiry, "sales_order")
    assert frappe.db.exists("Sales Order Item", {"parent": sales_order, "prevdoc_docname": accepted_quote})
    drawings = frappe.db.get_all("Actforce Drawing", filters={"enquiry": enquiry}, fields=["name", "revision", "file_url"])
    assert len(drawings) == 3 and all(row.file_url.startswith("/private/files/") for row in drawings)
    _, found, *_ = execute({"search": "TEST-DWG-A"})
    assert any(row.enquiry == enquiry for row in found)
    for term in (accepted_quote, "TEST-PART-B", "TEST Enquiry Customer", "B"):
        _, search_rows, *_ = execute({"search": term})
        assert any(row.enquiry == enquiry for row in search_rows), term
    _, won_rows, _, _, summary = execute({"status": "Won"})
    assert any(row.enquiry == enquiry for row in won_rows)
    assert any(card["label"] == "Won" and card["value"] >= 1 for card in summary)
    links = search_link("Actforce Enquiry Part", "TEST-PART", filters={"parent": enquiry},
                        reference_doctype="Actforce Drawing")
    assert len(links) >= 2
    sales_user = frappe.db.get_value("Custom DocPerm", {"parent": "Quotation", "role": "Sales User", "permlevel": 0}, "submit")
    sales_manager = frappe.db.get_value("Custom DocPerm", {"parent": "Quotation", "role": "Sales Manager", "permlevel": 0}, "submit")
    assert sales_user == 0 and sales_manager == 1
    company = frappe.get_doc("Company", "Actforce Engineers Pvt Ltd")
    assert company.abbr == "AEPL" and company.default_currency == "INR" and company.pan and company.gstin
    account_count = frappe.db.count("Account", {"company": company.name})
    assert account_count >= 94
    print("Account count after workflow", account_count)
    print("PASS saved workflow, drawing link search, permissions, company baseline")


def verify_restored_original_file():
    drawing = frappe.db.get_value("Actforce Drawing", {"drawing_number": "TEST-DWG-A", "revision": "A"},
                                  ["name", "file_url"], as_dict=True)
    assert drawing and drawing.file_url.startswith("/private/files/")
    file_name = frappe.db.get_value("File", {"file_url": drawing.file_url}, "name")
    original = frappe.get_doc("File", file_name).get_content()
    if isinstance(original, str):
        original = original.encode()
    assert original == b"0\nSECTION\n2\nENTITIES\n0\nENDSEC\n0\nEOF\n"
    print("PASS restored original drawing bytes and private file record")


def print_private_test_file_url():
    url = frappe.db.get_value("Actforce Drawing", {"drawing_number": "TEST-DWG-A", "revision": "A"}, "file_url")
    if not url or not url.startswith("/private/files/"):
        raise RuntimeError("Private test drawing URL not found")
    print(url)


def verify_amendment_ui_snapshot():
    from actforce_erp.workflow import validate_quotation

    enquiry = frappe.db.get_value("Actforce Enquiry", {"customer": "TEST Enquiry Customer"}, "name")
    previous_name = frappe.db.get_value("Quotation", {"actforce_enquiry": enquiry, "docstatus": 2}, "name")
    previous = frappe.get_doc("Quotation", previous_name)
    draft = frappe.copy_doc(previous)
    draft.amended_from = previous.name
    draft.actforce_revision_reason = "Customer drawing changed"
    latest_drawing = frappe.db.get_value("Actforce Drawing", {"drawing_number": "TEST-DWG-A", "revision": "B"}, "name")
    draft.items[0].actforce_drawing = latest_drawing
    assert draft.items[0].actforce_drawing_revision == "A"
    validate_quotation(draft)
    assert draft.items[0].actforce_drawing_revision == "B"
    assert frappe.db.get_value("Quotation Item", {"parent": previous.name, "idx": 1}, "actforce_drawing_revision") == "A"
    print("PASS amendment draft refreshes its drawing snapshot without changing the earlier quotation")


def verify_roles():
    role_users = (
        ("test.sales.preparer@example.invalid", "Sales User"),
        ("test.sales.approver@example.invalid", "Sales Manager"),
        ("test.technical@example.invalid", "Actforce Technical User"),
        ("test.enquiry.reader@example.invalid", "Actforce Enquiry Reader"),
        ("test.unrelated@example.invalid", "Projects User"),
    )
    for email, role in role_users:
        if not frappe.db.exists("User", email):
            frappe.get_doc({"doctype": "User", "email": email, "first_name": "TEST",
                            "user_type": "System User", "send_welcome_email": 0,
                            "roles": [{"role": role}]}).insert(ignore_permissions=True)
    enquiry = frappe.db.get_value("Actforce Enquiry", {"customer": "TEST Enquiry Customer"}, "name")
    drawing = frappe.db.get_value("Actforce Drawing", {"enquiry": enquiry, "revision": "A"}, "name")
    file_url = frappe.db.get_value("Actforce Drawing", drawing, "file_url")
    file = frappe.get_doc("File", frappe.db.get_value("File", {"file_url": file_url}, "name"))
    quote = frappe.db.get_value("Quotation", {"actforce_enquiry": enquiry, "docstatus": 1}, "name")
    assert not frappe.has_permission("Quotation", "submit", quote, user=role_users[0][0])
    assert frappe.has_permission("Quotation", "submit", quote, user=role_users[1][0])
    assert frappe.has_permission("Actforce Drawing", "read", drawing, user=role_users[2][0])
    assert frappe.has_permission("File", "read", file, user=role_users[2][0])
    assert not frappe.has_permission("Quotation", "read", quote, user=role_users[2][0])
    assert frappe.has_permission("Actforce Enquiry", "read", enquiry, user=role_users[3][0])
    assert not frappe.has_permission("Actforce Enquiry", "write", enquiry, user=role_users[3][0])
    assert not frappe.has_permission("File", "read", file, user=role_users[4][0])
    frappe.db.commit()
    print("PASS preparer, approver, technical, reader, and unrelated-user permissions")


def verify_history_guards():
    old = frappe.get_doc("Actforce Drawing", frappe.db.get_value(
        "Actforce Drawing", {"drawing_number": "TEST-DWG-A", "revision": "A"}, "name"
    ))
    original_url = old.file_url
    newer_url = frappe.db.get_value("Actforce Drawing", {"drawing_number": "TEST-DWG-A", "revision": "B"}, "file_url")
    old.file_url = newer_url
    try:
        old.save(ignore_permissions=True)
    except frappe.ValidationError:
        pass
    else:
        raise AssertionError("Existing drawing file was replaceable")
    assert frappe.db.get_value("Actforce Drawing", old.name, "file_url") == original_url
    file_name = frappe.db.get_value("File", {"file_url": original_url}, "name")
    try:
        frappe.delete_doc("File", file_name, ignore_permissions=True)
    except frappe.ValidationError:
        pass
    else:
        raise AssertionError("Original drawing file was deletable")
    assert frappe.db.exists("File", file_name)
    print("PASS original drawing file cannot be replaced or deleted")
