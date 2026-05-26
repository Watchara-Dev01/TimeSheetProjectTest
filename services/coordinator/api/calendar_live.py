"""Live Calendar API — fetches real Google Calendar events and returns drafts.

GET /v1/calendar/events — fetch today's events
POST /v1/calendar/drafts — generate drafts from real calendar events
"""

from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/v1/calendar", tags=["Calendar Live"])

TOKEN_FILE = Path(__file__).parent.parent.parent.parent / "scripts" / "google_token.json"


class CalendarEventResponse(BaseModel):
    id: str
    title: str
    start: str
    end: str
    duration_minutes: int
    visibility: str


class DraftFromCalendar(BaseModel):
    id: str
    project_name: str
    activity_date: str
    duration_minutes: int
    description: str
    audit_status: str
    status: str
    source: str


def _get_calendar_service():
    """Build Google Calendar service from saved token."""
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    if not TOKEN_FILE.exists():
        raise HTTPException(
            status_code=401,
            detail="Google Calendar not connected. Run scripts/test_calendar.py first.",
        )

    creds = Credentials.from_authorized_user_file(str(TOKEN_FILE))

    if creds.expired and creds.refresh_token:
        from google.auth.transport.requests import Request
        creds.refresh(Request())
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    return build("calendar", "v3", credentials=creds)


@router.get("/events", response_model=list[CalendarEventResponse])
async def get_today_events() -> list[CalendarEventResponse]:
    """Fetch today's real Google Calendar events."""
    service = _get_calendar_service()

    now = datetime.now(timezone.utc)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = start_of_day + timedelta(days=1)

    events_result = service.events().list(
        calendarId="primary",
        timeMin=start_of_day.isoformat(),
        timeMax=end_of_day.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    ).execute()

    events = events_result.get("items", [])
    result = []

    for event in events:
        start_str = event["start"].get("dateTime", event["start"].get("date", ""))
        end_str = event["end"].get("dateTime", event["end"].get("date", ""))

        # Calculate duration
        if "dateTime" in event["start"] and "dateTime" in event["end"]:
            start_dt = datetime.fromisoformat(start_str)
            end_dt = datetime.fromisoformat(end_str)
            duration = int((end_dt - start_dt).total_seconds() / 60)
        else:
            duration = 480  # all-day = 8h

        result.append(CalendarEventResponse(
            id=event.get("id", ""),
            title=event.get("summary", "(No title)"),
            start=start_str,
            end=end_str,
            duration_minutes=duration,
            visibility=event.get("visibility", "default"),
        ))

    return result


@router.post("/drafts", response_model=list[DraftFromCalendar])
async def generate_drafts_from_calendar() -> list[DraftFromCalendar]:
    """Fetch real calendar events and generate AI drafts from them."""
    service = _get_calendar_service()

    now = datetime.now(timezone.utc)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = start_of_day + timedelta(days=1)

    events_result = service.events().list(
        calendarId="primary",
        timeMin=start_of_day.isoformat(),
        timeMax=end_of_day.isoformat(),
        singleEvents=True,
        orderBy="startTime",
    ).execute()

    events = events_result.get("items", [])
    drafts = []

    for event in events:
        # Skip private events (Privacy Mode)
        if event.get("visibility") == "private":
            continue

        start_str = event["start"].get("dateTime", event["start"].get("date", ""))
        end_str = event["end"].get("dateTime", event["end"].get("date", ""))
        title = event.get("summary", "(No title)")

        # Calculate duration
        if "dateTime" in event["start"] and "dateTime" in event["end"]:
            start_dt = datetime.fromisoformat(start_str)
            end_dt = datetime.fromisoformat(end_str)
            duration = int((end_dt - start_dt).total_seconds() / 60)
        else:
            duration = 480

        # Generate description (mock Drafter logic)
        description = _generate_description(title)
        project_name = _infer_project(title)

        drafts.append(DraftFromCalendar(
            id=str(uuid.uuid4()),
            project_name=project_name,
            activity_date=str(date.today()),
            duration_minutes=duration,
            description=description,
            audit_status="clean",
            status="pending_review",
            source="google_calendar",
        ))

    return drafts


def _generate_description(title: str) -> str:
    """Generate NL description from event title."""
    title_lower = title.lower()
    if any(kw in title_lower for kw in ("meeting", "standup", "sync", "call")):
        return f"Attended {title} — discussed project progress and action items."
    if any(kw in title_lower for kw in ("review", "pr", "feedback")):
        return f"Participated in {title} — reviewed code and provided feedback."
    if any(kw in title_lower for kw in ("planning", "sprint", "retro")):
        return f"Attended {title} — planned upcoming work and priorities."
    return f"Worked on {title}."


def _infer_project(title: str) -> str:
    """Infer project name from event title."""
    title_lower = title.lower()
    if "alpha" in title_lower:
        return "Project Alpha"
    if "beta" in title_lower:
        return "Project Beta"
    return "General"
