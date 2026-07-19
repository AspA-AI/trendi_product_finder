from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class MarketListing:
    source: str
    title: str
    price: float | None = None
    currency: str | None = None
    url: str | None = None
    image_url: str | None = None
    rating: float | None = None
    review_count: int | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class SearchResult:
    source: str
    keyword: str
    listings: list[MarketListing]
    total_count: int | None = None
    notes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class MarketSignal:
    keyword: str
    demand_score: float
    competition_score: float
    listing_count: int
    total_count: int | None = None
    avg_price: float | None = None
    median_price: float | None = None
    avg_rating: float | None = None
    review_count: int | None = None
    rated_listing_count: int | None = None
    notes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ProductOpportunity:
    keyword: str
    demand_score: float
    competition_score: float
    opportunity_score: float
    listing_count: int
    total_count: int | None = None
    avg_price: float | None = None
    median_price: float | None = None
    avg_rating: float | None = None
    review_count: int | None = None
    rated_listing_count: int | None = None
    notes: list[str] = field(default_factory=list)
