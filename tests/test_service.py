import unittest

from trendi_product_finder.providers.demo import DemoDemandProvider, DemoListingProvider
from trendi_product_finder.service import MarketResearchService


class ServiceTests(unittest.TestCase):
    def test_demo_service_returns_signal_and_listings(self) -> None:
        service = MarketResearchService(DemoListingProvider(), DemoDemandProvider())
        signal, opportunity, listings = service.analyze_keyword("minimalist wallet")

        self.assertEqual(signal.keyword, "minimalist wallet")
        self.assertEqual(signal.listing_count, 4)
        self.assertEqual(opportunity.keyword, "minimalist wallet")
        self.assertEqual(len(listings), 4)
        self.assertGreater(opportunity.opportunity_score, 0)


if __name__ == "__main__":
    unittest.main()

