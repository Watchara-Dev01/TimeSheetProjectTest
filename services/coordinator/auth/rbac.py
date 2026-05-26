"""Role-Based Access Control (RBAC) decorators and dependencies.

Usage:
    @app.get("/admin-only")
    async def admin_only(user: AuthenticatedUser = Depends(require_role("Administrator"))):
        ...

    @app.get("/pm-or-admin")
    async def pm_or_admin(user: AuthenticatedUser = Depends(require_role("ProjectManager", "Administrator"))):
        ...
"""

from __future__ import annotations

from typing import Callable

from fastapi import Depends, HTTPException, status

from .jwt_verifier import AuthenticatedUser, get_current_user


def require_role(*roles: str) -> Callable[..., AuthenticatedUser]:
    """Create a FastAPI dependency that enforces role membership.

    Args:
        *roles: One or more role names (case-insensitive). User must have at least one.

    Returns:
        A dependency function that returns AuthenticatedUser if authorized.
    """
    allowed_roles = [r.lower() for r in roles]

    async def _check_role(
        user: AuthenticatedUser = Depends(get_current_user),
    ) -> AuthenticatedUser:
        user_roles = [g.lower() for g in user.groups]
        if not any(role in user_roles for role in allowed_roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {', '.join(roles)}",
            )
        return user

    return _check_role
