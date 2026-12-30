frappe.ui.form.on("Actforce Purchase Enquiry", {
    refresh(frm) {
        if (frm.is_new()) return;
        frm.add_custom_button(__("Compare Offers"), () =>
            frappe.set_route("query-report", "Actforce Supplier Comparison", { purchase_enquiry: frm.doc.name }), __("View"));
        const received = (frm.doc.offers || []).filter(row => row.offer_status === "Received");
        if (received.length && !frm.doc.purchase_order) {
            frm.add_custom_button(__("Select Offer"), () => {
                const labels = received.map(row => `${row.name} | ${row.supplier_name} | ${row.estimated_total}`);
                const dialog = new frappe.ui.Dialog({
                    title: __("Select supplier offer"),
                    fields: [
                        { fieldname: "offer", label: __("Received offer"), fieldtype: "Select",
                          options: labels.join("\n"), reqd: 1 },
                        { fieldname: "reason", label: __("Reason for selection"),
                          fieldtype: "Small Text", reqd: 1 },
                    ],
                    primary_action_label: __("Select"),
                    primary_action(values) {
                        const index = labels.indexOf(values.offer);
                        if (index < 0) return;
                        frappe.call({
                            method: "actforce_erp.actforce_erp.doctype.actforce_purchase_enquiry.actforce_purchase_enquiry.select_offer",
                            args: { enquiry: frm.doc.name, offer_row: received[index].name, reason: values.reason },
                            callback() { dialog.hide(); frm.reload_doc(); },
                        });
                    },
                });
                dialog.show();
            }, __("Actions"));
        }
        if (frm.doc.selected_offer) {
            const selected = (frm.doc.offers || []).find(row => row.name === frm.doc.selected_offer);
            if (selected && !selected.supplier) {
                frm.add_custom_button(__("Approve or Link Supplier"), () => {
                    frappe.call({
                        method: "actforce_erp.actforce_erp.doctype.actforce_purchase_enquiry.actforce_purchase_enquiry.supplier_matches",
                        args: { enquiry: frm.doc.name },
                        callback(result) {
                            const matches = result.message || [];
                            const dialog = new frappe.ui.Dialog({
                                title: __("Review Supplier matches"),
                                fields: [
                                    { fieldname: "matches", fieldtype: "HTML",
                                      options: matches.length ? __("Possible matches: {0}", [matches.join(", ")]) : __("No exact Supplier match found.") },
                                    { fieldname: "existing_supplier", label: __("Link existing Supplier"),
                                      fieldtype: "Link", options: "Supplier" },
                                    { fieldname: "confirm_new", label: __("Create a new Supplier after duplicate review"),
                                      fieldtype: "Check" },
                                ],
                                primary_action_label: __("Approve Supplier"),
                                primary_action(values) {
                                    frappe.call({
                                        method: "actforce_erp.actforce_erp.doctype.actforce_purchase_enquiry.actforce_purchase_enquiry.convert_supplier",
                                        args: { enquiry: frm.doc.name,
                                            existing_supplier: values.existing_supplier,
                                            confirm_new: values.confirm_new },
                                        callback(done) {
                                            dialog.hide(); frm.reload_doc();
                                            frappe.msgprint(__("Linked Supplier {0}", [done.message]));
                                        },
                                    });
                                },
                            });
                            dialog.show();
                        },
                    });
                }, __("Actions"));
            }
            if (selected && selected.supplier && !selected.supplier_quotation) {
                frm.add_custom_button(__("Create Supplier Quotation"), () =>
                    frappe.call({
                        method: "actforce_erp.actforce_erp.doctype.actforce_purchase_enquiry.actforce_purchase_enquiry.create_supplier_quotation",
                        args: { enquiry: frm.doc.name },
                        callback(done) { frappe.set_route("Form", "Supplier Quotation", done.message); },
                    }), __("Create"));
            }
        }
    },
});
