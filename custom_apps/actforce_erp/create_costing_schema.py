"""Generate the internal Actforce Cost Sheet DocTypes without touching existing schemas."""

import json
from pathlib import Path


ROOT = Path(__file__).parent / "actforce_erp" / "actforce_erp" / "doctype"


def field(name, label, kind="Data", **kwargs):
    return {"fieldname": name, "label": label, "fieldtype": kind, **kwargs}


def write(name, fields, **kwargs):
    slug = name.lower().replace(" ", "_")
    folder = ROOT / slug
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "__init__.py").touch()
    doc = {
        "doctype": "DocType", "name": name, "module": "Actforce ERP",
        "fields": fields, "field_order": [f["fieldname"] for f in fields],
        "engine": "InnoDB", "track_changes": 1, **kwargs,
    }
    (folder / f"{slug}.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")


write("Actforce Cost Operation", [
    field("operation_name", "Operation", reqd=1, in_list_view=1),
    field("basis", "Calculation Basis", "Select", reqd=1, in_list_view=1,
          options="Per Part\nPer Net kg\nPer Gross kg\nPer mm Perimeter\nLaser Formula\nArea per 305 mm\nPer Batch"),
    field("rate", "Rate (INR)", "Currency", reqd=1, in_list_view=1),
    field("multiplier", "Count / Multiplier", "Float", default="1", reqd=1,
          description="For bending enter bends per part; for pipe cutting enter cuts per part. For a batch charge enter the number of batch charges."),
    field("unit_cost", "Cost per Part", "Currency", read_only=1, in_list_view=1),
    field("batch_cost", "Fixed Batch Cost", "Currency", read_only=1),
    field("notes", "Internal Notes", "Small Text"),
], istable=1, editable_grid=1)


write("Actforce Cost Sheet", [
    field("naming_series", "Series", "Select", options="COST-.YYYY.-.#####", default="COST-.YYYY.-.#####", reqd=1, hidden=1),
    field("quotation", "Quotation", "Link", options="Quotation", reqd=1, in_list_view=1, in_standard_filter=1),
    field("quotation_item_row", "Quotation Row ID", read_only=1, reqd=1),
    field("item_code", "Item", "Link", options="Item", read_only=1, in_list_view=1),
    field("part_name", "Part Name", read_only=1, in_list_view=1),
    field("quantity", "Order Quantity", "Float", reqd=1, in_list_view=1),
    field("geometry_section", "Geometry and Weight", "Section Break"),
    field("length_mm", "Blank Length (mm)", "Float"),
    field("width_mm", "Blank Width (mm)", "Float"),
    field("thickness_mm", "Thickness (mm)", "Float"),
    field("perimeter_mm", "Laser Perimeter (mm)", "Float"),
    field("laser_start_points", "Laser Start Points", "Int"),
    field("density_kg_per_mm3", "Density (kg/mm³)", "Float", default="0.000008",
          description="Example workbook uses 0.000008 for SS304. Review for each material."),
    field("scrap_percent", "Blank Allowance (%)", "Percent", default="14",
          description="Example workbook adds 14% to net sheet weight."),
    field("gross_weight_override_kg", "Gross Weight Override (kg)", "Float",
          description="Use for pipe or non-rectangular stock when blank dimensions do not give the correct charged weight."),
    field("net_weight_kg", "Net Weight per Part (kg)", "Float", read_only=1),
    field("gross_weight_kg", "Charged Weight per Part (kg)", "Float", read_only=1),
    field("laser_length_divisor", "Laser Length Divisor", "Float", default="2000",
          description="Example workbook: perimeter × thickness ÷ 2000."),
    field("laser_start_divisor", "Laser Start Divisor", "Float", default="30",
          description="Example workbook: start points × thickness ÷ 30."),
    field("operations_section", "Selected Operations", "Section Break"),
    field("operations", "Operation Costs", "Table", options="Actforce Cost Operation", reqd=1,
          description="Add only required operations. Material is a Per Gross kg row when Actforce supplies it; leave it out for customer-supplied material. Loading and unloading can each be Per Gross kg rows."),
    field("pricing_section", "Internal Price Calculation", "Section Break"),
    field("direct_unit_cost", "Direct Cost per Part", "Currency", read_only=1),
    field("batch_fixed_cost", "Fixed Cost for Batch", "Currency", read_only=1),
    field("overhead_percent", "Overhead (%)", "Percent", default="15",
          description="Example workbook uses 15%; adjust for the job."),
    field("markup_percent", "Profit Markup on Cost (%)", "Percent", default="0",
          description="Markup is added on cost after overhead; enter zero if no markup is needed."),
    field("calculated_unit_rate", "Suggested Quotation Rate per Part", "Currency", read_only=1, in_list_view=1),
    field("calculated_order_total", "Suggested Order Total", "Currency", read_only=1),
    field("internal_notes", "Internal Assumptions", "Text Editor"),
], permissions=[
    {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1, "report": 1},
    {"role": "Sales Manager", "read": 1, "write": 1, "create": 1, "delete": 1, "report": 1},
    {"role": "Sales User", "read": 1, "write": 1, "create": 1, "report": 1},
], autoname="naming_series:", title_field="part_name", search_fields="quotation,item_code,part_name", sort_field="modified", sort_order="DESC", make_attachments_public=0)
