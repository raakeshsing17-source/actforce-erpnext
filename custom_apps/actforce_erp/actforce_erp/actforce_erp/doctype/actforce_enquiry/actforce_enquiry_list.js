frappe.listview_settings["Actforce Enquiry"] = {
    add_fields: ["status", "next_follow_up", "customer", "priority"],
    get_indicator(doc) {
        const colour = doc.status === "Won" ? "green" :
            doc.status === "Lost" ? "red" :
            doc.next_follow_up && doc.next_follow_up < frappe.datetime.get_today() ? "orange" : "blue";
        return [__(doc.status), colour, `status,=,${doc.status}`];
    },
    onload(listview) {
        listview.page.add_inner_button(__("Search Enquiries & Drawings"), () =>
            frappe.set_route("query-report", "Actforce Enquiry Search"));
    },
};
