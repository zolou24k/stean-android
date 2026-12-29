"""Bounded public research signals for BMO Creator.

Google Trends provides discovery signals. Optional configured YouTube channel and
Reddit community RSS feeds provide public video/community discovery. These are
not representative samples, endorsements, factual verification, or comment APIs.
"""
from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from datetime import timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit, parse_qs

import httpx

TRENDS_FEED_URL = "https://trends.google.com/trending/rss?geo=US"
ALLOWED_FEED_HOSTS = {"youtube.com", "www.youtube.com", "reddit.com", "www.reddit.com"}
MAX_FEEDS = 8
MAX_FEED_BYTES = 1_000_000


class ResearchDiscoveryFailure(RuntimeError):
    pass


def _get_xml(url: str) -> ET.Element:
    try:
        response = httpx.get(
            url,
            headers={"User-Agent": "BMO-CreatorResearch/1.0 (+public RSS reader)"},
            timeout=8.0,
            follow_redirects=False,
        )
        response.raise_for_status()
        if len(response.content) > MAX_FEED_BYTES:
            raise ResearchDiscoveryFailure("A configured research feed exceeded the size limit.")
        return ET.fromstring(response.content)
    except ResearchDiscoveryFailure:
        raise
    except (httpx.HTTPError, ET.ParseError) as exc:
        raise ResearchDiscoveryFailure("A public research feed could not be read safely.") from exc


def _date(value: str) -> str:
    if not value:
        return ""
    try:
        return parsedate_to_datetime(value).astimezone(timezone.utc).isoformat()
    except (TypeError, ValueError, OverflowError):
        try:
            from datetime import datetime
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return parsed.astimezone(timezone.utc).isoformat()
        except (TypeError, ValueError, OverflowError):
            return ""


def _configured_feed_urls() -> list[tuple[str, str]]:
    raw = os.getenv("BMO_RESEARCH_FEED_URLS", "")
    feeds = []
    for value in raw.splitlines():
        url = value.strip()
        if not url:
            continue
        parsed = urlsplit(url)
        host = (parsed.hostname or "").lower().rstrip(".")
        if parsed.scheme != "https" or host not in ALLOWED_FEED_HOSTS or parsed.username or parsed.password:
            continue
        if host.endswith("youtube.com"):
            query = parse_qs(parsed.query)
            if parsed.path != "/feeds/videos.xml" or not query.get("channel_id"):
                continue
            feeds.append((url, "video"))
        elif host.endswith("reddit.com"):
            if not parsed.path.startswith("/r/") or not parsed.path.endswith(".rss"):
                continue
            feeds.append((url, "community"))
        if len(feeds) >= MAX_FEEDS:
            break
    return feeds


def discover_daily_trends(limit: int = 20) -> list[dict]:
    if not 1 <= limit <= 50:
        raise ValueError("limit must be between 1 and 50")
    root = _get_xml(TRENDS_FEED_URL)
    items = []
    for node in root.findall(".//item")[:limit]:
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        if not title or not link.startswith("https://trends.google.com/"):
            continue
        items.append({
            "title": title[:500], "source_url": link[:2000],
            "published_at": _date(node.findtext("pubDate") or ""),
            "source_type": "web", "signal_type": "search_trend",
            "interpretation": "Trend signal only; independently verify facts and audience relevance.",
        })
    return items


def discover_public_feed_items(limit: int = 30) -> list[dict]:
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    items: list[dict] = []
    for url, source_type in _configured_feed_urls():
        root = _get_xml(url)
        entries = root.findall(".//{http://www.w3.org/2005/Atom}entry")
        if not entries:
            entries = root.findall(".//item")
        for entry in entries:
            title = (entry.findtext("{http://www.w3.org/2005/Atom}title") or entry.findtext("title") or "").strip()
            link = (entry.find("{http://www.w3.org/2005/Atom}link") if entry.tag.endswith("feed") else None)
            if entry.tag.endswith("entry"):
                link_node = entry.find("{http://www.w3.org/2005/Atom}link")
                link_url = link_node.get("href", "") if link_node is not None else ""
                published = entry.findtext("{http://www.w3.org/2005/Atom}published") or entry.findtext("{http://www.w3.org/2005/Atom}updated") or ""
            else:
                link_url = (entry.findtext("link") or "").strip()
                published = entry.findtext("pubDate") or ""
            parsed_link = urlsplit(link_url)
            expected = "youtube.com" if source_type == "video" else "reddit.com"
            link_host = (parsed_link.hostname or "").lower().rstrip(".")
            valid_host = link_host == expected or link_host.endswith("." + expected)
            if not title or parsed_link.scheme != "https" or not valid_host:
                continue
            items.append({
                "title": title[:500], "source_url": link_url[:2000],
                "published_at": _date(published), "source_type": source_type,
                "signal_type": "public_video" if source_type == "video" else "public_community_post",
                "interpretation": "Public feed discovery only; not a full platform search, comment sample, or fact verification.",
            })
            if len(items) >= limit:
                return items
    return items


def discover_research_signals(limit: int = 30) -> dict:
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    trends = discover_daily_trends(min(limit, 50))
    public_feeds = discover_public_feed_items(limit)
    return {
        "items": (trends + public_feeds)[:limit],
        "counts": {"search_trends": len(trends), "public_video_and_community_feeds": len(public_feeds)},
        "configured_public_feeds": len(_configured_feed_urls()),
        "signal_only": True,
        "fact_verified": False,
    }
