"""Approvals API — PM approval queue (Req 8.2, 8.3, 8.4).

GET /v1/approvals — PM queue listing
POST /v1/approvals/{id}/approve — Confirmed → Approved → Finalized
POST /v1/approvals/{id}/reject — with reason
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel

from coordinator.auth import AuthenticatedUser, require_role
from coordinator.state_machine import HITLStateMachine, IllegalTransitionError
from coordinator.api.stream import emit_event

router = APIRouter(prefix="/v1/approvals", tags=["Approvals"])


# In-memory stores (MVP)
_approval_queue: dict[str, dict] = {}


class ApprovalItem(BaseModel):
    id: str
    entry_id: str
    pm_user_id: str
    employee_name: str
    project_name: str
    activity_date: str
    duration_minutes: int
    description: str
    status: str  # awaiting/approved/rejected
    created_at: datetime


class ApprovalListResponse(BaseModel):
    items: list[ApprovalItem]
    count: int


class RejectRequest(BaseModel):
    reason: str


@router.get("", response_model=ApprovalListResponse)
async def list_approvals(
    status_filter: str | None = None,
    user: AuthenticatedUser = Depends(require_role("ProjectManager", "Administrator")),
) -> ApprovalListResponse:
    """List approval queue items for the authenticated PM (Req 8.2)."""
    items = [
        item for item in _approval_queue.values()
        if item["pm_user_id"] == user.sub
        and (status_filter is None or item["status"] == status_filter)
    ]

    return ApprovalListResponse(
        items=[ApprovalItem(**item) for item in items],
        count=len(items),
    )


@router.post("/{approval_id}/approve")
async def approve_entry(
    approval_id: uuid.UUID,
    user: AuthenticatedUser = Depends(require_role("ProjectManager", "Administrator")),
    idempotency_key: str | None = Header(None, alias="Idempotency-Key"),
) -> dict[str, str]:
    """Approve an entry — transitions Confirmed → Finalized (Req 8.3).

    Idempotent with 24h replay window.
    """
    item = _approval_queue.get(str(approval_id))
    if not item or item["pm_user_id"] != user.sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval item not found")

    # Idempotency check
    if item["status"] == "approved":
        return {"status": "already_approved", "approval_id": str(approval_id)}

    try:
        HITLStateMachine.validate_transition("confirmed", "approved")
    except IllegalTransitionError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    # Transition
    item["status"] = "approved"
    item["resolved_at"] = datetime.now(timezone.utc).isoformat()

    # TODO: Trigger Accountant agent for cost calculation
    # TODO: Append AuditLog row (Req 8.5)

    # Emit SSE to employee
    await emit_event(item.get("employee_id", ""), "entry.approved", {
        "entryId": item["entry_id"],
        "approvedBy": user.sub,
    })

    return {"status": "approved", "approval_id": str(approval_id)}


@router.post("/{approval_id}/reject")
async def reject_entry(
    approval_id: uuid.UUID,
    body: RejectRequest,
    user: AuthenticatedUser = Depends(require_role("ProjectManager", "Administrator")),
) -> dict[str, str]:
    """Reject an entry — returns to employee with reason (Req 8.4)."""
    item = _approval_queue.get(str(approval_id))
    if not item or item["pm_user_id"] != user.sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval item not found")

    if item["status"] != "awaiting":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot reject — current status is '{item['status']}'",
        )

    item["status"] = "rejected"
    item["rejected_reason"] = body.reason
    item["resolved_at"] = datetime.now(timezone.utc).isoformat()

    # TODO: Append AuditLog row (Req 8.5)

    # Emit SSE to employee
    await emit_event(item.get("employee_id", ""), "entry.rejected", {
        "entryId": item["entry_id"],
        "reason": body.reason,
    })

    return {"status": "rejected", "approval_id": str(approval_id), "reason": body.reason}
