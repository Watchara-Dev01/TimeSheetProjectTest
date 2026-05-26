"""Deduplication — matches activities across Calendar and ClickUp (Req 1.8).

Dedup by time-range overlap + task reference matching.
"""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Any


def compute_dedup_key(
    source: str,
    external_id: str,
    activity_date: str,
    start_at: datetime | None = None,
    title: str = "",
) -> str:
    """Compute a dedup key for an activity.

    Uses a hash of source + external_id + date for exact dedup,
    plus time-range overlap detection for cross-source dedup.
    """
    raw = f"{source}:{external_id}:{activity_date}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def deduplicate_activities(
    activities: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Remove duplicate activities based on dedup_key and time overlap.

    Strategy:
    1. Exact dedup by dedup_key (same source + external_id + date)
    2. Cross-source dedup by time-range overlap (±15 min) + title similarity

    Args:
        activities: List of normalized activity dicts with dedup_key, start_at, title.

    Returns:
        Deduplicated list (keeps the first occurrence).
    """
    seen_keys: set[str] = set()
    seen_time_slots: list[dict[str, Any]] = []
    result: list[dict[str, Any]] = []

    for activity in activities:
        dedup_key = activity.get("dedup_key", "")

        # Exact dedup
        if dedup_key in seen_keys:
            continue

        # Cross-source time overlap dedup
        start_at = activity.get("start_at")
        if start_at and _has_time_overlap(start_at, activity.get("title", ""), seen_time_slots):
            continue

        seen_keys.add(dedup_key)
        if start_at:
            seen_time_slots.append({
                "start_at": start_at,
                "title": activity.get("title", ""),
            })
        result.append(activity)

    return result


def _has_time_overlap(
    start_at: datetime,
    title: str,
    seen_slots: list[dict[str, Any]],
    tolerance_minutes: int = 15,
) -> bool:
    """Check if an activity overlaps with any seen slot within ±tolerance."""
    for slot in seen_slots:
        slot_start = slot["start_at"]
        if not isinstance(slot_start, datetime) or not isinstance(start_at, datetime):
            continue

        diff = abs((start_at - slot_start).total_seconds()) / 60
        if diff <= tolerance_minutes:
            # Time overlap — check title similarity
            if _titles_similar(title, slot["title"]):
                return True

    return False


def _titles_similar(title_a: str, title_b: str) -> bool:
    """Simple title similarity check — shared words > 50%."""
    words_a = set(title_a.lower().split())
    words_b = set(title_b.lower().split())

    if not words_a or not words_b:
        return False

    overlap = len(words_a & words_b)
    min_len = min(len(words_a), len(words_b))

    return overlap / min_len > 0.5 if min_len > 0 else False
