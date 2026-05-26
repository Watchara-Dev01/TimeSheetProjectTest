"""Drafts API with PostgreSQL persistence.

Saves drafts to DB on sync, reads from DB on page load.
Confirm/Discard updates DB status.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from services.coordinator.api.db import execute_query, execute_insert

router = APIRouter(prefix="/v1/db", tags=["Drafts (DB)"])


class DraftRow(BaseModel):
    id: str
    project_name: str
    activity_date: str
    duration_minutes: int
    description: str
    source: str
    clickup_status: str | None = None
    audit_status: str
    status: str
    created_at: str | None = None


@router.get("/drafts", response_model=list[DraftRow])
async def list_drafts(status_filter: str | None = None) -> list[DraftRow]:
    """List all drafts from DB."""
    if status_filter:
        rows = execute_query(
            "SELECT * FROM drafts WHERE status = %s ORDER BY created_at DESC",
            (status_filter,),
        )
    else:
        rows = execute_query(
            "SELECT * FROM drafts WHERE status != 'discarded' ORDER BY created_at DESC"
        )
    return [DraftRow(
        id=str(r["id"]),
        project_name=r["project_name"],
        activity_date=str(r["activity_date"]),
        duration_minutes=r["duration_minutes"],
        description=r["description"],
        source=r["source"],
        clickup_status=r.get("clickup_status"),
        audit_status=r["audit_status"],
        status=r["status"],
        created_at=str(r["created_at"]) if r.get("created_at") else None,
    ) for r in rows]


@router.post("/drafts/save")
async def save_drafts(drafts: list[DraftRow]) -> dict:
    """Save drafts to DB (upsert by description + date to avoid duplicates)."""
    saved = 0
    for d in drafts:
        # Check if already exists (same description + date + source)
        existing = execute_query(
            "SELECT id FROM drafts WHERE description = %s AND activity_date = %s AND source = %s LIMIT 1",
            (d.description, d.activity_date, d.source),
        )
        if existing:
            continue

        execute_insert(
            """INSERT INTO drafts (id, project_name, activity_date, duration_minutes, description, source, clickup_status, audit_status, status)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (d.id, d.project_name, d.activity_date, d.duration_minutes,
             d.description, d.source, d.clickup_status, d.audit_status, d.status),
        )
        saved += 1

    return {"saved": saved, "total": len(drafts)}


@router.post("/drafts/{draft_id}/confirm")
async def confirm_draft(draft_id: str) -> dict:
    """Confirm a draft → create entry."""
    # Check if draft exists in DB
    rows = execute_query("SELECT * FROM drafts WHERE id = %s", (draft_id,))
    if not rows:
        # Try by matching — draft might not be saved yet
        raise HTTPException(status_code=404, detail=f"Draft {draft_id} not found in DB. Click Sync first.")

    draft = rows[0]

    # Update draft status
    execute_insert(
        "UPDATE drafts SET status = 'confirmed', updated_at = now() WHERE id = %s",
        (draft_id,),
    )

    # Create entry
    entry_id = str(uuid.uuid4())
    execute_insert(
        """INSERT INTO entries (id, draft_id, project_name, activity_date, duration_minutes, description, status)
           VALUES (%s, %s, %s, %s, %s, %s, 'confirmed')""",
        (entry_id, draft_id, draft["project_name"], draft["activity_date"],
         draft["duration_minutes"], draft["description"]),
    )

    # Audit log
    execute_insert(
        """INSERT INTO audit_logs (actor_kind, event_type, target_kind, target_id, new_state)
           VALUES ('user', 'draft.confirmed', 'draft', %s, '{"status": "confirmed"}')""",
        (draft_id,),
    )

    return {"status": "confirmed", "entry_id": entry_id}


@router.post("/drafts/{draft_id}/discard")
async def discard_draft(draft_id: str) -> dict:
    """Discard a draft."""
    execute_insert(
        "UPDATE drafts SET status = 'discarded', updated_at = now() WHERE id = %s",
        (draft_id,),
    )

    # Audit log
    execute_insert(
        """INSERT INTO audit_logs (actor_kind, event_type, target_kind, target_id, new_state)
           VALUES ('user', 'draft.discarded', 'draft', %s, %s)""",
        (draft_id, '{"status": "discarded"}'),
    )

    return {"status": "discarded"}


@router.get("/entries")
async def list_entries(status_filter: str | None = None) -> list[dict]:
    """List entries (for PM approval queue)."""
    if status_filter:
        rows = execute_query(
            "SELECT * FROM entries WHERE status = %s ORDER BY confirmed_at DESC",
            (status_filter,),
        )
    else:
        rows = execute_query("SELECT * FROM entries ORDER BY confirmed_at DESC")

    return [{
        "id": str(r["id"]),
        "draft_id": str(r["draft_id"]),
        "project_name": r["project_name"],
        "activity_date": str(r["activity_date"]),
        "duration_minutes": r["duration_minutes"],
        "description": r["description"],
        "status": r["status"],
        "confirmed_at": str(r["confirmed_at"]),
    } for r in rows]


@router.post("/entries/{entry_id}/approve")
async def approve_entry(entry_id: str) -> dict:
    """PM approves an entry."""
    execute_insert(
        "UPDATE entries SET status = 'approved', approved_at = now() WHERE id = %s",
        (entry_id,),
    )

    execute_insert(
        """INSERT INTO audit_logs (actor_kind, event_type, target_kind, target_id, new_state)
           VALUES ('user', 'entry.approved', 'entry', %s, %s)""",
        (entry_id, '{"status": "approved"}'),
    )

    return {"status": "approved"}


@router.post("/entries/{entry_id}/reject")
async def reject_entry(entry_id: str, reason: str = "No reason provided") -> dict:
    """PM rejects an entry."""
    execute_insert(
        "UPDATE entries SET status = 'rejected', rejected_reason = %s WHERE id = %s",
        (reason, entry_id),
    )

    execute_insert(
        """INSERT INTO audit_logs (actor_kind, event_type, target_kind, target_id, new_state)
           VALUES ('user', 'entry.rejected', 'entry', %s, %s)""",
        (entry_id, f'{{"status": "rejected", "reason": "{reason}"}}'),
    )

    return {"status": "rejected"}


@router.get("/audit-logs")
async def list_audit_logs() -> list[dict]:
    """List audit logs."""
    rows = execute_query("SELECT * FROM audit_logs ORDER BY occurred_at DESC LIMIT 50")
    return [{
        "id": str(r["id"]),
        "occurred_at": str(r["occurred_at"]),
        "actor_kind": r["actor_kind"],
        "event_type": r["event_type"],
        "target_kind": r["target_kind"],
        "target_id": str(r["target_id"]),
    } for r in rows]
