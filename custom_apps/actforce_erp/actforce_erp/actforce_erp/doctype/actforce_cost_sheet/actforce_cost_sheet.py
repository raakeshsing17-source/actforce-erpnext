import frappe
from frappe.model.document import Document

from actforce_erp.costing import calculate


class ActforceCostSheet(Document):
    def validate(self):
        quotation = frappe.get_doc("Quotation", self.quotation)
        quotation.check_permission("write")
        if quotation.docstatus != 0:
            frappe.throw("Cost sheets for submitted quotations are frozen. Amend the quotation to recost it.")
        if not quotation.actforce_enquiry:
            frappe.throw("Use an Actforce enquiry quotation for this cost sheet")
        item = next((row for row in quotation.items if row.name == self.quotation_item_row), None)
        if not item:
            frappe.throw("Choose a quotation item row belonging to this draft quotation")
        self.item_code = item.item_code
        self.part_name = item.item_name or item.item_code
        if not self.quantity or self.quantity <= 0:
            frappe.throw("Enter a positive order quantity")
        try:
            result = calculate(self.as_dict(), [row.as_dict() for row in self.operations])
        except ValueError as error:
            frappe.throw(str(error))
        for row, values in zip(self.operations, result["operations"]):
            row.unit_cost = float(values["unit_cost"])
            row.batch_cost = float(values["batch_cost"])
        for key in ("net_weight_kg", "gross_weight_kg", "direct_unit_cost", "batch_fixed_cost",
                    "calculated_unit_rate", "calculated_order_total"):
            setattr(self, key, float(result[key]))

    def on_trash(self):
        if frappe.db.exists("Quotation Item", {"actforce_cost_sheet": self.name}):
            frappe.throw("Remove this cost sheet from the quotation row before deleting it")


@frappe.whitelist()
def apply_suggested_rate(cost_sheet):
    sheet = frappe.get_doc("Actforce Cost Sheet", cost_sheet)
    sheet.check_permission("read")
    quote = frappe.get_doc("Quotation", sheet.quotation)
    quote.check_permission("write")
    if quote.docstatus != 0:
        frappe.throw("Only a draft quotation can receive a costed rate")
    row = next((item for item in quote.items if item.name == sheet.quotation_item_row), None)
    if not row or abs(float(row.qty) - float(sheet.quantity)) > 0.000001:
        frappe.throw("Quotation item or quantity changed; prepare a matching cost sheet first")
    row.actforce_cost_sheet = sheet.name
    row.rate = sheet.calculated_unit_rate
    quote.save()
    return {"quotation": quote.name, "item": row.item_code, "rate": row.rate}
