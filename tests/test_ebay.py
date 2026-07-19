import json
import unittest
from io import BytesIO
from unittest.mock import patch

from trendi_product_finder.providers.ebay import EbayBrowseProvider


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._buffer = BytesIO(json.dumps(payload).encode("utf-8"))

    def read(self) -> bytes:
        return self._buffer.read()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class EbayProviderTests(unittest.TestCase):
    def test_search_mints_token_from_app_credentials(self) -> None:
        token_payload = {"access_token": "token-123", "expires_in": 7200}
        search_payload = {
            "total": 3,
            "itemSummaries": [
                {
                    "title": "Example Item",
                    "price": {"value": "12.34", "currency": "USD"},
                    "itemWebUrl": "https://example.test/item",
                }
            ],
        }
        with patch("trendi_product_finder.providers.ebay.urlopen", side_effect=[FakeResponse(token_payload), FakeResponse(search_payload)]):
            result = EbayBrowseProvider(
                app_id="app-id",
                cert_id="cert-id",
                environment="sandbox",
            ).search("jewelry")

        self.assertEqual(result.source, "ebay")
        self.assertEqual(result.total_count, 3)
        self.assertEqual(len(result.listings), 1)
        self.assertEqual(result.listings[0].title, "Example Item")
        self.assertEqual(result.listings[0].price, 12.34)


if __name__ == "__main__":
    unittest.main()
