"""Idempotency guard for scheduled jobs.

Keys on (job_type, run_date, scope_id) to prevent double-execution.
"""

from datetime import date


async def is_already_executed(job_type: str, run_date: date, scope_id: str) -> bool:
    """Check if a job has already been executed for the given scope."""
    # TODO: Query idempotency table
    return False


async def mark_executed(job_type: str, run_date: date, scope_id: str) -> None:
    """Mark a job as executed."""
    # TODO: Insert into idempotency table
    pass
