"""SOW Budget check — total project hours vs SOW budget (Req 3.2a).

Pure function, no IO.
"""

from __future__ import annotations

from decimal import Decimal
from typing import NamedTuple


class BudgetCheckResult(NamedTuple):
    """Result of a budget overrun check."""

    is_overrun: bool
    current_hours: Decimal
    budget_hours: Decimal
    remaining_hours: Decimal
    overrun_hours: Decimal


def check_budget_overrun(
    current_project_hours: Decimal,
    entry_duration_minutes: int,
    sow_budget_hours: Decimal,
) -> BudgetCheckResult:
    """Check if adding this entry would exceed the SOW budget.

    Args:
        current_project_hours: Total hours already logged for this project.
        entry_duration_minutes: Duration of the new entry in minutes.
        sow_budget_hours: Total budget hours from the SOW.

    Returns:
        BudgetCheckResult with overrun details.
    """
    entry_hours = Decimal(entry_duration_minutes) / Decimal(60)
    projected_total = current_project_hours + entry_hours
    remaining = sow_budget_hours - current_project_hours
    overrun = max(Decimal(0), projected_total - sow_budget_hours)

    return BudgetCheckResult(
        is_overrun=projected_total > sow_budget_hours,
        current_hours=current_project_hours,
        budget_hours=sow_budget_hours,
        remaining_hours=max(Decimal(0), remaining),
        overrun_hours=overrun,
    )
