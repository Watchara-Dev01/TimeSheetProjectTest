"""Multi-day event splitter (Req 1.7).

Splits calendar events spanning multiple days into per-day segments
with proportional duration.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

from ..adapters.google_calendar import CalendarEvent


def split_multi_day_events(events: list[CalendarEvent]) -> list[CalendarEvent]:
    """Split events spanning multiple days into per-day segments.

    Each segment gets proportional duration based on the total event span.

    Args:
        events: Calendar events (may span multiple days).

    Returns:
        Flat list of single-day events.
    """
    result: list[CalendarEvent] = []

    for event in events:
        start_date = event.start_at.date()
        end_date = event.end_at.date()

        if start_date == end_date:
            # Single-day event — no split needed
            result.append(event)
            continue

        # Multi-day: split proportionally
        total_minutes = event.duration_minutes
        total_days = (end_date - start_date).days + 1

        for day_offset in range(total_days):
            current_date = start_date + timedelta(days=day_offset)

            # Calculate this day's portion
            if day_offset == 0:
                # First day: from start_at to end of day
                day_end = datetime(
                    current_date.year, current_date.month, current_date.day,
                    23, 59, 59, tzinfo=timezone.utc
                )
                day_minutes = int((day_end - event.start_at).total_seconds() / 60)
            elif day_offset == total_days - 1:
                # Last day: from start of day to end_at
                day_start = datetime(
                    current_date.year, current_date.month, current_date.day,
                    0, 0, 0, tzinfo=timezone.utc
                )
                day_minutes = int((event.end_at - day_start).total_seconds() / 60)
            else:
                # Middle days: full day proportional
                day_minutes = total_minutes // total_days

            # Clamp to reasonable bounds
            day_minutes = max(1, min(day_minutes, 1440))

            segment = CalendarEvent(
                external_id=f"{event.external_id}_day{day_offset}",
                title=event.title,
                start_at=datetime(
                    current_date.year, current_date.month, current_date.day,
                    event.start_at.hour if day_offset == 0 else 0,
                    event.start_at.minute if day_offset == 0 else 0,
                    tzinfo=timezone.utc,
                ),
                end_at=datetime(
                    current_date.year, current_date.month, current_date.day,
                    event.end_at.hour if day_offset == total_days - 1 else 23,
                    event.end_at.minute if day_offset == total_days - 1 else 59,
                    tzinfo=timezone.utc,
                ),
                visibility=event.visibility,
                metadata={**event.metadata, "split_day": day_offset, "original_id": event.external_id},
            )
            result.append(segment)

    return result
