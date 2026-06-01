"""Dashboard read endpoints."""
from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends
from sqlmodel import Session

from ..database import get_session
from ..schemas import DashboardSummary, LowUtilJob, NamedValue, TimePoint
from ..services import metrics

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def get_summary(session: Session = Depends(get_session)) -> DashboardSummary:
    return metrics.summary(session)


@router.get("/cost-over-time", response_model=List[TimePoint])
def get_cost_over_time(session: Session = Depends(get_session)) -> List[TimePoint]:
    return metrics.cost_over_time(session)


@router.get("/top-projects", response_model=List[NamedValue])
def get_top_projects(session: Session = Depends(get_session)) -> List[NamedValue]:
    return metrics.top_projects(session)


@router.get("/low-utilization", response_model=List[LowUtilJob])
def get_low_utilization(session: Session = Depends(get_session)) -> List[LowUtilJob]:
    return metrics.low_utilization_jobs(session)
