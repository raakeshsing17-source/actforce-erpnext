frappe.ui.form.on("Quotation", {
    refresh(frm) {
        if (frm.is_new()) return;
        if (frm.doc.docstatus === 0 || frm.doc.docstatus === 1) {
            frm.add_custom_button(__("Pro Forma Invoice"), () => {
                if (frm.is_dirty()) {
                    frappe.msgprint(__("Save the Quotation before creating its Pro Forma Invoice."));
                    return;
                }
                frappe.model.open_mapped_doc({
                    method: "actforce_erp.actforce_erp.doctype.actforce_pro_forma_invoice.actforce_pro_forma_invoice.make_from_quotation",
                    frm,
                });
            }, __("Create"));
        }
        if (!frm.doc.actforce_enquiry) return;
        frm.add_custom_button(__("Cost Sheets"), () =>
            frappe.set_route("List", "Actforce Cost Sheet", { quotation: frm.doc.name }), __("View"));
        if (frm.doc.docstatus !== 0) return;
        frm.add_custom_button(__("Cost a Part"), () => {
            const choices = frm.doc.items.map((row, index) =>
                `${index + 1}: ${row.item_code || row.item_name} — ${row.qty} ${row.uom || ""}`);
            const dialog = new frappe.ui.Dialog({
                title: __("Select quotation part to cost"),
                fields: [{ fieldname: "part", label: __("Part"), fieldtype: "Select",
                    options: choices.join("\n"), reqd: 1 }],
                primary_action_label: __("Create Cost Sheet"),
                primary_action(values) {
                    const index = choices.indexOf(values.part);
                    if (index < 0) return;
                    const row = frm.doc.items[index];
                    dialog.hide();
                    frappe.new_doc("Actforce Cost Sheet", {
                        quotation: frm.doc.name,
                        quotation_item_row: row.name,
                        item_code: row.item_code,
                        part_name: row.item_name,
                        quantity: row.qty,
                    });
                },
            });
            dialog.show();
        }, __("Create"));
    },
});
