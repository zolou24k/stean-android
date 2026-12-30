import os

from app import creator_readiness


def test_readiness_never_claims_pipeline_is_complete(monkeypatch):
    for key in list(os.environ):
        if key.startswith("BMO_"):
            monkeypatch.delenv(key, raising=False)
    report = creator_readiness.creator_readiness()
    assert report["ready_to_generate_and_publish"] is False
    assert report["configuration_score"]["configured"] == 0
    ids = {item["id"] for item in report["implementation"]}
    assert {"web_research", "youtube_comments", "youtube_analytics", "media_generation", "youtube_upload", "approval_ui"} <= ids
    assert next(x for x in report["implementation"] if x["id"] == "trend_signals")["implemented"] is True
    assert next(x for x in report["implementation"] if x["id"] == "configured_public_feeds")["implemented"] is True
    implemented = {"trend_signals", "configured_public_feeds", "source_quality_scoring", "claim_support_screening", "local_slideshow_render", "owner_supplied_srt_captions", "scheduled_research", "bounded_page_retrieval"}
    assert all(x["implemented"] is (x["id"] in implemented) for x in report["implementation"])


def test_readiness_reports_presence_without_exposing_secret(monkeypatch):
    monkeypatch.setenv("BMO_OPENROUTER_API_KEY", "do-not-return-this")
    monkeypatch.setenv("BMO_VIDEO_API_KEY", "video-secret")
    monkeypatch.setenv("BMO_VIDEO_API_BASE", "https://video.example/v1")
    monkeypatch.setenv("BMO_YOUTUBE_CLIENT_ID", "client-id")
    monkeypatch.setenv("BMO_YOUTUBE_CLIENT_SECRET", "oauth-secret")
    report = creator_readiness.creator_readiness()
    rendered = repr(report)
    assert "do-not-return-this" not in rendered
    assert "video-secret" not in rendered
    assert "oauth-secret" not in rendered
    assert next(x for x in report["configuration"] if x["id"] == "text_ai")["configured"] is True
    assert next(x for x in report["configuration"] if x["id"] == "youtube_oauth_app")["configured"] is True
