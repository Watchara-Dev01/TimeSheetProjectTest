"""Drafter personalization — few-shot example builder from AuditorMemory (Req 2.6, 6.4).

Injects last-N corrections per user into the Drafter prompt.
Updated daily by the retrain job (Req 6.3).
"""

from __future__ import annotations

import hashlib
from typing import Any


def compute_pattern_signature(
    activity_title: str,
    source: str,
    project_id: str,
) -> str:
    """Compute a pattern signature for recurring activity matching (Req 6.4).

    Hash of normalized title + source + project to identify recurring patterns.
    """
    normalized = f"{activity_title.lower().strip()}:{source}:{project_id}"
    return hashlib.sha256(normalized.encode()).hexdigest()[:16]


def build_few_shot_examples(
    user_memory_records: list[dict[str, Any]],
    current_pattern_signature: str,
    max_examples: int = 5,
) -> list[dict[str, str]]:
    """Build few-shot examples from user's correction history.

    Filters by pattern_signature match, then takes the most recent N corrections.
    Only applies when user has > 10 corrections on a pattern (Req 6.4).

    Args:
        user_memory_records: AuditorMemoryRecord entries for this user.
        current_pattern_signature: Pattern signature of the current activity.
        max_examples: Maximum number of examples to include.

    Returns:
        List of {original, corrected} pairs for prompt injection.
    """
    # Filter by matching pattern
    matching = [
        record for record in user_memory_records
        if record.get("pattern_signature") == current_pattern_signature
        and record.get("event_kind") == "edit"
        and record.get("edited_draft") is not None
    ]

    # Only apply if > 10 corrections on this pattern (Req 6.4)
    if len(matching) < 10:
        return []

    # Sort by most recent first
    matching.sort(key=lambda r: r.get("occurred_at", ""), reverse=True)

    # Take last N
    examples: list[dict[str, str]] = []
    for record in matching[:max_examples]:
        original = record.get("original_draft", {})
        edited = record.get("edited_draft", {})
        examples.append({
            "original_description": original.get("description", ""),
            "corrected_description": edited.get("description", ""),
            "original_duration": str(original.get("duration_minutes", "")),
            "corrected_duration": str(edited.get("duration_minutes", "")),
        })

    return examples


def format_few_shot_prompt(examples: list[dict[str, str]]) -> str:
    """Format few-shot examples into a prompt section.

    Returns empty string if no examples available.
    """
    if not examples:
        return ""

    lines = [
        "\n## Your past corrections for similar activities:",
        "Use these as guidance for how the user prefers their entries:",
        "",
    ]

    for i, ex in enumerate(examples, 1):
        lines.append(f"Example {i}:")
        lines.append(f"  Original: {ex['original_description']}")
        lines.append(f"  User corrected to: {ex['corrected_description']}")
        if ex.get("original_duration") != ex.get("corrected_duration"):
            lines.append(f"  Duration changed: {ex['original_duration']}min → {ex['corrected_duration']}min")
        lines.append("")

    return "\n".join(lines)
