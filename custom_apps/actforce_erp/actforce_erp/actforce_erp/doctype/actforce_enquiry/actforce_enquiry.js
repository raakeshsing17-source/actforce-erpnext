frappe.ui.form.on("Actforce Enquiry", {
    refresh(frm) {
        if (frm.is_new()) return;
        frm.add_custom_button(__("Drawings"), () =>
            frappe.set_route("List", "Actforce Drawing", { enquiry: frm.doc.name }), __("View"));
        frm.add_custom_button(__("Quotations"), () =>
            frappe.set_route("List", "Quotation", { actforce_enquiry: frm.doc.name }), __("View"));
        frm.add_custom_button(__("New Drawing"), () =>
            frappe.new_doc("Actforce Drawing", { enquiry: frm.doc.name }), __("Create"));
        frm.add_custom_button(__("New Quotation"), () =>
            frappe.new_doc("Quotation", {
                quotation_to: frm.doc.customer ? "Customer" : "Lead",
                party_name: frm.doc.customer || frm.doc.lead,
                company: frm.doc.company, actforce_enquiry: frm.doc.name,
            }), __("Create"));
        if (frm.doc.lead && !frm.doc.customer) {
            frm.add_custom_button(__("Convert to Customer"), () => {
                frappe.call({
                    method: "actforce_erp.actforce_erp.doctype.actforce_enquiry.actforce_enquiry.customer_matches",
                    args: { enquiry: frm.doc.name },
                    callback(result) {
                        const matches = result.message || [];
                        const dialog = new frappe.ui.Dialog({
                            title: __("Review Customer matches"),
                            fields: [
                                { fieldname: "matches", fieldtype: "HTML",
                                  options: matches.length ? __("Possible matches: {0}", [matches.join(", ")]) : __("No exact Customer match found.") },
                                { fieldname: "existing_customer", label: __("Link existing Customer"),
                                  fieldtype: "Link", options: "Customer",
                                  description: __("Select a matching Customer, or leave blank to create a new one after review.") },
                                { fieldname: "confirm_new", label: __("Create a new Customer after duplicate review"),
                                  fieldtype: "Check" },
                            ],
                            primary_action_label: __("Convert"),
                            primary_action(values) {
                                frappe.call({
                                    method: "actforce_erp.actforce_erp.doctype.actforce_enquiry.actforce_enquiry.convert_to_customer",
                                    args: { enquiry: frm.doc.name,
                                        existing_customer: values.existing_customer,
                                        confirm_new: values.confirm_new },
                                    callback(done) {
                                        dialog.hide();
                                        frm.reload_doc();
                                        frappe.msgprint(__("Linked Customer {0}", [done.message]));
                                    },
                                });
                            },
                        });
                        dialog.show();
                    },
                });
            }, __("Actions"));
        }
        if (frm.doc.customer && frm.doc.status !== "Won") {
            frm.add_custom_button(__("Sales Order from Quotation"), () => {
                const dialog = new frappe.ui.Dialog({
                    title: __("Create Sales Order from approved enquiry"),
                    fields: [{ fieldname: "quotation", label: __("Submitted Quotation"),
                        fieldtype: "Link", options: "Quotation", reqd: 1,
                        get_query: () => ({ filters: { actforce_enquiry: frm.doc.name, docstatus: 1 } }) }],
                    primary_action_label: __("Create Draft Sales Order"),
                    primary_action(values) {
                        dialog.hide();
                        frappe.model.open_mapped_doc({
                            method: "actforce_erp.actforce_erp.doctype.actforce_enquiry.actforce_enquiry.make_sales_order_for_enquiry",
                            frm, args: { quotation: values.quotation },
                        });
                    },
                });
                dialog.show();
            }, __("Create"));
        }
        if (frm.doc.status !== "Won") {
            frm.add_custom_button(__("Confirm Customer Order"), () => {
                const dialog = new frappe.ui.Dialog({
                    title: __("Confirm Customer Order"),
                    fields: [
                        { fieldname: "quotation", label: __("Accepted Quotation"), fieldtype: "Link", options: "Quotation", reqd: 1,
                          get_query: () => ({ filters: { actforce_enquiry: frm.doc.name, docstatus: 1 } }) },
                        { fieldname: "sales_order", label: __("Submitted Sales Order"), fieldtype: "Link", options: "Sales Order", reqd: 1,
                          get_query: () => ({ filters: { actforce_enquiry: frm.doc.name, docstatus: 1 } }) },
                        { fieldname: "customer_po_number", label: __("Customer PO Number"), fieldtype: "Data", reqd: 1 },
                        { fieldname: "customer_po_file", label: __("Private PO attachment URL"), fieldtype: "Data",
                          description: __("Attach the PO privately to this enquiry first, then paste its file URL here.") },
                    ],
                    primary_action_label: __("Confirm"),
                    primary_action(values) {
                        frappe.call({
                            method: "actforce_erp.actforce_erp.doctype.actforce_enquiry.actforce_enquiry.confirm_order",
                            args: { enquiry: frm.doc.name, ...values },
                            callback() { dialog.hide(); frm.reload_doc(); },
                        });
                    },
                });
                dialog.show();
            }, __("Actions"));
        }
    },
});
