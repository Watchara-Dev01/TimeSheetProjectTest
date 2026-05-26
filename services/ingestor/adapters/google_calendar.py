"""Google Calendar adapter — mock and real implementations.

Toggle via CALENDAR_MOCK=true env var (D4-5 mock-first strategy).
"""

from __future__ import annotations

import os
import uuid
from abc import ABC, abstractmethod
from datetime import date, datetime, timezone, timedelta
from typing import Any


class CalendarEvent:
    """Normalized calendar event."""

    def __init__(
        self,
        external_id: str,
        title: str,
        start_at: datetime,
        end_at: datetime,
        visibility: str = "default",
        metadata: dict[str, Any] | None = None,
    ):
        self.external_id = external_id
        self.title = title
        self.start_at = start_at
        self.end_at = end_at
        self.visibility = visibility
        self.metadata = metadata or {}

    @property
    def duration_minutes(self) -> int:
        return int((self.end_at - self.start_at).total_seconds() / 60)

    @property
    def is_private(self) -> bool:
        return self.visibility == "private" or any(
            tag in self.title.lower() for tag in ("private", "personal")
        )


class CalendarAdapter(ABC):
    @abstractmethod
    async def fetch_events(self, user_id: str, target_date: date) -> list[CalendarEvent]:
        ...


class MockCalendarAdapter(CalendarAdapter):
    """In-memory mock data for development."""

    async def fetch_events(self, user_id: str, target_date: date) -> list[CalendarEvent]:
        base = datetime(target_date.year, target_date.month, target_date.day, tzinfo=timezone.utc)
        return [
            CalendarEvent(
                external_id=f"gcal-{uuid.uuid4().hex[:8]}",
                title="Daily Standup",
                start_at=base.replace(hour=9, minute=0),
                end_at=base.replace(hour=9, minute=30),
                visibility="default",
                metadata={"organizer": "team-lead@company.com"},
            ),
            CalendarEvent(
                external_id=f"gcal-{uuid.uuid4().hex[:8]}",
                title="Sprint Planning",
                start_at=base.replace(hour=10, minute=0),
                end_at=base.replace(hour=11, minute=0),
                visibility="default",
                metadata={"organizer": "pm@company.com"},
            ),
            CalendarEvent(
                external_id=f"gcal-{uuid.uuid4().hex[:8]}",
                title="Code Review Session",
                start_at=base.replace(hour=14, minute=0),
                end_at=base.replace(hour=15, minute=0),
                visibility="default",
            ),
            CalendarEvent(
                external_id=f"gcal-{uuid.uuid4().hex[:8]}",
                title="Personal Doctor Appointment",
                start_at=base.replace(hour=16, minute=0),
                end_at=base.replace(hour=17, minute=0),
                visibility="private",
            ),
        ]


class RealCalendarAdapter(CalendarAdapter):
    """Real Google Calendar API adapter.

    Uses OAuth 2.0 with tokens stored in Secrets Manager (or local .env for dev).
    Requests minimum scope: calendar.readonly (Req 11.7).
    """

    def __init__(self):
        self.client_id = os.getenv("GOOGLE_CLIENT_ID", "")
        self.client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")
        self.redirect_uri = os.getenv(
            "GOOGLE_REDIRECT_URI",
            "http://localhost",
        )

    def get_auth_url(self, state: str) -> str:
        """Generate OAuth authorization URL for user consent."""
        from urllib.parse import urlencode

        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": "https://www.googleapis.com/auth/calendar.readonly",
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

    async def exchange_code_for_tokens(self, code: str) -> dict[str, Any]:
        """Exchange authorization code for access + refresh tokens."""
        import httpx

        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": self.redirect_uri,
                },
            )
            response.raise_for_status()
            return response.json()

    async def refresh_access_token(self, refresh_token: str) -> dict[str, Any]:
        """Refresh the access token using refresh token (Req 11.4)."""
        import httpx

        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
            response.raise_for_status()
            return response.json()

    async def fetch_events(
        self, user_id: str, target_date: date, access_token: str | None = None
    ) -> list[CalendarEvent]:
        """Fetch calendar events for a specific date.

        Args:
            user_id: User ID (used to look up stored tokens).
            target_date: Date to fetch events for.
            access_token: OAuth access token (if None, will look up from store).
        """
        import httpx

        if not access_token:
            # TODO: Look up token from Secrets Manager / DB
            raise ValueError("access_token required for real adapter")

        # Google Calendar API — list events for the day
        time_min = datetime(
            target_date.year, target_date.month, target_date.day,
            0, 0, 0, tzinfo=timezone.utc
        ).isoformat()
        time_max = datetime(
            target_date.year, target_date.month, target_date.day,
            23, 59, 59, tzinfo=timezone.utc
        ).isoformat()

        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://www.googleapis.com/calendar/v3/calendars/primary/events",
                params={
                    "timeMin": time_min,
                    "timeMax": time_max,
                    "singleEvents": "true",
                    "orderBy": "startTime",
                },
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response.raise_for_status()
            data = response.json()

        # Convert to CalendarEvent objects
        events: list[CalendarEvent] = []
        for item in data.get("items", []):
            start = item.get("start", {})
            end = item.get("end", {})

            # Parse start/end (can be dateTime or date for all-day events)
            start_at = _parse_google_datetime(start)
            end_at = _parse_google_datetime(end)

            if not start_at or not end_at:
                continue

            events.append(
                CalendarEvent(
                    external_id=item.get("id", ""),
                    title=item.get("summary", "(No title)"),
                    start_at=start_at,
                    end_at=end_at,
                    visibility=item.get("visibility", "default"),
                    metadata={
                        "organizer": item.get("organizer", {}).get("email", ""),
                        "attendees": [
                            a.get("email", "") for a in item.get("attendees", [])
                        ],
                        "location": item.get("location", ""),
                        "html_link": item.get("htmlLink", ""),
                    },
                )
            )

        return events


def _parse_google_datetime(dt_obj: dict[str, str]) -> datetime | None:
    """Parse Google Calendar dateTime or date field."""
    if "dateTime" in dt_obj:
        return datetime.fromisoformat(dt_obj["dateTime"])
    elif "date" in dt_obj:
        # All-day event — treat as full day
        d = date.fromisoformat(dt_obj["date"])
        return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
    return None


def get_calendar_adapter() -> CalendarAdapter:
    if os.getenv("CALENDAR_MOCK", "true").lower() == "true":
        return MockCalendarAdapter()
    return RealCalendarAdapter()
