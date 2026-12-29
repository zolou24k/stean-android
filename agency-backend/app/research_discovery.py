"""Safe, bounded public trend discovery for Creator research.

This first adapter reads Google's public US daily-trends RSS feed. Trends are
idea signals only, not factual evidence or audience-demand guarantees. It does
not scrape creator accounts, comments, or YouTube search results.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import httpx

TRENDS_FEED_URL = "https://trends.google.com/trending/rss?geo=US"


class ResearchDiscoveryFailure(RuntimeError):
    pass


def discover_daily_trends(limit: int = 20) -> list[dict]:
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    try:
        response = httpx.get(
            TRENDS_FEED_URL,
            headers={"User-Agent": "BMO-CreatorResearch/1.0"},
            timeout=8.0,
            follow_redirects=False,
        )
        response.raise_for_status()
        root = ET.fromstring(response.content)
    except (httpx.HTTPError, ET.ParseError) as exc:
        raise ResearchDiscoveryFailure("The public trends feed could not be read safely.") from exc

    items = []
    for node in root.findall(".//item")[:limit]:
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        published = (node.findtext("pubDate") or "").strip()
        if not title or not link.startswith("https://trends.google.com/"):
            continue
        try:
            published_at = parsedate_to_datetime(published).astimezone(timezone.utc).isoformat() if published else ""
        except (TypeError, ValueError, OverflowError):
            published_at = ""
        items.append({
            "title": title[:500],
            "source_url": link[:2000],
            "published_at": published_at,
            "source_type": "web",
            "signal_type": "search_trend",
            "interpretation": "Trend signal only; independently verify facts and audience relevance.",
        })
    return items
