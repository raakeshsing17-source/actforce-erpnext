frappe.ui.form.on("Communication", {
    refresh(frm) {
        const doc = frm.doc;
        if (frm.is_new() || doc.communication_type !== "Communication" ||
            doc.communication_medium !== "Email" || doc.sent_or_received !== "Received") return;

        frm.add_custom_button(__("Create Actforce Enquiry"), () => {
            frappe.call({
                method: "actforce_erp.email_enquiry.suggest_customers",
                args: { communication: doc.name },
                callback(r) {
                    const matches = r.message || [];
                    const dialog = new frappe.ui.Dialog({
                        title: __("Create Enquiry from Reviewed Email"),
                        fields: [
                            { fieldname: "match_note", fieldtype: "HTML",
                              options: matches.length === 1
                                ? __("One exact sender match found. Confirm the customer before creating.")
                                : __("Choose an existing Customer or Lead, or enter a prospect name. A new Customer is not required for an enquiry.") },
                            { fieldname: "customer", label: __("Existing Customer"), fieldtype: "Link", options: "Customer" },
                            { fieldname: "lead", label: __("Existing Prospect Lead"), fieldtype: "Link", options: "Lead" },
                            { fieldname: "prospect_name", label: __("New Prospect Name"), fieldtype: "Data" },
                            { fieldname: "part_name", label: __("First Part Description"), fieldtype: "Data", reqd: 1 },
                            { fieldname: "quantity", label: __("Required Quantity"), fieldtype: "Float", reqd: 1 },
                            { fieldname: "uom", label: __("UOM"), fieldtype: "Link", options: "UOM" },
                        ],
                        primary_action_label: __("Create Enquiry"),
                        primary_action(values) {
                            frappe.call({
                                method: "actforce_erp.email_enquiry.create_enquiry_from_email",
                                args: { communication: doc.name, ...values },
                                callback(result) {
                                    dialog.hide();
                                    frappe.set_route("Form", "Actforce Enquiry", result.message);
                                },
                            });
                        },
                    });
                    if (matches.length === 1) dialog.set_value("customer", matches[0]);
                    dialog.show();
                },
            });
        }, __("Actforce"));

        frm.add_custom_button(__("Link Existing Enquiry"), () => {
            const dialog = new frappe.ui.Dialog({
                title: __("Link Email to Enquiry"),
                fields: [{ fieldname: "enquiry", label: __("Actforce Enquiry"), fieldtype: "Link",
                    options: "Actforce Enquiry", reqd: 1 }],
                primary_action_label: __("Link"),
                primary_action(values) {
                    frappe.call({
                        method: "actforce_erp.email_enquiry.link_email",
                        args: { communication: doc.name, enquiry: values.enquiry },
                        callback() { dialog.hide(); frm.reload_doc(); },
                    });
                },
            });
            dialog.show();
        }, __("Actforce"));
    },
});
