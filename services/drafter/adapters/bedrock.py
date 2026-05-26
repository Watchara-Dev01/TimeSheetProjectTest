"""Bedrock adapter — mock and real implementations for Drafter (Claude Sonnet).

Toggle via BEDROCK_MOCK=true env var (D4-5 mock-first strategy).
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any


class BedrockDrafterAdapter(ABC):
    """Abstract adapter for Bedrock LLM calls."""

    @abstractmethod
    async def generate_description(
        self, activity_title: str, activity_metadata: dict[str, Any] | None, project_name: str
    ) -> str:
        """Generate a natural-language timesheet description."""
        ...


class MockBedrockDrafterAdapter(BedrockDrafterAdapter):
    """Deterministic mock — returns canned NL descriptions per fixture activity."""

    TEMPLATES = {
        "meeting": "Attended {title} — discussed project progress and next steps.",
        "development": "Worked on {title} — implemented features and resolved issues.",
        "review": "Reviewed {title} — provided feedback and approved changes.",
        "default": "Completed work on {title}.",
    }

    async def generate_description(
        self, activity_title: str, activity_metadata: dict[str, Any] | None, project_name: str
    ) -> str:
        title_lower = activity_title.lower()

        if any(kw in title_lower for kw in ("meeting", "standup", "sync", "call")):
            template = self.TEMPLATES["meeting"]
        elif any(kw in title_lower for kw in ("dev", "implement", "code", "fix", "bug")):
            template = self.TEMPLATES["development"]
        elif any(kw in title_lower for kw in ("review", "pr", "feedback")):
            template = self.TEMPLATES["review"]
        else:
            template = self.TEMPLATES["default"]

        return template.format(title=activity_title)


class RealBedrockDrafterAdapter(BedrockDrafterAdapter):
    """Real Bedrock adapter — calls Claude Sonnet via InvokeModelWithResponseStream."""

    async def generate_description(
        self, activity_title: str, activity_metadata: dict[str, Any] | None, project_name: str
    ) -> str:
        # TODO: Implement real Bedrock call (Task 8.7)
        raise NotImplementedError("Real Bedrock adapter not yet implemented")


def get_drafter_adapter() -> BedrockDrafterAdapter:
    """Factory — returns mock or real adapter based on env."""
    if os.getenv("BEDROCK_MOCK", "true").lower() == "true":
        return MockBedrockDrafterAdapter()
    return RealBedrockDrafterAdapter()
