"""BMO agent blueprint registry.

This stage stores reusable agent definitions and returns reviewed provisioning
manifests. It deliberately does not execute agents or install packages.
"""
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, JSON, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .auth import require_token
from .db import Base, get_db
from .models import AuditEvent

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AgentCategory(str, Enum):
    creator_ugc = "creator_ugc"
    creator_research = "creator_research"
    editing_design = "editing_design"
    ecommerce_research = "ecommerce_research"
    digital_products = "digital_products"
    software_development = "software_development"
    workflow_automation = "workflow_automation"
    customer_support = "customer_support"
    market_research = "market_research"
    business_operations = "business_operations"


CATALOG = {
    "creator_ugc": {
        "label": "UGC & Creator Studio",
        "description": "Plans disclosed synthetic or creator-authorized UGC campaigns and production packages.",
        "goals": ["brief", "script", "storyboard", "asset_plan", "caption_draft", "quality_check"],
        "tools": ["research_public_sources", "script_writer", "storyboard_builder", "media_provider_adapter", "caption_builder"],
        "dependencies": ["bmo-creator-orchestrator", "rights-checker", "media-provider-adapter", "ffmpeg-worker"],
        "connections": ["optional approved image provider", "optional approved video provider", "optional approved voice provider"],
        "approval": ["synthetic_media_disclosure", "rights_review", "owner_review_before_export_or_publish"],
    },
    "creator_research": {
        "label": "Creator Research Analyst",
        "description": "Finds public creator trends and UGC examples, records provenance, and separates signals from verified facts.",
        "goals": ["trend_scan", "format_analysis", "hook_analysis", "source_provenance", "fact_check_queue"],
        "tools": ["public_feed_reader", "research_ranker", "citation_recorder"],
        "dependencies": ["bmo-research-connectors", "provenance-store"],
        "connections": ["optional approved public-platform connectors"],
        "approval": ["respect_platform_terms", "no_private_data_collection"],
    },
    "editing_design": {
        "label": "Editing & Design Assistant",
        "description": "Creates editing plans, visual assets, covers, captions, and accessibility checks.",
        "goals": ["edit_decisions", "thumbnail_brief", "subtitle_plan", "accessibility_review"],
        "tools": ["image_provider_adapter", "caption_builder", "media_qc"],
        "dependencies": ["bmo-media-toolkit", "ffmpeg-worker"],
        "connections": ["optional licensed asset library"],
        "approval": ["asset_license_review", "owner_review_for_final_export"],
    },
    "ecommerce_research": {
        "label": "Product Research Assistant",
        "description": "Compares lawful products and summarizes public product information without deceptive claims.",
        "goals": ["product_research", "competitor_comparison", "listing_draft"],
        "tools": ["public_web_research", "comparison_builder"],
        "dependencies": ["bmo-research-connectors"],
        "connections": ["optional approved commerce catalog"],
        "approval": ["claims_review", "owner_review_before_listing_or_purchase"],
    },
    "digital_products": {
        "label": "Digital Product Builder",
        "description": "Plans original templates, guides, learning materials, and digital product drafts.",
        "goals": ["audience_problem", "outline", "draft", "quality_review"],
        "tools": ["document_builder", "research_citations", "originality_checklist"],
        "dependencies": ["bmo-document-toolkit"],
        "connections": ["optional document storage"],
        "approval": ["copyright_review", "owner_review_before_sale_or_distribution"],
    },
    "software_development": {
        "label": "Software Builder",
        "description": "Plans, writes, tests, and documents authorized software projects.",
        "goals": ["architecture", "implementation_plan", "code_draft", "test_plan", "documentation"],
        "tools": ["code_workspace", "test_runner", "dependency_auditor"],
        "dependencies": ["isolated-code-runner", "language-toolchains"],
        "connections": ["optional authorized source repository"],
        "approval": ["owner_approval_before_source_changes_or_deployment"],
    },
    "workflow_automation": {
        "label": "Workflow Automation Planner",
        "description": "Designs scoped automations and dry-runs reversible workflows.",
        "goals": ["workflow_map", "trigger_plan", "failure_handling", "audit_plan"],
        "tools": ["scheduler", "connector_adapters", "dry_run_engine"],
        "dependencies": ["bmo-task-runner", "bmo-audit-log"],
        "connections": ["only explicitly connected apps"],
        "approval": ["approval_for_external_or_irreversible_actions"],
    },
    "customer_support": {
        "label": "Customer Support Draft Assistant",
        "description": "Builds knowledge-grounded response drafts for human review.",
        "goals": ["knowledge_index", "response_draft", "escalation_detection"],
        "tools": ["knowledge_search", "response_writer"],
        "dependencies": ["bmo-memory-index"],
        "connections": ["optional approved support inbox"],
        "approval": ["human_review_before_sending"],
    },
    "market_research": {
        "label": "Market Research Analyst",
        "description": "Analyzes public market and competitor information with source attribution.",
        "goals": ["market_map", "competitor_scan", "opportunity_brief"],
        "tools": ["public_web_research", "source_ranker", "report_builder"],
        "dependencies": ["bmo-research-connectors", "provenance-store"],
        "connections": ["optional approved data sources"],
        "approval": ["source_quality_review", "no_investment_execution"],
    },
    "business_operations": {
        "label": "Business Operations Planner",
        "description": "Creates plans, checklists, and operational reports; does not make commitments or payments.",
        "goals": ["process_map", "operations_plan", "performance_report"],
        "tools": ["document_builder", "task_planner", "analytics_reader"],
        "dependencies": ["bmo-document-toolkit", "bmo-task-runner"],
        "connections": ["optional approved business workspace"],
        "approval": ["owner_approval_for_outbound_commitments_or_spending"],
    },
}


