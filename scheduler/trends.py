"""Free US trending-topic matcher for evidence-backed pair selection."""

import re
import xml.etree.ElementTree as ET

import requests

US_TRENDS_RSS = "https://trends.google.com/trending/rss?geo=US"

# Keyword groups aligned with editor.PAIRS indices.
PAIR_KEYWORDS = {
    0: ("coal", "gas", "electricity", "power", "grid", "energy", "utility", "blackout"),
    1: (
        "phone",
        "mobile",
        "iphone",
        "android",
        "landline",
        "cell",
        "wireless",
        "5g",
        "telecom",
        "verizon",
        "att",
        "tmobile",
    ),
    2: (
        "retirement",
        "social security",
        "aging",
        "boomer",
        "elderly",
        "population",
        "medicare",
        "pension",
        "kids",
        "school",
    ),
    3: (
        "nuclear",
        "solar",
        "wind",
        "renewable",
        "reactor",
        "clean energy",
        "green energy",
        "smr",
        "data center",
    ),
    4: (
        "city",
        "cities",
        "rural",
        "urban",
        "suburb",
        "housing",
        "rent",
        "apartment",
        "move",
        "migration",
    ),
    5: (
        "tech",
        "chip",
        "semiconductor",
        "germany",
        "export",
        "manufacturing",
        "factory",
        "tariff",
        "nvidia",
        "ai",
    ),
    6: ("internet", "broadband", "fiber", "wifi", "starlink", "canada", "isp", "cable"),
    7: (
        "airline",
        "flight",
        "airport",
        "boeing",
        "airbus",
        "tsa",
        "travel",
        "passenger",
        "delta",
        "united",
        "american",
    ),
    8: ("electricity", "france", "nuclear", "power", "grid", "utility", "energy bill"),
    9: (
        "birth",
        "fertility",
        "baby",
        "japan",
        "population",
        "family",
        "child",
        "demographic",
    ),
    10: (
        "farm",
        "farming",
        "agriculture",
        "forest",
        "wildfire",
        "food",
        "grocery",
        "beef",
        "corn",
        "soy",
    ),
    11: (
        "tariff",
        "trade",
        "import",
        "export",
        "deficit",
        "customs",
        "shipping",
        "supply chain",
    ),
}


def fetch_us_trends(url=US_TRENDS_RSS, timeout=10):
    """Fetch current US trending search titles from Google Trends public RSS."""
    resp = requests.get(
        url,
        timeout=timeout,
        headers={
            "User-Agent": "DeltaProofBot/1.0 (+https://github.com/deltaproof-studio)"
        },
    )
    resp.raise_for_status()
    return parse_trends_rss(resp.text)


def parse_trends_rss(xml_text):
    """Extract trending titles from RSS XML without external dependencies."""
    root = ET.fromstring(xml_text)
    titles = []
    for item in root.findall("./channel/item"):
        title = (item.findtext("title") or "").strip()
        if title:
            titles.append(title)
    return titles


def score_pair(index, trends):
    """Score a PAIRS index against trending US headlines."""
    keywords = PAIR_KEYWORDS.get(index, ())
    if not keywords or not trends:
        return 0, None
    best_title = None
    best_hits = 0
    total = 0
    for title in trends:
        text = title.lower()
        hits = sum(1 for kw in keywords if re.search(rf"\b{re.escape(kw)}s?\b", text))
        if hits:
            total += hits
            if hits > best_hits:
                best_hits = hits
                best_title = title
    return total, best_title


def pick_pair(default_number, total_pairs, used_pairs=None, trends=None):
    """Choose the best unused US trending pair, or fall back to default_number."""
    used = set(used_pairs or ())
    if trends is None:
        try:
            trends = fetch_us_trends()
        except (requests.RequestException, ET.ParseError, ValueError):
            trends = []
    best_idx = None
    best_score = 0
    best_title = None
    cycle = default_number // total_pairs
    for offset in range(total_pairs):
        candidate = cycle * total_pairs + offset
        if candidate in used:
            continue
        score, title = score_pair(offset, trends)
        if score > best_score:
            best_score = score
            best_idx = candidate
            best_title = title
    if best_idx is not None:
        return best_idx, best_title
    return default_number, None
