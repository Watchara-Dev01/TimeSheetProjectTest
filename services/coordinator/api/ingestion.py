"""Ingestion API — POST /v1/ingestion/refresh (Req 1.4)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from coordinator.auth import get_current_user, AuthenticatedUser
from coordinator.api.schemas import RefreshResponse
from coordinator.api.stream import emit_event
from coordinator.observability import get_correlation_id

router = APIRouter(prefix="/v1/ingestion", tags=["Ingestion"])


@router.post("/refresh", response_model=RefreshResponse, status_code=202)
async def manual_refresh(
    user: AuthenticatedUser = Depends(get_current_user),
) -> RefreshResponse:
    """Trigger manual ingestion from all connected sources.

    Starts LangGraph workflow; opens correlationId; ≤ 10s budget (Req 1.4).
    """
    correlation_id = get_correlation_id() or str(uuid.uuid4())

    # Emit status event
    await emit_event(user.sub, "agent.status", {"status": "thinking"})

    # TODO: Start LangGraph workflow asynchronously
    # For now, emit a "done" event after mock processing
    await emit_event(user.sub, "agent.status", {"status": "drafting"})
    await emit_event(user.sub, "agent.status", {"status": "done"})

    return RefreshResponse(correlation_id=correlation_id)
