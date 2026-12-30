def get_data():
    return {
        "fieldname": "actforce_enquiry",
        "non_standard_fieldnames": {"Actforce Drawing": "enquiry", "Actforce Pro Forma Invoice": "actforce_enquiry"},
        "transactions": [{"label": "Documents", "items": ["Actforce Drawing", "Quotation", "Actforce Pro Forma Invoice", "Sales Order"]}],
    }
