import unittest
from decimal import Decimal

from actforce_erp.costing import calculate


class CostingTest(unittest.TestCase):
    def test_spreadsheet_laser_is_per_part_before_order_total(self):
        inputs = {
            "quantity": 2, "length_mm": 225, "width_mm": 225,
            "thickness_mm": 2, "perimeter_mm": 795, "laser_start_points": 4,
            "density_kg_per_mm3": 0.000008, "scrap_percent": 14,
            "laser_length_divisor": 2000, "laser_start_divisor": 30,
            "overhead_percent": 15,
        }
        operations = [
            {"operation_name": "Laser", "basis": "Laser Formula", "rate": 90, "multiplier": 1},
            {"operation_name": "Material", "basis": "Per Gross kg", "rate": 300, "multiplier": 1},
            {"operation_name": "Labour", "basis": "Per Gross kg", "rate": 200, "multiplier": 1},
            {"operation_name": "Tapping", "basis": "Area per 305 mm", "rate": 180, "multiplier": 1},
        ]
        result = calculate(inputs, operations)
        self.assertEqual(result["operations"][0]["unit_cost"], Decimal("95.55"))
        self.assertEqual(result["net_weight_kg"], Decimal("0.8100000000"))
        self.assertEqual(result["calculated_order_total"], result["calculated_unit_rate"] * 2)

    def test_processing_only_and_batch_charge_change_unit_price_with_quantity(self):
        inputs = {"quantity": 10, "gross_weight_override_kg": 2, "overhead_percent": 10}
        operations = [
            {"operation_name": "Pipe cutting", "basis": "Per Part", "rate": 20, "multiplier": 2},
            {"operation_name": "Loading", "basis": "Per Gross kg", "rate": 2, "multiplier": 1},
            {"operation_name": "Unloading", "basis": "Per Gross kg", "rate": 2, "multiplier": 1},
            {"operation_name": "Handling", "basis": "Per Batch", "rate": 10, "multiplier": 1},
        ]
        ten = calculate(inputs, operations)
        hundred = calculate({**inputs, "quantity": 100}, operations)
        self.assertEqual(ten["direct_unit_cost"], Decimal("48.00"))
        self.assertEqual(ten["batch_fixed_cost"], Decimal("10.00"))
        self.assertEqual(ten["calculated_unit_rate"], Decimal("53.90"))
        self.assertEqual(hundred["calculated_unit_rate"], Decimal("52.91"))

    def test_missing_weight_rejected_for_per_kg_operation(self):
        with self.assertRaisesRegex(ValueError, "Charged weight"):
            calculate({"quantity": 1}, [
                {"operation_name": "Loading", "basis": "Per Gross kg", "rate": 5, "multiplier": 1}
            ])


if __name__ == "__main__":
    unittest.main()
