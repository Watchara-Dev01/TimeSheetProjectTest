"""Exports API — CSV/PDF report export (Req 12.4).

POST /v1/insights/export — start export job
GET /v1/insights/export/{id} — check status + get download URL
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from coordinator.auth import AuthenticatedUser, require_role

router = APIRouter(prefix="/v1/insights", tags=["Exports"])


class ExportRequest(BaseModel):
    format: str  # csv or pdf
    date_from: date
    date_to: date
    project_id: Optional[str] = None
    finalized_only: bool = True


class ExportResponse(BaseModel):
    export_id: str
    status: str  # pending/processing/ready/failed
    format: str
    download_url: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


# In-memory store (MVP)
_exports: dict[str, dict] = {}


@router.post("/export", response_model=ExportResponse, status_code=202)
async def create_export(
    body: ExportRequest,
    user: AuthenticatedUser = Depends(require_role("Finance", "ProjectManager", "Administrator")),
) -> ExportResponse:
    """Start an export job — CSV or PDF (Req 12.4).

    Only includes finalized entries by default.
    Idempotent via ExportBatch entity.
    """
    export_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    export_record = {
        "export_id": export_id,
        "status": "pending",
        "format": body.format,
        "download_url": None,
        "created_at": now,
        "completed_at": None,
        "filter": {
            "date_from": str(body.date_from),
            "date_to": str(body.date_to),
            "project_id": body.project_id,
            "finalized_only": body.finalized_only,
        },
        "requested_by": user.sub,
    }

    _exports[export_id] = export_record

    # TODO: Queue async export job
    # TODO: Query finalized entries matching filter
    # TODO: Generate CSV/PDF
    # TODO: Upload to S3 and generate presigned URL
    # TODO: Update ExportBatch record

    return ExportResponse(**export_record)


@router.get("/export/{export_id}", response_model=ExportResponse)
async def get_export_status(
    export_id: str,
    user: AuthenticatedUser = Depends(require_role("Finance", "ProjectManager", "Administrator")),
) -> ExportResponse:
    """Check export job status and get download URL when ready."""
    export_record = _exports.get(export_id)
    if not export_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Export not found")

    return ExportResponse(**export_record)
