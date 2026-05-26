"""Lambda handler for scheduled daily ingestion (17:00 local per user).

Triggered by EventBridge at 10:00 UTC (17:00 ICT).
Iterates users with connected integrations, runs pipeline per user.
Timezone-aware scheduling per user (Req 1.1).
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timezone
from typing import Any


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda entry point for daily ingestion.

    Process:
    1. Query all users with connected integrations
    2. Filter to users whose local time is ~17:00 (±30 min)
    3. Run ingestion pipeline per user
    4. Handle errors with retry (Req 1.6)
    """
    result = asyncio.get_event_loop().run_until_complete(_run_daily_ingestion())
    return {"statusCode": 200, "body": result}


async def _run_daily_ingestion() -> dict[str, Any]:
    """Run daily ingestion for all eligible users."""
    # TODO: Query users with IntegrationConnection.status = 'connected'
    # TODO: Filter by timezone (user.timezone → check if local time is ~17:00)
    # TODO: For each user, run ingest_activities with retry
    # TODO: On auth error, mark IntegrationConnection.status = 'needs_reauth'
    # TODO: On transient error, retry with backoff (1s/4s/16s)

    return {
        "users_processed": 0,
        "events_ingested": 0,
        "errors": 0,
        "run_date": str(date.today()),
    }
