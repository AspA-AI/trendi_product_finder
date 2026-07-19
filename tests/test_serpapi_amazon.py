import json
import unittest
from io import BytesIO
from unittest.mock import patch

from trendi_product_finder.providers.serpapi import SerpApiProvider


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._buffer = BytesIO(json.dumps(payload).encode("utf-8"))

    def read(self) -> bytes:
        return self._buffer.read()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class SerpApiAmazonTests(unittest.TestCase):
    def test_search_parses_amazon_product_results(self) -> None:
        payload = {
            "search_information": {"total_results": 77},
            "product_results": [
                {
                    "title": "Test Amazon Item",
                    "price": "$12.34",
                    "extracted_price": 12.34,
                    "link": "https://example.test/amazon-item",
                }
            ],
        }
        with patch("trendi_product_finder.providers.serpapi.urlopen", return_value=FakeResponse(payload)):
            result = SerpApiProvider(api_key="test", engine="amazon", amazon_domain="amazon.de").search("jewelry")

        self.assertEqual(result.source, "serpapi")
        self.assertEqual(result.total_count, 77)
        self.assertEqual(len(result.listings), 1)
        self.assertEqual(result.listings[0].title, "Test Amazon Item")
        self.assertEqual(result.listings[0].price, 12.34)


if __name__ == "__main__":
    unittest.main()

