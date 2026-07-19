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


class SerpApiTests(unittest.TestCase):
    def test_search_parses_shopping_results(self) -> None:
        payload = {
            "search_information": {"total_results": 250},
            "shopping_results": [
                {
                    "title": "Slim Wallet",
                    "price": "$24.99",
                    "extracted_price": 24.99,
                    "currency": "USD",
                    "link": "https://example.test/item/serpapi",
                }
            ],
        }
        with patch("trendi_product_finder.providers.serpapi.urlopen", return_value=FakeResponse(payload)):
            result = SerpApiProvider(api_key="test").search("wallet")

        self.assertEqual(result.source, "serpapi")
        self.assertEqual(result.total_count, 250)
        self.assertEqual(len(result.listings), 1)
        self.assertEqual(result.listings[0].title, "Slim Wallet")
        self.assertEqual(result.listings[0].price, 24.99)


if __name__ == "__main__":
    unittest.main()

