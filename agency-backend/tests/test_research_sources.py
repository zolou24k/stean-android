from pydantic import ValidationError
import pytest

from app.research_sources import ResearchSourceCreate, validate_public_https_url


def test_research_source_accepts_public_https_url():
    payload = ResearchSourceCreate(
        job_id="creator-job-123",
        source_url="https://www.example.com/research/article",
        title="Example research article",
        source_type="web",
        summary="A short source note.",
    )
    assert payload.source_url.startswith("https://")
    assert payload.source_type == "web"


@pytest.mark.parametrize("url", [
    "http://example.com/article",
    "https://localhost/private",
    "https://127.0.0.1/internal",
    "https://10.0.0.1/internal",
    "https://user:password@example.com/article",
    "file:///etc/passwd",
])
def test_research_source_rejects_unsafe_urls(url):
    with pytest.raises((ValueError, ValidationError)):
        validate_public_https_url(url)


def test_research_source_rejects_unknown_source_type():
    with pytest.raises(ValidationError):
        ResearchSourceCreate(
            job_id="creator-job-123",
            source_url="https://www.example.com/article",
            title="Example article",
            source_type="unknown",
        )
