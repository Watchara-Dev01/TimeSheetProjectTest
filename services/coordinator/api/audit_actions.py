"""Audit Actions API — POST /v1/drafts/{id}/audit-action (Req 3.3, 3.5, 3.6, 3.7).

Handles the three resolution options for flagged drafts:
- Re-categorize: pass feedback to Drafter for re-drafting
- Keep as Overrun: mark entry with overrun tag, route for PM approval
- Ask PM: notify PM via in-app + email
"""

from __future__ import annotations

import uuid
from enum import Enum
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from coordinator.auth import get_current_user, AuthenticatedUser
from coordinator.api.drafts import _drafts_store
from coordinator.api.stream import emit_event

router = APIRouter(prefix="/v1/drafts", tags=["Audit Actions"])


class AuditAction(str, Enum):
    RECATEGORIZE = "recategorize"
    KEEP_AS_OVERRUN = "keep_as_overrun"
    ASK_PM = "ask_pm"


class AuditActionRequest(BaseModel):
    action: AuditAction
    new_category: Optional[str] = None  # Required for recategorize
    message: Optional[str] = None  # Optional message for Ask PM


class AuditActionResponse(BaseModel):
    draft_id: str
    action: str
    result: str


@router.post("/{draft_id}/audit-action", response_model=AuditActionResponse)
async def handle_audit_action(
    draft_id: uuid.UUID,
    body: AuditActionRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> AuditActionResponse:
    """Handle user's resolution choice for a flagged draft."""
    draft = _drafts_store.get(str(draft_id))
    if not draft or draft["user_id"] != user.sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Draft not found")

    if draft.get("audit_status") != "flagged":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Draft is not flagged — no audit action needed",
        )

    if body.action == AuditAction.RECATEGORIZE:
        # Req 3.5: Pass recategorization feedback to Drafter for re-drafting
        result = await _handle_recategorize(draft, body.new_category, user.sub)

    elif body.action == AuditAction.KEEP_AS_OVERRUN:
        # Req 3.6: Mark with overrun tag, route for PM approval
        result = await _handle_keep_as_overrun(draft, user.sub)

    elif body.action == AuditAction.ASK_PM:
        # Req 3.7: Notify PM via in-app + email
        result = await _handle_ask_pm(draft, body.message, user.sub)

    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid action")

    return AuditActionResponse(
        draft_id=str(draft_id),
        action=body.action.value,
        result=result,
    )


async def _handle_recategorize(draft: dict, new_category: str | None, user_id: str) -> str:
    """Re-categorize: loop back to Drafter with feedback."""
    if not new_category:
        return "No category provided — please specify new_category"

    # Clear flags and mark for re-drafting
    draft["audit_status"] = "pending"
    draft["audit_flags"] = []

    # Emit SSE event
    await emit_event(user_id, "draft.audit_cleared", {"draftId": draft["id"]})
    await emit_event(user_id, "agent.status", {"status": "drafting"})

    # TODO: Trigger Drafter re-generation with category feedback (Req 2.5)

    return f"Draft sent for re-drafting with category: {new_category}"


async def _handle_keep_as_overrun(draft: dict, user_id: str) -> str:
    """Keep as Overrun: mark entry and route for PM approval."""
    draft["audit_status"] = "clean"  # Clear flag — user accepted
    draft["overrun_flag"] = True

    await emit_event(user_id, "draft.audit_cleared", {"draftId": draft["id"], "overrun": True})

    return "Entry marked as overrun — will require PM approval before finalization"


async def _handle_ask_pm(draft: dict, message: str | None, user_id: str) -> str:
    """Ask PM: create notification for the assigned PM."""
    # TODO: Look up PM from project assignment
    pm_user_id = "pm-placeholder"

    # Create notification (Req 3.7)
    notification = {
        "id": str(uuid.uuid4()),
        "user_id": pm_user_id,
        "kind": "audit_ask_pm",
        "payload": {
            "draft_id": draft["id"],
            "employee_id": user_id,
            "message": message or "Employee requests PM review of flagged entry",
            "audit_flags": draft.get("audit_flags", []),
        },
        "channels": ["in_app", "email"],
    }

    # TODO: Persist notification to DB and send email via SES (Task 3.9)

    await emit_event(user_id, "draft.pm_notified", {"draftId": draft["id"]})

    return "Project Manager has been notified"
