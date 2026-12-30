frappe.query_reports["Actforce Enquiry Search"] = {
    filters: [
        { fieldname: "search", label: __("Search all"), fieldtype: "Data" },
        { fieldname: "customer", label: __("Customer"), fieldtype: "Link", options: "Customer" },
        { fieldname: "lead", label: __("Prospect Lead"), fieldtype: "Link", options: "Lead" },
        { fieldname: "source", label: __("Source"), fieldtype: "Select", options: "\nEmail\nWhatsApp\nPhone\nWebsite\nReferral\nOther" },
        { fieldname: "converted", label: __("Converted to Customer"), fieldtype: "Check" },
        { fieldname: "lost_reason", label: __("Lost Reason"), fieldtype: "Select", options: "\nNo Response\nNot Interested\nPrice Too High\nDeferred\nDuplicate\nOther" },
        { fieldname: "status", label: __("Enquiry Status"), fieldtype: "Select",
          options: "\nNew\nUnder Review\nAwaiting Technical Information\nCosting\nReady for Quotation\nQuotation Submitted\nAwaiting Customer Response\nFollow-up Required\nWon\nLost\nOn Hold" },
        { fieldname: "part_number", label: __("Part Number"), fieldtype: "Data" },
        { fieldname: "drawing_number", label: __("Drawing Number"), fieldtype: "Data" },
        { fieldname: "assigned_employee", label: __("Assigned Employee"), fieldtype: "Link", options: "Employee" },
        { fieldname: "quotation_status", label: __("Quotation Status"), fieldtype: "Select", options: "\nDraft\nSubmitted" },
        { fieldname: "received_from", label: __("Received From"), fieldtype: "Date" },
        { fieldname: "received_to", label: __("Received To"), fieldtype: "Date" },
        { fieldname: "follow_up_before", label: __("Follow-up Due By"), fieldtype: "Date" },
    ],
};
