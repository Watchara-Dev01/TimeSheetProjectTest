"""ClickUp adapter — mock and real implementations.

Toggle via CLICKUP_MOCK=true env var (D4-5 mock-first strategy).
"""

from __future__ import annotations

import os
import uuid
from abc import ABC, abstractmethod
from datetime import date, datetime, timezone
from typing import Any


class ClickUpActivity:
    """Normalized ClickUp activity."""

    def __init__(
        self,
        external_id: str,
        title: str,
        activity_date: date,
        duration_minutes: int,
        task_list: str = "",
        project_name: str = "",
        metadata: dict[str, Any] | None = None,
    ):
        self.external_id = external_id
        self.title = title
        self.activity_date = activity_date
        self.duration_minutes = duration_minutes
        self.task_list = task_list
        self.project_name = project_name
        self.metadata = metadata or {}


class ClickUpAdapter(ABC):
    @abstractmethod
    async def fetch_activities(self, user_id: str, target_date: date) -> list[ClickUpActivity]:
        ...


class MockClickUpAdapter(ClickUpAdapter):
    """In-memory mock data for development."""

    async def fetch_activities(self, user_id: str, target_date: date) -> list[ClickUpActivity]:
        return [
            ClickUpActivity(
                external_id=f"cu-{uuid.uuid4().hex[:8]}",
                title="Implement user authentication flow",
                activity_date=target_date,
                duration_minutes=180,
                task_list="Backend",
                project_name="Project Alpha",
                metadata={"status_change": "in_progress -> review", "assignee": user_id},
            ),
            ClickUpActivity(
                external_id=f"cu-{uuid.uuid4().hex[:8]}",
                title="Fix pagination bug on dashboard",
                activity_date=target_date,
                duration_minutes=60,
                task_list="Frontend",
                project_name="Project Alpha",
                metadata={"status_change": "open -> in_progress", "assignee": user_id},
            ),
            ClickUpActivity(
                external_id=f"cu-{uuid.uuid4().hex[:8]}",
                title="Write API documentation",
                activity_date=target_date,
                duration_minutes=90,
                task_list="Documentation",
                project_name="Project Beta",
                metadata={"time_tracked": True, "assignee": user_id},
            ),
        ]


class RealClickUpAdapter(ClickUpAdapter):
    """Real ClickUp API adapter (Task 8.2)."""

    async def fetch_activities(self, user_id: str, target_date: date) -> list[ClickUpActivity]:
        raise NotImplementedError("Real ClickUp adapter not yet implemented")


def get_clickup_adapter() -> ClickUpAdapter:
    if os.getenv("CLICKUP_MOCK", "true").lower() == "true":
        return MockClickUpAdapter()
    return RealClickUpAdapter()
