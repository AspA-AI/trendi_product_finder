from __future__ import annotations

from dataclasses import dataclass, asdict
from math import log10
from typing import Any

from .demand_capture import DemandSnapshot
from .economics import EconomicsResult
from .models import ProductOpportunity


@dataclass(slots=True)
class LaunchDecision:
    score: float
    verdict: str
    summary: str
    reasons: list[str]
    risks: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_launch(
    demand: DemandSnapshot | None,
    opportunity: ProductOpportunity | None,
    economics: EconomicsResult | None,
) -> LaunchDecision:
    score = 0.0
    reasons: list[str] = []
    risks: list[str] = []

    if demand is not None:
        demand_score, demand_reasons, demand_risks = _score_demand(demand)
        score += demand_score
        reasons.extend(demand_reasons)
        risks.extend(demand_risks)

    if opportunity is not None:
        market_score = min(30.0, max(0.0, opportunity.opportunity_score * 0.3))
        score += market_score
        reasons.append(f"market opportunity score {opportunity.opportunity_score:.2f}")
        if opportunity.competition_score > 75:
            risks.append("market competition is high")

    if economics is not None:
        economics_score, economics_reasons, economics_risks = _score_economics(economics)
        score += economics_score
        reasons.extend(economics_reasons)
        risks.extend(economics_risks)
        if economics.gross_profit is not None and economics.gross_profit < 0:
            score -= 18.0
            risks.append("current test price does not break even")
        elif economics.gross_margin_pct is not None and economics.target_margin_pct and economics.gross_margin_pct < economics.target_margin_pct:
            score -= 8.0
            risks.append("current margin is below target")

    score = round(max(0.0, min(100.0, score)), 2)
    if economics is not None and economics.gross_profit is not None and economics.gross_profit < 0:
        verdict = "Not viable at the tested price"
    elif score >= 75:
        verdict = "Worth testing"
    elif score >= 50:
        verdict = "Promising, but verify more data"
    else:
        verdict = "Needs more proof"

    summary = "Combined demand, market, and economics view."
    return LaunchDecision(score=score, verdict=verdict, summary=summary, reasons=_dedupe(reasons), risks=_dedupe(risks))


def _score_demand(demand: DemandSnapshot) -> tuple[float, list[str], list[str]]:
    score = 0.0
    reasons: list[str] = []
    risks: list[str] = []

    if demand.volume is not None:
        volume_score = min(25.0, max(0.0, log10(demand.volume + 1) * 8.0))
        score += volume_score
        reasons.append(f"search volume {demand.volume:,}")
    if demand.global_volume is not None:
        score += min(10.0, max(0.0, log10(demand.global_volume + 1) * 2.5))
        reasons.append(f"global volume {demand.global_volume:,}")
    if demand.keyword_difficulty is not None:
        if demand.keyword_difficulty <= 35:
            score += 8.0
            reasons.append("keyword difficulty is manageable")
        elif demand.keyword_difficulty >= 70:
            risks.append("keyword difficulty is high")
    if demand.intent and demand.intent.lower() == "commercial":
        score += 6.0
        reasons.append("commercial intent")
    if demand.cpc is not None and demand.cpc >= 1.0:
        score += 3.0
        reasons.append(f"cpc ${demand.cpc:.2f} suggests monetized intent")
    if demand.competitive_density is not None and demand.competitive_density <= 0.2:
        score += 4.0
        reasons.append("paid search competition is relatively low")
    if demand.interest_change_vs_previous_week is not None and demand.interest_change_vs_previous_week > 0:
        score += min(6.0, demand.interest_change_vs_previous_week / 10.0)
        reasons.append("interest is trending up")

    score = min(40.0, score)
    return score, reasons, risks


def _score_economics(economics: EconomicsResult) -> tuple[float, list[str], list[str]]:
    score = 0.0
    reasons: list[str] = []
    risks: list[str] = []

    if economics.gross_profit is not None:
        if economics.gross_profit > 0:
            score += min(20.0, economics.gross_profit * 2.0)
            reasons.append(f"positive gross profit ${economics.gross_profit:.2f}")
        else:
            risks.append("unit economics are negative")
            score -= 10.0
    if economics.gross_margin_pct is not None:
        if economics.gross_margin_pct >= 40:
            score += 15.0
            reasons.append("gross margin is strong")
        elif economics.gross_margin_pct >= 20:
            score += 8.0
            reasons.append("gross margin is workable")
        else:
            risks.append("gross margin is thin")
            score -= 5.0
    if economics.target_margin_pct and economics.gross_margin_pct is not None:
        if economics.gross_margin_pct >= economics.target_margin_pct:
            score += 5.0
        else:
            risks.append("gross margin misses target")
            score -= 5.0
    score = max(0.0, min(30.0, score))
    return score, reasons, risks


def _dedupe(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        key = value.strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        result.append(value)
    return result
