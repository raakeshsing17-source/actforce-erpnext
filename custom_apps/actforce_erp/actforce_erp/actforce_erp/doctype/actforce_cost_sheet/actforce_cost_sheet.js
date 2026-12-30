frappe.ui.form.on("Actforce Cost Sheet", {
    refresh(frm) {
        if (frm.is_new() || !frm.doc.quotation) return;
        frm.add_custom_button(__("Quotation"), () =>
            frappe.set_route("Form", "Quotation", frm.doc.quotation), __("View"));
        frm.add_custom_button(__("Apply Suggested Rate"), () => {
            frappe.call({
                method: "actforce_erp.actforce_erp.doctype.actforce_cost_sheet.actforce_cost_sheet.apply_suggested_rate",
                args: { cost_sheet: frm.doc.name },
                callback(response) {
                    if (!response.exc) {
                        frappe.show_alert({ message: __("Rate applied to draft quotation"), indicator: "green" });
                        frappe.set_route("Form", "Quotation", frm.doc.quotation);
                    }
                },
            });
        }, __("Actions"));
    },
});
