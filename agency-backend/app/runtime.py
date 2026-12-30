"""Durable BMO agent runtime: task queue, agent routing, schedules, and approval gates.

This runtime coordinates bounded internal tasks. It does not execute arbitrary code,
publish content, send messages, spend money, alter accounts, or deploy software.
External/provider execution adapters remain disabled until separately implemented.
"""
import asyncio
import logging
from datetime import datetime, timedelta, timezone
from enum import Enum
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Boolean, DateTime, Integer, JSON, String, Text, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import require_token
from .db import Base, get_db, SessionLocal
from .models import AuditEvent

router = APIRouter(prefix="/api/v1/runtime", tags=["agent-runtime"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc_aware(value: datetime) -> datetime:
    """Normalize SQLite's naive DateTime values and aware DB values to UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class TaskState(str, Enum):
    queued = "queued"
    pending_approval = "pending_approval"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class AgentTask(Base):
    __tablename__ = "bmo_runtime_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    task_type: Mapped[str] = mapped_column(String(60), index=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    assigned_agent: Mapped[str] = mapped_column(String(40), default="CAESAR", index=True)
    state: Mapped[str] = mapped_column(String(30), default="queued", index=True)
    priority: Mapped[int] = mapped_column(Integer, default=50, index=True)
    requires_approval: Mapped[bool] = mapped_column(Boolean, default=False)
    approval_status: Mapped[str] = mapped_column(String(30), default="not_required")
    idempotency_key: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    lease_owner: Mapped[str] = mapped_column(String(80), default="")
    lease_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    result: Mapped[dict] = mapped_column(JSON, default=dict)
    error_summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AgentOrchestration(Base):
    __tablename__ = "bmo_agent_orchestrations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    goal: Mapped[str] = mapped_column(String(1000))
    task_ids: Mapped[list] = mapped_column(JSON, default=list)
    state: Mapped[str] = mapped_column(String(30), default="queued", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AgentSchedule(Base):
    __tablename__ = "bmo_runtime_schedules"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(120))
    task_type: Mapped[str] = mapped_column(String(60))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    assigned_agent: Mapped[str] = mapped_column(String(40), default="CAESAR")
    interval_minutes: Mapped[int] = mapped_column(Integer)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    next_run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


AGENTS = [
    {"id": "BMO", "role": "user_interface", "description": "User-facing assistant and status presenter."},
    {"id": "CAESAR", "role": "coordinator", "description": "Plans work, assigns agents, tracks tasks and dependencies."},
    {"id": "VEGAPUNK", "role": "independent_reviewer", "description": "Independent research and technical review; separate from Caesar."},
    {"id": "MUSE_SPARK", "role": "reasoning_and_creative", "description": "Structures reasoning, creative concepts, and model selection."},
    {"id": "SENTINEL", "role": "security_and_approvals", "description": "Checks permissions, approval gates, and audit requirements."},
]

# Only internal, bounded workflow tasks are eligible for worker claiming.
SAFE_TASK_TYPES = {"plan", "research_digest", "quality_review", "status_report", "agent_handoff"}
SENSITIVE_TASK_TYPES = {"source_edit", "publish", "external_message", "purchase", "payment", "account_change", "deploy"}


class TaskCreate(BaseModel):
    task_type: str = Field(min_length=2, max_length=60)
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=8000)
    payload: dict = Field(default_factory=dict)
    assigned_agent: str = Field(default="CAESAR", pattern="^(BMO|CAESAR|VEGAPUNK|MUSE_SPARK|SENTINEL)$")
    priority: int = Field(default=50, ge=1, le=100)
    idempotency_key: str | None = Field(default=None, max_length=120)
    max_attempts: int = Field(default=3, ge=1, le=8)


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    task_type: str
    title: str
    description: str
    payload: dict
    assigned_agent: str
    state: str
    priority: int
    requires_approval: bool
    approval_status: str
    idempotency_key: str | None
    attempts: int
    max_attempts: int
    lease_owner: str
    lease_expires_at: datetime | None
    result: dict
    error_summary: str
    created_at: datetime
    updated_at: datetime


class OrchestrationTaskSpec(BaseModel):
    task_type: str = Field(pattern="^(plan|research_digest|quality_review|status_report|agent_handoff)$")
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=4000)
    payload: dict = Field(default_factory=dict)
    assigned_agent: str = Field(pattern="^(CAESAR|VEGAPUNK|MUSE_SPARK|SENTINEL)$")
    priority: int = Field(default=50, ge=1, le=100)


class OrchestrationCreate(BaseModel):
    goal: str = Field(min_length=5, max_length=1000)
    tasks: list[OrchestrationTaskSpec] = Field(min_length=2, max_length=10)


class ScheduleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    task_type: str = Field(pattern="^(plan|research_digest|quality_review|status_report|agent_handoff)$")
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(default="", max_length=8000)
    payload: dict = Field(default_factory=dict)
    assigned_agent: str = Field(default="CAESAR", pattern="^(BMO|CAESAR|VEGAPUNK|MUSE_SPARK|SENTINEL)$")
    interval_minutes: int = Field(ge=5, le=10080)


class ScheduleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    task_type: str
    title: str
    description: str
    payload: dict
    assigned_agent: str
    interval_minutes: int
    enabled: bool
    next_run_at: datetime
    last_run_at: datetime | None
    created_at: datetime


def _audit(db: Session, action: str, target_id: str, details: str) -> None:
    db.add(AuditEvent(action=action, target_id=target_id, details=details))


@router.get("/agents", dependencies=[Depends(require_token)])
def runtime_agents():
    return {"mode": "coordinated_runtime", "external_actions_enabled": False, "agents": AGENTS}


@router.post("/tasks", response_model=TaskRead, status_code=202, dependencies=[Depends(require_token)])
def create_task(payload: TaskCreate, db: Session = Depends(get_db)):
    if payload.task_type not in SAFE_TASK_TYPES | SENSITIVE_TASK_TYPES:
        raise HTTPException(status_code=422, detail="Unsupported runtime task type.")
    if payload.idempotency_key:
        existing = db.scalars(select(AgentTask).where(AgentTask.idempotency_key == payload.idempotency_key)).first()
        if existing:
            return existing
    sensitive = payload.task_type in SENSITIVE_TASK_TYPES
    task = AgentTask(
        task_type=payload.task_type, title=payload.title.strip(), description=payload.description,
        payload=payload.payload, assigned_agent=payload.assigned_agent, priority=payload.priority,
        requires_approval=sensitive, approval_status="pending" if sensitive else "not_required",
        state=TaskState.pending_approval.value if sensitive else TaskState.queued.value,
        idempotency_key=payload.idempotency_key, max_attempts=payload.max_attempts,
    )
    db.add(task)
    _audit(db, "runtime.task.created", task.id,
           f"Task type={task.task_type}; state={task.state}; external action execution is disabled.")
    db.commit()
    db.refresh(task)
    return task


@router.get("/tasks", response_model=list[TaskRead], dependencies=[Depends(require_token)])
def list_tasks(state: TaskState | None = None, limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    stmt = select(AgentTask).order_by(AgentTask.priority.asc(), AgentTask.created_at.asc()).limit(limit)
    if state:
        stmt = stmt.where(AgentTask.state == state.value)
    return list(db.scalars(stmt).all())


@router.post("/tasks/{task_id}/approve", response_model=TaskRead, dependencies=[Depends(require_token)])
def approve_task(task_id: str, db: Session = Depends(get_db)):
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Runtime task not found.")
    if not task.requires_approval or task.state != TaskState.pending_approval.value:
        raise HTTPException(status_code=409, detail="Task is not awaiting owner approval.")
    # Approval records authorization only; it does not enable unsupported external adapters.
    task.approval_status = "approved"
    task.state = TaskState.queued.value
    task.updated_at = utc_now()
    _audit(db, "runtime.task.owner_approved", task.id, "Owner approval recorded; execution remains limited to implemented safe handlers.")
    db.commit()
    db.refresh(task)
    return task


@router.post("/tasks/{task_id}/claim", response_model=TaskRead, dependencies=[Depends(require_token)])
def claim_task(task_id: str, worker_id: str = Query(min_length=2, max_length=80), db: Session = Depends(get_db)):
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Runtime task not found.")
    now = utc_now()
    if task.state == TaskState.running.value and task.lease_expires_at and _as_utc_aware(task.lease_expires_at) > now:
        raise HTTPException(status_code=409, detail="Task already has an active worker lease.")
    if task.state not in {TaskState.queued.value, TaskState.running.value}:
        raise HTTPException(status_code=409, detail="Task is not claimable.")
    if task.task_type not in SAFE_TASK_TYPES:
        raise HTTPException(status_code=403, detail="No execution adapter is enabled for this task type.")
    if task.attempts >= task.max_attempts:
        task.state = TaskState.failed.value
        task.error_summary = "Maximum attempts reached."
        db.commit()
        raise HTTPException(status_code=409, detail="Task has exhausted its retry limit.")
    task.state = TaskState.running.value
    task.lease_owner = worker_id
    task.lease_expires_at = now + timedelta(minutes=2)
    task.attempts += 1
    task.updated_at = now
    _audit(db, "runtime.task.claimed", task.id, f"Claimed by worker={worker_id}; attempt={task.attempts}.")
    db.commit()
    db.refresh(task)
    return task


@router.post("/tasks/{task_id}/heartbeat", response_model=TaskRead, dependencies=[Depends(require_token)])
def heartbeat_task(task_id: str, worker_id: str = Query(min_length=2, max_length=80), db: Session = Depends(get_db)):
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Runtime task not found.")
    if task.state != TaskState.running.value or task.lease_owner != worker_id:
        raise HTTPException(status_code=409, detail="Worker does not own an active task lease.")
    task.lease_expires_at = utc_now() + timedelta(minutes=2)
    task.updated_at = utc_now()
    db.commit()
    db.refresh(task)
    return task


@router.post("/tasks/{task_id}/complete", response_model=TaskRead, dependencies=[Depends(require_token)])
def complete_task(task_id: str, result: dict, worker_id: str = Query(min_length=2, max_length=80), db: Session = Depends(get_db)):
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Runtime task not found.")
    if task.state != TaskState.running.value or task.lease_owner != worker_id:
        raise HTTPException(status_code=409, detail="Worker does not own an active task lease.")
    if task.task_type not in SAFE_TASK_TYPES:
        raise HTTPException(status_code=403, detail="No execution adapter is enabled for this task type.")
    task.result = result
    task.state = TaskState.completed.value
    task.lease_owner = ""
    task.lease_expires_at = None
    task.updated_at = utc_now()
    _audit(db, "runtime.task.completed", task.id, "Internal task completed by its leased worker.")
    db.commit()
    db.refresh(task)
    return task


@router.post("/tasks/{task_id}/fail", response_model=TaskRead, dependencies=[Depends(require_token)])
def fail_task(task_id: str, worker_id: str = Query(min_length=2, max_length=80), error: str = Query(default="Worker failed.", max_length=2000), db: Session = Depends(get_db)):
    task = db.get(AgentTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Runtime task not found.")
    if task.state != TaskState.running.value or task.lease_owner != worker_id:
        raise HTTPException(status_code=409, detail="Worker does not own an active task lease.")
    task.error_summary = error
    task.state = TaskState.queued.value if task.attempts < task.max_attempts else TaskState.failed.value
    task.lease_owner = ""
    task.lease_expires_at = None
    task.updated_at = utc_now()
    _audit(db, "runtime.task.failed", task.id, f"Worker failure recorded; next_state={task.state}.")
    db.commit()
    db.refresh(task)
    return task


@router.post("/orchestrations", dependencies=[Depends(require_token)])
def create_orchestration(payload: OrchestrationCreate, db: Session = Depends(get_db)):
    """Fan one goal out to independent specialist tasks coordinated by Caesar."""
    run = AgentOrchestration(goal=payload.goal.strip(), task_ids=[], state="queued")
    db.add(run)
    db.flush()
    tasks = []
    for spec in payload.tasks:
        task = AgentTask(
            task_type=spec.task_type, title=spec.title.strip(), description=spec.description,
            payload={**spec.payload, "orchestration_id": run.id, "orchestration_goal": run.goal},
            assigned_agent=spec.assigned_agent, priority=spec.priority,
            state=TaskState.queued.value, approval_status="not_required",
        )
        db.add(task)
        tasks.append(task)
    db.flush()
    run.task_ids = [task.id for task in tasks]
    _audit(db, "runtime.orchestration.created", run.id,
           f"Caesar created {len(tasks)} specialist tasks; tasks remain queued until a worker claims them.")
    db.commit()
    db.refresh(run)
    return {"id": run.id, "goal": run.goal, "state": run.state, "task_ids": run.task_ids,
            "tasks": [{"id": task.id, "assigned_agent": task.assigned_agent, "task_type": task.task_type,
                       "state": task.state} for task in tasks]}


@router.get("/orchestrations/{orchestration_id}", dependencies=[Depends(require_token)])
def get_orchestration(orchestration_id: str, db: Session = Depends(get_db)):
    run = db.get(AgentOrchestration, orchestration_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Orchestration not found.")
    tasks = [db.get(AgentTask, task_id) for task_id in run.task_ids]
    tasks = [task for task in tasks if task is not None]
    states = [task.state for task in tasks]
    if states and all(state == TaskState.completed.value for state in states):
        run.state = "completed"
    elif any(state == TaskState.failed.value for state in states):
        run.state = "needs_attention"
    elif any(state == TaskState.running.value for state in states):
        run.state = "running"
    else:
        run.state = "queued"
    run.updated_at = utc_now()
    db.commit()
    return {"id": run.id, "goal": run.goal, "state": run.state,
            "tasks": [{"id": task.id, "title": task.title, "assigned_agent": task.assigned_agent,
                       "state": task.state, "result": task.result, "error_summary": task.error_summary}
                      for task in tasks]}


def _run_builtin_handler(task: AgentTask, db: Session) -> dict:
    """Execute only bounded, deterministic local handlers; no network or external side effects."""
    if task.task_type == "plan":
        return {
            "handler": "local_plan_template",
            "goal": task.title,
            "context": task.description,
            "assigned_agent": task.assigned_agent,
            "steps": [
                "Clarify the intended outcome and constraints.",
                "Break the work into small, independently verifiable tasks.",
                "Identify required inputs, dependencies, and risks.",
                "Define a completion check for each task.",
                "Return for owner review before any external or irreversible action.",
            ],
            "note": "Template-generated plan; no live model was called.",
        }
    if task.task_type == "quality_review":
        return {
            "handler": "local_quality_checklist",
            "subject": task.title,
            "checks": [
                "Source provenance and factual accuracy",
                "Privacy, consent, and rights",
                "Safety and platform-rule compliance",
                "Honest claims and clear synthetic-media disclosure where applicable",
                "Owner approval before external action",
            ],
            "note": "Checklist only; no claim of factual verification.",
        }
    if task.task_type == "status_report":
        counts = {
            state.value: db.scalar(select(func.count()).select_from(AgentTask).where(AgentTask.state == state.value)) or 0
            for state in TaskState
        }
        return {"handler": "local_runtime_status", "task_counts": counts, "note": "Counts reflect the runtime database at execution time."}
    if task.task_type == "agent_handoff":
        return {
            "handler": "local_agent_handoff",
            "assigned_agent": task.assigned_agent,
            "handoff_summary": task.description or task.title,
            "note": "Routing metadata recorded; no separate model process was started.",
        }
    raise HTTPException(status_code=503, detail="No approved research connector or live AI handler is configured for this task type.")


@router.post("/worker/run-next", dependencies=[Depends(require_token)])
def run_next_internal_task(worker_id: str = Query(min_length=2, max_length=80), db: Session = Depends(get_db)):
    """Run one bounded local task. Research and provider-backed tasks stay blocked."""
    now = utc_now()
    task = db.scalars(
        select(AgentTask)
        .where(AgentTask.state == TaskState.queued.value, AgentTask.task_type.in_(SAFE_TASK_TYPES))
        .order_by(AgentTask.priority.asc(), AgentTask.created_at.asc())
        .limit(1)
    ).first()
    if task is None:
        return {"status": "idle", "message": "No eligible internal task is queued."}
    task.state = TaskState.running.value
    task.lease_owner = worker_id
    task.lease_expires_at = now + timedelta(minutes=2)
    task.attempts += 1
    task.updated_at = now
    db.commit()
    db.refresh(task)
    try:
        result = _run_builtin_handler(task, db)
        task.result = result
        task.state = TaskState.completed.value
        task.error_summary = ""
        status = "completed"
    except HTTPException as exc:
        task.state = TaskState.failed.value
        task.error_summary = str(exc.detail)
        task.result = {"handler": "unavailable", "reason": str(exc.detail)}
        status = "blocked"
    finally:
        task.lease_owner = ""
        task.lease_expires_at = None
        task.updated_at = utc_now()
        _audit(db, "runtime.task.local_worker_finished", task.id,
               f"Worker={worker_id}; outcome={task.state}; no external side effects.")
        db.commit()
        db.refresh(task)
    return {"status": status, "task": TaskRead.model_validate(task).model_dump(mode="json")}


@router.post("/worker/run-ai-next", dependencies=[Depends(require_token)])
async def run_next_ai_task(worker_id: str = Query(min_length=2, max_length=80), db: Session = Depends(get_db)):
    """Run one approved internal task through a configured encrypted-vault AI provider."""
    from . import provider

    task = db.scalars(
        select(AgentTask)
        .where(
            AgentTask.state == TaskState.queued.value,
            AgentTask.task_type.in_(SAFE_TASK_TYPES),
            AgentTask.attempts < AgentTask.max_attempts,
        )
        .order_by(AgentTask.priority.asc(), AgentTask.created_at.asc())
        .limit(1)
    ).first()
    if task is None:
        return {"status": "idle", "message": "No eligible internal AI task is queued."}
    task.state = TaskState.running.value
    task.lease_owner = worker_id
    task.lease_expires_at = utc_now() + timedelta(minutes=3)
    task.attempts += 1
    task.updated_at = utc_now()
    db.commit()
    db.refresh(task)
    try:
        result = await asyncio.to_thread(
            provider.generate_agent_task_response,
            task_type=task.task_type,
            title=task.title,
            description=task.description,
            payload=task.payload or {},
            assigned_agent=task.assigned_agent,
        )
        task.result = result
        task.state = TaskState.completed.value
        task.error_summary = ""
        outcome = "completed"
    except provider.ProviderNotConfigured as exc:
        task.state = TaskState.queued.value
        task.error_summary = str(exc)
        outcome = "provider_not_configured"
    except provider.ProviderFailure as exc:
        task.state = TaskState.queued.value if task.attempts < task.max_attempts else TaskState.failed.value
        task.error_summary = str(exc)
        outcome = "retry_queued" if task.state == TaskState.queued.value else "failed"
    finally:
        task.lease_owner = ""
        task.lease_expires_at = None
        task.updated_at = utc_now()
        _audit(db, "runtime.task.ai_worker_finished", task.id,
               f"Worker={worker_id}; outcome={task.state}; external actions disabled.")
        db.commit()
        db.refresh(task)
    if outcome == "provider_not_configured":
        raise HTTPException(status_code=503, detail="No encrypted-vault AI provider is configured; task remains queued.")
    return {"status": outcome, "task": TaskRead.model_validate(task).model_dump(mode="json")}


@router.post("/schedules", response_model=ScheduleRead, status_code=201, dependencies=[Depends(require_token)])
def create_schedule(payload: ScheduleCreate, db: Session = Depends(get_db)):
    schedule = AgentSchedule(**payload.model_dump(), next_run_at=utc_now() + timedelta(minutes=payload.interval_minutes))
    db.add(schedule)
    _audit(db, "runtime.schedule.created", schedule.id, f"Schedule interval={payload.interval_minutes} minutes; task creation occurs on scheduler tick.")
    db.commit()
    db.refresh(schedule)
    return schedule


@router.get("/schedules", response_model=list[ScheduleRead], dependencies=[Depends(require_token)])
def list_schedules(db: Session = Depends(get_db)):
    return list(db.scalars(select(AgentSchedule).order_by(AgentSchedule.next_run_at)).all())


def _dispatch_due_schedules(db: Session, now: datetime) -> tuple[int, int]:
    due = list(db.scalars(select(AgentSchedule).where(
        AgentSchedule.enabled.is_(True), AgentSchedule.next_run_at <= now
    ).order_by(AgentSchedule.next_run_at).limit(50)).all())
    created = 0
    for schedule in due:
        task = AgentTask(
            task_type=schedule.task_type, title=schedule.title, description=schedule.description,
            payload=schedule.payload, assigned_agent=schedule.assigned_agent, priority=50,
            state=TaskState.queued.value, approval_status="not_required",
            idempotency_key=f"schedule:{schedule.id}:{int(schedule.next_run_at.timestamp())}",
        )
        db.add(task)
        schedule.last_run_at = now
        schedule.next_run_at = now + timedelta(minutes=schedule.interval_minutes)
        _audit(db, "runtime.schedule.dispatched", schedule.id, f"Created internal task {task.id}.")
        created += 1
    return len(due), created


async def background_scheduler_loop(poll_seconds: int = 15) -> None:
    """Single-process scheduler loop; durable schedule/task records survive restarts."""
    while True:
        db = SessionLocal()
        try:
            _dispatch_due_schedules(db, utc_now())
            db.commit()
        except Exception:
            db.rollback()
            logging.getLogger("bmo.runtime").exception("Background scheduler tick failed")
        finally:
            db.close()
        await asyncio.sleep(poll_seconds)


@router.post("/scheduler/tick", dependencies=[Depends(require_token)])
def scheduler_tick(db: Session = Depends(get_db)):
    due_count, created = _dispatch_due_schedules(db, utc_now())
    db.commit()
    return {"due_schedules": due_count, "tasks_created": created, "scheduler_mode": "durable_tick", "background_scheduler_enabled": True}


@router.get("/status", dependencies=[Depends(require_token)])
def runtime_status(db: Session = Depends(get_db)):
    counts = {}
    for state in TaskState:
        counts[state.value] = db.scalar(select(func.count()).select_from(AgentTask).where(AgentTask.state == state.value)) or 0
    return {
        "runtime": "durable_queue",
        "agents_registered": len(AGENTS),
        "task_counts": counts,
        "scheduler": "persistent schedules; background tick loop active when backend lifespan is running",
        "live_model_execution": False,
        "external_actions_enabled": False,
        "owner_approval_gates": True,
    }
