"""Transparent heuristic source scoring and cross-source claim support checks.

This module never fetches pages or declares facts true. It assesses provenance metadata
and lexical support across separately hosted sources, then leaves final verification
to a human/editor or a future reviewed fact-checking provider.
"""
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import require_token
from .db import get_db
from .creator import CreatorJob
from .research_sources import ResearchSource

router = APIRouter(prefix="/api/v1/creator/research", tags=["creator-research-quality"])

OFFICIAL_SUFFIXES = (".gov", ".edu")
HIGH_TRUST_DOMAINS = {"who.int", "www.who.int", "un.org", "www.un.org", "data.gov"}
STOPWORDS = {"the","a","an","about","after","again","also","among","because","before","being","between","could","does","during","from","have","into","more","most","other","over","said","should","some","such","than","that","their","them","then","there","these","they","this","those","through","under","were","what","when","where","which","while","with","would","your","will","been","were","that","video","source"}


def _tokens(value: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]{3,}", (value or "").lower()) if word not in STOPWORDS}


def score_source(source: ResearchSource, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    host = (urlsplit(source.source_url).hostname or "").lower().rstrip(".")
    score = 20
    reasons = ["Recorded HTTPS source with provenance metadata."]
    if host in HIGH_TRUST_DOMAINS or host.endswith(OFFICIAL_SUFFIXES):
        score += 35
        reasons.append("Official/government/education domain signal.")
    elif host.endswith(".org"):
        score += 12
        reasons.append("Organization-domain signal; ownership still needs checking.")
    elif source.source_type == "paper":
        score += 18
        reasons.append("Research-paper source type; publication quality still needs checking.")
    elif source.source_type == "official":
        score += 15
        reasons.append("Marked official by the recorder; issuer not independently authenticated.")
    elif source.source_type == "video":
        score += 5
        reasons.append("Public video is useful for format discovery, not automatically factual evidence.")
    else:
        reasons.append("General/community source; corroboration is important.")
    if source.published_at:
        try:
            published = datetime.fromisoformat(source.published_at.replace("Z", "+00:00"))
            age_days = max(0, (now - published.astimezone(timezone.utc)).days)
            if age_days <= 30:
                score += 15
                reasons.append("Published within 30 days.")
            elif age_days <= 365:
                score += 8
                reasons.append("Published within one year.")
            else:
                reasons.append("Older source; check whether the claim has changed.")
        except ValueError:
            reasons.append("Publication date could not be parsed.")
    else:
        reasons.append("No publication date recorded.")
    return {"source_id": source.id, "source_url": source.source_url, "title": source.title,
            "source_type": source.source_type, "domain": host, "quality_score": min(score, 100),
            "score_is_heuristic": True, "reasons": reasons}


class ClaimCheckRequest(BaseModel):
    job_id: str = Field(min_length=1, max_length=36)
    claims: list[str] = Field(min_length=1, max_length=20)
    minimum_distinct_hosts: int = Field(default=2, ge=2, le=5)


@router.get("/quality", dependencies=[Depends(require_token)])
def get_research_quality(job_id: str, db: Session = Depends(get_db)):
    if db.get(CreatorJob, job_id) is None:
        raise HTTPException(status_code=404, detail="Creator job not found.")
    sources = list(db.scalars(select(ResearchSource).where(ResearchSource.job_id == job_id)).all())
    ranked = sorted((score_source(source) for source in sources), key=lambda item: item["quality_score"], reverse=True)
    return {"job_id": job_id, "items": ranked, "scoring_method": "Heuristic metadata score; not a source-authenticity or truth determination."}


@router.post("/claim-check", dependencies=[Depends(require_token)])
def check_claim_support(payload: ClaimCheckRequest, db: Session = Depends(get_db)):
    if db.get(CreatorJob, payload.job_id) is None:
        raise HTTPException(status_code=404, detail="Creator job not found.")
    sources = list(db.scalars(select(ResearchSource).where(ResearchSource.job_id == payload.job_id)).all())
    # Retrieved page snapshots contribute text to screening, but never constitute verification.
    from .research_evidence import ResearchSnapshot
    snapshots = list(db.scalars(select(ResearchSnapshot).where(ResearchSnapshot.job_id == payload.job_id)).all())
    snapshots_by_source: dict[str, list[ResearchSnapshot]] = {}
    for snapshot in snapshots:
        snapshots_by_source.setdefault(snapshot.source_id, []).append(snapshot)
    results = []
    for claim in payload.claims:
        claim_tokens = _tokens(claim)
        matches = []
        for source in sources:
            source_snapshots = snapshots_by_source.get(source.id, [])
            page_text = " ".join(item.extracted_text for item in source_snapshots[-2:])
            evidence = _tokens(" ".join([source.title, source.summary, source.relevance_note, page_text]))
            overlap = claim_tokens & evidence
            ratio = len(overlap) / max(1, len(claim_tokens))
            if ratio >= 0.25 and len(overlap) >= 2:
                matches.append({"source_id": source.id, "domain": (urlsplit(source.source_url).hostname or "").lower(),
                                "overlap_terms": sorted(overlap), "support_signal": round(ratio, 3),
                                "quality_score": score_source(source)["quality_score"],\n                                "retrieved_snapshot_count": len(source_snapshots),\n                                "evidence_text_used": "page_snapshot" if source_snapshots else "recorded_metadata_only"})
        domains = sorted({item["domain"] for item in matches})
        supported = len(domains) >= payload.minimum_distinct_hosts
        results.append({"claim": claim, "matching_sources": matches, "distinct_host_count": len(domains),
                        "status": "multi_host_support_signal" if supported else "insufficient_distinct_host_support",
                        "fact_verified": False,
                        "editor_note": "Lexical overlap and distinct domains are screening signals only; open sources, check primary evidence, dates, context, and conflicts before treating this claim as factual."})
    return {"job_id": payload.job_id, "claims": results, "fact_verified": False,
            "method": "Heuristic text overlap across distinct hostnames using recorded metadata and any retrieved page snapshots; this is not semantic fact-checking or a truth judgment."}
