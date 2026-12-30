"""Gross offer comparison; tax recoverability must be reviewed separately."""

import frappe


def execute(filters=None):
    filters = frappe._dict(filters or {})
    columns = [
        {"label":"Purchase Enquiry","fieldname":"purchase_enquiry","fieldtype":"Link","options":"Actforce Purchase Enquiry","width":170},
        {"label":"Item","fieldname":"item_description","fieldtype":"Data","width":190},
        {"label":"Supplier Prospect","fieldname":"supplier_name","fieldtype":"Data","width":190},
        {"label":"Response","fieldname":"offer_status","fieldtype":"Data","width":105},
        {"label":"Qty","fieldname":"quoted_qty","fieldtype":"Float","width":80},
        {"label":"Unit Price","fieldname":"unit_price","fieldtype":"Currency","width":100},
        {"label":"Tax %","fieldname":"tax_percent","fieldtype":"Percent","width":75},
        {"label":"Freight","fieldname":"freight","fieldtype":"Currency","width":90},
        {"label":"Other","fieldname":"other_charges","fieldtype":"Currency","width":90},
        {"label":"Estimated Gross","fieldname":"estimated_total","fieldtype":"Currency","width":125},
        {"label":"Lead Days","fieldname":"lead_time_days","fieldtype":"Int","width":80},
        {"label":"Technical Fit","fieldname":"technical_compliant","fieldtype":"Check","width":90},
        {"label":"Payment Terms","fieldname":"payment_terms","fieldtype":"Data","width":160},
        {"label":"Certifications","fieldname":"certifications","fieldtype":"Data","width":150},
        {"label":"Selected","fieldname":"selected","fieldtype":"Check","width":80},
        {"label":"Approved Supplier","fieldname":"supplier","fieldtype":"Link","options":"Supplier","width":150},
        {"label":"Supplier Quotation","fieldname":"supplier_quotation","fieldtype":"Link","options":"Supplier Quotation","width":160},
        {"label":"Purchase Order","fieldname":"purchase_order","fieldtype":"Link","options":"Purchase Order","width":150},
    ]
    allowed = frappe.get_list("Actforce Purchase Enquiry", fields=["name"], page_length=10000)
    if not allowed:
        return columns, [], None, None, []
    names = [row.name for row in allowed]
    if filters.get("purchase_enquiry"):
        names = [name for name in names if name == filters.purchase_enquiry]
    if not names:
        return columns, [], None, None, []
    placeholders = ",".join(["%s"] * len(names))
    where = [f"e.name in ({placeholders})"]
    params = list(names)
    if filters.get("status"):
        where.append("e.status = %s")
        params.append(filters.status)
    if filters.get("response_status"):
        where.append("o.offer_status = %s")
        params.append(filters.response_status)
    data = frappe.db.sql(f"""select e.name as purchase_enquiry, e.item_description,
        o.supplier_name, o.offer_status, o.quoted_qty, o.unit_price, o.tax_percent,
        o.freight, o.other_charges, o.estimated_total, o.lead_time_days,
        o.technical_compliant, o.payment_terms, o.certifications, o.selected,
        o.supplier, o.supplier_quotation, e.purchase_order
        from `tabActforce Purchase Enquiry` e
        join `tabActforce Supplier Offer` o on o.parent=e.name
        where {' and '.join(where)}
        order by e.request_date desc, e.name desc, o.selected desc, o.estimated_total asc
        limit 1000""", tuple(params), as_dict=True)
    summary = [
        {"label":"Offers","value":len(data),"datatype":"Int"},
        {"label":"Received","value":sum(row.offer_status == "Received" for row in data),"datatype":"Int"},
        {"label":"Selected","value":sum(bool(row.selected) for row in data),"datatype":"Int"},
    ]
    return columns, data, None, None, summary
