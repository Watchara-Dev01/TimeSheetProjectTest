"""Billable cost calculator — Decimal arithmetic, multi-currency (Req 4.1, 4.5).

Never uses float for money math.
"""

from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import NamedTuple


class CostCalculation(NamedTuple):
    """Result of a billable cost calculation."""

    billable_cost: Decimal
    currency: str
    hourly_rate: Decimal
    duration_hours: Decimal
    converted_cost: Decimal | None  # If multi-currency conversion applied
    target_currency: str | None


def calculate_billable_cost(
    duration_minutes: int,
    hourly_rate: Decimal,
    currency: str,
    target_currency: str | None = None,
    exchange_rate: Decimal | None = None,
) -> CostCalculation:
    """Calculate billable cost for a timesheet entry.

    Args:
        duration_minutes: Duration of the entry in minutes.
        hourly_rate: User's hourly billing rate.
        currency: Currency of the billing rate.
        target_currency: Optional target currency for conversion.
        exchange_rate: Exchange rate from currency to target_currency.

    Returns:
        CostCalculation with cost details.
    """
    duration_hours = Decimal(duration_minutes) / Decimal(60)
    billable_cost = (duration_hours * hourly_rate).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP
    )

    converted_cost: Decimal | None = None
    if target_currency and exchange_rate and target_currency != currency:
        converted_cost = (billable_cost * exchange_rate).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )

    return CostCalculation(
        billable_cost=billable_cost,
        currency=currency,
        hourly_rate=hourly_rate,
        duration_hours=duration_hours,
        converted_cost=converted_cost,
        target_currency=target_currency,
    )
