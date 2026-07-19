from __future__ import annotations

from statistics import mean, median

from .models import MarketListing, MarketSignal, ProductOpportunity


def _competition_score(listing_count: int) -> float:
    if listing_count <= 0:
        return 0.0
    # Log-style scaling keeps huge categories from dominating the score.
    score = min(100.0, (listing_count ** 0.5) * 7.5)
    return round(score, 2)


def _price_summary(listings: list[MarketListing]) -> tuple[float | None, float | None]:
    prices = [listing.price for listing in listings if isinstance(listing.price, (int, float))]
    if not prices:
        return None, None
    return round(mean(prices), 2), round(median(prices), 2)


def _rating_summary(listings: list[MarketListing]) -> tuple[float | None, int | None, int | None]:
    ratings = [listing.rating for listing in listings if isinstance(listing.rating, (int, float))]
    review_counts = [listing.review_count for listing in listings if isinstance(listing.review_count, int)]
    if not ratings and not review_counts:
        return None, None, None
    avg_rating = round(mean(ratings), 2) if ratings else None
    total_reviews = sum(review_counts) if review_counts else None
    rated_listing_count = len(ratings) if ratings else None
    return avg_rating, total_reviews, rated_listing_count


def build_market_signal(
    keyword: str,
    listings: list[MarketListing],
    demand_score: float,
    total_count: int | None = None,
) -> MarketSignal:
    avg_price, med_price = _price_summary(listings)
    avg_rating, review_count, rated_listing_count = _rating_summary(listings)
    competition_basis = total_count if total_count is not None else len(listings)
    return MarketSignal(
        keyword=keyword,
        demand_score=round(float(demand_score), 2),
        competition_score=_competition_score(competition_basis),
        listing_count=len(listings),
        total_count=total_count,
        avg_price=avg_price,
        median_price=med_price,
        avg_rating=avg_rating,
        review_count=review_count,
        rated_listing_count=rated_listing_count,
    )


def rank_product_opportunities(signals: list[MarketSignal]) -> list[ProductOpportunity]:
    opportunities: list[ProductOpportunity] = []
    for signal in signals:
        # Higher demand and lower competition should rise to the top.
        opportunity = max(0.0, (signal.demand_score * 0.75) + ((100.0 - signal.competition_score) * 0.25))
        opportunities.append(
            ProductOpportunity(
                keyword=signal.keyword,
                demand_score=signal.demand_score,
                competition_score=signal.competition_score,
                opportunity_score=round(opportunity, 2),
                listing_count=signal.listing_count,
                total_count=signal.total_count,
                avg_price=signal.avg_price,
                median_price=signal.median_price,
                avg_rating=signal.avg_rating,
                review_count=signal.review_count,
                rated_listing_count=signal.rated_listing_count,
                notes=list(signal.notes),
            )
        )
    opportunities.sort(key=lambda item: item.opportunity_score, reverse=True)
    return opportunities
