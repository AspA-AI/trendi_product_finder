from __future__ import annotations

import base64
import json
import re
import subprocess
import tempfile
from urllib.parse import unquote_plus
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any


@dataclass(slots=True)
class DemandQuery:
    query: str
    change: float | None = None
    change_text: str | None = None


@dataclass(slots=True)
class DemandSnapshot:
    source: str
    keyword: str | None = None
    country: str | None = None
    timeframe: str | None = None
    volume: int | None = None
    global_volume: int | None = None
    keyword_difficulty: float | None = None
    intent: str | None = None
    cpc: float | None = None
    competitive_density: float | None = None
    interest_change_vs_previous_24h: float | None = None
    interest_change_vs_previous_week: float | None = None
    top_queries: list[DemandQuery] = field(default_factory=list)
    rising_queries: list[DemandQuery] = field(default_factory=list)
    raw_text: str = ""
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        return payload


_COUNTRY_ALIASES = {
    "austria": "AT",
    "germany": "DE",
    "switzerland": "CH",
    "united states": "US",
    "usa": "US",
    "uk": "GB",
    "united kingdom": "GB",
    "france": "FR",
    "italy": "IT",
    "spain": "ES",
    "netherlands": "NL",
    "belgium": "BE",
    "poland": "PL",
    "sweden": "SE",
    "turkey": "TR",
}


def load_snapshot_from_payload(payload: dict[str, Any]) -> DemandSnapshot:
    top_queries = [_load_query(item) for item in payload.get("top_queries", []) if isinstance(item, dict)]
    rising_queries = [_load_query(item) for item in payload.get("rising_queries", []) if isinstance(item, dict)]
    return DemandSnapshot(
        source=str(payload.get("source") or "json"),
        keyword=_as_string(payload.get("keyword")),
        country=_as_string(payload.get("country")),
        timeframe=_as_string(payload.get("timeframe")),
        volume=_as_int(payload.get("volume")),
        global_volume=_as_int(payload.get("global_volume")),
        keyword_difficulty=_as_float(payload.get("keyword_difficulty")),
        intent=_as_string(payload.get("intent")),
        cpc=_as_float(payload.get("cpc")),
        competitive_density=_as_float(payload.get("competitive_density")),
        interest_change_vs_previous_24h=_as_float(payload.get("interest_change_vs_previous_24h")),
        interest_change_vs_previous_week=_as_float(payload.get("interest_change_vs_previous_week")),
        top_queries=top_queries,
        rising_queries=rising_queries,
        raw_text=_as_string(payload.get("raw_text")) or "",
        notes=[str(note) for note in payload.get("notes", []) if note is not None],
    )


def parse_demand_snapshot_from_json_text(json_text: str) -> DemandSnapshot:
    payload = json.loads(json_text)
    if not isinstance(payload, dict):
        raise ValueError("Expected a JSON object")
    return load_snapshot_from_payload(payload)


def parse_demand_snapshot_from_text(text: str, source_hint: str = "auto") -> DemandSnapshot:
    normalized = text.strip()
    if not normalized:
        raise ValueError("No text was provided")

    if source_hint == "semrush" or _looks_like_semrush(normalized):
        return parse_semrush_text(normalized)
    if source_hint == "google_trends" or _looks_like_google_trends(normalized):
        return parse_google_trends_text(normalized)
    return parse_semrush_text(normalized)


def parse_demand_snapshot_from_image_path(image_path: Path, source_hint: str = "auto") -> DemandSnapshot:
    text = run_tesseract_ocr(image_path)
    snapshot = parse_demand_snapshot_from_text(text, source_hint=source_hint)
    snapshot.raw_text = text
    snapshot.notes.append(f"ocr source={image_path.name}")
    return snapshot


def parse_data_url_image(data_url: str, source_hint: str = "auto") -> DemandSnapshot:
    prefix = "base64,"
    if prefix not in data_url:
        raise ValueError("Expected a data URL with base64-encoded image content")
    header, encoded = data_url.split(prefix, 1)
    suffix = _guess_extension_from_data_url(header)
    image_bytes = base64.b64decode(encoded)
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_file:
        temp_file.write(image_bytes)
        temp_path = Path(temp_file.name)
    try:
        return parse_demand_snapshot_from_image_path(temp_path, source_hint=source_hint)
    finally:
        temp_path.unlink(missing_ok=True)


def run_tesseract_ocr(image_path: Path) -> str:
    command = ["tesseract", str(image_path), "stdout", "--psm", "6"]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        stderr = completed.stderr.strip()
        raise RuntimeError(f"Tesseract OCR failed: {stderr or 'unknown error'}")
    return completed.stdout


