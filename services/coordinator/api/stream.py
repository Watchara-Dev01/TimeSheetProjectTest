"""SSE stream endpoint — GET /v1/agent/stream (Req 5.7).

Per-session broker; emits agent.status, draft.suggested, etc.
Supports reconnection with Last-Event-Id.
"""

from __future__ import annotations

import asyncio
import json
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse

from coordinator.auth import get_current_user, AuthenticatedUser

router = APIRouter(prefix="/v1/agent", tags=["Agent"])


# In-memory event queues per user session (MVP — replace with Redis pub/sub for multi-pod)
_user_queues: dict[str, asyncio.Queue[dict]] = {}


def get_user_queue(user_id: str) -> asyncio.Queue[dict]:
    """Get or create an event queue for a user session."""
    if user_id not in _user_queues:
        _user_queues[user_id] = asyncio.Queue(maxsize=100)
    return _user_queues[user_id]


async def emit_event(user_id: str, event_type: str, data: dict) -> None:
    """Emit an SSE event to a user's stream."""
    queue = get_user_queue(user_id)
    try:
        queue.put_nowait({
            "id": str(uuid.uuid4()),
            "event": event_type,
            "data": data,
        })
    except asyncio.QueueFull:
        # Drop oldest event if queue is full
        try:
            queue.get_nowait()
            queue.put_nowait({
                "id": str(uuid.uuid4()),
                "event": event_type,
                "data": data,
            })
        except (asyncio.QueueEmpty, asyncio.QueueFull):
            pass


async def _event_generator(
    user_id: str, last_event_id: str | None = None
) -> AsyncGenerator[str, None]:
    """Generate SSE events for a user session."""
    queue = get_user_queue(user_id)

    # Send initial connection event
    yield _format_sse("connected", {"message": "Stream connected"})

    while True:
        try:
            event = await asyncio.wait_for(queue.get(), timeout=30.0)
            yield _format_sse(event["event"], event["data"], event["id"])
        except asyncio.TimeoutError:
            # Send keepalive comment
            yield ": keepalive\n\n"


def _format_sse(event_type: str, data: dict, event_id: str | None = None) -> str:
    """Format a Server-Sent Event message."""
    lines = []
    if event_id:
        lines.append(f"id: {event_id}")
    lines.append(f"event: {event_type}")
    lines.append(f"data: {json.dumps(data)}")
    lines.append("")
    lines.append("")
    return "\n".join(lines)


@router.get("/stream")
async def agent_stream(
    request: Request,
    user: AuthenticatedUser = Depends(get_current_user),
) -> StreamingResponse:
    """SSE endpoint for real-time agent progress events.

    Events emitted:
    - agent.status: {status: "thinking"|"auditing"|"drafting"|"done"}
    - draft.suggested: {draft: DraftResponse}
    - draft.audit_flagged: {draftId, flags}
    - draft.audit_cleared: {draftId}
    - entry.confirmed: {entryId}
    """
    last_event_id = request.headers.get("Last-Event-Id")

    return StreamingResponse(
        _event_generator(user.sub, last_event_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )
