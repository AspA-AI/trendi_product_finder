from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..models import MarketListing, SearchResult


@dataclass(slots=True)
class MercadoLibreProvider:
    site_id: str = "MLA"
    base_url: str = "https://api.mercadolibre.com/sites"

    def search(self, keyword: str) -> SearchResult:
        query = urlencode({"q": keyword, "limit": "50"})
        request = Request(
            f"{self.base_url}/{self.site_id}/search?{query}",
            headers={"Accept": "application/json"},
        )
        with urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))

        items = payload.get("results", [])
        listings: list[MarketListing] = []
        for item in items:
            price = item.get("price")
            listings.append(
                MarketListing(
                    source="mercadolibre",
                    title=item.get("title", "").strip(),
                    price=_to_float(price),
                    currency=item.get("currency_id"),
                    url=item.get("permalink"),
                    image_url=_extract_image_url(item),
                    rating=None,
                    review_count=None,
                    raw=item,
                )
            )

        paging = payload.get("paging") or {}
        total_count = _to_int(paging.get("total"))
        notes = ["public Mercado Libre listings endpoint"]
        if total_count is not None:
            notes.append(f"api reported {total_count} active listings")

        return SearchResult(
            source="mercadolibre",
            keyword=keyword,
            listings=listings,
            total_count=total_count,
            notes=notes,
        )


def _to_float(value: object) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value: object) -> int | None:
    try:
        if value is None:
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _extract_image_url(item: dict) -> str | None:
    for key in ("thumbnail", "secure_thumbnail", "image", "image_url"):
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict):
            for nested_key in ("url", "secure_url", "link"):
                nested_value = value.get(nested_key)
                if isinstance(nested_value, str) and nested_value.strip():
                    return nested_value.strip()
    pictures = item.get("pictures")
    if isinstance(pictures, list):
        for picture in pictures:
            if isinstance(picture, dict):
                for key in ("url", "secure_url", "link"):
                    value = picture.get(key)
                    if isinstance(value, str) and value.strip():
                        return value.strip()
    return None
