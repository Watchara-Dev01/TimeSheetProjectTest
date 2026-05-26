"""SOW Category check — task category vs SOW-defined categories (Req 3.2b).

Pure function, no IO.
"""

from __future__ import annotations

from typing import NamedTuple


class CategoryCheckResult(NamedTuple):
    """Result of a category match check."""

    is_match: bool
    entry_category: str
    sow_categories: list[str]
    suggested_categories: list[str]


def check_category_match(
    entry_category: str,
    sow_categories: list[dict],
) -> CategoryCheckResult:
    """Check if the entry's category exists in the SOW.

    Args:
        entry_category: Category assigned to the draft entry.
        sow_categories: List of category dicts from SOW [{name, cap_hours, rate}].

    Returns:
        CategoryCheckResult with match status and suggestions.
    """
    category_names = [cat["name"].lower() for cat in sow_categories]
    is_match = entry_category.lower() in category_names

    # If no match, suggest closest categories
    suggested: list[str] = []
    if not is_match:
        # Simple substring matching for suggestions
        entry_lower = entry_category.lower()
        for cat in sow_categories:
            cat_lower = cat["name"].lower()
            if (
                entry_lower in cat_lower
                or cat_lower in entry_lower
                or _word_overlap(entry_lower, cat_lower) > 0.3
            ):
                suggested.append(cat["name"])

        # If no substring match, suggest all categories
        if not suggested:
            suggested = [cat["name"] for cat in sow_categories]

    return CategoryCheckResult(
        is_match=is_match,
        entry_category=entry_category,
        sow_categories=[cat["name"] for cat in sow_categories],
        suggested_categories=suggested,
    )


def _word_overlap(a: str, b: str) -> float:
    """Calculate word overlap ratio between two strings."""
    words_a = set(a.split())
    words_b = set(b.split())
    if not words_a or not words_b:
        return 0.0
    overlap = len(words_a & words_b)
    return overlap / min(len(words_a), len(words_b))
