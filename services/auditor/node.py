"""Auditor LangGraph node — SOW validation and anomaly detection.

Deterministic rules for budget/category/period/rate checks.
Bedrock Haiku for category suggestion only (Req 3.4).
Soft-flag — never blocks submission (Req 3.3).
Performance: ≤ 2s per Draft (Req 3.1).
"""

from __future__ import annotations

import sys
import os
from datetime import date, datetime
from decimal import Decimal
from typing import Any

# Add packages to path for import
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "packages"))

from sow_rules.budget import check_budget_overrun
from sow_rules.category import check_category_match
from sow_rules.period import check_within_period
from sow_rules.rate import check_rate_match
from sow_rules.anomalies import detect_anomalies


# Mock SOW data (MVP — replace with DB lookup)
_MOCK_SOW = {
    "proj-alpha-001": {
        "total_budget_hours": Decimal("500"),
        "start_date": date(2025, 1, 1),
        "end_date": date(2025, 12, 31),
        "categories": [
            {"name": "Development", "cap_hours": 300, "rate": 150},
            {"name": "Meeting", "cap_hours": 100, "rate": 150},
            {"name": "Code Review", "cap_hours": 50, "rate": 150},
            {"name": "Documentation", "cap_hours": 50, "rate": 120},
        ],
    },
    "proj-beta-001": {
        "total_budget_hours": Decimal("200"),
        "start_date": date(2025, 3, 1),
        "end_date": date(2025, 9, 30),
        "categories": [
            {"name": "Development", "cap_hours": 120, "rate": 130},
            {"name": "Documentation", "cap_hours": 80, "rate": 100},
        ],
    },
}

# Mock current hours per project
_MOCK_CURRENT_HOURS: dict[str, Decimal] = {
    "proj-alpha-001": Decimal("180"),
    "proj-beta-001": Decimal("195"),  # Near budget limit
}


async def audit_drafts(state: dict[str, Any]) -> dict[str, Any]:
    """Auditor node — validates drafts against SOW constraints.

    Runs all deterministic checks per draft:
    1. Budget overrun (Req 3.2a)
    2. Category match (Req 3.2b)
    3. Rate match (Req 3.2c)
    4. Period validity (Req 3.2d)
    5. Anomaly detection (Req 3.8)

    Soft-flags with resolution options — never blocks.
    """
    drafts = state.get("drafts", [])
    activity_events = state.get("activity_events", [])
    audit_flags_count = 0
    audit_loop_iteration = state.get("audit_loop_iteration", 0)

    for draft in drafts:
        # Skip already-clean drafts
        if draft.get("audit_status") == "clean":
            continue

        project_id = draft.get("project_id", "")
        sow = _MOCK_SOW.get(project_id)

        if not sow:
            # No SOW found — mark clean (can't validate)
            draft["audit_status"] = "clean"
            draft["audit_flags"] = []
            continue

        flags: list[dict[str, Any]] = []
        entry_date = _parse_date(draft.get("activity_date"))

        # 1. Budget check (Req 3.2a)
        current_hours = _MOCK_CURRENT_HOURS.get(project_id, Decimal(0))
        budget_result = check_budget_overrun(
            current_project_hours=current_hours,
            entry_duration_minutes=draft.get("duration_minutes", 0),
            sow_budget_hours=sow["total_budget_hours"],
        )
        if budget_result.is_overrun:
            flags.append({
                "kind": "sow_overrun",
                "detail": f"Project hours would exceed SOW budget by {budget_result.overrun_hours:.1f}h (budget: {budget_result.budget_hours}h)",
                "suggested_options": ["Re-categorize", "Keep as Overrun", "Ask PM"],
            })

        # 2. Category check (Req 3.2b)
        entry_category = _infer_category(draft.get("description", ""))
        category_result = check_category_match(entry_category, sow["categories"])
        if not category_result.is_match:
            flags.append({
                "kind": "category_mismatch",
                "detail": f"Category '{entry_category}' not in SOW. Suggested: {', '.join(category_result.suggested_categories[:3])}",
                "suggested_options": category_result.suggested_categories[:3],
            })

        # 3. Rate check (Req 3.2c)
        user_rate = Decimal("150")  # Mock — replace with DB lookup
        rate_result = check_rate_match(user_rate, entry_category, sow["categories"])
        if not rate_result.is_valid:
            flags.append({
                "kind": "rate_mismatch",
                "detail": f"User rate ({rate_result.user_rate}) exceeds SOW rate ({rate_result.sow_rate}) for {rate_result.category}",
                "suggested_options": [],
            })

        # 4. Period check (Req 3.2d)
        period_result = check_within_period(entry_date, sow["start_date"], sow["end_date"])
        if not period_result.is_within_period:
            flags.append({
                "kind": "period_violation",
                "detail": f"Entry date {entry_date} is outside SOW period ({sow['start_date']} to {sow['end_date']})",
                "suggested_options": [],
            })

        # 5. Anomaly detection (Req 3.8)
        existing_today = [
            e for e in activity_events
            if e.get("activity_date") == draft.get("activity_date")
            and e.get("id") not in draft.get("activity_event_ids", [])
        ]
        entry_start = _parse_datetime(
            next((e.get("start_at") for e in activity_events if e.get("id") in draft.get("activity_event_ids", [])), None)
        )
        anomaly_result = detect_anomalies(
            entry_date=entry_date,
            entry_start=entry_start,
            entry_duration_minutes=draft.get("duration_minutes", 0),
            existing_entries_today=existing_today,
        )
        for anomaly in anomaly_result.anomalies:
            flags.append({
                "kind": anomaly.kind,
                "detail": anomaly.detail,
                "suggested_options": [],
            })

        # Update draft
        if flags:
            draft["audit_status"] = "flagged"
            draft["audit_flags"] = flags
            draft["audit_loop_count"] = draft.get("audit_loop_count", 0) + 1
            audit_flags_count += 1
        else:
            draft["audit_status"] = "clean"
            draft["audit_flags"] = []

    # Update state
    state["drafts"] = drafts
    state["audit_flags_count"] = audit_flags_count
    state["audit_loop_iteration"] = audit_loop_iteration + 1
    state["current_node"] = "auditor"

    return state


def _infer_category(description: str) -> str:
    """Infer a category from the draft description (simple keyword matching)."""
    desc_lower = description.lower()
    if any(kw in desc_lower for kw in ("meeting", "standup", "sync", "call", "attended")):
        return "Meeting"
    if any(kw in desc_lower for kw in ("review", "pr", "feedback")):
        return "Code Review"
    if any(kw in desc_lower for kw in ("doc", "documentation", "write", "api doc")):
        return "Documentation"
    return "Development"


def _parse_date(value: Any) -> date:
    """Parse a date from various formats."""
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    return date.today()


def _parse_datetime(value: Any) -> datetime | None:
    """Parse a datetime from various formats."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None
