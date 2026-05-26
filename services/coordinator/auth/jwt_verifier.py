"""Cognito JWT verification middleware.

Verifies tokens using JWKS with LRU cache (24h TTL).
Checks: aud, iss, exp, token_use.
Extracts cognito:groups for RBAC.
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

import httpx
from fastapi import Depends, HTTPException, Request, status
from jose import JWTError, jwk, jwt


COGNITO_REGION = os.getenv("COGNITO_REGION", "ap-southeast-1")
COGNITO_USER_POOL_ID = os.getenv("COGNITO_USER_POOL_ID", "")
COGNITO_CLIENT_ID = os.getenv("COGNITO_CLIENT_ID", "")

ISSUER = f"https://cognito-idp.{COGNITO_REGION}.amazonaws.com/{COGNITO_USER_POOL_ID}"
JWKS_URL = f"{ISSUER}/.well-known/jwks.json"

# Cache JWKS for 24 hours
_jwks_cache: dict[str, Any] = {}
_jwks_cache_time: float = 0.0
JWKS_CACHE_TTL = 86400  # 24h


@dataclass
class AuthenticatedUser:
    """Represents the authenticated user extracted from JWT."""

    sub: str
    email: str
    groups: list[str] = field(default_factory=list)

    @property
    def primary_role(self) -> str:
        """Return the highest-priority role from Cognito groups."""
        role_priority = ["Administrator", "Finance", "ProjectManager", "Employee"]
        for role in role_priority:
            if role in self.groups:
                return role.lower()
        return "employee"

    def has_role(self, role: str) -> bool:
        """Check if user has a specific role (case-insensitive)."""
        return role.lower() in [g.lower() for g in self.groups]


def _get_jwks() -> dict[str, Any]:
    """Fetch and cache JWKS from Cognito."""
    global _jwks_cache, _jwks_cache_time

    now = time.time()
    if _jwks_cache and (now - _jwks_cache_time) < JWKS_CACHE_TTL:
        return _jwks_cache

    response = httpx.get(JWKS_URL, timeout=10)
    response.raise_for_status()
    _jwks_cache = response.json()
    _jwks_cache_time = now
    return _jwks_cache


def _get_signing_key(token: str) -> Any:
    """Get the signing key for the given token from JWKS."""
    jwks_data = _get_jwks()
    unverified_header = jwt.get_unverified_header(token)
    kid = unverified_header.get("kid")

    for key in jwks_data.get("keys", []):
        if key["kid"] == kid:
            return jwk.construct(key)

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unable to find signing key",
    )


def _extract_token(request: Request) -> str:
    """Extract Bearer token from Authorization header."""
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return auth_header[7:]


async def get_current_user(request: Request) -> AuthenticatedUser:
    """FastAPI dependency — verify JWT and return authenticated user.

    Usage:
        @app.get("/protected")
        async def protected(user: AuthenticatedUser = Depends(get_current_user)):
            ...
    """
    token = _extract_token(request)

    try:
        payload = jwt.decode(
            token,
            _get_jwks(),
            algorithms=["RS256"],
            audience=COGNITO_CLIENT_ID,
            issuer=ISSUER,
            options={"verify_at_hash": False},
        )
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token verification failed: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Validate token_use
    if payload.get("token_use") not in ("id", "access"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token_use",
        )

    return AuthenticatedUser(
        sub=payload.get("sub", ""),
        email=payload.get("email", ""),
        groups=payload.get("cognito:groups", []),
    )
