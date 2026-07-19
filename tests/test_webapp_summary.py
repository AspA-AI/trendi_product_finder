import unittest
from types import SimpleNamespace

from trendi_product_finder.webapp import (
    _build_comparison_summary,
    _build_market_guidance_summary,
    _build_market_summary,
    _build_recommendation_summary,
)


class WebappSummaryTests(unittest.TestCase):
    def test_build_comparison_summary_extracts_price_gap_and_best_provider(self) -> None:
        comparison = [
            {
                "provider": "google",
                "country": "AT",
                "signal": {
                    "listing_count": 40,
                    "competition_score": 98.0,
                    "avg_price": 42.0,
                    "median_price": 44.0,
                    "avg_rating": 4.5,
                    "review_count": 120,
                },
                "opportunity": {"opportunity_score": 38.0},
                "top_listings": [{"title": "Google Item", "price": 44.0}],
            },
            {
                "provider": "amazon",
                "country": "AT",
                "signal": {
                    "listing_count": 12,
                    "competition_score": 36.0,
                    "avg_price": 28.0,
                    "median_price": 30.0,
                    "avg_rating": 4.8,
                    "review_count": 80,
                },
                "opportunity": {"opportunity_score": 66.0},
                "top_listings": [{"title": "Amazon Item", "price": 30.0}],
            },
        ]

        summary = _build_comparison_summary(comparison)

        self.assertEqual(summary["provider_count"], 2)
        self.assertEqual(summary["cheapest_provider"], "amazon")
        self.assertEqual(summary["most_expensive_provider"], "google")
        self.assertEqual(summary["price_gap"], 14.0)
        self.assertEqual(summary["price_gap_pct"], 46.67)
        self.assertEqual(summary["best_opportunity_provider"], "amazon")
        self.assertEqual(summary["highest_review_provider"], "google")
        self.assertEqual(summary["best_place_to_buy"], "amazon")
        self.assertEqual(summary["best_place_to_sell"], "amazon")
        self.assertEqual(summary["cheapest_listing_title"], "Amazon Item")

    def test_build_market_summary_uses_best_market_signal(self) -> None:
        best_market = {
            "provider": "amazon",
            "country": "AT",
            "signal": {
                "listing_count": 12,
                "total_count": 30,
                "competition_score": 36.0,
                "demand_score": 50.0,
                "avg_price": 28.0,
                "median_price": 30.0,
                "avg_rating": 4.8,
                "review_count": 80,
                "rated_listing_count": 12,
            },
            "opportunity": {"opportunity_score": 66.0},
        }

        summary = _build_market_summary(best_market, [best_market])

        self.assertEqual(summary["provider"], "amazon")
        self.assertEqual(summary["provider_count"], 1)
        self.assertEqual(summary["median_price"], 30.0)
        self.assertEqual(summary["avg_rating"], 4.8)
        self.assertEqual(summary["review_count"], 80)

    def test_build_market_guidance_summary_uses_market_scan_as_price_anchor(self) -> None:
        market_summary = {
            "listing_count": 12,
            "competition_score": 36.0,
            "demand_score": 50.0,
            "median_price": 30.0,
        }
        comparison_summary = {
            "provider_count": 2,
            "cheapest_median_price": 24.0,
            "most_expensive_median_price": 42.0,
            "avg_median_price": 33.0,
            "price_gap": 18.0,
            "price_gap_pct": 75.0,
            "best_place_to_buy": "amazon",
            "best_place_to_sell": "google",
        }

        guidance = _build_market_guidance_summary(market_summary, comparison_summary)

        self.assertEqual(guidance["price_anchor"], 33.0)
        self.assertEqual(guidance["price_low"], 24.0)
        self.assertEqual(guidance["price_high"], 42.0)
        self.assertIn("amazon", " ".join(guidance["inference_notes"]))
        self.assertIn("google", " ".join(guidance["inference_notes"]))
        self.assertGreaterEqual(len(guidance["missing_inputs"]), 3)
        self.assertTrue(guidance["reliability_note"])

    def test_build_recommendation_summary_combines_launch_and_market_signals(self) -> None:
        decision = SimpleNamespace(score=72.5, verdict="Worth testing")
        demand_summary = {"volume": 1600}
        market_summary = {"competition_score": 36.0}
        comparison_summary = {
            "best_place_to_buy": "amazon",
            "best_place_to_buy_title": "Amazon Item",
            "best_place_to_buy_price": 30.0,
            "best_place_to_sell": "google",
            "best_place_to_sell_listing_title": "Google Item",
            "best_place_to_sell_score": 66.0,
            "price_gap_pct": 46.67,
        }
        economics_summary = {"gross_margin_pct": 28.5, "gross_profit": 4.2}

        summary = _build_recommendation_summary(
            keyword="pottery",
            decision=decision,
            demand_summary=demand_summary,
            market_summary=market_summary,
            comparison_summary=comparison_summary,
            economics_summary=economics_summary,
        )

        self.assertEqual(summary["product_to_launch"], "pottery")
        self.assertEqual(summary["best_place_to_buy"], "amazon")
        self.assertEqual(summary["best_place_to_sell"], "google")
        self.assertEqual(summary["best_place_to_sell_score"], 66.0)
        self.assertEqual(summary["best_place_to_buy_score"], 46.67)
        self.assertEqual(summary["confidence_score"], 61.72)
        self.assertGreaterEqual(len(summary["reasons"]), 3)


if __name__ == "__main__":
    unittest.main()
