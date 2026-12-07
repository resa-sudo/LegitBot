"""Illustrative unit economics; no market data or actual revenue is implied.

Run from the repository root: python scripts/economics.py
Edit model/economics.json, or pass --input path --output path.
Each offer is an ALTERNATIVE standalone business, not additive revenue.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


def number(data: dict, key: str, *, positive: bool = False, fraction: bool = False) -> float:
    value = data[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{key} must be a number")
    value = float(value)
    if not math.isfinite(value) or value < 0 or (positive and value == 0):
        raise ValueError(f"{key} must be finite and {'positive' if positive else 'nonnegative'}")
    if fraction and value > 1:
        raise ValueError(f"{key} must be between 0 and 1")
    return value


def calculate(offer: dict, scenario: dict) -> dict:
    """One period = a purchase for packs/single, one billed month for recurring offers.

    Costs apply to ALL delivered checks, including refunded orders. Processing fees
    apply to gross revenue and are conservatively assumed non-refundable. Retention
    is represented by explicitly supplied lifetime paid periods, never by 1/churn.
    """
    price = number(offer, "price", positive=True)
    included = number(offer, "included_checks", positive=True)
    usage = number(offer, "usage_fraction", fraction=True)
    lifetime = number(offer, "lifetime_paid_periods", positive=True)
    support = number(offer, "support_cost_per_paid_period")
    customers = number(scenario, "monthly_paid_periods") * number(offer, "volume_factor")
    new_share = number(scenario, "new_customer_share", fraction=True)
    refund = number(scenario, "refund_fraction", fraction=True)
    fee = number(scenario, "payment_fee_fraction", fraction=True)
    cost = number(scenario, "cost_per_delivered_check")
    fixed = number(scenario, "monthly_fixed_cost")
    cac = number(scenario, "acquisition_cost_per_new_customer") * number(offer, "cac_factor")
    startup = number(scenario, "startup_cost")
    reserve = number(scenario, "cac_share_of_ltv", fraction=True)
    usage_multiplier = number(scenario, "usage_multiplier")
    checks = min(included, included * usage * usage_multiplier)
    net_revenue = price * (1 - refund)
    variable = price * fee + checks * cost + support
    contribution = net_revenue - variable
    acquisition_per_period = cac * new_share
    after_acquisition = contribution - acquisition_per_period
    ltv = contribution * lifetime
    max_cac = max(0.0, ltv * reserve)
    operating_profit = after_acquisition * customers - fixed
    break_even = math.ceil(fixed / after_acquisition) if after_acquisition > 0 else None
    break_even_without_acquisition = math.ceil(fixed / contribution) if contribution > 0 else None
    return {
        "monthly_paid_periods": customers,
        "cac_per_new_customer": cac,
        "delivered_checks_per_paid_period": checks,
        "gross_revenue_per_period": price,
        "net_revenue_per_period": net_revenue,
        "variable_cost_per_period": variable,
        "contribution_per_period": contribution,
        "contribution_margin": contribution / net_revenue if net_revenue else None,
        "contribution_after_acquisition_per_period": after_acquisition,
        "monthly_gross_revenue": price * customers,
        "monthly_net_revenue": net_revenue * customers,
        "monthly_variable_cost": variable * customers,
        "monthly_acquisition_spend": acquisition_per_period * customers,
        "monthly_fixed_cost": fixed,
        "monthly_operating_profit_before_tax": operating_profit,
        "break_even_paid_periods_including_acquisition": break_even,
        "break_even_paid_periods_without_acquisition": break_even_without_acquisition,
        "contribution_ltv_before_cac": ltv,
        "allowable_cac_by_policy": max_cac,
        "ltv_to_cac": ltv / cac if cac else None,
        "cac_payback_paid_periods": cac / contribution if contribution > 0 else None,
        "startup_payback_months_at_constant_volume": (
            math.ceil(startup / operating_profit) if operating_profit > 0 else None
        ),
        "year_one_cash_after_startup_at_constant_volume": operating_profit * 12 - startup,
        "profitable_at_assumed_volume": operating_profit > 0,
        "cac_within_policy": cac <= max_cac,
    }


def run(model: dict) -> dict:
    if not isinstance(model, dict):
        raise ValueError("Model must be a JSON object")
    if model.get("schema_version") != 1:
        raise ValueError("Unsupported schema_version")
    for collection in ("offers", "scenarios"):
        values = model.get(collection)
        if not isinstance(values, dict) or not values:
            raise ValueError(f"{collection} must be a nonempty object")
        if any(not isinstance(value, dict) for value in values.values()):
            raise ValueError(f"Each {collection} entry must be an object")
    return {
        "notice": "MODEL ASSUMPTIONS ONLY. No actual customers, revenue or validated prices.",
        "currency": model["currency"],
        "scenarios": {
            name: {offer_name: calculate(offer, scenario) for offer_name, offer in model["offers"].items()}
            for name, scenario in model["scenarios"].items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path(__file__).resolve().parents[1] / "model" / "economics.json")
    parser.add_argument("--output", type=Path, help="Optional JSON result; stdout otherwise")
    args = parser.parse_args()
    try:
        result = run(json.loads(args.input.read_text(encoding="utf-8")))
        rendered = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"Invalid model: {error}\n")
    if args.output:
        try:
            args.output.write_text(rendered, encoding="utf-8")
        except OSError as error:
            parser.exit(2, f"Cannot write result: {error}\n")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
