import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from .auth import require_token
from .db import Base, engine, get_db
from .models import AgencyJob, AuditEvent, Prospect
from .schemas import JobCreate, JobRead, ProspectCreate, ProspectRead
from .creator import router as creator_router
from .agent_factory import router as agent_factory_router
from .provider_vault import router as provider_vault_router
from .model_router import router as model_router
from .runtime import router as runtime_router, background_scheduler_loop
from .revenue import router as revenue_router
from .model_catalog import MODEL_CATALOG
from . import model_discovery, creator_readiness, system_readiness, activation
from .research_sources import router as research_sources_router, ResearchSource
from . import research_discovery
from .research_quality import router as research_quality_router
from .research_evidence import router as research_evidence_router
from .research_intelligence import router as research_intelligence_router
from .youtube_oauth import router as youtube_oauth_router
from .business_trust import router as business_trust_router, payments_router as payment_monitor_router
from .media_render import router as media_render_router
from .speech import router as speech_router

API_TOKEN = os.getenv("BMO_AGENCY_API_TOKEN", "")
ALLOWED_JOB_TYPES = {"discover", "verify", "qualify", "build_demo", "test_demo", "publish_demo", "prepare_outreach"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    scheduler_task = asyncio.create_task(background_scheduler_loop())
    try:
        yield
    finally:
        scheduler_task.cancel()
        try:
            await scheduler_task
        except asyncio.CancelledError:
            pass


app = FastAPI(title="BMO Agency Backend", version="0.1.0", description="Initial API and durable records; provider actions are not connected.", lifespan=lifespan)
# The Android app loads a bundled file:// dashboard (Origin: null). The API
# authenticates every private route with its bearer token; CORS enables that
# dashboard to call the API without embedding credentials in the APK.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)



@app.get("/health")
def health():
    return {"status": "ok", "service": "bmo-agency-backend", "version": app.version, "integrations": "mock/not configured"}


@app.post("/api/v1/prospects", response_model=ProspectRead, status_code=201, dependencies=[Depends(require_token)])
def create_prospect(payload: ProspectCreate, db: Session = Depends(get_db)):
    name_key = payload.business_name.casefold().strip()
    existing = db.scalars(select(Prospect).where(Prospect.business_name.ilike(name_key))).first()
    if existing:
        raise HTTPException(status_code=409, detail="A prospect with this normalized business name already exists; review/update the existing record.")
    prospect = Prospect(**payload.model_dump(mode="json"))
    db.add(prospect)
    db.add(AuditEvent(action="prospect.created", target_id=prospect.id, details="Prospect record created via authenticated API."))
    db.commit()
    db.refresh(prospect)
    return prospect


@app.get("/api/v1/prospects", response_model=list[ProspectRead], dependencies=[Depends(require_token)])
def list_prospects(stage: str | None = None, limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    stmt = select(Prospect).order_by(Prospect.created_at.desc()).limit(limit)
    if stage:
        stmt = stmt.where(Prospect.stage == stage)
    return list(db.scalars(stmt).all())


@app.post("/api/v1/jobs", response_model=JobRead, status_code=202, dependencies=[Depends(require_token)])
def enqueue_job(payload: JobCreate, db: Session = Depends(get_db)):
    if payload.idempotency_key:
        existing = db.scalars(select(AgencyJob).where(AgencyJob.idempotency_key == payload.idempotency_key)).first()
        if existing:
            return existing
    if payload.entity_id and payload.job_type != "discover":
        if db.get(Prospect, payload.entity_id) is None:
            raise HTTPException(status_code=404, detail="Prospect not found for this job.")
    job = AgencyJob(**payload.model_dump())
    db.add(job)
    db.add(AuditEvent(action="job.queued", target_id=job.id, details=f"Job type={job.job_type}; queued only, no worker/provider action executed."))
    db.commit()
    db.refresh(job)
    return job


@app.get("/api/v1/jobs", response_model=list[JobRead], dependencies=[Depends(require_token)])
def list_jobs(state: str | None = None, limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    stmt = select(AgencyJob).order_by(AgencyJob.created_at.desc()).limit(limit)
    if state:
        stmt = stmt.where(AgencyJob.state == state)
    return list(db.scalars(stmt).all())




@app.get("/api/v1/brain/catalog", dependencies=[Depends(require_token)])
def list_brain_model_capabilities(task: str | None = None):
    """Return starter task/model capability metadata; no model downloads are triggered."""
    items = MODEL_CATALOG
    if task:
        items = [item for item in items if task in item["task_families"]]
    return {"mode": "catalog_only", "auto_download_enabled": False, "items": items}



@app.get("/api/v1/brain/discover", dependencies=[Depends(require_token)])
def discover_brain_models(task: str = "text-generation", query: str = "", limit: int = Query(default=20, ge=1, le=30)):
    """Query public Hugging Face model metadata; discovery never downloads or installs."""
    try:
        items = model_discovery.discover_models(task=task, query=query, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except model_discovery.DiscoveryFailure as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    return {"mode": "live_discovery_only", "download_enabled": False, "items": items}


@app.get("/api/v1/providers/status", dependencies=[Depends(require_token)])
def provider_setup_status():
    """Show configured provider key presence only; never return secret values."""
    from .provider_profiles import provider_status
    return provider_status()

app.include_router(activation.router)\napp.include_router(creator_router)
app.include_router(agent_factory_router)
app.include_router(provider_vault_router)
app.include_router(model_router)
app.include_router(runtime_router)
app.include_router(revenue_router)
app.include_router(research_sources_router)
app.include_router(research_quality_router)
app.include_router(research_evidence_router)
app.include_router(research_intelligence_router)
app.include_router(youtube_oauth_router)
app.include_router(business_trust_router)
app.include_router(payment_monitor_router)
app.include_router(media_render_router)
app.include_router(speech_router)


@app.get("/api/v1/creator/research/trends", dependencies=[Depends(require_token)])
def get_creator_daily_trends(limit: int = Query(default=20, ge=1, le=50)):
    """Return public Google Trends signals; this is ideation data, not fact verification."""
    try:
        items = research_discovery.discover_daily_trends(limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except research_discovery.ResearchDiscoveryFailure as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    return {
        "source": "Google Trends public US daily RSS",
        "signal_only": True,
        "fact_verified": False,
        "items": items,
    }



@app.get("/api/v1/creator/research/discover", dependencies=[Depends(require_token)])
def discover_creator_research(
    limit: int = Query(default=30, ge=1, le=100),
    job_id: str | None = None,
    db: Session = Depends(get_db),
):
    """Collect public trend/video/community feed signals; optionally attach provenance to a Creator job."""
    from .creator import CreatorJob
    if job_id and db.get(CreatorJob, job_id) is None:
        raise HTTPException(status_code=404, detail="Creator job not found.")
    try:
        result = research_discovery.discover_research_signals(limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except research_discovery.ResearchDiscoveryFailure as exc:
        raise HTTPException(status_code=502, detail=str(exc))

    recorded = 0
    duplicates = 0
    if job_id:
        for item in result["items"]:
            existing = db.scalars(select(ResearchSource).where(
                ResearchSource.job_id == job_id,
                ResearchSource.source_url == item["source_url"],
            )).first()
            if existing:
                duplicates += 1
                continue
            db.add(ResearchSource(
                job_id=job_id,
                source_url=item["source_url"],
                title=item["title"][:500],
                source_type=item["source_type"],
                published_at=item.get("published_at", ""),
                summary=item["interpretation"],
                relevance_note="Discovered public signal; independently verify claims before using as factual support.",
            ))
            recorded += 1
        if recorded:
            db.add(AuditEvent(
                action="creator.research.discovery_recorded",
                target_id=job_id,
                details=f"Recorded {recorded} public discovery signals; skipped {duplicates} duplicates. No fact verification performed.",
            ))
        db.commit()

    return {
        **result,
        "job_id": job_id,
        "recorded_to_job": recorded,
        "duplicates_skipped": duplicates,
        "discovery_scope": "Google Trends US RSS plus explicitly configured public YouTube channel and Reddit community RSS feeds.",
    }


@app.get("/api/v1/creator/readiness", dependencies=[Depends(require_token)])
def get_creator_readiness():
    """Report creator pipeline blockers without exposing credentials or implying readiness."""
    return creator_readiness.creator_readiness()


@app.get("/api/v1/system/readiness", dependencies=[Depends(require_token)])
def get_system_readiness():
    """Report backend and Android-shell readiness without exposing secrets."""
    return system_readiness.system_readiness()
