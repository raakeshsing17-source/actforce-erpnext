frappe.ui.form.on("Actforce Drawing", {
    setup(frm) {
        frm.set_query("enquiry_part", () => ({ filters: { parent: frm.doc.enquiry || "" } }));
    },
    refresh(frm) {
        if (frm.is_new()) return;
        frm.add_custom_button(__("Enquiry"), () =>
            frappe.set_route("Form", "Actforce Enquiry", frm.doc.enquiry));
        if (!frm.doc.file_url) {
            frm.set_intro(__("Save the drawing record, then attach a private original file. Add more private files through Attachments."), "blue");
        }
    },
});
