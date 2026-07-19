from __future__ import annotations

from ..models import MarketListing, SearchResult


class DemoListingProvider:
    def search(self, keyword: str) -> SearchResult:
        sample = {
            "minimalist wallet": [
                ("Slim Leather Wallet", 24.99),
                ("RFID Wallet", 29.99),
                ("Minimal Card Holder", 18.5),
                ("Front Pocket Wallet", 27.0),
            ],
            "phone stand": [
                ("Adjustable Desk Phone Stand", 14.99),
                ("Magnetic Phone Dock", 19.99),
                ("Foldable Aluminum Stand", 16.5),
            ],
        }
        rows = sample.get(keyword.lower(), [(f"{keyword.title()} Product", 19.99)])
        listings = [
            MarketListing(
                source="demo",
                title=title,
                price=price,
                currency="USD",
                url=None,
                image_url=None,
                rating=None,
                review_count=None,
                raw={},
            )
            for title, price in rows
        ]
        return SearchResult(
            source="demo",
            keyword=keyword,
            listings=listings,
            total_count=len(listings),
            notes=["demo mode uses fixed listing data"],
        )


class DemoDemandProvider:
    def demand_score(self, keyword: str) -> tuple[float, list[str]]:
        score_map = {
            "minimalist wallet": 72.0,
            "phone stand": 61.0,
        }
        score = score_map.get(keyword.lower(), 50.0)
        return score, ["demo mode uses fixed demand scores"]
