from dataclasses import replace
from pathlib import Path
import unittest

from launch_model import Channel, Option, Scenario, benchmark_snapshot, evaluate, load_config


class LaunchModelTests(unittest.TestCase):
    def setUp(self):
        self.channel = Channel("Search", 100, 10, 1, 1, 1)
        self.option = Option("Example", 6, 100, 100, 1, 20, 1, 0.20, 0.25, 0.02, 10, 100, (self.channel,))
        self.base = Scenario("Base", 1, 1, 0)

    def test_reconciles_refunds_receipts_and_direct_costs(self):
        r = evaluate(self.option, self.base, 0.20)
        self.assertEqual((r.leads, r.applications, r.qualified, r.booked, r.retained), (10, 10, 10, 10, 8))
        self.assertEqual((r.gross_tuition, r.refunds, r.net_tuition), (1000, 200, 800))
        self.assertEqual((r.partner_cost, r.processing_cost, r.delivery_cost), (200, 20, 80))
        self.assertEqual(r.contribution, 300)
        self.assertAlmostEqual(r.margin, 300/800)
        self.assertEqual(r.break_even_bookings, 4)
        self.assertEqual(r.hurdle_bookings, 6)
        self.assertEqual(r.gate, "Pass")

    def test_cap_applies_before_refunds_without_cutting_acquisition(self):
        r = evaluate(replace(self.option, capacity=6), self.base, 0.20)
        self.assertEqual((r.uncapped_bookings, r.booked, r.acquisition_cost), (10, 6, 100))
        self.assertAlmostEqual(r.retained, 4.8)
        self.assertEqual(r.gate, "Pass")

    def test_no_enrolments_preserves_costs_and_holds_launch(self):
        r = evaluate(self.option, replace(self.base, pay_multiplier=0), 0.20)
        self.assertEqual(r.contribution, -200)
        self.assertIsNone(r.margin)
        self.assertIsNone(r.acquisition_per_retained)
        self.assertEqual(r.gate, "Hold")

    def test_price_increase_reduces_demand_when_elasticity_is_positive(self):
        low = evaluate(self.option, self.base, 0.20)
        high = evaluate(replace(self.option, price=200), self.base, 0.20)
        self.assertEqual(high.booked, low.booked / 2)

    def test_invalid_input_raises_clear_errors(self):
        for operation in (
            lambda: replace(self.channel, cost_per_lead=0),
            lambda: replace(self.option, capacity=0),
            lambda: replace(self.option, refund_rate=float("inf")),
            lambda: evaluate(self.option, replace(self.base, refund_change=-0.5), 0.20),
        ):
            with self.assertRaises(ValueError):
                operation()

    def test_unviable_unit_contribution_has_no_break_even(self):
        r = evaluate(replace(self.option, delivery_per_retained=100), self.base, 0.20)
        self.assertIsNone(r.break_even_bookings)
        self.assertIsNone(r.hurdle_bookings)

    def test_documented_cases_are_reproducible(self):
        root = Path(__file__).resolve().parents[1]
        data, options, cases = load_config(root / "data/assumptions.json")
        results = {(o.name, c.name): evaluate(o, c, data["target_margin"]) for o in options for c in cases}
        self.assertEqual(results[("Operations pilot", "Base")].gate, "Pass")
        self.assertEqual(results[("Operations pilot", "Downside")].gate, "Hold")
        self.assertEqual(results[("Leadership certificate", "Base")].gate, "Hold")
        benchmark = benchmark_snapshot(root / "data/benchmark.csv")
        self.assertEqual(benchmark["observations"], 8)
        self.assertEqual(benchmark["inr_observations"], 6)


if __name__ == "__main__":
    unittest.main()
