"""LangGraph node entry point for manual refresh ingestion.

Fetches activities from connected sources, applies Privacy filter,
multi-day split, and dedup. Writes normalized ActivityEvent data to state.
"""

from __future__ import annotations

import uuid
from datetime import date
from typing import Any

from ingestor.adapters.google_calendar import get_calendar_adapter
from ingestor.adapters.clickup import get_clickup_adapter
from ingestor.pipeline.filter import apply_privacy_filter
from ingestor.pipeline.splitter import split_multi_day_events
from ingestor.pipeline.dedup import compute_dedup_key, deduplicate_activities


async def ingest_activities(state: dict[str, Any]) -> dict[str, Any]:
    """Ingestor LangGraph node — fetches activities from connected sources.

    Applies Privacy filter, multi-day split, and dedup.
    Performance: ≤ 10 seconds for manual refresh (Req 1.4).
    """
    user_id = state.get("user_id", "")
    run_date_str = state.get("run_date", str(date.today()))
    run_date = date.fromisoformat(run_date_str) if isinstance(run_date_str, str) else run_date_str
    privacy_mode = state.get("privacy_mode_enabled", True)

    # Fetch from Google Calendar
    calendar_adapter = get_calendar_adapter()
    calendar_events = await calendar_adapter.fetch_events(user_id, run_date)

    # Apply Privacy filter (Req 1.3)
    filtered_events = apply_privacy_filter(calendar_events, privacy_mode)

    # Multi-day split (Req 1.7)
    split_events = split_multi_day_events(filtered_events)

    # Normalize calendar events
    activities: list[dict[str, Any]] = []
    for event in split_events:
        activities.append({
            "id": str(uuid.uuid4()),
            "source": "google_calendar",
            "external_id": event.external_id,
            "activity_date": str(run_date),
            "start_at": event.start_at.isoformat() if event.start_at else None,
            "end_at": event.end_at.isoformat() if event.end_at else None,
            "duration_minutes": event.duration_minutes,
            "title": event.title,
            "metadata": event.metadata,
            "dedup_key": compute_dedup_key("google_calendar", event.external_id, str(run_date), event.start_at, event.title),
            "privacy_excluded": False,
        })

    # Fetch from ClickUp
    clickup_adapter = get_clickup_adapter()
    clickup_activities = await clickup_adapter.fetch_activities(user_id, run_date)

    for activity in clickup_activities:
        activities.append({
            "id": str(uuid.uuid4()),
            "source": "clickup",
            "external_id": activity.external_id,
            "activity_date": str(activity.activity_date),
            "start_at": None,
            "end_at": None,
            "duration_minutes": activity.duration_minutes,
            "title": activity.title,
            "metadata": {
                "task_list": activity.task_list,
                "project_name": activity.project_name,
                **(activity.metadata or {}),
            },
            "dedup_key": compute_dedup_key("clickup", activity.external_id, str(activity.activity_date)),
            "privacy_excluded": False,
        })

    # Deduplicate across sources (Req 1.8)
    deduped = deduplicate_activities(activities)

    state["activity_events"] = deduped
    state["current_node"] = "ingestor"

    return state
