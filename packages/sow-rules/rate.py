"""SOW Rate check — billable rate vs SOW rate card (Req 3.2c).

Pure function, no IO.
"""

from __future__ import annotations

from decimal import Decimal
from typing import NamedTuple


class RateCheckResult(NamedTuple):
    """Result of a rate validation check."""

    is_valid: bool
    user_rate: Decimal
    sow_rate: Decimal
    difference: Decimal
    category: str


def check_rate_match(
    user_hourly_rate: Decimal,
    entry_category: str,
    sow_categories: list[dict],
) -> RateCheckResult:
    """Check if the user's billing rate matches the SOW rate card for the category.

    Args:
        user_hourly_rate: User's configured hourly rate.
        entry_category: Category of the entry.
        sow_categories: SOW categories [{name, cap_hours, rate}].

    Returns:
        RateCheckResult with match status.
    """
    # Find the matching category rate
    sow_rate = Decimal(0)
    matched_category = ""

    for cat in sow_categories:
        if cat["name"].lower() == entry_category.lower():
            sow_rate = Decimal(str(cat.get("rate", 0)))
            matched_category = cat["name"]
            break

    if not matched_category:
        # Category not found — can't validate rate
        return RateCheckResult(
            is_valid=True,  # Don't flag if category doesn't exist (separate check)
            user_rate=user_hourly_rate,
            sow_rate=Decimal(0),
            difference=Decimal(0),
            category=entry_category,
        )

    difference = user_hourly_rate - sow_rate
    # Allow exact match or user rate ≤ SOW rate (billing at or below contract)
    is_valid = user_hourly_rate <= sow_rate

    return RateCheckResult(
        is_valid=is_valid,
        user_rate=user_hourly_rate,
        sow_rate=sow_rate,
        difference=difference,
        category=matched_category,
    )
