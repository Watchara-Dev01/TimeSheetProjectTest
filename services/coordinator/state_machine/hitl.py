"""HITL State Machine — typed Python class enforcing billing transitions.

Transitions: Draft.pending_review → Entry.confirmed → Entry.approved → Entry.finalized
Refuses illegal transitions. CHECK constraint on DB enforces in parallel (Req 8.6).

No agent or admin can bypass this gate.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional


class EntryStatus(str, Enum):
    CONFIRMED = "confirmed"
    APPROVED = "approved"
    REJECTED = "rejected"
    FINALIZED = "finalized"


class DraftStatus(str, Enum):
    PENDING_REVIEW = "pending_review"
    CONFIRMED = "confirmed"
    DISCARDED = "discarded"


# Valid transitions map
_VALID_TRANSITIONS: dict[str, set[str]] = {
    "pending_review": {"confirmed", "discarded"},
    "confirmed": {"approved", "rejected"},
    "approved": {"finalized"},
    "rejected": {"confirmed"},  # Employee can re-confirm after revision
    # "finalized" → no further transitions allowed
}


class HITLStateMachine:
    """Enforces monotonic state transitions for the HITL workflow.

    Raises IllegalTransitionError on invalid state changes.
    """

    @staticmethod
    def validate_transition(current_status: str, new_status: str) -> bool:
        """Check if a transition is valid.

        Args:
            current_status: Current status of the draft/entry.
            new_status: Desired new status.

        Returns:
            True if transition is valid.

        Raises:
            IllegalTransitionError: If transition is not allowed.
        """
        allowed = _VALID_TRANSITIONS.get(current_status, set())
        if new_status not in allowed:
            raise IllegalTransitionError(
                f"Cannot transition from '{current_status}' to '{new_status}'. "
                f"Allowed: {allowed or 'none (terminal state)'}"
            )
        return True

    @staticmethod
    def can_confirm(draft_status: str) -> bool:
        """Check if a draft can be confirmed."""
        return draft_status == DraftStatus.PENDING_REVIEW

    @staticmethod
    def can_approve(entry_status: str) -> bool:
        """Check if an entry can be approved by PM."""
        return entry_status == EntryStatus.CONFIRMED

    @staticmethod
    def can_finalize(entry_status: str) -> bool:
        """Check if an entry can be finalized."""
        return entry_status == EntryStatus.APPROVED

    @staticmethod
    def is_terminal(status: str) -> bool:
        """Check if a status is terminal (no further transitions)."""
        return status == EntryStatus.FINALIZED


class IllegalTransitionError(Exception):
    """Raised when an illegal state transition is attempted."""

    pass
