"""Anomaly detection — deterministic rules (Req 3.8).

Detects:
(a) Total daily hours exceeding 12 hours
(b) Duplicate entries within ±15 minutes
(c) Entries on weekends/holidays without override flag
(d) Gaps greater than 2 hours during standard working hours

Pure functions, no IO, no LLM.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import NamedTuple


class Anomaly(NamedTuple):
    """A detected anomaly."""

    kind: str  # anomaly_daily_hours, anomaly_duplicate, anomaly_weekend, anomaly_gap
    detail: str
    severity: str  # warning, info


class AnomalyDetectionResult(NamedTuple):
    """Result of anomaly detection."""

    anomalies: list[Anomaly]
    has_anomalies: bool


def detect_anomalies(
    entry_date: date,
    entry_start: datetime | None,
    entry_duration_minutes: int,
    existing_entries_today: list[dict],
    is_weekend_override: bool = False,
    holidays: list[date] | None = None,
    working_hours_start: time = time(9, 0),
    working_hours_end: time = time(18, 0),
) -> AnomalyDetectionResult:
    """Run all anomaly detectors on a draft entry.

    Args:
        entry_date: Date of the entry.
        entry_start: Start time of the entry (None for ClickUp tasks without time).
        entry_duration_minutes: Duration in minutes.
        existing_entries_today: List of existing entries for the same day.
        is_weekend_override: Whether user explicitly flagged weekend work.
        holidays: List of holiday dates.
        working_hours_start: Start of standard working hours.
        working_hours_end: End of standard working hours.

    Returns:
        AnomalyDetectionResult with list of detected anomalies.
    """
    anomalies: list[Anomaly] = []

    # (a) Daily hours > 12
    daily_anomaly = _check_daily_hours(entry_duration_minutes, existing_entries_today)
    if daily_anomaly:
        anomalies.append(daily_anomaly)

    # (b) Duplicate within ±15 minutes
    if entry_start:
        dup_anomaly = _check_duplicate(entry_start, existing_entries_today)
        if dup_anomaly:
            anomalies.append(dup_anomaly)

    # (c) Weekend/holiday without override
    weekend_anomaly = _check_weekend_holiday(
        entry_date, is_weekend_override, holidays or []
    )
    if weekend_anomaly:
        anomalies.append(weekend_anomaly)

    # (d) Gap > 2 hours during working hours
    if entry_start:
        gap_anomaly = _check_gap(
            entry_start, existing_entries_today, working_hours_start, working_hours_end
        )
        if gap_anomaly:
            anomalies.append(gap_anomaly)

    return AnomalyDetectionResult(
        anomalies=anomalies,
        has_anomalies=len(anomalies) > 0,
    )


def _check_daily_hours(
    entry_duration_minutes: int,
    existing_entries: list[dict],
) -> Anomaly | None:
    """Check if total daily hours exceed 12."""
    total_minutes = sum(e.get("duration_minutes", 0) for e in existing_entries)
    total_minutes += entry_duration_minutes

    if total_minutes > 12 * 60:
        total_hours = total_minutes / 60
        return Anomaly(
            kind="anomaly_daily_hours",
            detail=f"Total daily hours ({total_hours:.1f}h) exceed 12h limit",
            severity="warning",
        )
    return None


def _check_duplicate(
    entry_start: datetime,
    existing_entries: list[dict],
    tolerance_minutes: int = 15,
) -> Anomaly | None:
    """Check for duplicate entries within ±15 minutes."""
    for existing in existing_entries:
        existing_start = existing.get("start_at")
        if not existing_start:
            continue

        if isinstance(existing_start, str):
            try:
                existing_start = datetime.fromisoformat(existing_start)
            except ValueError:
                continue

        diff = abs((entry_start - existing_start).total_seconds()) / 60
        if diff <= tolerance_minutes:
            return Anomaly(
                kind="anomaly_duplicate",
                detail=f"Possible duplicate — entry within ±{tolerance_minutes}min of '{existing.get('title', 'existing entry')}'",
                severity="warning",
            )
    return None


def _check_weekend_holiday(
    entry_date: date,
    is_override: bool,
    holidays: list[date],
) -> Anomaly | None:
    """Check for entries on weekends/holidays without override."""
    if is_override:
        return None

    if entry_date.weekday() >= 5:  # Saturday=5, Sunday=6
        day_name = "Saturday" if entry_date.weekday() == 5 else "Sunday"
        return Anomaly(
            kind="anomaly_weekend",
            detail=f"Entry on {day_name} without weekend override flag",
            severity="info",
        )

    if entry_date in holidays:
        return Anomaly(
            kind="anomaly_weekend",
            detail=f"Entry on holiday ({entry_date}) without override flag",
            severity="info",
        )

    return None


def _check_gap(
    entry_start: datetime,
    existing_entries: list[dict],
    working_start: time,
    working_end: time,
) -> Anomaly | None:
    """Check for gaps > 2 hours during standard working hours."""
    if not existing_entries:
        return None

    # Only check during working hours
    entry_time = entry_start.time()
    if entry_time < working_start or entry_time > working_end:
        return None

    # Find the latest end time before this entry
    latest_end: datetime | None = None
    for existing in existing_entries:
        end_at = existing.get("end_at")
        if not end_at:
            continue
        if isinstance(end_at, str):
            try:
                end_at = datetime.fromisoformat(end_at)
            except ValueError:
                continue
        if end_at < entry_start:
            if latest_end is None or end_at > latest_end:
                latest_end = end_at

    if latest_end:
        gap_minutes = (entry_start - latest_end).total_seconds() / 60
        if gap_minutes > 120:  # > 2 hours
            return Anomaly(
                kind="anomaly_gap",
                detail=f"Gap of {gap_minutes / 60:.1f}h detected during working hours",
                severity="info",
            )

    return None
