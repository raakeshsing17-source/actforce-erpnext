const ACTFORCE_PFI_METHOD = "actforce_erp.actforce_erp.doctype.actforce_pro_forma_invoice.actforce_pro_forma_invoice";

function actforce_pfi_manual(frm) {
    return frm.doc.source_type === "Manual";
}

function actforce_pfi_totals(frm) {
    if (!actforce_pfi_manual(frm)) return;
    const money = value => Math.round((Number(value) || 0) * 100) / 100;
    let subtotal = 0;
    (frm.doc.items || []).forEach(row => {
        row.amount = money((Number(row.qty) || 0) * (Number(row.rate) || 0) *
            (1 - (Number(row.discount_percentage) || 0) / 100));
        row.net_amount = row.amount;
        subtotal += row.amount;
    });
    subtotal = money(subtotal);
    const net = money(subtotal - (Number(frm.doc.discount_amount) || 0));
    let running = net;
    (frm.doc.taxes || []).forEach(row => {
        row.tax_amount = money(net * (Number(row.rate) || 0) / 100);
        running = money(running + row.tax_amount);
        row.total = running;
    });
    frm.set_value({
        total: subtotal, net_total: net,
        total_taxes_and_charges: money(running - net),
        grand_total: running, rounded_total: running,
    });
    frm.refresh_field("items");
    frm.refresh_field("taxes");
}

frappe.ui.form.on("Actforce Pro Forma Invoice", {
    refresh(frm) {
        const locked = !actforce_pfi_manual(frm) || frm.doc.docstatus !== 0;
        if (frm.doc.source_type === "Quotation" && frm.doc.source_document && frm.doc.docstatus === 0) {
            frappe.db.get_value("Quotation", frm.doc.source_document, "docstatus").then(result => {
                if (Number(result.message?.docstatus) === 0) {
                    frm.dashboard.set_headline_alert(
                        __("Draft only: submit the Quotation before issuing this Pro Forma Invoice."), "orange");
                }
            });
        }
        for (const field of ["party_type", "party_name", "items", "taxes", "currency", "discount_amount"]) {
            frm.set_df_property(field, "read_only", locked ? 1 : 0);
        }
        for (const field of ["customer_name", "contact_email", "billing_address", "shipping_address"]) {
            frm.set_df_property(field, "read_only", frm.doc.docstatus !== 0 ? 1 : 0);
        }
        if (frm.is_new() && actforce_pfi_manual(frm) && !frm.doc.company) {
            frappe.call({
                method: `${ACTFORCE_PFI_METHOD}.get_manual_defaults`,
                callback(result) {
                    if (result.message) {
                        frm.set_value({company: result.message.company, currency: result.message.currency});
                    }
                },
            });
        }
    },
    party_type(frm) {
        if (!actforce_pfi_manual(frm)) return;
        frm.set_value({party_name: "", customer_name: "", contact_email: "", billing_address: "", shipping_address: ""});
    },
    party_name(frm) {
        if (!actforce_pfi_manual(frm) || !frm.doc.party_name) return;
        const requested = frm.doc.party_name;
        frappe.call({
            method: `${ACTFORCE_PFI_METHOD}.get_party_defaults`,
            args: {party_type: frm.doc.party_type, party_name: requested},
            callback(result) {
                if (!result.message || frm.doc.party_name !== requested) return;
                frm.set_value(result.message);
            },
        });
    },
    discount_amount: actforce_pfi_totals,
});

frappe.ui.form.on("Actforce Pro Forma Item", {
    item_code(frm, cdt, cdn) {
        if (!actforce_pfi_manual(frm)) return;
        const row = locals[cdt][cdn];
        if (!row.item_code) return;
        const requested_code = row.item_code;
        frappe.db.get_value("Item", requested_code, ["item_name", "description", "stock_uom"])
            .then(result => {
                if (!result.message || locals[cdt][cdn].item_code !== requested_code) return;
                const item = result.message;
                frappe.model.set_value(cdt, cdn, "item_name", item.item_name);
                frappe.model.set_value(cdt, cdn, "description", item.description);
                frappe.model.set_value(cdt, cdn, "uom", item.stock_uom);
            });
    },
    qty: actforce_pfi_totals,
    rate: actforce_pfi_totals,
    discount_percentage: actforce_pfi_totals,
    items_add: actforce_pfi_totals,
    items_remove: actforce_pfi_totals,
});

frappe.ui.form.on("Actforce Pro Forma Tax", {
    rate: actforce_pfi_totals,
    taxes_add: actforce_pfi_totals,
    taxes_remove: actforce_pfi_totals,
});
