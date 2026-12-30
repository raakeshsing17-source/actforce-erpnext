import frappe
from frappe.utils import getdate, today


def execute(filters=None):
    filters = frappe._dict(filters or {})
    allowed = frappe.get_list("Actforce Enquiry", fields=["name", "status", "next_follow_up", "source", "converted_on", "estimated_value"], page_length=10000)
    columns = [
        {"label": "Enquiry", "fieldname": "enquiry", "fieldtype": "Link", "options": "Actforce Enquiry", "width": 150},
        {"label": "Received", "fieldname": "received_on", "fieldtype": "Date", "width": 110},
        {"label": "Customer", "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 190},
        {"label": "Prospect Lead", "fieldname": "lead", "fieldtype": "Link", "options": "Lead", "width": 170},
        {"label": "Prospect Name", "fieldname": "prospect_name", "fieldtype": "Data", "width": 190},
        {"label": "Source", "fieldname": "source", "fieldtype": "Data", "width": 100},
        {"label": "Estimated Value", "fieldname": "estimated_value", "fieldtype": "Currency", "width": 120},
        {"label": "Lost Reason", "fieldname": "lost_reason", "fieldtype": "Data", "width": 125},
        {"label": "Converted On", "fieldname": "converted_on", "fieldtype": "Date", "width": 115},
        {"label": "Customer Ref", "fieldname": "customer_reference", "fieldtype": "Data", "width": 140},
        {"label": "Status", "fieldname": "status", "fieldtype": "Data", "width": 160},
        {"label": "Part Number", "fieldname": "part_number", "fieldtype": "Data", "width": 140},
        {"label": "Part Description", "fieldname": "part_name", "fieldtype": "Data", "width": 180},
        {"label": "Drawing Number", "fieldname": "drawing_number", "fieldtype": "Data", "width": 150},
        {"label": "Revision", "fieldname": "revision", "fieldtype": "Data", "width": 85},
        {"label": "Drawing", "fieldname": "drawing", "fieldtype": "Link", "options": "Actforce Drawing", "width": 150},
        {"label": "Quotation", "fieldname": "quotation", "fieldtype": "Link", "options": "Quotation", "width": 160},
        {"label": "Quotation Status", "fieldname": "quotation_status", "fieldtype": "Data", "width": 120},
        {"label": "Assigned", "fieldname": "assigned_employee", "fieldtype": "Link", "options": "Employee", "width": 130},
        {"label": "Follow-up", "fieldname": "next_follow_up", "fieldtype": "Date", "width": 110},
        {"label": "Latest Activity", "fieldname": "modified", "fieldtype": "Datetime", "width": 150},
    ]
    if not allowed:
        return columns, [], None, None, []
    placeholders = ", ".join(["%s"] * len(allowed))
    params = [row.name for row in allowed]
    conditions = [f"e.name in ({placeholders})"]

    for field, expression in (
        ("customer", "e.customer = %s"), ("lead", "e.lead = %s"),
        ("source", "e.source = %s"), ("status", "e.status = %s"),
        ("lost_reason", "e.lost_reason = %s"),
        ("assigned_employee", "e.assigned_employee = %s"),
        ("quotation_status", "case when q.docstatus = 1 then 'Submitted' when q.docstatus = 0 then 'Draft' else '' end = %s"),
    ):
        if filters.get(field):
            conditions.append(expression)
            params.append(filters[field])
    for field, expression in (
        ("part_number", "p.part_number like %s"),
        ("drawing_number", "coalesce(d.drawing_number, p.drawing_number) like %s"),
    ):
        if filters.get(field):
            conditions.append(expression)
            params.append(f"%{filters[field]}%")
    for field, expression in (
        ("received_from", "e.received_on >= %s"),
        ("received_to", "e.received_on <= %s"),
        ("follow_up_before", "e.next_follow_up <= %s"),
    ):
        if filters.get(field):
            conditions.append(expression)
            params.append(filters[field])
    if filters.get("search"):
        conditions.append("""(e.name like %s or e.customer like %s or e.lead like %s or e.prospect_name like %s or e.customer_reference like %s
            or p.part_number like %s or p.part_name like %s or p.drawing_number like %s
            or d.drawing_number like %s or d.revision like %s or q.name like %s)""")
        params.extend([f"%{filters.search}%"] * 11)
    if filters.get("converted"):
        conditions.append("e.converted_on is not null")

    data = frappe.db.sql(
        f"""select distinct e.name as enquiry, e.received_on, e.customer, e.lead, e.prospect_name,
                e.source, e.estimated_value, e.lost_reason, e.converted_on, e.customer_reference,
                e.status, p.part_number, p.part_name,
                coalesce(d.drawing_number, p.drawing_number) as drawing_number,
                d.revision, d.name as drawing, q.name as quotation,
                case when q.docstatus = 1 then 'Submitted' when q.docstatus = 0 then 'Draft' else '' end as quotation_status,
                e.assigned_employee, e.next_follow_up, e.modified
            from `tabActforce Enquiry` e
            left join `tabActforce Enquiry Part` p on p.parent = e.name
            left join `tabActforce Drawing` d on d.enquiry_part = p.name
            left join `tabQuotation` q on q.actforce_enquiry = e.name and q.docstatus < 2
            where {' and '.join(conditions)}
            order by e.received_on desc, e.name desc, p.idx, d.creation desc
            limit 1000""",
        tuple(params), as_dict=True,
    )
    status_counts = {}
    overdue = 0
    for row in allowed:
        status_counts[row.status] = status_counts.get(row.status, 0) + 1
        if row.next_follow_up and getdate(row.next_follow_up) < getdate(today()) and row.status not in ("Won", "Lost"):
            overdue += 1
    summary = [
        {"label": label, "value": status_counts.get(label, 0), "indicator": "Blue", "datatype": "Int"}
        for label in ("New", "Under Review", "Awaiting Technical Information", "Costing", "Ready for Quotation", "Quotation Submitted",
                      "Awaiting Customer Response", "Follow-up Required", "Won", "Lost")
    ]
    summary.append({"label": "Overdue Follow-ups", "value": overdue, "indicator": "Orange", "datatype": "Int"})
    summary.append({"label": "Converted to Customer", "value": sum(bool(row.converted_on) for row in allowed), "indicator": "Green", "datatype": "Int"})
    summary.append({"label": "Conversion Rate %", "value": round(100 * sum(bool(row.converted_on) for row in allowed) / len(allowed), 1), "datatype": "Percent"})
    return columns, data, None, None, summary
