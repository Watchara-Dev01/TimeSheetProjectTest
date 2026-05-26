"""Burn rate calculator — cumulative hours / SOW budget (Req 4.3).

Provides:
- Current burn rate percentage
- Projected overrun date (Req 12.6)
- Threshold alerts (Req 4.4 — 80%)
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import NamedTuple


class BurnRateResult(NamedTuple):
    """Result of burn rate calculation."""

    burn_rate_percent: Decimal
    cumulative_hours: Decimal
    budget_hours: Decimal
    remaining_hours: Decimal
    is_over_threshold: bool  # > 80%
    projected_overrun_date: date | None
    days_until_overrun: int | None


def calculate_burn_rate(
    cumulative_hours: Decimal,
    budget_hours: Decimal,
    sow_start_date: date,
    sow_end_date: date,
    daily_average_hours: Decimal | None = None,
    threshold_percent: Decimal = Decimal("80"),
) -> BurnRateResult:
    """Calculate burn rate and project overrun date.

    Formula: burn_rate = (cumulative_hours / budget_hours) × 100%

    Args:
        cumulative_hours: Total hours logged so far.
        budget_hours: Total SOW budget hours.
        sow_start_date: SOW contract start.
        sow_end_date: SOW contract end.
        daily_average_hours: Average hours logged per day (for projection).
        threshold_percent: Alert threshold (default 80%).

    Returns:
        BurnRateResult with rate, projection, and threshold status.
    """
    if budget_hours <= 0:
        return BurnRateResult(
            burn_rate_percent=Decimal("100"),
            cumulative_hours=cumulative_hours,
            budget_hours=budget_hours,
            remaining_hours=Decimal(0),
            is_over_threshold=True,
            projected_overrun_date=None,
            days_until_overrun=None,
        )

    burn_rate = (cumulative_hours / budget_hours * Decimal(100)).quantize(Decimal("0.1"))
    remaining = max(Decimal(0), budget_hours - cumulative_hours)
    is_over_threshold = burn_rate >= threshold_percent

    # Project overrun date
    projected_overrun_date: date | None = None
    days_until_overrun: int | None = None

    if daily_average_hours and daily_average_hours > 0 and remaining > 0:
        days_to_exhaust = int(remaining / daily_average_hours)
        projected_overrun_date = date.today() + timedelta(days=days_to_exhaust)

        if projected_overrun_date < sow_end_date:
            days_until_overrun = (projected_overrun_date - date.today()).days
        else:
            projected_overrun_date = None  # Won't overrun before SOW ends

    return BurnRateResult(
        burn_rate_percent=burn_rate,
        cumulative_hours=cumulative_hours,
        budget_hours=budget_hours,
        remaining_hours=remaining,
        is_over_threshold=is_over_threshold,
        projected_overrun_date=projected_overrun_date,
        days_until_overrun=days_until_overrun,
    )
