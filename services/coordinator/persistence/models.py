"""SQLAlchemy models for all 14 TimeCanvas entities."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base, TimestampMixin, generate_uuid


# ─── User ───────────────────────────────────────────────────────────────────

class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    cognito_sub: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    primary_role: Mapped[str] = mapped_column(Text, nullable=False)  # employee/pm/finance/admin
    privacy_mode_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    timezone: Mapped[str] = mapped_column(Text, nullable=False, server_default="'UTC'")
    deleted_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)


# ─── Project ────────────────────────────────────────────────────────────────

class Project(Base, TimestampMixin):
    __tablename__ = "projects"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    code: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    client_name: Mapped[str] = mapped_column(Text, nullable=False)
    primary_pm_user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="'active'")  # active/closed

    __table_args__ = (
        Index("ix_projects_primary_pm_user_id", "primary_pm_user_id"),
    )


# ─── SOW ────────────────────────────────────────────────────────────────────

class SOW(Base, TimestampMixin):
    __tablename__ = "sows"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    project_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    total_budget_hours: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    currency: Mapped[str] = mapped_column(Text, nullable=False)  # ISO 4217
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="'draft'")  # draft/active/closed
    categories: Mapped[dict] = mapped_column(JSONB, nullable=False)  # [{name, cap_hours, rate}]

    __table_args__ = (
        UniqueConstraint("project_id", "version", name="uq_sows_project_version"),
        Index("ix_sows_project_status", "project_id", "status"),
    )


# ─── BillingRate ────────────────────────────────────────────────────────────

class BillingRate(Base):
    __tablename__ = "billing_rates"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    hourly_rate: Mapped[Decimal] = mapped_column(Numeric(15, 4), nullable=False)
    currency: Mapped[str] = mapped_column(Text, nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    role_label: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), server_default=func.now())

    __table_args__ = (
        Index("ix_billing_rates_user_project_date", "user_id", "project_id", "effective_from"),
    )


# ─── IntegrationConnection ──────────────────────────────────────────────────

class IntegrationConnection(Base):
    __tablename__ = "integration_connections"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)  # google_calendar/clickup
    status: Mapped[str] = mapped_column(Text, nullable=False)  # connected/needs_reauth/disconnected
    secret_arn: Mapped[str] = mapped_column(Text, nullable=False)
    scopes: Mapped[list] = mapped_column(ARRAY(Text), nullable=False)
    connected_at: Mapped[datetime] = mapped_column(nullable=False)
    last_refreshed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    disconnected_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    __table_args__ = (
        UniqueConstraint("user_id", "source", name="uq_integration_connections_user_source"),
    )


# ─── ExchangeRate ───────────────────────────────────────────────────────────

class ExchangeRate(Base):
    __tablename__ = "exchange_rates"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    from_currency: Mapped[str] = mapped_column(Text, nullable=False)
    to_currency: Mapped[str] = mapped_column(Text, nullable=False)
    rate: Mapped[Decimal] = mapped_column(Numeric(20, 10), nullable=False)
    effective_date: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False, server_default="'admin_manual'")

    __table_args__ = (
        UniqueConstraint("from_currency", "to_currency", "effective_date", name="uq_exchange_rates_pair_date"),
    )


# ─── ActivityEvent ──────────────────────────────────────────────────────────

class ActivityEvent(Base):
    __tablename__ = "activity_events"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)  # google_calendar/clickup
    external_id: Mapped[str] = mapped_column(Text, nullable=False)
    activity_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    end_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[Optional[dict]] = mapped_column("metadata", JSONB, nullable=True)
    dedup_key: Mapped[str] = mapped_column(Text, nullable=False)
    ingested_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), server_default=func.now())
    privacy_excluded: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    __table_args__ = (
        UniqueConstraint("user_id", "source", "external_id", "activity_date", name="uq_activity_events_user_source_ext_date"),
        Index("ix_activity_events_user_date", "user_id", "activity_date"),
        Index("ix_activity_events_dedup_key", "dedup_key"),
    )


# ─── Draft ──────────────────────────────────────────────────────────────────

class Draft(Base, TimestampMixin):
    __tablename__ = "drafts"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    activity_event_ids: Mapped[list] = mapped_column(ARRAY(PG_UUID(as_uuid=True)), nullable=False)
    activity_date: Mapped[date] = mapped_column(Date, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    audit_status: Mapped[str] = mapped_column(Text, nullable=False, server_default="'pending'")  # pending/clean/flagged
    audit_flags: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    audit_loop_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="'pending_review'")  # pending_review/confirmed/discarded

    __table_args__ = (
        Index("ix_drafts_user_date_status", "user_id", "activity_date", "status"),
    )


# ─── Entry ──────────────────────────────────────────────────────────────────

class Entry(Base):
    __tablename__ = "entries"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    draft_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("drafts.id"), unique=True, nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    project_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    sow_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("sows.id"), nullable=False)
    billing_rate_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("billing_rates.id"), nullable=False)
    activity_date: Mapped[date] = mapped_column(Date, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)  # confirmed/approved/rejected/finalized
    overrun_flag: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    billable_cost: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 4), nullable=True)
    billable_currency: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confirmed_at: Mapped[datetime] = mapped_column(nullable=False)
    approved_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    approved_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    rejected_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    finalized_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    __table_args__ = (
        CheckConstraint(
            """
            (status = 'confirmed' AND approved_at IS NULL AND finalized_at IS NULL)
            OR (status = 'approved' AND approved_at IS NOT NULL AND approved_by_user_id IS NOT NULL AND finalized_at IS NULL)
            OR (status = 'rejected' AND rejected_reason IS NOT NULL)
            OR (status = 'finalized' AND approved_at IS NOT NULL AND finalized_at IS NOT NULL AND billable_cost IS NOT NULL)
            """,
            name="ck_entries_hitl_state",
        ),
        Index("ix_entries_project_status_date", "project_id", "status", "activity_date"),
        Index("ix_entries_user_status", "user_id", "status"),
        Index("ix_entries_approved_by_status", "approved_by_user_id", "status"),
    )


# ─── ApprovalQueueItem ──────────────────────────────────────────────────────

class ApprovalQueueItem(Base):
    __tablename__ = "approval_queue_items"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    entry_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("entries.id"), unique=True, nullable=False)
    pm_user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default="'awaiting'")  # awaiting/approved/rejected
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), server_default=func.now())
    resolved_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)

    __table_args__ = (
        Index("ix_approval_queue_pm_status_created", "pm_user_id", "status", "created_at"),
    )


# ─── AuditLog (immutable) ───────────────────────────────────────────────────

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    occurred_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), server_default=func.now())
    actor_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    actor_kind: Mapped[str] = mapped_column(Text, nullable=False)  # user/agent/system
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    target_kind: Mapped[str] = mapped_column(Text, nullable=False)
    target_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    previous_state: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    new_state: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    correlation_id: Mapped[str] = mapped_column(Text, nullable=False)
    extra: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        Index("ix_audit_logs_target", "target_kind", "target_id", "occurred_at"),
        Index("ix_audit_logs_occurred_at", "occurred_at"),
    )


# ─── AuditorMemoryRecord ────────────────────────────────────────────────────

class AuditorMemoryRecord(Base):
    __tablename__ = "auditor_memory_records"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    event_kind: Mapped[str] = mapped_column(Text, nullable=False)  # edit/discard
    original_draft: Mapped[dict] = mapped_column(JSONB, nullable=False)
    edited_draft: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    diff: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    discard_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    activity_event_ids: Mapped[Optional[list]] = mapped_column(ARRAY(PG_UUID(as_uuid=True)), nullable=True)
    pattern_signature: Mapped[str] = mapped_column(Text, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(nullable=False)

    __table_args__ = (
        Index("ix_auditor_memory_user_pattern_date", "user_id", "pattern_signature", "occurred_at"),
    )


# ─── ExportBatch ────────────────────────────────────────────────────────────

class ExportBatch(Base):
    __tablename__ = "export_batches"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    requested_by_user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    filter_json: Mapped[dict] = mapped_column(JSONB, nullable=False)
    format: Mapped[str] = mapped_column(Text, nullable=False)  # csv/pdf
    s3_key: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    entry_ids: Mapped[list] = mapped_column(ARRAY(PG_UUID(as_uuid=True)), nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), server_default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)


# ─── Notification ───────────────────────────────────────────────────────────

class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    user_id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict] = mapped_column(JSONB, nullable=False)
    channels: Mapped[list] = mapped_column(ARRAY(Text), nullable=False)
    read_at: Mapped[Optional[datetime]] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=lambda: datetime.now(timezone.utc), server_default=func.now())
