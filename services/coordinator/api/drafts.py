"""Drafts API — GET /v1/drafts, POST confirm/edit/discard."""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, status

from coordinator.auth import get_current_user, AuthenticatedUser
from coordinator.state_machine import HITLStateMachine, IllegalTransitionError
from coordinator.api.schemas import (
    DraftDiscardRequest,
    DraftEditRequest,
    DraftListResponse,
    DraftResponse,
    EntryResponse,
)

router = APIRouter(prefix="/v1/drafts", tags=["Drafts"])


# ─── In-memory store (MVP — replace with DB in production) ──────────────────

_drafts_store: dict[str, dict] = {}
_entries_store: dict[str, dict] = {}


@router.get("", response_model=DraftListResponse)
async def list_drafts(
    date_filter: date | None = None,
    status_filter: str | None = None,
    user: AuthenticatedUser = Depends(get_current_user),
) -> DraftListResponse:
    """List today's drafts for the authenticated user."""
    target_date = date_filter or date.today()

    user_drafts = [
        d for d in _drafts_store.values()
        if d["user_id"] == user.sub
        and d["activity_date"] == target_date
        and (status_filter is None or d["status"] == status_filter)
    ]

    return DraftListResponse(
        drafts=[DraftResponse(**d) for d in user_drafts],
        count=len(user_drafts),
    )


@router.post("/{draft_id}/confirm", response_model=EntryResponse)
async def confirm_draft(
    draft_id: uuid.UUID,
    user: AuthenticatedUser = Depends(get_current_user),
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
) -> EntryResponse:
    """Confirm a draft — creates an Entry (Req 5.4, 8.1)."""
    draft = _drafts_store.get(str(draft_id))
    if not draft or draft["user_id"] != user.sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")

    # Idempotency check
    if draft["status"] == "confirmed":
        existing_entry = next(
            (e for e in _entries_store.values() if e["draft_id"] == str(draft_id)),
            None,
        )
        if existing_entry:
            return EntryResponse(**existing_entry)

    # Validate transition
    try:
        HITLStateMachine.validate_transition(draft["status"], "confirmed")
    except IllegalTransitionError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    # Create Entry
    entry_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    entry = {
        "id": entry_id,
        "draft_id": str(draft_id),
        "user_id": user.sub,
        "project_id": draft["project_id"],
        "activity_date": draft["activity_date"],
        "duration_minutes": draft["duration_minutes"],
        "description": draft["description"],
        "status": "confirmed",
        "confirmed_at": now,
    }

    _entries_store[entry_id] = entry
    draft["status"] = "confirmed"

    return EntryResponse(**entry)


@router.post("/{draft_id}/edit", response_model=DraftResponse)
async def edit_draft(
    draft_id: uuid.UUID,
    body: DraftEditRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> DraftResponse:
    """Edit a draft before confirmation (Req 5.5)."""
    draft = _drafts_store.get(str(draft_id))
    if not draft or draft["user_id"] != user.sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")

    if draft["status"] != "pending_review":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Can only edit drafts in pending_review status",
        )

    # Apply edits
    if body.project_id is not None:
        draft["project_id"] = str(body.project_id)
    if body.duration_minutes is not None:
        draft["duration_minutes"] = body.duration_minutes
    if body.description is not None:
        draft["description"] = body.description

    return DraftResponse(**draft)


@router.post("/{draft_id}/discard")
async def discard_draft(
    draft_id: uuid.UUID,
    body: DraftDiscardRequest | None = None,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, str]:
    """Discard a draft (Req 6.2 — logs discard reason)."""
    draft = _drafts_store.get(str(draft_id))
    if not draft or draft["user_id"] != user.sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")

    if draft["status"] != "pending_review":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Can only discard drafts in pending_review status",
        )

    draft["status"] = "discarded"

    # TODO: Log to AuditorMemoryRecord (Task 6.1)

    return {"status": "discarded", "draft_id": str(draft_id)}
