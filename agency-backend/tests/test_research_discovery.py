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
