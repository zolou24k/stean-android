from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class ProspectCreate(BaseModel):
    business_name: str = Field(min_length=2, max_length=200)
    industry: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=200)
    website_url: HttpUrl | None = None
    public_contact: str | None = Field(default=None, max_length=300)
    source_notes: str = Field(default="", max_length=4000)


class ProspectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    business_name: str
    industry: str | None
    location: str | None
    website_url: str | None
    public_contact: str | None
    stage: str
    confidence: float | None
    source_notes: str
    created_at: datetime


class JobCreate(BaseModel):
    job_type: str = Field(pattern="^(discover|verify|qualify|build_demo|test_demo|publish_demo|prepare_outreach)$")
    entity_id: str | None = None
    idempotency_key: str | None = Field(default=None, max_length=120)


class JobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    job_type: str
    entity_id: str | None
    state: str
    attempts: int
    idempotency_key: str | None
    error_summary: str
    created_at: datetime
