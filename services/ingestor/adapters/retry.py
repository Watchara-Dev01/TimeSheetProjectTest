"""Retry with exponential backoff — 1s/4s/16s, max 3 attempts (Req 1.6).

Used for transient failures from Calendar/ClickUp APIs.
"""

from __future__ import annotations

import asyncio
import functools
from typing import Any, Callable, TypeVar

T = TypeVar("T")

DEFAULT_DELAYS = [1.0, 4.0, 16.0]  # Exponential backoff: 1s, 4s, 16s


class RetryExhaustedError(Exception):
    """Raised when all retry attempts are exhausted."""

    def __init__(self, last_error: Exception, attempts: int):
        self.last_error = last_error
        self.attempts = attempts
        super().__init__(f"All {attempts} retry attempts exhausted. Last error: {last_error}")


async def retry_with_backoff(
    func: Callable[..., Any],
    *args: Any,
    delays: list[float] | None = None,
    retryable_exceptions: tuple[type[Exception], ...] = (Exception,),
    **kwargs: Any,
) -> Any:
    """Execute a function with retry and exponential backoff.

    Args:
        func: Async function to execute.
        *args: Positional arguments for func.
        delays: List of delay durations in seconds (default: [1, 4, 16]).
        retryable_exceptions: Tuple of exception types to retry on.
        **kwargs: Keyword arguments for func.

    Returns:
        Result of the function call.

    Raises:
        RetryExhaustedError: If all attempts fail.
    """
    retry_delays = delays or DEFAULT_DELAYS
    last_error: Exception | None = None

    # First attempt (no delay)
    try:
        return await func(*args, **kwargs)
    except retryable_exceptions as e:
        last_error = e

    # Retry attempts with backoff
    for i, delay in enumerate(retry_delays):
        await asyncio.sleep(delay)
        try:
            return await func(*args, **kwargs)
        except retryable_exceptions as e:
            last_error = e

    raise RetryExhaustedError(last_error or Exception("Unknown error"), len(retry_delays) + 1)
