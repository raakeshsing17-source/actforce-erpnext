frappe.ui.form.on("Customer", {
    refresh(frm) {
        if (frm.is_new()) return;
        frm.add_custom_button(__("Verify GSTIN and Fill Registered Address"), () =>
            verify_customer_gstin(frm), __("GST"));
    },

    gstin(frm) {
        if (frm.is_new() || !frm.doc.gstin || frm.doc.gstin.length !== 15) return;
        if (frm._actforce_last_checked_gstin === frm.doc.gstin) return;
        verify_customer_gstin(frm);
    },
});

async function verify_customer_gstin(frm) {
    const gstin = (frm.doc.gstin || "").trim().toUpperCase();
    if (!gstin) {
        frappe.msgprint(__("Enter the customer GSTIN first."));
        return;
    }
    if (gstin.length !== 15) {
        frappe.msgprint(__("Enter a 15-character GSTIN."));
        return;
    }
    if (frm.is_new()) {
        frappe.msgprint(__("Save this Customer, then verify the GSTIN and create its registered address. GST autofill is also available in New Customer quick entry when the API account is connected."));
        return;
    }

    const { message: result } = await frappe.call({
        method: "actforce_erp.customer_gstin.lookup_customer_gstin",
        args: { customer: frm.doc.name, gstin },
        freeze: true,
        freeze_message: __("Checking GST registration"),
    });

    if (result.setup_required) {
        frappe.msgprint({
            title: __("GST lookup account needed"),
            message: __(
                "Connect the India Compliance Account, then turn off Sandbox Mode in GST Settings. Until then, you can check the GSTIN on the official GST portal. The address will not be marked verified or filled automatically without a live lookup."
            ) + `<br><br><a href="${result.account_route}">${__("Open India Compliance Account")}</a>`
                + ` · <a href="${result.settings_route}">${__("GST Settings")}</a>`
                + ` · <a href="${result.portal_url}" target="_blank" rel="noopener noreferrer">${__("Official GST search")}</a>`,
            indicator: "orange",
        });
        return;
    }

    frm._actforce_last_checked_gstin = gstin;
    const address = result.address || {};
    const active = result.status === "Active";
    const dialog = new frappe.ui.Dialog({
        title: __("GST registration result"),
        fields: [
            { fieldname: "gstin", label: __("GSTIN"), fieldtype: "Data", read_only: 1, default: result.gstin },
            { fieldname: "status", label: __("Status"), fieldtype: "Data", read_only: 1, default: result.status },
            { fieldname: "legal_name", label: __("Registered Legal Name"), fieldtype: "Data", read_only: 1, default: result.legal_name },
            { fieldname: "trade_name", label: __("Trade Name"), fieldtype: "Data", read_only: 1, default: result.trade_name },
            { fieldname: "address_line1", label: __("Registered Address"), fieldtype: "Data", read_only: 1, default: address.address_line1 },
            { fieldname: "address_line2", label: __("Address Line 2"), fieldtype: "Data", read_only: 1, default: address.address_line2 },
            { fieldname: "city", label: __("City"), fieldtype: "Data", read_only: 1, default: address.city },
            { fieldname: "state", label: __("State"), fieldtype: "Data", read_only: 1, default: address.state },
            { fieldname: "pincode", label: __("PIN Code"), fieldtype: "Data", read_only: 1, default: address.pincode },
            { fieldname: "checked_at", label: __("Checked At"), fieldtype: "Data", read_only: 1, default: result.checked_at },
        ],
        primary_action_label: __("Use Registered Address"),
        async primary_action() {
            if (frm.is_dirty()) await frm.save();
            await frappe.call({
                method: "actforce_erp.customer_gstin.apply_customer_gst_address",
                args: { customer: frm.doc.name, gstin },
                freeze: true,
            });
            dialog.hide();
            await frm.reload_doc();
            frappe.show_alert({ message: __("Registered GST address saved as the primary billing address"), indicator: "green" });
        },
    });
    dialog.show();
    if (!active || !address.address_line1 || !address.city) {
        dialog.disable_primary_action();
        frappe.msgprint({
            message: __("This GST registration is not active or has no complete registered address. No customer details were changed."),
            indicator: "orange",
        });
    }
}
