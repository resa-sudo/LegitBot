"""Financial identities and unprofitable boundaries; no external data."""
import copy
import json
from pathlib import Path
import unittest

from scripts.economics import calculate, run


class EconomicsTests(unittest.TestCase):
    def setUp(self):
        self.model = json.loads((Path(__file__).resolve().parents[1] / "model/economics.json").read_text())
        self.offer = self.model["offers"]["single"]
        self.scenario = self.model["scenarios"]["base"]

    def test_base_single_financial_identity(self):
        actual = calculate(self.offer, self.scenario)
        self.assertAlmostEqual(actual["net_revenue_per_period"], 465.5)
        self.assertAlmostEqual(actual["variable_cost_per_period"], 262.15)
        self.assertAlmostEqual(actual["contribution_per_period"], 203.35)
        self.assertAlmostEqual(actual["monthly_operating_profit_before_tax"], -26598)
        self.assertEqual(actual["break_even_paid_periods_including_acquisition"], 1059)
        self.assertAlmostEqual(actual["contribution_ltv_before_cac"], 406.7)
        self.assertFalse(actual["cac_within_policy"])

    def test_no_fake_break_even_when_each_sale_loses_money(self):
        scenario = dict(self.scenario, cost_per_delivered_check=1000)
        actual = calculate(self.offer, scenario)
        self.assertLess(actual["contribution_per_period"], 0)
        self.assertIsNone(actual["break_even_paid_periods_including_acquisition"])
        self.assertIsNone(actual["startup_payback_months_at_constant_volume"])
        self.assertEqual(actual["allowable_cac_by_policy"], 0)

    def test_refunds_do_not_erase_delivery_cost(self):
        actual = calculate(self.offer, dict(self.scenario, refund_fraction=1))
        self.assertEqual(actual["net_revenue_per_period"], 0)
        self.assertGreater(actual["variable_cost_per_period"], 0)
        self.assertIsNone(actual["contribution_margin"])

    def test_usage_is_capped_at_included_checks(self):
        actual = calculate(self.offer, dict(self.scenario, usage_multiplier=100))
        self.assertEqual(actual["delivered_checks_per_paid_period"], 1)

    def test_zero_volume_and_zero_cac_are_defined(self):
        actual = calculate(self.offer, dict(self.scenario, monthly_paid_periods=0, acquisition_cost_per_new_customer=0))
        self.assertEqual(actual["monthly_operating_profit_before_tax"], -30000)
        self.assertIsNone(actual["ltv_to_cac"])

    def test_invalid_assumptions_fail_instead_of_silent_results(self):
        for value in [-1, float("nan"), float("inf"), True, "490"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                calculate(dict(self.offer, price=value), self.scenario)
        with self.assertRaises(ValueError):
            calculate(self.offer, dict(self.scenario, refund_fraction=1.1))

    def test_all_twelve_models_are_serializable_and_inputs_unchanged(self):
        before = copy.deepcopy(self.model)
        result = run(self.model)
        self.assertEqual(sum(len(x) for x in result["scenarios"].values()), 12)
        json.dumps(result, allow_nan=False)
        self.assertEqual(self.model, before)

    def test_bad_model_structure_is_rejected(self):
        for model in [[], {}, dict(self.model, offers=[]), dict(self.model, scenarios={}),
                      dict(self.model, offers={"single": []})]:
            with self.subTest(model=model), self.assertRaises(ValueError):
                run(model)
