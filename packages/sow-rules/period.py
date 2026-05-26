"""SOW Period check — date within SOW contract period (Req 3.2d).

Pure function, no IO.
"""

from __future__ import annotations

from datetime import date
from typing import NamedTuple


class PeriodCheckResult(NamedTuple):
    """Result of a period validity check."""

    is_within_period: bool
    entry_date: date
    sow_start: date
    sow_end: date
    days_before_start: int  # > 0 if entry is before SOW start
    days_after_end: int  # > 0 if entry is after SOW end


def check_within_period(
    entry_date: date,
    sow_start_date: date,
    sow_end_date: date,
) -> PeriodCheckResult:
    """Check if the entry date falls within the SOW contract period.

    Args:
        entry_date: Date of the timesheet entry.
        sow_start_date: SOW contract start date.
        sow_end_date: SOW contract end date.

    Returns:
        PeriodCheckResult with validity and distance info.
    """
    is_within = sow_start_date <= entry_date <= sow_end_date

    days_before = max(0, (sow_start_date - entry_date).days)
    days_after = max(0, (entry_date - sow_end_date).days)

    return PeriodCheckResult(
        is_within_period=is_within,
        entry_date=entry_date,
        sow_start=sow_start_date,
        sow_end=sow_end_date,
        days_before_start=days_before,
        days_after_end=days_after,
    )
