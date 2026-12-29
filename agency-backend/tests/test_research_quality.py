from datetime import datetime, timezone
from types import SimpleNamespace

from app.research_quality import score_source, _tokens


def test_source_quality_rewards_official_domains_and_recent_dates():
    source = SimpleNamespace(id="src-1", source_url="https://www.cdc.gov/example",
        title="Health guidance", source_type="official",
        published_at=datetime.now(timezone.utc).isoformat())
    result = score_source(source)
    assert result["quality_score"] >= 70
    assert result["score_is_heuristic"] is True


def test_source_quality_does_not_treat_video_as_fact_authority():
    source = SimpleNamespace(id="src-2", source_url="https://www.youtube.com/watch?v=abc",
        title="Video", source_type="video", published_at="")
    result = score_source(source)
    assert result["quality_score"] < 50
    assert "not automatically factual evidence" in " ".join(result["reasons"])


def test_tokenizer_removes_common_words():
    assert _tokens("The latest public research about climate change") == {"latest", "public", "research", "climate", "change"}
