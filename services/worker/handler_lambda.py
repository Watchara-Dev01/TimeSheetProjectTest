"""Lambda handler for short-lived scheduled jobs (ingestion trigger)."""

from typing import Any


def handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda entry point for short scheduled jobs."""
    # TODO: Route to appropriate job based on event payload
    return {"statusCode": 200, "body": "job complete"}
