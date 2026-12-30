frappe.ui.form.on("Sales Order", {
    refresh(frm) {
        if (frm.is_new() || frm.doc.docstatus !== 1) return;
        frm.add_custom_button(__("Pro Forma Invoice"), () =>
            frappe.model.open_mapped_doc({
                method: "actforce_erp.actforce_erp.doctype.actforce_pro_forma_invoice.actforce_pro_forma_invoice.make_from_sales_order",
                frm,
            }), __("Create"));
    },
});
