from app import research_discovery


class FakeResponse:
    content = b"""<?xml version="1.0"?><rss><channel><item>
    <title>Sample topic</title><link>https://trends.google.com/trending/rss?x=1</link>
    <pubDate>Tue, 29 Dec 2026 12:00:00 GMT</pubDate></item></channel></rss>"""
    def raise_for_status(self):
        return None


def test_daily_trends_parses_public_signal(monkeypatch):
    monkeypatch.setattr(research_discovery.httpx, "get", lambda *a, **k: FakeResponse())
    items = research_discovery.discover_daily_trends()
    assert len(items) == 1
    assert items[0]["title"] == "Sample topic"
    assert items[0]["signal_type"] == "search_trend"
    assert "verify facts" in items[0]["interpretation"]


def test_daily_trends_rejects_invalid_limit():
    import pytest
    with pytest.raises(ValueError):
        research_discovery.discover_daily_trends(0)


def test_daily_trends_skips_non_google_links(monkeypatch):
    class BadLink(FakeResponse):
        content = b"<rss><channel><item><title>Bad</title><link>https://example.com/x</link></item></channel></rss>"
    monkeypatch.setattr(research_discovery.httpx, "get", lambda *a, **k: BadLink())
    assert research_discovery.discover_daily_trends() == []



def test_public_feed_config_accepts_only_supported_public_feed_shapes(monkeypatch):
    monkeypatch.setenv("BMO_RESEARCH_FEED_URLS", "\n".join([
        "https://www.youtube.com/feeds/videos.xml?channel_id=UC123",
        "https://www.reddit.com/r/animation/.rss",
        "https://example.com/feed.xml",
        "http://www.reddit.com/r/animation/.rss",
        "https://www.youtube.com.evil.example/feeds/videos.xml?channel_id=UC123",
        "https://www.youtube.com/feeds/videos.xml",
    ]))
    feeds = research_discovery._configured_feed_urls()
    assert len(feeds) == 2
    assert feeds[0][1] == "video"
    assert feeds[1][1] == "community"


def test_public_youtube_atom_feed_is_parsed(monkeypatch):
    import os
    atom = b"""<feed xmlns="http://www.w3.org/2005/Atom">
      <entry><title>Public creator video</title><link href="https://www.youtube.com/watch?v=abc"/>
      <published>2026-12-29T12:00:00Z</published></entry></feed>"""
    class Response:
        content = atom
        def raise_for_status(self):
            return None
    monkeypatch.setenv("BMO_RESEARCH_FEED_URLS", "https://www.youtube.com/feeds/videos.xml?channel_id=UC123")
    monkeypatch.setattr(research_discovery.httpx, "get", lambda *a, **k: Response())
    items = research_discovery.discover_public_feed_items()
    assert len(items) == 1
    assert items[0]["source_type"] == "video"
    assert items[0]["signal_type"] == "public_video"
    assert items[0]["title"] == "Public creator video"


def test_public_feed_size_limit_is_enforced(monkeypatch):
    import pytest
    class Oversized:
        content = b"x" * (research_discovery.MAX_FEED_BYTES + 1)
        def raise_for_status(self):
            return None
    monkeypatch.setenv("BMO_RESEARCH_FEED_URLS", "https://www.reddit.com/r/animation/.rss")
    monkeypatch.setattr(research_discovery.httpx, "get", lambda *a, **k: Oversized())
    with pytest.raises(research_discovery.ResearchDiscoveryFailure):
        research_discovery.discover_public_feed_items()


def test_public_feed_items_reject_lookalike_external_hosts(monkeypatch):
    import os
    atom = b"""<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Lookalike</title><link href="https://notyoutube.com/watch?v=abc"/></entry></feed>"""
    class Response:
        content = atom
        def raise_for_status(self):
            return None
    monkeypatch.setenv("BMO_RESEARCH_FEED_URLS", "https://www.youtube.com/feeds/videos.xml?channel_id=UC123")
    monkeypatch.setattr(research_discovery.httpx, "get", lambda *a, **k: Response())
    assert research_discovery.discover_public_feed_items() == []
