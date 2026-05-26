"""Live ClickUp API — fetches tasks and time tracking using API key.

GET /v1/clickup/tasks — fetch tasks assigned to user
GET /v1/clickup/time-entries — fetch time entries for today
POST /v1/clickup/drafts — generate drafts from ClickUp data
"""

from __future__ import annotations

import os
import uuid
from datetime import date, datetime, timezone, timedelta
from typing import Any

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/v1/clickup", tags=["ClickUp Live"])

CLICKUP_API_KEY = os.getenv("CLICKUP_API_KEY", "pk_312605553_ZCT0O1GVZ95FYAOVJ7TC5VOCT4EOY7UN")
CLICKUP_BASE_URL = "https://api.clickup.com/api/v2"


def _headers() -> dict[str, str]:
    return {"Authorization": CLICKUP_API_KEY}


class ClickUpTask(BaseModel):
    id: str
    name: str
    status: str
    project: str
    list_name: str
    date_updated: str | None = None
    time_spent_ms: int = 0


class ClickUpTimeEntry(BaseModel):
    id: str
    task_id: str | None = None
    task_name: str
    duration_ms: int
    start: str
    end: str


class DraftFromClickUp(BaseModel):
    id: str
    project_name: str
    activity_date: str
    duration_minutes: int
    description: str
    audit_status: str
    status: str
    source: str
    clickup_status: str = ""  # ClickUp task status (to do, doing, done, etc.)


@router.get("/teams")
async def get_teams() -> list[dict]:
    """Get ClickUp teams/workspaces."""
    async with httpx.AsyncClient() as client:
        res = await client.get(f"{CLICKUP_BASE_URL}/team", headers=_headers())
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        data = res.json()
    return data.get("teams", [])


@router.get("/tasks", response_model=list[ClickUpTask])
async def get_tasks(team_id: str | None = None) -> list[ClickUpTask]:
    """Fetch tasks assigned to the user (via API key owner)."""
    # First get teams if not provided
    async with httpx.AsyncClient() as client:
        if not team_id:
            teams_res = await client.get(f"{CLICKUP_BASE_URL}/team", headers=_headers())
            if teams_res.status_code != 200:
                raise HTTPException(status_code=teams_res.status_code, detail=teams_res.text)
            teams = teams_res.json().get("teams", [])
            if not teams:
                return []
            team_id = teams[0]["id"]

        # Get tasks assigned to me
        # First get my user ID
        user_id = None
        teams_data = teams_res.json().get("teams", [])
        for team in teams_data:
            for member in team.get("members", []):
                user_info = member.get("user", {})
                if user_info:
                    user_id = user_info.get("id")
                    break
            if user_id:
                break

        params: dict[str, Any] = {
            "order_by": "updated",
            "reverse": "true",
            "subtasks": "true",
            "include_closed": "false",
        }
        if user_id:
            params["assignees[]"] = [str(user_id)]

        res = await client.get(
            f"{CLICKUP_BASE_URL}/team/{team_id}/task",
            headers=_headers(),
            params=params,
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        data = res.json()

    tasks = []
    for task in data.get("tasks", []):
        tasks.append(ClickUpTask(
            id=task.get("id", ""),
            name=task.get("name", ""),
            status=task.get("status", {}).get("status", "unknown"),
            project=task.get("project", {}).get("name", "") if task.get("project") else "",
            list_name=task.get("list", {}).get("name", "") if task.get("list") else "",
            date_updated=task.get("date_updated"),
            time_spent_ms=int(task.get("time_spent", 0) or 0),
        ))

    return tasks


@router.get("/time-entries", response_model=list[ClickUpTimeEntry])
async def get_time_entries(team_id: str | None = None) -> list[ClickUpTimeEntry]:
    """Fetch today's time tracking entries."""
    async with httpx.AsyncClient() as client:
        if not team_id:
            teams_res = await client.get(f"{CLICKUP_BASE_URL}/team", headers=_headers())
            if teams_res.status_code != 200:
                raise HTTPException(status_code=teams_res.status_code, detail=teams_res.text)
            teams = teams_res.json().get("teams", [])
            if not teams:
                return []
            team_id = teams[0]["id"]

        # Today's range in milliseconds
        now = datetime.now(timezone.utc)
        start_of_day = int(now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp() * 1000)
        end_of_day = int((now.replace(hour=23, minute=59, second=59, microsecond=0)).timestamp() * 1000)

        res = await client.get(
            f"{CLICKUP_BASE_URL}/team/{team_id}/time_entries",
            headers=_headers(),
            params={
                "start_date": str(start_of_day),
                "end_date": str(end_of_day),
            },
        )
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        data = res.json()

    entries = []
    for entry in data.get("data", []):
        entries.append(ClickUpTimeEntry(
            id=entry.get("id", ""),
            task_id=entry.get("task", {}).get("id") if entry.get("task") else None,
            task_name=entry.get("task", {}).get("name", "No task") if entry.get("task") else "No task",
            duration_ms=int(entry.get("duration", 0) or 0),
            start=entry.get("start", ""),
            end=entry.get("end", ""),
        ))

    return entries


@router.post("/drafts", response_model=list[DraftFromClickUp])
async def generate_drafts_from_clickup() -> list[DraftFromClickUp]:
    """Fetch ClickUp tasks and time entries, generate timesheet drafts."""
    # Get all tasks (not just today's)
    tasks = await get_tasks()

    today = date.today()
    drafts: list[DraftFromClickUp] = []

    # Generate drafts from active tasks (in progress, doing, review)
    # Filter to ZenProduct ([ZENN] Sprint) only
    active_statuses = {"doing", "in progress", "in review", "review", "waiting to deploy [dev]"}
    for task in tasks:
        if task.status.lower() in active_statuses and "zenn" in task.project.lower():
            duration = max(30, task.time_spent_ms // 60000) if task.time_spent_ms > 0 else 60
            description = _generate_description(task.name, task.status)
            project_name = task.project or task.list_name or "General"

            drafts.append(DraftFromClickUp(
                id=str(uuid.uuid4()),
                project_name=project_name,
                activity_date=str(today),
                duration_minutes=duration,
                description=description,
                audit_status="clean",
                status="pending_review",
                source="clickup",
                clickup_status=task.status,
            ))

    # Also get time entries for today
    try:
        time_entries = await get_time_entries()
        for entry in time_entries:
            duration = max(1, entry.duration_ms // 60000)
            drafts.append(DraftFromClickUp(
                id=str(uuid.uuid4()),
                project_name="Time Tracked",
                activity_date=str(today),
                duration_minutes=duration,
                description=f"Worked on {entry.task_name} (time tracked).",
                audit_status="clean",
                status="pending_review",
                source="clickup",
            ))
    except Exception:
        pass  # Time entries may fail if no entries today

    return drafts


def _generate_description(task_name: str, status: str) -> str:
    """Generate NL description from task name and status."""
    status_lower = status.lower()
    if status_lower in ("complete", "closed", "done"):
        return f"Completed task: {task_name}."
    if status_lower in ("in progress", "doing"):
        return f"Worked on: {task_name} — currently in progress."
    if status_lower in ("review", "in review"):
        return f"Submitted for review: {task_name}."
    return f"Updated task: {task_name} (status: {status})."
