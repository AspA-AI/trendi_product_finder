from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..models import MarketListing, SearchResult


@dataclass(slots=True)
class SerpApiProvider:
    api_key: str | None = None
    engine: str = "google_shopping"
    country: str = "US"
    amazon_domain: str | None = None
    timeout_seconds: int = 60
    retries: int = 2
    base_url: str = "https://serpapi.com/search.json"

    def search(self, keyword: str) -> SearchResult:
        key = self.api_key or os.getenv("SERP_API_KEY") or os.getenv("SERPAPI_API_KEY")
        if not key:
            raise RuntimeError("SERP_API_KEY is required for live SerpApi lookups")

        params = {"api_key": key, "engine": self.engine, "hl": "en"}
        if self.engine == "amazon":
            params["k"] = keyword
        else:
            params["q"] = keyword
            params["gl"] = self.country
        if self.engine == "amazon":
            params["amazon_domain"] = self.amazon_domain or _amazon_domain_for_country(self.country)
        request = Request(f"{self.base_url}?{urlencode(params)}", headers={"Accept": "application/json"})
        payload = None
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                with urlopen(request, timeout=self.timeout_seconds) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except Exception as exc:
                last_error = exc
                if attempt < self.retries:
                    time.sleep(1.0)
                    continue
        if payload is None:
            raise RuntimeError(f"SerpApi request failed after {self.retries + 1} attempts: {last_error}")

        listings = _parse_listings(payload)
        total_count = _extract_total_count(payload)
        notes = [f"SerpApi engine={self.engine}"]
        notes.append(f"country={self.country}")
        if self.amazon_domain:
            notes.append(f"amazon_domain={self.amazon_domain}")
        if total_count is not None:
            notes.append(f"api reported {total_count} results")
        if self.engine == "amazon" and not listings:
            notes.append("amazon search returned no parsed product listings")

        return SearchResult(
            source="serpapi",
            keyword=keyword,
            listings=listings,
            total_count=total_count,
            notes=notes,
        )


def _parse_listings(payload: dict) -> list[MarketListing]:
    raw_items = (
        payload.get("shopping_results")
        or payload.get("product_results")
        or payload.get("featured_products")
        or payload.get("organic_results")
        or []
    )
    listings: list[MarketListing] = []
    for item in raw_items:
        if isinstance(item, dict) and item.get("products"):
            section_title = str(item.get("title") or "").strip()
            for product in item.get("products", []):
                listings.append(_build_listing(product, section_title=section_title))
            continue
        if isinstance(item, dict):
            listings.append(_build_listing(item))
    return listings


def _build_listing(item: dict, section_title: str | None = None) -> MarketListing:
    title = item.get("title") or item.get("name") or ""
    if section_title and not item.get("title"):
        title = f"{section_title} - {title}".strip(" -")
    price = item.get("extracted_price")
    if price is None:
        price = _extract_price(item.get("price"))
    rating = _extract_rating(item)
    review_count = _extract_review_count(item)
    return MarketListing(
        source="serpapi",
        title=str(title).strip(),
        price=_to_float(price),
        currency=item.get("currency") or item.get("currency_id"),
        url=item.get("link_clean") or item.get("link") or item.get("product_link") or item.get("serpapi_link"),
        image_url=_extract_image_url(item),
        rating=rating,
        review_count=review_count,
        raw=item,
    )


def _extract_total_count(payload: dict) -> int | None:
    if isinstance(payload.get("search_information"), dict):
        total = payload["search_information"].get("total_results")
        parsed = _to_int(total)
        if parsed is not None:
            return parsed
    if isinstance(payload.get("search_metadata"), dict):
        return None
    return None


def _amazon_domain_for_country(country: str) -> str:
    mapping = {
        "AT": "amazon.de",
        "DE": "amazon.de",
        "CH": "amazon.de",
        "US": "amazon.com",
        "GB": "amazon.co.uk",
        "UK": "amazon.co.uk",
        "FR": "amazon.fr",
        "IT": "amazon.it",
        "ES": "amazon.es",
        "NL": "amazon.nl",
        "BE": "amazon.nl",
        "PL": "amazon.pl",
        "SE": "amazon.se",
        "TR": "amazon.com.tr",
    }
    return mapping.get(country.upper(), "amazon.com")


def _extract_price(value: object) -> object:
    if isinstance(value, str):
        cleaned = "".join(ch for ch in value if ch.isdigit() or ch in ".-")
        return cleaned or None
    return value


def _extract_rating(item: dict) -> float | None:
    for key in ("rating", "rating_value", "stars", "average_rating", "review_rating"):
        value = item.get(key)
        parsed = _to_float(value)
        if parsed is not None:
            return parsed
    return None


def _extract_review_count(item: dict) -> int | None:
    for key in (
        "reviews",
        "review_count",
        "reviews_count",
        "total_reviews",
        "rating_count",
        "ratings_total",
        "review_total",
    ):
        value = item.get(key)
        parsed = _to_int(value)
        if parsed is not None:
            return parsed
    return None


def _extract_image_url(item: dict) -> str | None:
    for key in (
        "thumbnail",
        "thumbnail_url",
        "image",
        "image_url",
        "product_image",
        "product_thumbnail",
        "serpapi_thumbnail",
    ):
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict):
            for nested_key in ("url", "link", "image", "thumbnail"):
                nested_value = value.get(nested_key)
                if isinstance(nested_value, str) and nested_value.strip():
                    return nested_value.strip()
    if isinstance(item.get("images"), list):
        for image in item["images"]:
            if isinstance(image, str) and image.strip():
                return image.strip()
            if isinstance(image, dict):
                for nested_key in ("url", "link"):
                    nested_value = image.get(nested_key)
                    if isinstance(nested_value, str) and nested_value.strip():
                        return nested_value.strip()
    return None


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
