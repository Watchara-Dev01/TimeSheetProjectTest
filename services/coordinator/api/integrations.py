"""Integrations API — OAuth connections management (Req 11).

GET /v1/integrations — list connections
POST /v1/integrations/{type}/connect — initiate OAuth flow
DELETE /v1/integrations/{type} — disconnect
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from coordinator.auth import get_current_user, AuthenticatedUser

router = APIRouter(prefix="/v1/integrations", tags=["Integrations"])


class IntegrationStatus(BaseModel):
    source: str  # google_calendar / clickup
    status: str  # connected / needs_reauth / disconnected
    connected_at: Optional[datetime] = None
    last_refreshed_at: Optional[datetime] = None
    scopes: list[str] = []


class IntegrationListResponse(BaseModel):
    integrations: list[IntegrationStatus]


class ConnectResponse(BaseModel):
    auth_url: str
    state: str


@router.get("", response_model=IntegrationListResponse)
async def list_integrations(
    user: AuthenticatedUser = Depends(get_current_user),
) -> IntegrationListResponse:
    """List all integration connections for the user (Req 11.6)."""
    # TODO: Query IntegrationConnection table
    return IntegrationListResponse(
        integrations=[
            IntegrationStatus(
                source="google_calendar",
                status="connected",
                connected_at=datetime(2025, 1, 15, tzinfo=timezone.utc),
                last_refreshed_at=datetime.now(timezone.utc),
                scopes=["https://www.googleapis.com/auth/calendar.readonly"],
            ),
            IntegrationStatus(
                source="clickup",
                status="connected",
                connected_at=datetime(2025, 1, 15, tzinfo=timezone.utc),
                last_refreshed_at=datetime.now(timezone.utc),
                scopes=["task:read", "time_tracking:read"],
            ),
        ]
    )


@router.post("/{source}/connect", response_model=ConnectResponse)
async def connect_integration(
    source: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> ConnectResponse:
    """Initiate OAuth flow for a source (Req 11.1, 11.2).

    Returns the OAuth authorization URL for the user to visit.
    Requests minimum scopes only (Req 11.7).
    """
    if source not in ("google_calendar", "clickup"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported source: {source}. Supported: google_calendar, clickup",
        )

    state_token = str(uuid.uuid4())

    if source == "google_calendar":
        # Minimum scope: read-only events (Req 11.7)
        auth_url = (
            "https://accounts.google.com/o/oauth2/v2/auth"
            "?client_id=PLACEHOLDER"
            "&redirect_uri=http://localhost:8000/v1/integrations/google_calendar/callback"
            "&response_type=code"
            "&scope=https://www.googleapis.com/auth/calendar.readonly"
            f"&state={state_token}"
            "&access_type=offline"
            "&prompt=consent"
        )
    else:
        # ClickUp OAuth
        auth_url = (
            "https://app.clickup.com/api"
            "?client_id=PLACEHOLDER"
            "&redirect_uri=http://localhost:8000/v1/integrations/clickup/callback"
            f"&state={state_token}"
        )

    return ConnectResponse(auth_url=auth_url, state=state_token)


@router.delete("/{source}")
async def disconnect_integration(
    source: str,
    user: AuthenticatedUser = Depends(get_current_user),
) -> dict[str, str]:
    """Disconnect an integration (Req 11.8).

    Stops ingestion within 1 minute.
    Does NOT delete historical drafts.
    """
    if source not in ("google_calendar", "clickup"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported source: {source}",
        )

    # TODO: Update IntegrationConnection.status = 'disconnected'
    # TODO: Set disconnected_at = now()
    # TODO: Revoke OAuth tokens from Secrets Manager

    return {
        "status": "disconnected",
        "source": source,
        "message": "Integration disconnected. Historical drafts are preserved.",
    }
