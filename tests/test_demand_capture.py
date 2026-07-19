import unittest

from trendi_product_finder.demand_capture import parse_google_trends_text, parse_semrush_text


class DemandCaptureTests(unittest.TestCase):
    def test_parse_semrush_text_extracts_core_metrics(self) -> None:
        text = """
        Keyword Overview: pottery
        Austria Desktop Jul 5, 2026 USD
        Volume Global Volume Intent CPC
        1.6K 335.6K Commercial $2.30
        Keyword Difficulty 30% Possible
        Competitive Density 0.12
        Top queries
        1 ceramic
        2 keramik bemalen +30%
        3 gmundner keramik -50%
        Rising queries
        1 keramik bemalen +30%
        2 pottery clay +20%
        """
        snapshot = parse_semrush_text(text)

        self.assertEqual(snapshot.keyword, "pottery")
        self.assertEqual(snapshot.country, "AT")
        self.assertEqual(snapshot.volume, 1600)
        self.assertEqual(snapshot.global_volume, 335600)
        self.assertEqual(snapshot.intent, "Commercial")
        self.assertEqual(snapshot.cpc, 2.30)
        self.assertEqual(snapshot.keyword_difficulty, 30.0)
        self.assertEqual(snapshot.competitive_density, 0.12)
        self.assertGreaterEqual(len(snapshot.top_queries), 2)
        self.assertGreaterEqual(len(snapshot.rising_queries), 1)

    def test_parse_semrush_text_recovers_keyword_from_noisy_text(self) -> None:
        text = """
        https://semrush.com/analytics/keywordoverview/?db=at&q=pottery
        Keyword Overview: pottery
        Austria Desktop Jul 5, 2026 USD
        Volume Global Volume Intent CPC
        1.6K 335.6K Commercial $2.30
        """
        snapshot = parse_semrush_text(text)

        self.assertEqual(snapshot.keyword, "pottery")
        self.assertEqual(snapshot.country, "AT")

    def test_parse_google_trends_text_extracts_queries(self) -> None:
        text = """
        Ceramic Topic
        Austria Past 24 hours Web Search
        Interest over time
        Top queries
        1 keramik +6%
        2 keramik bemalen +30%
        Rising queries
        1 keramik bemalen wien +10%
        2 keramik -50%
        """
        snapshot = parse_google_trends_text(text)

        self.assertEqual(snapshot.country, "AT")
        self.assertEqual(snapshot.keyword, "Ceramic")
        self.assertGreaterEqual(len(snapshot.top_queries), 2)
        self.assertGreaterEqual(len(snapshot.rising_queries), 1)


if __name__ == "__main__":
    unittest.main()
