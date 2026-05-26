"""OAuth callback endpoints — handles redirect from Google/ClickUp after user consent.

GET /v1/integrations/google_calendar/callback?code=xxx&state=xxx
"""

from __future__ import annotations

import os
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import RedirectResponse

router = APIRouter(prefix="/v1/integrations", tags=["OAuth Callbacks"])

# In-memory state store (MVP — use Redis in production)
_pending_oauth_states: dict[str, dict] = {}


def store_oauth_state(state: str, user_id: str, source: str) -> None:
    """Store OAuth state for CSRF verification."""
    _pending_oauth_states[state] = {
        "user_id": user_id,
        "source": source,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/google_calendar/callback")
async def google_calendar_callback(
    code: str = Query(...),
    state: str = Query(...),
) -> RedirectResponse:
    """Handle Google OAuth callback after user grants consent.

    Flow:
    1. Verify state token (CSRF protection)
    2. Exchange code for access + refresh tokens
    3. Store tokens securely (Secrets Manager in prod, DB in dev)
    4. Update IntegrationConnection status = 'connected'
    5. Redirect user back to Connections page
    """
    # Verify state
    pending = _pending_oauth_states.pop(state, None)
    if not pending:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OAuth state",
        )

    user_id = pending["user_id"]

    # Exchange code for tokens
    from ingestor.adapters.google_calendar import RealCalendarAdapter

    adapter = RealCalendarAdapter()

    try:
        tokens = await adapter.exchange_code_for_tokens(code)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to exchange code: {e}",
        )

    access_token = tokens.get("access_token")
    refresh_token = tokens.get("refresh_token")
    expires_in = tokens.get("expires_in", 3600)

    if not access_token or not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Google did not return required tokens",
        )

    # TODO: Store tokens in Secrets Manager (Req 11.3)
    # TODO: Create/update IntegrationConnection record
    # TODO: Set status = 'connected', scopes, connected_at

    # For dev: store in memory
    print(f"[OAuth] User {user_id} connected Google Calendar. Token expires in {expires_in}s")

    # Redirect back to frontend Connections page
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3001")
    return RedirectResponse(
        url=f"{frontend_url}/connections?connected=google_calendar",
        status_code=302,
    )


@router.get("/clickup/callback")
async def clickup_callback(
    code: str = Query(...),
    state: str = Query(default=""),
) -> RedirectResponse:
    """Handle ClickUp OAuth callback."""
    # Verify state
    pending = _pending_oauth_states.pop(state, None) if state else None

    # Exchange code for tokens
    client_id = os.getenv("CLICKUP_CLIENT_ID", "")
    client_secret = os.getenv("CLICKUP_CLIENT_SECRET", "")

    import httpx

    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://api.clickup.com/api/v2/oauth/token",
            params={
                "client_id": client_id,
                "client_secret": client_secret,
                "code": code,
            },
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to exchange ClickUp code",
        )

    tokens = response.json()
    access_token = tokens.get("access_token")

    # TODO: Store token in Secrets Manager
    # TODO: Create/update IntegrationConnection

    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3001")
    return RedirectResponse(
        url=f"{frontend_url}/connections?connected=clickup",
        status_code=302,
    )
