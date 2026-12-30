frappe.query_reports["Actforce Supplier Comparison"] = {
    filters: [
        { fieldname: "purchase_enquiry", label: __("Purchase Enquiry"), fieldtype: "Link", options: "Actforce Purchase Enquiry" },
        { fieldname: "status", label: __("Enquiry Status"), fieldtype: "Select", options: "\nOpen\nComparing\nSelected\nOrdered\nClosed" },
        { fieldname: "response_status", label: __("Offer Response"), fieldtype: "Select", options: "\nRequested\nReceived\nDeclined\nNo Response" },
    ],
};
