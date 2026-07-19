from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.parse import urlencode
from urllib.request import Request, urlopen


@dataclass(slots=True)
class GoogleTrendsProvider:
    country: str = "US"
    time_range: str = "today 3-m"

    def demand_score(self, keyword: str) -> tuple[float, list[str]]:
        # Google Trends does not provide absolute search volume.
        # We use the latest relative-interest point as a normalized demand signal.
        payload = {
            "comparisonItem": [{"keyword": keyword, "geo": self.country, "time": self.time_range}],
            "category": 0,
            "property": "",
        }
        explore_url = "https://trends.google.com/trends/api/explore"
        query = urlencode({"hl": "en-US", "req": json.dumps(payload), "tz": "0"})
        request = Request(explore_url + "?" + query, headers={"Accept": "application/json"})

        with urlopen(request, timeout=20) as response:
            raw = response.read().decode("utf-8")

        cleaned = _strip_xssi_prefix(raw)
        widgets = json.loads(cleaned)["widgets"]
        timeseries = next(widget for widget in widgets if widget.get("id") == "TIMESERIES")

        data_query = urlencode(
            {
                "hl": "en-US",
                "req": json.dumps(timeseries["request"]),
                "token": timeseries["token"],
                "tz": "0",
            }
        )
        data_url = "https://trends.google.com/trends/api/widgetdata/multiline?" + data_query
        data_request = Request(data_url, headers={"Accept": "application/json"})
        with urlopen(data_request, timeout=20) as response:
            data_raw = response.read().decode("utf-8")

        cleaned_data = _strip_xssi_prefix(data_raw)
        timeline = json.loads(cleaned_data)["default"]["timelineData"]
        if not timeline:
            return 0.0, ["google trends returned no timeline data"]

        latest = float(timeline[-1]["value"][0])
        peak = max(float(row["value"][0]) for row in timeline)
        score = 0.0 if peak <= 0 else round((latest / peak) * 100.0, 2)
        notes = ["google trends relative interest score"]
        return score, notes


def _strip_xssi_prefix(text: str) -> str:
    prefix = ")]}',"
    if text.startswith(prefix):
        return text[len(prefix) :]
    return text
