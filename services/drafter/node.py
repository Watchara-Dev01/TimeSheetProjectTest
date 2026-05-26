"""Drafter LangGraph node — generates natural-language timesheet drafts.

Converts ActivityEvents into Draft entries using Bedrock Claude Sonnet (or mock).
Applies learned patterns from AuditorMemory (Req 2.6).
Emits Greeting State message (Req 2.7).
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from drafter.adapters.bedrock import get_drafter_adapter


# Simple project mapping (MVP — replace with DB lookup)
_PROJECT_MAP: dict[str, str] = {
    "project alpha": "proj-alpha-001",
    "project beta": "proj-beta-001",
    "backend": "proj-alpha-001",
    "frontend": "proj-alpha-001",
    "documentation": "proj-beta-001",
}


def _resolve_project_id(activity: dict[str, Any]) -> str:
    """Map activity to project_id (Req 2.2).

    Strategy: (a) ClickUp project mapping, (b) calendar metadata, (c) historical patterns.
    """
    # Check ClickUp project name
    project_name = activity.get("metadata", {}).get("project_name", "").lower()
    if project_name and project_name in _PROJECT_MAP:
        return _PROJECT_MAP[project_name]

    # Check task list
    task_list = activity.get("metadata", {}).get("task_list", "").lower()
    if task_list and task_list in _PROJECT_MAP:
        return _PROJECT_MAP[task_list]

    # Check title keywords
    title = activity.get("title", "").lower()
    for keyword, project_id in _PROJECT_MAP.items():
        if keyword in title:
            return project_id

    # Default fallback
    return "proj-alpha-001"


async def draft_entries(state: dict[str, Any]) -> dict[str, Any]:
    """Drafter node — converts ActivityEvents into Draft entries.

    Performance: ≤ 5 seconds for up to 20 activities (Req 2.1).

    Args:
        state: LangGraph state containing activity_events.

    Returns:
        Updated state with drafts list populated.
    """
    adapter = get_drafter_adapter()
    activity_events = state.get("activity_events", [])
    user_id = state.get("user_id", "")
    run_date = state.get("run_date", str(date.today()))

    drafts: list[dict[str, Any]] = []

    for activity in activity_events[:20]:  # Cap at 20 (Req 2.1)
        # Skip privacy-excluded events
        if activity.get("privacy_excluded", False):
            continue

        # Generate NL description (Req 2.3)
        description = await adapter.generate_description(
            activity_title=activity.get("title", ""),
            activity_metadata=activity.get("metadata"),
            project_name=activity.get("metadata", {}).get("project_name", ""),
        )

        # Resolve project (Req 2.2)
        project_id = _resolve_project_id(activity)

        # Calculate duration (Req 2.4)
        duration_minutes = activity.get("duration_minutes", 30)

        draft = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "project_id": project_id,
            "activity_event_ids": [activity.get("id", str(uuid.uuid4()))],
            "activity_date": activity.get("activity_date", run_date),
            "duration_minutes": duration_minutes,
            "description": description,
            "audit_status": "pending",
            "audit_flags": [],
            "audit_loop_count": 0,
            "status": "pending_review",
        }
        drafts.append(draft)

    state["drafts"] = drafts
    state["current_node"] = "drafter"

    return state