def parse_semrush_text(text: str) -> DemandSnapshot:
    keyword = _extract_semrush_keyword(text)
    country = _first_country(text) or "AT"
    timeframe = _first_match(text, r"(Past\s+\d+\s+\w+)")
    volume, global_volume, intent, cpc = _extract_semrush_volume_block(text)
    keyword_difficulty = _as_float(_first_match(text, r"Keyword Difficulty\s+([\d.,]+)"))
    competitive_density = _as_float(_first_match(text, r"Competitive Density\s+([\d.,]+)"))
    top_queries = _parse_query_block(text, "Top queries", "Rising queries")
    rising_queries = _parse_query_block(text, "Rising queries", None)
    notes = ["parsed semrush screenshot/text"]
    if not keyword:
        notes.append("keyword not detected by OCR")
    return DemandSnapshot(
        source="semrush",
        keyword=keyword,
        country=country,
        timeframe=timeframe,
        volume=volume,
        global_volume=global_volume,
        keyword_difficulty=keyword_difficulty,
        intent=_normalize_value(intent),
        cpc=cpc,
        competitive_density=competitive_density,
        top_queries=top_queries,
        rising_queries=rising_queries,
        raw_text=text,
        notes=notes,
    )


def _extract_semrush_keyword(text: str) -> str | None:
    patterns = [
        r"Keyword Overview:\s*([^\n|]+)",
        r"Keyword Overview\s+([^\n|]+)",
        r"[?&]q=([^&\s]+)",
        r"[?&]keyword=([^&\s]+)",
        r"Keyword:\s*([^\n|]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            continue
        raw_value = _normalize_value(match.group(1))
        if not raw_value:
            continue
        cleaned = raw_value.strip(" |:-")
        if "semrush" in cleaned.lower():
            continue
        if "?" in cleaned or "=" in cleaned:
            cleaned = cleaned.split("?", 1)[0].split("&", 1)[0].strip()
        if not cleaned:
            continue
        if cleaned.startswith("http"):
            cleaned = cleaned.split("q=", 1)[-1]
        cleaned = unquote_plus(cleaned)
        cleaned = cleaned.strip(" |:-")
        if cleaned:
            return cleaned
    title_match = re.search(r"\bKeyword Overview\b[:\s]*([A-Za-z0-9][^\n|]{0,80})", text, re.IGNORECASE)
    if title_match:
        cleaned = _normalize_value(title_match.group(1))
        if cleaned:
            return cleaned.strip(" |:-")
    return None


def _extract_semrush_volume_block(text: str) -> tuple[int | None, int | None, str | None, float | None]:
    volume_block = _section_between(text, "Volume", "Keyword Difficulty")
    if not volume_block:
        return None, None, None, None
    compact_numbers = re.findall(r"\b\d+(?:\.\d+)?[KMB]?\b", volume_block, re.IGNORECASE)
    volume = _parse_compact_number(compact_numbers[0]) if len(compact_numbers) >= 1 else None
    global_volume = _parse_compact_number(compact_numbers[1]) if len(compact_numbers) >= 2 else None
    intent = _first_match(volume_block, r"(Commercial|Transactional|Informational|Navigational)")
    cpc = _parse_money(_first_match(volume_block, r"\$([\d.,]+)"))
    return volume, global_volume, intent, cpc


def parse_google_trends_text(text: str) -> DemandSnapshot:
    keyword = _first_match(text, r"^\s*([A-Za-z0-9][^\n]+?)\s+Topic", flags=re.MULTILINE)
    country = _first_country(text) or "AT"
    timeframe = _first_match(text, r"(Past\s+\d+\s+\w+)")
    top_queries = _parse_query_block(text, "Top queries", "Rising queries")
    rising_queries = _parse_query_block(text, "Rising queries", None)
    interest_change_vs_previous_24h = _as_float(_first_match(text, r"(\d+)%\s+vs preceding 24 hours"))
    interest_change_vs_previous_week = _as_float(_first_match(text, r"(\d+)%\s+vs same time previous week"))
    notes = ["parsed google trends screenshot/text"]
    return DemandSnapshot(
        source="google_trends",
        keyword=_normalize_value(keyword),
        country=country,
        timeframe=timeframe,
        interest_change_vs_previous_24h=interest_change_vs_previous_24h,
        interest_change_vs_previous_week=interest_change_vs_previous_week,
        top_queries=top_queries,
        rising_queries=rising_queries,
        raw_text=text,
        notes=notes,
    )


def _parse_query_block(text: str, start_marker: str, end_marker: str | None) -> list[DemandQuery]:
    start_index = text.find(start_marker)
    if start_index < 0:
        return []
    section = text[start_index + len(start_marker) :]
    if end_marker:
        end_index = section.find(end_marker)
        if end_index >= 0:
            section = section[:end_index]
    section = re.sub(r"\s+(?=\d+\s+)", "\n", section)
    rows: list[DemandQuery] = []
    seen: set[str] = set()
    for raw_line in section.splitlines():
        line = _normalize_line(raw_line)
        if not line:
            continue
        if re.match(r"^\d+\s*-\s*\d+\s+of\s+\d+$", line, re.IGNORECASE):
            continue
        if re.match(r"^(Query|Search interest|Change|People who searched|Austria|Past|Web Search|Topic)$", line):
            continue
        line = re.sub(r"^\d+\s+", "", line).strip()
        if not line:
            continue
        match = re.search(r"(.+?)\s+([+\-]?\d+(?:\.\d+)?%?)$", line)
        query = line
        change_text = None
        change_value = None
        if match:
            query = match.group(1).strip()
            change_text = match.group(2).strip()
            change_value = _parse_signed_percentage(change_text)
        query = query.replace("  ", " ").strip()
        if not query or query.lower() in seen:
            continue
        seen.add(query.lower())
        rows.append(DemandQuery(query=query, change=change_value, change_text=change_text))
    return rows


def _load_query(item: dict[str, Any]) -> DemandQuery:
    return DemandQuery(
        query=_as_string(item.get("query")) or "",
        change=_as_float(item.get("change")),
        change_text=_as_string(item.get("change_text")),
    )


def _first_match(text: str, pattern: str, flags: int = 0) -> str | None:
    match = re.search(pattern, text, flags)
    if not match:
        return None
    return _normalize_value(match.group(1))


def _section_between(text: str, start_marker: str, end_marker: str | None) -> str:
    start_index = text.lower().find(start_marker.lower())
    if start_index < 0:
        return ""
    section = text[start_index + len(start_marker) :]
    if end_marker:
        end_index = section.lower().find(end_marker.lower())
        if end_index >= 0:
            section = section[:end_index]
    return section


def _first_country(text: str) -> str | None:
    for name, code in _COUNTRY_ALIASES.items():
        if re.search(rf"\b{re.escape(name)}\b", text, re.IGNORECASE):
            return code
    return None


def _looks_like_semrush(text: str) -> bool:
    markers = ("Keyword Overview", "Global Volume", "Competitive Density", "Keyword Difficulty", "CPC")
    return sum(1 for marker in markers if marker.lower() in text.lower()) >= 2


def _looks_like_google_trends(text: str) -> bool:
    markers = ("Interest over time", "Commonly searched queries", "Top queries", "Rising queries")
    return sum(1 for marker in markers if marker.lower() in text.lower()) >= 2


def _normalize_line(value: str) -> str:
    value = value.replace("\u200b", " ").replace("\xa0", " ")
    value = re.sub(r"\s+", " ", value).strip()
    return value


def _normalize_value(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = _normalize_line(value)
    return cleaned if cleaned else None


def _parse_compact_number(value: str | None) -> int | None:
    if value is None:
        return None
    cleaned = value.strip().replace(",", "")
    match = re.fullmatch(r"(\d+(?:\.\d+)?)([KMB]?)", cleaned, re.IGNORECASE)
    if not match:
        return _as_int(cleaned)
    number = float(match.group(1))
    suffix = match.group(2).upper()
    multiplier = {"": 1, "K": 1_000, "M": 1_000_000, "B": 1_000_000_000}[suffix]
    return int(round(number * multiplier))


def _parse_signed_percentage(value: str | None) -> float | None:
    if value is None:
        return None
    cleaned = value.strip().replace("%", "")
    cleaned = cleaned.replace("↑", "").replace("↓", "")
    return _as_float(cleaned)


def _parse_money(value: str | None) -> float | None:
    return _as_float(value)


def _as_string(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


def _as_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        text = str(value).strip().replace(",", "")
        if not text:
            return None
        return float(text)
    except (TypeError, ValueError):
        return None


def _as_int(value: Any) -> int | None:
    try:
        if value is None:
            return None
        text = str(value).strip().replace(",", "")
        if not text:
            return None
        return int(float(text))
    except (TypeError, ValueError):
        return None


def _guess_extension_from_data_url(header: str) -> str:
    if "image/png" in header:
        return ".png"
    if "image/jpeg" in header or "image/jpg" in header:
        return ".jpg"
    if "image/webp" in header:
        return ".webp"
    return ".png"
