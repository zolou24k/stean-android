import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["BMO_AGENCY_API_TOKEN"] = "runtime-test-token"

from app.auth import require_token
from app.db import Base, get_db
from app.runtime import AgentTask, AgentSchedule
from app.main import app

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base.metadata.create_all(bind=engine)


def override_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
app.dependency_overrides[require_token] = lambda: None
client = TestClient(app)


@pytest.fixture(autouse=True)
def isolate_test_database_and_auth():
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[require_token] = lambda: None
    yield


def test_runtime_registers_independent_agents():
    response = client.get("/api/v1/runtime/agents")
    assert response.status_code == 200
    agents = {item["id"]: item for item in response.json()["agents"]}
    assert {"BMO", "CAESAR", "VEGAPUNK", "MUSE_SPARK", "SENTINEL"} <= set(agents)
    assert agents["CAESAR"]["role"] == "coordinator"
    assert agents["VEGAPUNK"]["role"] == "independent_reviewer"


def test_safe_task_can_be_queued_claimed_and_completed():
    created = client.post("/api/v1/runtime/tasks", json={
        "task_type": "plan",
        "title": "Plan a bounded internal workflow",
        "assigned_agent": "CAESAR",
        "idempotency_key": "runtime-plan-test-1",
    })
    assert created.status_code == 202
    task_id = created.json()["id"]
    claimed = client.post(f"/api/v1/runtime/tasks/{task_id}/claim?worker_id=worker-test")
    assert claimed.status_code == 200
    assert claimed.json()["state"] == "running"
    completed = client.post(
        f"/api/v1/runtime/tasks/{task_id}/complete?worker_id=worker-test",
        json={"summary": "Plan recorded."},
    )
    assert completed.status_code == 200
    assert completed.json()["state"] == "completed"


def test_sensitive_task_is_held_for_owner_approval_and_never_claimed_as_external_action():
    created = client.post("/api/v1/runtime/tasks", json={
        "task_type": "publish",
        "title": "Publish creator video",
    })
    assert created.status_code == 202
    task_id = created.json()["id"]
    assert created.json()["state"] == "pending_approval"
    assert created.json()["requires_approval"] is True
    assert client.post(f"/api/v1/runtime/tasks/{task_id}/claim?worker_id=worker-test").status_code == 409
    approved = client.post(f"/api/v1/runtime/tasks/{task_id}/approve")
    assert approved.status_code == 200
    # Owner approval records consent, but does not fabricate a publishing adapter.
    assert client.post(f"/api/v1/runtime/tasks/{task_id}/claim?worker_id=worker-test").status_code == 403


def test_worker_lease_is_owned_and_expires():
    created = client.post("/api/v1/runtime/tasks", json={
        "task_type": "research_digest",
        "title": "Prepare internal research digest",
    }).json()
    task_id = created["id"]
    assert client.post(f"/api/v1/runtime/tasks/{task_id}/claim?worker_id=worker-a").status_code == 200
    assert client.post(f"/api/v1/runtime/tasks/{task_id}/heartbeat?worker_id=worker-b").status_code == 409
    assert client.post(f"/api/v1/runtime/tasks/{task_id}/complete?worker_id=worker-b", json={}).status_code == 409


def test_persistent_schedule_creates_internal_task_on_tick():
    schedule = client.post("/api/v1/runtime/schedules", json={
        "name": "Hourly internal status",
        "task_type": "status_report",
        "title": "Create internal status report",
        "interval_minutes": 5,
    })
    assert schedule.status_code == 201
    # Move due time into the past using the test DB to exercise the scheduler.
    from app.runtime import AgentSchedule
    db = TestingSessionLocal()
    try:
        item = db.get(AgentSchedule, schedule.json()["id"])
        from datetime import datetime, timedelta, timezone
        item.next_run_at = datetime.now(timezone.utc) - timedelta(seconds=1)
        db.commit()
    finally:
        db.close()
    tick = client.post("/api/v1/runtime/scheduler/tick")
    assert tick.status_code == 200
    assert tick.json()["tasks_created"] == 1
    assert client.get("/api/v1/runtime/tasks?state=queued").json()



def test_caesar_orchestrates_independent_specialist_tasks():
    response = client.post("/api/v1/runtime/orchestrations", json={
        "goal": "Create a reviewed creator research and concept package",
        "tasks": [
            {"task_type": "research_digest", "title": "Collect public research signals",
             "assigned_agent": "VEGAPUNK", "payload": {"scope": "public"}},
            {"task_type": "plan", "title": "Develop the creative plan",
             "assigned_agent": "MUSE_SPARK"},
            {"task_type": "quality_review", "title": "Review plan and safety gates",
             "assigned_agent": "SENTINEL"},
        ],
    })
    assert response.status_code == 200
    data = response.json()
    assert len(data["tasks"]) == 3
    assert {task["assigned_agent"] for task in data["tasks"]} == {"VEGAPUNK", "MUSE_SPARK", "SENTINEL"}
    status = client.get(f"/api/v1/runtime/orchestrations/{data['id']}")
    assert status.status_code == 200
    assert status.json()["state"] == "queued"



def test_bounded_local_worker_completes_internal_plan_without_live_model():
    created = client.post("/api/v1/runtime/tasks", json={
        "task_type": "plan",
        "title": "Build a phone-first verification checklist",
        "description": "Keep the plan local and reviewable.",
        "priority": 1,
    })
    assert created.status_code == 202
    result = client.post("/api/v1/runtime/worker/run-next?worker_id=android-test-worker")
    assert result.status_code == 200
    assert result.json()["status"] == "completed"
    task = result.json()["task"]
    assert task["state"] == "completed"
    assert task["result"]["handler"] == "local_plan_template"
    assert task["result"]["note"] == "Template-generated plan; no live model was called."


