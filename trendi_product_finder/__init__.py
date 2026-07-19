"""Trendi Product Finder.

Feature one: identify promising products by combining marketplace supply
signals with demand signals.
"""

from .models import MarketListing, MarketSignal, ProductOpportunity, SearchResult
from .ranker import rank_product_opportunities
