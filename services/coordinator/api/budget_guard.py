"""Per-user daily token budget guardrail (D3-15).

Enforced at Coordinator pre-Bedrock-call.
Rejects with 429 BUDGET_EXCEEDED when daily cap is hit.
CloudWatch alarm at 80%.
"""

from __future__ import annotations

import os
from datetime import date
from typing import Any

from fastapi import HTTPException, status


# Daily token budget per user (configurable via env)
DAILY_TOKEN_BUDGET = int(os.getenv("BUDGET_TOKENS_PER_USER_DAILY", "100000"))
BUDGET_WARNING_THRESHOLD = 0.8  # 80%

# In-memory tracking (MVP — replace with Redis/DynamoDB)
_user_token_usage: dict[str, dict[str, int]] = {}


def get_user_usage(user_id: str, usage_date: date | None = None) -> int:
    """Get current token usage for a user today."""
    target_date = str(usage_date or date.today())
    user_data = _user_token_usage.get(user_id, {})
    return user_data.get(target_date, 0)


def record_token_usage(user_id: str, tokens_used: int, usage_date: date | None = None) -> None:
    """Record token usage for a user."""
    target_date = str(usage_date or date.today())
    if user_id not in _user_token_usage:
        _user_token_usage[user_id] = {}
    current = _user_token_usage[user_id].get(target_date, 0)
    _user_token_usage[user_id][target_date] = current + tokens_used


def check_budget(user_id: str) -> None:
    """Check if user has remaining token budget.

    Raises HTTPException 429 if budget exceeded.
    """
    usage = get_user_usage(user_id)

    if usage >= DAILY_TOKEN_BUDGET:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="BUDGET_EXCEEDED: Daily AI token budget reached. Resets at midnight UTC.",
            headers={"Retry-After": "3600"},
        )

    # Log warning at 80% threshold
    if usage >= DAILY_TOKEN_BUDGET * BUDGET_WARNING_THRESHOLD:
        # TODO: Emit CloudWatch metric for budget warning
        pass
