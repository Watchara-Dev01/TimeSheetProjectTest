"""Multi-currency support — exchange rate lookup and conversion (Req 4.5).

Phase 1: daily fixed rate stored in ExchangeRate table, manually updated by admin.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import NamedTuple


class ConversionResult(NamedTuple):
    """Result of a currency conversion."""

    original_amount: Decimal
    original_currency: str
    converted_amount: Decimal
    target_currency: str
    exchange_rate: Decimal
    effective_date: date


def convert_currency(
    amount: Decimal,
    from_currency: str,
    to_currency: str,
    exchange_rate: Decimal,
    effective_date: date,
) -> ConversionResult:
    """Convert an amount from one currency to another.

    Args:
        amount: Amount to convert.
        from_currency: Source currency (ISO 4217).
        to_currency: Target currency (ISO 4217).
        exchange_rate: Rate from ExchangeRate table.
        effective_date: Date the rate is effective.

    Returns:
        ConversionResult with converted amount.
    """
    if from_currency == to_currency:
        return ConversionResult(
            original_amount=amount,
            original_currency=from_currency,
            converted_amount=amount,
            target_currency=to_currency,
            exchange_rate=Decimal(1),
            effective_date=effective_date,
        )

    converted = (amount * exchange_rate).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    return ConversionResult(
        original_amount=amount,
        original_currency=from_currency,
        converted_amount=converted,
        target_currency=to_currency,
        exchange_rate=exchange_rate,
        effective_date=effective_date,
    )
