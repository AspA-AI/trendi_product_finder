from __future__ import annotations

import json
import os
import time
from base64 import b64encode
from dataclasses import dataclass
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from ..models import MarketListing, SearchResult


@dataclass(slots=True)
class EbayBrowseProvider:
    marketplace_id: str = "EBAY_US"
    oauth_token: str | None = None
    app_id: str | None = None
    cert_id: str | None = None
    environment: str = "sandbox"
    scopes: str | None = None
    base_url: str = "https://api.ebay.com/buy/browse/v1/item_summary/search"
    token_url: str | None = None
    _cached_token: str | None = None
    _cached_token_expires_at: float = 0.0

    def search(self, keyword: str) -> SearchResult:
        token = self._get_access_token()
        if not token:
            raise RuntimeError("EBAY_OAUTH_TOKEN or EBAY_APP_ID/EBAY_CERT_ID is required for live eBay lookups")

        query = urlencode({"q": keyword, "limit": "50"})
        request = Request(
            f"{self.base_url}?{query}",
            headers={
                "Authorization": f"Bearer {token}",
                "X-EBAY-C-MARKETPLACE-ID": self.marketplace_id,
                "Accept": "application/json",
            },
        )
        with urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))

        items = payload.get("itemSummaries", [])
        listings: list[MarketListing] = []
        for item in items:
            price = item.get("price") or {}
            listings.append(
                MarketListing(
                    source="ebay",
                    title=item.get("title", "").strip(),
                    price=_to_float(price.get("value")),
                    currency=price.get("currency"),
                    url=item.get("itemWebUrl"),
                    image_url=_extract_image_url(item),
                    rating=_extract_rating(item),
                    review_count=_extract_review_count(item),
                    raw=item,
                )
            )
        total_count = _to_int(payload.get("total"))
        return SearchResult(
            source="ebay",
            keyword=keyword,
            listings=listings,
            total_count=total_count,
            notes=["eBay Browse API"],
        )

    def _get_access_token(self) -> str | None:
        if self.oauth_token:
            return self.oauth_token
        env_token = os.getenv("EBAY_OAUTH_TOKEN")
        if env_token:
            return env_token
        if self._cached_token and time.time() < self._cached_token_expires_at - 30:
            return self._cached_token

        app_id = self.app_id or os.getenv("EBAY_APP_ID") or os.getenv("EBAY_CLIENT_ID")
        cert_id = self.cert_id or os.getenv("EBAY_CERT_ID") or os.getenv("EBAY_CLIENT_SECRET")
        if not app_id or not cert_id:
            return None

        token = self._mint_access_token(app_id, cert_id)
        self._cached_token = token
        return token

    def _mint_access_token(self, app_id: str, cert_id: str) -> str:
        token_url = self.token_url or _token_url_for_environment(self.environment)
        scopes = self.scopes or os.getenv("EBAY_OAUTH_SCOPES") or "https://api.ebay.com/oauth/api_scope"
        credentials = b64encode(f"{app_id}:{cert_id}".encode("utf-8")).decode("ascii")
        request_body = urlencode({"grant_type": "client_credentials", "scope": scopes}).encode("utf-8")
        request = Request(
            token_url,
            data=request_body,
            headers={
                "Authorization": f"Basic {credentials}",
                "Content-Type": "application/x-www-form-urlencoded",
                "Accept": "application/json",
            },
            method="POST",
        )
        with urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
        access_token = payload.get("access_token")
        if not access_token:
            raise RuntimeError(f"Failed to mint eBay access token: {payload}")
        expires_in = int(payload.get("expires_in") or 7200)
        self._cached_token_expires_at = time.time() + expires_in
        return str(access_token)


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


def _extract_rating(item: dict) -> float | None:
    for key in ("itemRating", "rating", "averageRating"):
        parsed = _to_float(item.get(key))
        if parsed is not None:
            return parsed
    return None


def _extract_review_count(item: dict) -> int | None:
    for key in ("reviews", "reviewCount", "ratingCount", "review_count", "totalReviews"):
        parsed = _to_int(item.get(key))
        if parsed is not None:
            return parsed
    return None


def _extract_image_url(item: dict) -> str | None:
    image = item.get("image")
    if isinstance(image, dict):
        for key in ("imageUrl", "image_url", "url"):
            value = image.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    if isinstance(item.get("thumbnailImages"), list):
        for candidate in item["thumbnailImages"]:
            if isinstance(candidate, dict):
                for key in ("imageUrl", "image_url", "url"):
                    value = candidate.get(key)
                    if isinstance(value, str) and value.strip():
                        return value.strip()
    for key in ("imageUrl", "image_url", "thumbnail", "thumbnailUrl"):
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _token_url_for_environment(environment: str) -> str:
    env = (environment or "sandbox").strip().lower()
    if env == "production":
        return "https://api.ebay.com/identity/v1/oauth2/token"
    return "https://api.sandbox.ebay.com/identity/v1/oauth2/token"
