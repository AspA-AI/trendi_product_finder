from __future__ import annotations

from dataclasses import dataclass, asdict
from math import ceil
from typing import Any


@dataclass(slots=True)
class EconomicsInputs:
    landed_cost: float = 0.0
    packaging_cost: float = 0.0
    shipping_cost: float = 0.0
    other_costs: float = 0.0
    platform_fee_pct: float = 0.0
    ad_spend_pct: float = 0.0
    target_margin_pct: float = 0.0
    selling_price: float | None = None


@dataclass(slots=True)
class EconomicsResult:
    landed_cost: float
    packaging_cost: float
    shipping_cost: float
    other_costs: float
    total_unit_cost: float
    platform_fee_pct: float
    ad_spend_pct: float
    target_margin_pct: float
    tested_selling_price: float | None
    selling_price: float | None
    recommended_price: float | None
    rounded_recommended_price: float | None
    platform_fee_amount: float | None
    ad_spend_amount: float | None
    gross_profit: float | None
    gross_margin_pct: float | None
    break_even_price: float | None
    notes: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def calculate_product_economics(inputs: EconomicsInputs) -> EconomicsResult:
    total_unit_cost = round(
        float(inputs.landed_cost + inputs.packaging_cost + inputs.shipping_cost + inputs.other_costs),
        2,
    )
    fee_rate = max(0.0, inputs.platform_fee_pct) / 100.0
    ad_rate = max(0.0, inputs.ad_spend_pct) / 100.0
    target_margin_rate = max(0.0, inputs.target_margin_pct) / 100.0
    notes: list[str] = []

    break_even_price = None
    if fee_rate + ad_rate < 1.0:
        break_even_price = round(total_unit_cost / (1.0 - fee_rate - ad_rate), 2)
    else:
        notes.append("platform fee and ad spend leave no room for profit")

    selling_price = inputs.selling_price
    tested_selling_price = round(float(selling_price), 2) if selling_price is not None else None
    recommended_price = None
    rounded_recommended_price = None

    if break_even_price is not None and target_margin_rate < 1.0:
        denominator = 1.0 - fee_rate - ad_rate - target_margin_rate
        if denominator > 0:
            recommended_price = round(total_unit_cost / denominator, 2)
            rounded_recommended_price = _round_to_psychological_price(recommended_price)
        else:
            notes.append("target margin is too high for the entered fees")
    else:
        notes.append("unable to compute a target-margin price")

    platform_fee_amount = None
    ad_spend_amount = None
    gross_profit = None
    gross_margin_pct = None

    if selling_price is not None:
        gross_revenue = float(selling_price)
        platform_fee_amount = round(gross_revenue * fee_rate, 2)
        ad_spend_amount = round(gross_revenue * ad_rate, 2)
        gross_profit = round(
            gross_revenue - total_unit_cost - platform_fee_amount - ad_spend_amount,
            2,
        )
        if gross_revenue > 0:
            gross_margin_pct = round((gross_profit / gross_revenue) * 100.0, 2)

    if gross_profit is not None and gross_profit < 0:
        notes.append("this price loses money per unit")
    elif gross_margin_pct is not None and gross_margin_pct < inputs.target_margin_pct:
        notes.append("gross margin is below the target")
    elif gross_margin_pct is not None:
        notes.append("gross margin clears the target")

    return EconomicsResult(
        landed_cost=round(float(inputs.landed_cost), 2),
        packaging_cost=round(float(inputs.packaging_cost), 2),
        shipping_cost=round(float(inputs.shipping_cost), 2),
        other_costs=round(float(inputs.other_costs), 2),
        total_unit_cost=total_unit_cost,
        platform_fee_pct=round(inputs.platform_fee_pct, 2),
        ad_spend_pct=round(inputs.ad_spend_pct, 2),
        target_margin_pct=round(inputs.target_margin_pct, 2),
        tested_selling_price=tested_selling_price,
        selling_price=round(float(selling_price), 2) if selling_price is not None else None,
        recommended_price=recommended_price,
        rounded_recommended_price=rounded_recommended_price,
        platform_fee_amount=platform_fee_amount,
        ad_spend_amount=ad_spend_amount,
        gross_profit=gross_profit,
        gross_margin_pct=gross_margin_pct,
        break_even_price=break_even_price,
        notes=notes,
    )


def _round_to_psychological_price(value: float) -> float:
    whole = int(value)
    if value <= 0:
        return 0.0
    if value - whole < 0.8:
        return round(whole + 0.99, 2)
    return round(float(ceil(value)), 2)
