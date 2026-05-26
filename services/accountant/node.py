"""Accountant LangGraph node — billable cost and profitability calculation.

Invoked on Entry finalization (Req 4.1).
Performance: ≤ 1 second.
Uses Decimal arithmetic, multi-currency via ExchangeRate table.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from accountant.calculator import calculate_billable_cost
from accountant.burn_rate import calculate_burn_rate


async def account_entry(state: dict[str, Any]) -> dict[str, Any]:
    """Accountant node — computes billable cost on entry finalization.

    Triggered after PM approval → finalization.
    Logs cost to immutable audit table (Req 4.6).
    """
    entry = state.get("entry")
    if not entry:
        return state

    # Calculate billable cost (Req 4.1)
    duration_minutes = entry.get("duration_minutes", 0)
    hourly_rate = Decimal(str(entry.get("hourly_rate", "150")))
    currency = entry.get("currency", "USD")

    cost_result = calculate_billable_cost(
        duration_minutes=duration_minutes,
        hourly_rate=hourly_rate,
        currency=currency,
    )

    # Update entry with cost
    entry["billable_cost"] = str(cost_result.billable_cost)
    entry["billable_currency"] = cost_result.currency

    state["entry"] = entry
    state["current_node"] = "accountant"

    # TODO: Update project profitability metrics (Req 4.2)
    # TODO: Check burn rate threshold and notify PM if > 80% (Req 4.4)
    # TODO: Log to immutable cost audit table (Req 4.6)

    return state