class AgentBlueprint(Base):
    __tablename__ = "bmo_agent_blueprints"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(40), index=True)
    purpose: Mapped[str] = mapped_column(Text, default="")
    goals: Mapped[list] = mapped_column(JSON, default=list)
    autonomy_level: Mapped[str] = mapped_column(String(8), default="L0")
    model_preference: Mapped[str] = mapped_column(String(160), default="auto")
    enabled_tools: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(30), default="blueprint_ready")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AgentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    category: AgentCategory
    purpose: str = Field(min_length=5, max_length=2000)
    goals: list[str] = Field(default_factory=list, max_length=20)
    autonomy_level: str = Field(default="L0", pattern="^L[0-2]$")
    model_preference: str = Field(default="auto", max_length=160)


class AgentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    category: str
    purpose: str
    goals: list[str]
    autonomy_level: str
    model_preference: str
    enabled_tools: list[str]
    status: str
    created_at: datetime


@router.get("/catalog", dependencies=[Depends(require_token)])
def get_agent_catalog():
    return {"count": len(CATALOG), "items": [{"id": key, **value} for key, value in CATALOG.items()]}


@router.post("", response_model=AgentRead, status_code=201, dependencies=[Depends(require_token)])
def create_agent_blueprint(payload: AgentCreate, db: Session = Depends(get_db)):
    template = CATALOG[payload.category.value]
    allowed_goals = set(template["goals"])
    goals = payload.goals or list(template["goals"])
    unknown = sorted(set(goals) - allowed_goals)
    if unknown:
        raise HTTPException(status_code=422, detail={"message": "Goals are not supported by this category.", "unknown_goals": unknown})
    agent = AgentBlueprint(
        name=payload.name.strip(),
        category=payload.category.value,
        purpose=payload.purpose.strip(),
        goals=goals,
        autonomy_level=payload.autonomy_level,
        model_preference=payload.model_preference.strip() or "auto",
        enabled_tools=list(template["tools"]),
    )
    db.add(agent)
    db.add(AuditEvent(action="agent.blueprint.created", target_id=agent.id,
                      details=f"Blueprint created for category={payload.category.value}; no agent execution or package installation performed."))
    db.commit()
    db.refresh(agent)
    return agent


@router.get("", response_model=list[AgentRead], dependencies=[Depends(require_token)])
def list_agent_blueprints(category: AgentCategory | None = None, limit: int = Query(default=50, ge=1, le=200), db: Session = Depends(get_db)):
    stmt = select(AgentBlueprint).order_by(AgentBlueprint.created_at.desc()).limit(limit)
    if category:
        stmt = stmt.where(AgentBlueprint.category == category.value)
    return list(db.scalars(stmt).all())


@router.get("/{agent_id}/provisioning-manifest", dependencies=[Depends(require_token)])
def get_provisioning_manifest(agent_id: str, db: Session = Depends(get_db)):
    agent = db.get(AgentBlueprint, agent_id)
    if agent is None:
        raise HTTPException(status_code=404, detail="Agent blueprint not found.")
    template = CATALOG[agent.category]
    return {
        "agent_id": agent.id,
        "status": "manifest_only",
        "dependencies": template["dependencies"],
        "required_connections": template["connections"],
        "approval_policy": template["approval"],
        "installation_performed": False,
        "execution_enabled": False,
        "note": "Dependencies are proposed only. A later provisioning service must pin, verify, isolate, and approve installs.",
    }
