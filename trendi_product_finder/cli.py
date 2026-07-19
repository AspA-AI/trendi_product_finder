from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from dataclasses import asdict

from .env import load_env_file
from .providers.demo import DemoDemandProvider, DemoListingProvider
from .providers.ebay import EbayBrowseProvider
from .providers.google_trends import GoogleTrendsProvider
from .providers.mercadolibre import MercadoLibreProvider
from .providers.serpapi import SerpApiProvider
from .providers.static_demand import StaticDemandProvider
from .service import MarketResearchService


def build_listing_providers(use_live: bool, country: str) -> list[tuple[str, object]]:
    if use_live:
        providers: list[tuple[str, object]] = []
        mercadolibre_site = _mercadolibre_site(country)
        if mercadolibre_site:
            providers.append(("mercadolibre", MercadoLibreProvider(site_id=mercadolibre_site)))
        serpapi_key = os.getenv("SERP_API_KEY") or os.getenv("SERPAPI_API_KEY")
        if serpapi_key:
            providers.append(("serpapi-google", SerpApiProvider(api_key=serpapi_key, country=country)))
            providers.append(
                (
                    "serpapi-amazon",
                    SerpApiProvider(
                        api_key=serpapi_key,
                        engine="amazon",
                        country=country,
                        amazon_domain=_amazon_domain_for_country(country),
                    ),
                )
            )
        ebay_app_id = os.getenv("EBAY_APP_ID") or os.getenv("EBAY_CLIENT_ID")
        ebay_cert_id = os.getenv("EBAY_CERT_ID") or os.getenv("EBAY_CLIENT_SECRET")
        if os.getenv("EBAY_OAUTH_TOKEN") or (ebay_app_id and ebay_cert_id):
            providers.append(
                (
                    "ebay",
                    EbayBrowseProvider(
                        marketplace_id=os.getenv("EBAY_MARKETPLACE_ID", "EBAY_US"),
                        oauth_token=os.getenv("EBAY_OAUTH_TOKEN"),
                        app_id=ebay_app_id,
                        cert_id=ebay_cert_id,
                        environment=os.getenv("EBAY_ENV", "sandbox"),
                        scopes=os.getenv("EBAY_OAUTH_SCOPES"),
                    ),
                )
            )
        return providers
    return [("demo", DemoListingProvider())]


def main() -> int:
    load_env_file()

    parser = argparse.ArgumentParser(description="Rank product opportunities from demand and marketplace signals.")
    parser.add_argument("keyword", nargs="+", help="One or more product keywords to analyze")
    parser.add_argument("--live", action="store_true", help="Use live marketplace lookups")
    parser.add_argument(
        "--country",
        default=os.getenv("MARKET_COUNTRY", "AT"),
        help="Country code for live market comparison, e.g. AT, US, MX",
    )
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    parser.add_argument("--output", help="Write JSON output to a file")
    parser.add_argument("--output-dir", help="Write one JSON file per endpoint and a comparison manifest")
    args = parser.parse_args()

    country = args.country.upper()
    listing_providers = build_listing_providers(args.live, country)
    demand_provider = StaticDemandProvider() if args.live else DemoDemandProvider()
    demand_source_name = "static" if args.live else "demo"
    comparison_results = []

    for provider_name, listing_provider in listing_providers:
        service = MarketResearchService(listing_provider=listing_provider, demand_provider=demand_provider)
        for keyword in args.keyword:
            signal, opportunity, listings = service.analyze_keyword(keyword)
            comparison_results.append(
                {
                    "provider": provider_name,
                    "keyword": keyword,
                    "country": country,
                    "demand_source": demand_source_name,
                    "signal": asdict(signal),
                    "opportunity": asdict(opportunity),
                    "top_listings": [asdict(item) for item in listings[:10]],
                }
            )

    output = {
        "keywords": args.keyword,
        "country": country,
        "mode": "live" if args.live else "demo",
        "comparison": comparison_results,
    }

    if args.json:
        payload = json.dumps(output, indent=2, ensure_ascii=False)
    else:
        lines: list[str] = []
        for result in comparison_results:
            signal = result["signal"]
            opportunity = result["opportunity"]
            lines.append(f"Provider: {result['provider']}")
            lines.append(f"Keyword: {signal['keyword']}")
            lines.append(f"Demand score: {signal['demand_score']}")
            lines.append(f"Competition score: {signal['competition_score']}")
            lines.append(f"Opportunity score: {opportunity['opportunity_score']}")
            lines.append(f"Listings found: {signal['listing_count']}")
            if signal["median_price"] is not None:
                lines.append(f"Median price: ${signal['median_price']:.2f}")
            for listing in result["top_listings"][:5]:
                lines.append(f"- {listing['title']} (${listing['price']})")
        payload = "\n".join(lines)

    if args.output:
        Path(args.output).write_text(payload, encoding="utf-8")

    if args.output_dir:
        output_dir = Path(args.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        manifest = {
            "keywords": args.keyword,
            "country": country,
            "mode": "live" if args.live else "demo",
            "files": [],
        }
        for result in comparison_results:
            slug = _slugify(result["keyword"])
            provider = result["provider"]
            filename = f"{provider}-{result['country']}-{slug}.json"
            file_path = output_dir / filename
            file_payload = {
                "provider": provider,
                "keyword": result["keyword"],
                "country": result["country"],
                "demand_source": result["demand_source"],
                "signal": result["signal"],
                "opportunity": result["opportunity"],
                "top_listings": result["top_listings"],
            }
            file_path.write_text(json.dumps(file_payload, indent=2, ensure_ascii=False), encoding="utf-8")
            manifest["files"].append(
                {"provider": provider, "keyword": result["keyword"], "country": result["country"], "path": filename}
            )
        (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print(payload)

    return 0


def _slugify(value: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in value).strip("-")


def _mercadolibre_site(country: str) -> str:
    mapping = {
        "AR": "MLA",
        "BR": "MLB",
        "CL": "MLC",
        "CO": "MCO",
        "CR": "MCR",
        "EC": "MEC",
        "MX": "MLM",
        "PE": "MPE",
        "PT": "MPT",
        "UY": "MLU",
        "VE": "MLV",
    }
    return mapping.get(country.upper(), "")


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


if __name__ == "__main__":
    raise SystemExit(main())
