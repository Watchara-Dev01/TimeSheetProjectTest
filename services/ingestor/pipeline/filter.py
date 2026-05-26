"""Privacy Mode filter — excludes private calendar events (Req 1.3, 5.11, 10.7).

When Privacy Mode is ON:
- Exclude calendar events with visibility=private
- Exclude events with "Private" or "Personal" in title
- ClickUp tasks are NOT filtered (OQ-1 default: no equivalent flag)
"""

from __future__ import annotations

from ..adapters.google_calendar import CalendarEvent


def apply_privacy_filter(
    events: list[CalendarEvent],
    privacy_mode_enabled: bool,
) -> list[CalendarEvent]:
    """Filter out private events when Privacy Mode is enabled.

    Args:
        events: Raw calendar events from adapter.
        privacy_mode_enabled: User's Privacy Mode setting (default ON per Req 5.11).

    Returns:
        Filtered list of events safe for processing.
    """
    if not privacy_mode_enabled:
        return events

    return [event for event in events if not event.is_private]
