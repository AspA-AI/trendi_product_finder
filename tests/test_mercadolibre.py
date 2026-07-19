import json
import unittest
from io import BytesIO
from unittest.mock import patch

from trendi_product_finder.providers.mercadolibre import MercadoLibreProvider


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._buffer = BytesIO(json.dumps(payload).encode("utf-8"))

    def read(self) -> bytes:
        return self._buffer.read()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class MercadoLibreTests(unittest.TestCase):
    def test_search_parses_public_results(self) -> None:
        payload = {
            "paging": {"total": 123},
            "results": [
                {
                    "title": "Slim Wallet",
                    "price": 24.99,
                    "currency_id": "USD",
                    "permalink": "https://example.test/item/1",
                }
            ],
        }
        with patch("trendi_product_finder.providers.mercadolibre.urlopen", return_value=FakeResponse(payload)):
            result = MercadoLibreProvider(site_id="MLA").search("wallet")

        self.assertEqual(result.source, "mercadolibre")
        self.assertEqual(result.total_count, 123)
        self.assertEqual(len(result.listings), 1)
        self.assertEqual(result.listings[0].title, "Slim Wallet")
        self.assertEqual(result.listings[0].price, 24.99)


if __name__ == "__main__":
    unittest.main()

