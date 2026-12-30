"""Internal per-part and per-batch costing; never used by customer print formats."""

from decimal import Decimal, ROUND_HALF_UP


CENT = Decimal("0.01")
BASES = {
    "Per Part", "Per Net kg", "Per Gross kg", "Per mm Perimeter",
    "Laser Formula", "Area per 305 mm", "Per Batch",
}


def number(value):
    return Decimal(str(value if value is not None else 0))


def money(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def positive(value, label):
    value = number(value)
    if value <= 0:
        raise ValueError(f"{label} must be greater than zero")
    return value


def nonnegative(value, label):
    value = number(value)
    if value < 0:
        raise ValueError(f"{label} cannot be negative")
    return value


def calculate(inputs, operations):
    """Return a transparent costing snapshot using input dictionaries.

    Each operation is either charged per part or once for the batch. The final
    unit rate includes the batch charge divided by order quantity.
    """
    qty = positive(inputs.get("quantity"), "Order quantity")
    length = nonnegative(inputs.get("length_mm"), "Blank length")
    width = nonnegative(inputs.get("width_mm"), "Blank width")
    thickness = nonnegative(inputs.get("thickness_mm"), "Thickness")
    perimeter = nonnegative(inputs.get("perimeter_mm"), "Laser perimeter")
    starts = nonnegative(inputs.get("laser_start_points"), "Laser start points")
    density = nonnegative(inputs.get("density_kg_per_mm3"), "Density")
    allowance = nonnegative(inputs.get("scrap_percent"), "Blank allowance")
    override = nonnegative(inputs.get("gross_weight_override_kg"), "Gross weight override")
    overhead = nonnegative(inputs.get("overhead_percent"), "Overhead")
    markup = nonnegative(inputs.get("markup_percent"), "Profit markup")

    net = length * width * thickness * density if length and width and thickness else Decimal(0)
    gross = override or net * (Decimal(1) + allowance / 100)
    per_part = Decimal(0)
    per_batch = Decimal(0)
    rows = []
    if not operations:
        raise ValueError("Add at least one required operation")

    for index, operation in enumerate(operations, 1):
        basis = operation.get("basis")
        if basis not in BASES:
            raise ValueError(f"Operation {index} has an unknown calculation basis")
        label = operation.get("operation_name") or f"Operation {index}"
        rate = nonnegative(operation.get("rate"), f"{label} rate")
        multiplier = positive(operation.get("multiplier", 1), f"{label} multiplier")
        unit = batch = Decimal(0)
        if basis == "Per Part":
            unit = rate * multiplier
        elif basis == "Per Net kg":
            unit = positive(net, "Net weight") * rate * multiplier
        elif basis == "Per Gross kg":
            unit = positive(gross, "Charged weight") * rate * multiplier
        elif basis == "Per mm Perimeter":
            unit = positive(perimeter, "Laser perimeter") * rate * multiplier
        elif basis == "Laser Formula":
            divisor1 = positive(inputs.get("laser_length_divisor"), "Laser length divisor")
            divisor2 = positive(inputs.get("laser_start_divisor"), "Laser start divisor")
            unit = ((positive(perimeter, "Laser perimeter") * positive(thickness, "Thickness") / divisor1)
                    + (starts * thickness / divisor2)) * rate * multiplier
        elif basis == "Area per 305 mm":
            unit = (positive(length, "Blank length") / 305) * (positive(width, "Blank width") / 305) * rate * multiplier
        elif basis == "Per Batch":
            batch = rate * multiplier
        unit, batch = money(unit), money(batch)
        per_part += unit
        per_batch += batch
        rows.append({"unit_cost": unit, "batch_cost": batch})

    unit_rate = money((per_part + per_batch / qty) * (1 + overhead / 100) * (1 + markup / 100))
    return {
        "net_weight_kg": net, "gross_weight_kg": gross,
        "direct_unit_cost": per_part, "batch_fixed_cost": per_batch,
        "calculated_unit_rate": unit_rate,
        "calculated_order_total": money(unit_rate * qty), "operations": rows,
    }
