from __future__ import annotations

from dataclasses import dataclass

from .models import MarketListing, MarketSignal, ProductOpportunity, SearchResult
from .ranker import build_market_signal, rank_product_opportunities


@dataclass(slots=True)
class MarketResearchService:
    listing_provider: object
    demand_provider: object

    def analyze_keyword(self, keyword: str) -> tuple[MarketSignal, ProductOpportunity, list[MarketListing]]:
        try:
            search_result: SearchResult = self.listing_provider.search(keyword)
        except Exception as exc:
            search_result = SearchResult(
                source="fallback",
                keyword=keyword,
                listings=[],
                total_count=None,
                notes=[f"listing lookup failed: {exc}"],
            )

        try:
            demand_score, demand_notes = self.demand_provider.demand_score(keyword)
        except Exception as exc:
            demand_score = 50.0
            demand_notes = [f"demand lookup failed: {exc}", "defaulted demand score to 50.0"]

        signal = build_market_signal(
            keyword=keyword,
            listings=search_result.listings,
            demand_score=demand_score,
            total_count=search_result.total_count,
        )
        signal.notes.extend(demand_notes)
        signal.notes.extend(search_result.notes)

        opportunity = rank_product_opportunities([signal])[0]
        opportunity.notes = list(signal.notes)
        return signal, opportunity, search_result.listings

    def analyze_keywords(self, keywords: list[str]) -> list[tuple[MarketSignal, ProductOpportunity, list[MarketListing]]]:
        results: list[tuple[MarketSignal, ProductOpportunity, list[MarketListing]]] = []
        for keyword in keywords:
            results.append(self.analyze_keyword(keyword))
        return results
