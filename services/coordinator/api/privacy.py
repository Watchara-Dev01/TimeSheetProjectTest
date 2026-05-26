"""Privacy & GDPR API — data export and deletion (Req 10.8, 10.9).

GET /v1/me/data-export — GDPR right to portability (JSON)
DELETE /v1/me/data — GDPR right to erasure (30-day grace)
PATCH /v1/me/privacy-mode — toggle Privacy Mode
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from coordinator.auth import get_current_user, AuthenticatedUser

router = APIRouter(prefix="/v1/me", tags=["Privacy"])


class PrivacyModeRequest(BaseModel):
    enabled: bool


class DataExportResponse(BaseModel):
    export_id: str
    status: str  # pending/ready
    download_url: str | None = None
    requested_at: datetime


class DataDeletionResponse(BaseModel):
    request_id: str
    status: str  # scheduled
    scheduled_deletion_date: str
    message: str


@router.patch("/privacy-mode")
async def update_privacy_mode(
    body: PrivacyModeRequest,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, bool]:
    """Toggle Privacy Mode (Req 5.10, 5.11).

    Persists per user across sessions.
    """
    # TODO: Update User.privacy_mode_enabled in DB
    return {"privacy_mode_enabled": body.enabled}


@router.get("/data-export", response_model=DataExportResponse)
async def request_data_export(
    user: AuthenticatedUser = Depends(get_current_user),
) -> DataExportResponse:
    """Request a full data export in JSON format (Req 10.8).

    Aggregates all user data: drafts, entries, activity events,
    learning history, audit logs referencing the user.
    Delivered via signed S3 URL.
    """
    export_id = str(uuid.uuid4())

    # TODO: Queue async export job
    # TODO: Aggregate user data into JSON
    # TODO: Upload to S3 and generate presigned URL
    # TODO: Create AuditLog entry for data.exported

    return DataExportResponse(
        export_id=export_id,
        status="pending",
        download_url=None,
        requested_at=datetime.now(timezone.utc),
    )


@router.delete("/data")
async def request_data_deletion(
    user: AuthenticatedUser = Depends(get_current_user),
) -> DataDeletionResponse:
    """Request deletion of all personal data (Req 10.9).

    Immediate soft-delete (deleted_at set).
    Scheduled hard-delete in 30 days.
    Subject to legal retention requirements (audit logs retained 7 years).
    """
    request_id = str(uuid.uuid4())

    # TODO: Set User.deleted_at = now()
    # TODO: Schedule hard-delete job in 30 days
    # TODO: Create AuditLog entry for data.deleted
    # TODO: Revoke all OAuth tokens
    # TODO: Notify admin

    from datetime import timedelta
    deletion_date = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%d")

    return DataDeletionResponse(
        request_id=request_id,
        status="scheduled",
        scheduled_deletion_date=deletion_date,
        message="Your data will be permanently deleted in 30 days. Audit logs are retained per legal requirements.",
    )
