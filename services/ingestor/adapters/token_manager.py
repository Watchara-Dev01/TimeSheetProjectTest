"""OAuth token manager — auto-refresh before expiry (Req 11.4).

Tokens stored encrypted in AWS Secrets Manager (Req 11.3).
Rotates refresh token on each refresh.
Notifies user when refresh token becomes invalid (Req 11.5).
"""

from __future__ import annotations

import os
from datetime import datetime, timezone, timedelta
from typing import Any


class TokenExpiredError(Exception):
    """Raised when refresh token is invalid and user must re-authenticate."""
    pass


class TokenManager:
    """Manages OAuth tokens for integrations."""

    def __init__(self, source: str, user_id: str):
        self.source = source
        self.user_id = user_id

    async def get_access_token(self) -> str:
        """Get a valid access token, refreshing if needed.

        Auto-refreshes before expiration (Req 11.4).
        Raises TokenExpiredError if refresh token is invalid.
        """
        # TODO: Read from Secrets Manager
        # TODO: Check expiry
        # TODO: Refresh if within 5 minutes of expiry
        # TODO: Rotate refresh token on each refresh
        return "mock-access-token"

    async def refresh_token(self) -> str:
        """Refresh the access token using the stored refresh token.

        Rotates the refresh token on each use.
        """
        # TODO: Call OAuth token endpoint
        # TODO: Store new tokens in Secrets Manager
        # TODO: If refresh fails with invalid_grant, raise TokenExpiredError
        return "mock-refreshed-access-token"

    async def store_tokens(self, access_token: str, refresh_token: str, expires_in: int) -> None:
        """Store tokens in Secrets Manager (Req 11.3)."""
        # TODO: Encrypt and store in Secrets Manager
        pass

    async def revoke_tokens(self) -> None:
        """Revoke all tokens for this integration."""
        # TODO: Delete from Secrets Manager
        pass


async def check_and_notify_reauth(user_id: str, source: str) -> None:
    """Notify user when refresh token becomes invalid (Req 11.5).

    Sends in-app notification + email.
    """
    # TODO: Create Notification entity
    # TODO: Send email via SES
    pass