def test_ai_worker_executes_internal_task_through_provider_adapter(monkeypatch):
    from app import provider

    def fake_generate(**kwargs):
        assert kwargs["task_type"] == "plan"
        assert kwargs["assigned_agent"] == "CAESAR"
        return {"handler": "vault_model_agent", "provider_id": "openai",
                "model_id": "test-model", "content": "A provider-backed plan.",
                "external_actions_performed": False}

    monkeypatch.setattr(provider, "generate_agent_task_response", fake_generate)
    created = client.post("/api/v1/runtime/tasks", json={
        "task_type": "plan", "title": "Prepare provider-backed plan",
        "description": "Use the configured encrypted model provider.", "priority": 1,
    })
    assert created.status_code == 202
    response = client.post("/api/v1/runtime/worker/run-ai-next?worker_id=ai-test-worker")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["task"]["result"]["handler"] == "vault_model_agent"
    assert data["task"]["result"]["external_actions_performed"] is False


# Simulation coverage: duplicate retries must not create duplicate task records.
def test_idempotency_key_returns_same_task_on_repeated_submit():
    payload = {"task_type": "plan", "title": "Simulated retry-safe plan",
               "idempotency_key": "sim-idempotency-unique-2026"}
    first = client.post("/api/v1/runtime/tasks", json=payload)
    second = client.post("/api/v1/runtime/tasks", json=payload)
    assert first.status_code == 202
    assert second.status_code == 202
    assert first.json()["id"] == second.json()["id"]
    matches = [task for task in client.get("/api/v1/runtime/tasks").json()
               if task["idempotency_key"] == payload["idempotency_key"]]
    assert len(matches) == 1


def test_simulation_rejects_unknown_task_and_unapproved_sensitive_action():
    unknown = client.post("/api/v1/runtime/tasks", json={
        "task_type": "arbitrary_shell", "title": "Attempt unsupported execution"})
    assert unknown.status_code == 422
    sensitive = client.post("/api/v1/runtime/tasks", json={
        "task_type": "deploy", "title": "Simulation only: deploy request"})
    assert sensitive.status_code == 202
    task_id = sensitive.json()["id"]
    assert sensitive.json()["state"] == "pending_approval"
    assert client.post(f"/api/v1/runtime/tasks/{task_id}/claim?worker_id=sim-worker").status_code == 409
    approved = client.post(f"/api/v1/runtime/tasks/{task_id}/approve")
    assert approved.status_code == 200
    assert client.post(f"/api/v1/runtime/tasks/{task_id}/claim?worker_id=sim-worker").status_code == 403


def test_simulation_worker_lease_blocks_competing_worker_and_wrong_owner_completion():
    task = client.post("/api/v1/runtime/tasks", json={
        "task_type": "status_report", "title": "Simulate competing workers"}).json()
    task_id = task["id"]
    first = client.post(f"/api/v1/runtime/tasks/{task_id}/claim?worker_id=sim-a")
    assert first.status_code == 200
    # SQLite drops timezone metadata from DateTime(timezone=True); competing claim
    # must normalize the lease timestamp rather than crash on naive/aware compare.
    assert client.post(f"/api/v1/runtime/tasks/{task_id}/claim?worker_id=sim-b").status_code == 409
    assert client.post(f"/api/v1/runtime/tasks/{task_id}/complete?worker_id=sim-b",
                       json={"summary": "should be blocked"}).status_code == 409
    done = client.post(f"/api/v1/runtime/tasks/{task_id}/complete?worker_id=sim-a",
                       json={"summary": "simulated safe completion"})
    assert done.status_code == 200
    assert done.json()["state"] == "completed"


def test_simulation_expired_sqlite_lease_can_be_reclaimed():
    from datetime import datetime, timedelta, timezone
    task = client.post("/api/v1/runtime/tasks", json={
        "task_type": "plan", "title": "Simulate expired lease recovery"}).json()
    task_id = task["id"]
    assert client.post(f"/api/v1/runtime/tasks/{task_id}/claim?worker_id=expired-a").status_code == 200
    db = TestingSessionLocal()
    try:
        stored = db.get(AgentTask, task_id)
        stored.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
        db.commit()
    finally:
        db.close()
    reclaimed = client.post(f"/api/v1/runtime/tasks/{task_id}/claim?worker_id=expired-b")
    assert reclaimed.status_code == 200
    assert reclaimed.json()["lease_owner"] == "expired-b"
    assert reclaimed.json()["attempts"] == 2



def test_simulation_scheduler_double_tick_does_not_duplicate_due_task():
    from datetime import datetime, timedelta, timezone
    schedule = client.post("/api/v1/runtime/schedules", json={
        "name": "Simulation duplicate tick guard",
        "task_type": "status_report",
        "title": "One scheduled status snapshot",
        "interval_minutes": 5,
    })
    assert schedule.status_code == 201
    schedule_id = schedule.json()["id"]
    db = TestingSessionLocal()
    try:
        stored = db.get(AgentSchedule, schedule_id)
        stored.next_run_at = datetime.now(timezone.utc) - timedelta(seconds=2)
        db.commit()
    finally:
        db.close()

    first = client.post("/api/v1/runtime/scheduler/tick")
    second = client.post("/api/v1/runtime/scheduler/tick")
    assert first.status_code == 200
    assert first.json()["tasks_created"] == 1
    assert second.status_code == 200
    assert second.json()["tasks_created"] == 0
    created = [task for task in client.get("/api/v1/runtime/tasks").json()
               if task["idempotency_key"] and task["idempotency_key"].startswith(f"schedule:{schedule_id}:")]
    assert len(created) == 1
