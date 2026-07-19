import unittest

from trendi_product_finder.models import MarketListing
from trendi_product_finder.ranker import build_market_signal, rank_product_opportunities


class RankerTests(unittest.TestCase):
    def test_rank_product_opportunities_prefers_high_demand_low_competition(self) -> None:
        low_comp = build_market_signal(
            "wallet",
            [MarketListing(source="demo", title="A", price=10.0, rating=4.5, review_count=10)],
            demand_score=90.0,
        )
        high_comp = build_market_signal(
            "saturated",
            [MarketListing(source="demo", title=str(i), price=10.0, rating=3.9, review_count=2) for i in range(100)],
            demand_score=60.0,
        )

        ranked = rank_product_opportunities([high_comp, low_comp])
        self.assertEqual(ranked[0].keyword, "wallet")
        self.assertGreater(ranked[0].opportunity_score, ranked[1].opportunity_score)

    def test_build_market_signal_aggregates_prices_ratings_and_reviews(self) -> None:
        signal = build_market_signal(
            "ceramic",
            [
                MarketListing(source="demo", title="A", price=10.0, rating=4.0, review_count=12),
                MarketListing(source="demo", title="B", price=30.0, rating=5.0, review_count=8),
            ],
            demand_score=50.0,
            total_count=25,
        )

        self.assertEqual(signal.listing_count, 2)
        self.assertEqual(signal.total_count, 25)
        self.assertEqual(signal.avg_price, 20.0)
        self.assertEqual(signal.median_price, 20.0)
        self.assertEqual(signal.avg_rating, 4.5)
        self.assertEqual(signal.review_count, 20)
        self.assertEqual(signal.rated_listing_count, 2)


if __name__ == "__main__":
    unittest.main()
