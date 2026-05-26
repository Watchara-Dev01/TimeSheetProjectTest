"""Observability module — structured logging and correlation-id propagation."""

from .logger import get_logger, configure_logging
from .correlation import CorrelationIdMiddleware, get_correlation_id

__all__ = [
    "get_logger",
    "configure_logging",
    "CorrelationIdMiddleware",
    "get_correlation_id",
]
