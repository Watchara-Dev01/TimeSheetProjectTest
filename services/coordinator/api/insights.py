"""Insights API — burn rate, profitability, employee summary (Req 12).

GET /v1/insights/burn-rate — per-project burn rate time series
GET /v1/insights/employee-summary — per-employee weekly summary
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from coordinator.auth import AuthenticatedUser, require_role

router = APIRouter(prefix="/v1/insights", tags=["Insights"])


class BurnRateDataPoint(BaseModel):
    date: date
    actual_hours: float
    budgeted_hours: float
    burn_rate_percent: float


class BurnRateResponse(BaseModel):
    project_id: str
    project_name: str
    budget_hours: float
    cumulative_hours: float
    burn_rate_percent: float
    projected_overrun_date: Optional[date] = None
    time_series: list[BurnRateDataPoint]


@router.get("/burn-rate", response_model=list[BurnRateResponse])
async def get_burn_rate(
    project_id: str | None = None,
    user: AuthenticatedUser = Depends(require_role("ProjectManager", "Finance", "Administrator")),
) -> list[BurnRateResponse]:
    """Get per-project burn rate with time series (Req 12.1, 12.6).

    Refreshes with max staleness of 5 minutes (Req 12.5).
    """
    # Mock data for MVP
    return [
        BurnRateResponse(
            project_id="proj-alpha-001",
            project_name="Project Alpha",
            budget_hours=500,
            cumulative_hours=180,
            burn_rate_percent=36.0,
            projected_overrun_date=None,
            time_series=[
                BurnRateDataPoint(date=date(2025, 1, 6), actual_hours=40, budgeted_hours=50, burn_rate_percent=8.0),
                BurnRateDataPoint(date=date(2025, 1, 13), actual_hours=85, budgeted_hours=100, burn_rate_percent=17.0),
                BurnRateDataPoint(date=date(2025, 1, 20), actual_hours=130, budgeted_hours=150, burn_rate_percent=26.0),
                BurnRateDataPoint(date=date(2025, 1, 27), actual_hours=180, budgeted_hours=200, burn_rate_percent=36.0),
            ],
        ),
        BurnRateResponse(
            project_id="proj-beta-001",
            project_name="Project Beta",
            budget_hours=200,
            cumulative_hours=195,
            burn_rate_percent=97.5,
            projected_overrun_date=date(2025, 2, 3),
            time_series=[
                BurnRateDataPoint(date=date(2025, 3, 3), actual_hours=50, budgeted_hours=50, burn_rate_percent=25.0),
                BurnRateDataPoint(date=date(2025, 3, 10), actual_hours=120, budgeted_hours=100, burn_rate_percent=60.0),
                BurnRateDataPoint(date=date(2025, 3, 17), actual_hours=195, budgeted_hours=150, burn_rate_percent=97.5),
            ],
        ),
    ]


class EmployeeSummary(BaseModel):
    user_id: str
    display_name: str
    total_hours: float
    project_distribution: dict[str, float]
    anomaly_count: int


@router.get("/employee-summary", response_model=list[EmployeeSummary])
async def get_employee_summary(
    week_start: date | None = None,
    user: AuthenticatedUser = Depends(require_role("ProjectManager", "Finance", "Administrator")),
) -> list[EmployeeSummary]:
    """Get per-employee weekly activity summary (Req 12.2)."""
    return [
        EmployeeSummary(
            user_id="user-1",
            display_name="John Doe",
            total_hours=37.5,
            project_distribution={"Project Alpha": 30.0, "Project Beta": 7.5},
            anomaly_count=0,
        ),
        EmployeeSummary(
            user_id="user-2",
            display_name="Jane Smith",
            total_hours=40.0,
            project_distribution={"Project Alpha": 20.0, "Project Beta": 20.0},
            anomaly_count=1,
        ),
    ]
