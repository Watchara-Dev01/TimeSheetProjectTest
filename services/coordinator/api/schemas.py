"""Pydantic v2 schemas for API request/response models."""

from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


# ─── Draft ──────────────────────────────────────────────────────────────────

class AuditFlagSchema(BaseModel):
    kind: str
    detail: str
    suggested_options: list[str] = Field(default_factory=list)


class DraftResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    project_id: uuid.UUID
    project_name: Optional[str] = None
    activity_date: date
    duration_minutes: int
    description: str
    audit_status: str
    audit_flags: list[AuditFlagSchema] = Field(default_factory=list)
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class DraftListResponse(BaseModel):
    drafts: list[DraftResponse]
    count: int


class DraftEditRequest(BaseModel):
    project_id: Optional[uuid.UUID] = None
    duration_minutes: Optional[int] = Field(None, gt=0)
    description: Optional[str] = Field(None, min_length=1)


class DraftDiscardRequest(BaseModel):
    reason: Optional[str] = None


# ─── Entry ──────────────────────────────────────────────────────────────────

class EntryResponse(BaseModel):
    id: uuid.UUID
    draft_id: uuid.UUID
    user_id: uuid.UUID
    project_id: uuid.UUID
    activity_date: date
    duration_minutes: int
    description: str
    status: str
    confirmed_at: datetime

    class Config:
        from_attributes = True


# ─── Ingestion ──────────────────────────────────────────────────────────────

class RefreshResponse(BaseModel):
    correlation_id: str


# ─── Activity Event ─────────────────────────────────────────────────────────

class ActivityEventSchema(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    source: str
    external_id: str
    activity_date: date
    start_at: Optional[datetime] = None
    end_at: Optional[datetime] = None
    duration_minutes: int
    title: str
    metadata: Optional[dict] = None

    class Config:
        from_attributes = True
