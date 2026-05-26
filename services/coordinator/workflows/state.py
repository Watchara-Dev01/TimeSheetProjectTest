"""LangGraph state schema — shared across all agent nodes."""

from __future__ import annotations

import uuid
from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class AuditFlag(BaseModel):
    kind: str
    detail: str
    suggested_options: list[str] = Field(default_factory=list)


class DraftState(BaseModel):
    """A single draft within the workflow state."""

    id: uuid.UUID
    project_id: uuid.UUID
    activity_event_ids: list[uuid.UUID]
    activity_date: date
    duration_minutes: int
    description: str
    audit_status: str = "pending"  # pending/clean/flagged
    audit_flags: list[AuditFlag] = Field(default_factory=list)
    audit_loop_count: int = 0


class ActivityEventState(BaseModel):
    """An ingested activity event within the workflow state."""

    id: uuid.UUID
    source: str
    external_id: str
    activity_date: date
    start_at: Optional[str] = None
    end_at: Optional[str] = None
    duration_minutes: int
    title: str
    metadata: Optional[dict] = None


class LangGraphState(BaseModel):
    """Top-level LangGraph workflow state.

    Persisted via PostgreSQL checkpointer at every node (R-2 mitigation).
    """

    # Identifiers
    correlation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: uuid.UUID
    run_date: date

    # Ingestor output
    activity_events: list[ActivityEventState] = Field(default_factory=list)

    # Drafter output
    drafts: list[DraftState] = Field(default_factory=list)

    # Auditor state
    audit_flags_count: int = 0
    audit_loop_iteration: int = 0
    max_audit_loops: int = 3  # Req 7.3

    # Workflow control
    current_node: str = "start"
    status: str = "running"  # running/completed/failed
    error: Optional[str] = None

    # Privacy
    privacy_mode_enabled: bool = True
