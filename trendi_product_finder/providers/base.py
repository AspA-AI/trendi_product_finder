from __future__ import annotations

from typing import Protocol

from ..models import SearchResult


class ListingProvider(Protocol):
    def search(self, keyword: str) -> SearchResult:
        raise NotImplementedError


class DemandProvider(Protocol):
    def demand_score(self, keyword: str) -> tuple[float, list[str]]:
        raise NotImplementedError
