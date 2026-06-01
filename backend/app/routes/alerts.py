"""Alerts (anomalies) endpoint."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, select

from ..database import get_session
from ..models import Anomaly
from ..schemas import AnomalyOut

router = APIRouter(prefix="/api", tags=["alerts"])

_SEV_RANK = {"high": 0, "medium": 1, "low": 2}


@router.get("/alerts", response_model=List[AnomalyOut])
def get_alerts(
    severity: Optional[str] = Query(default=None),
    session: Session = Depends(get_session),
) -> List[AnomalyOut]:
    query = select(Anomaly)
    if severity:
        query = query.where(Anomaly.severity == severity)
    rows = list(session.exec(query).all())
    rows.sort(key=lambda a: (_SEV_RANK.get(a.severity, 3), -a.estimated_savings))
    return [
        AnomalyOut(
            id=a.id,
            rule=a.rule,
            title=a.title,
            severity=a.severity,
            explanation=a.explanation,
            project=a.project,
            team=a.team,
            job_name=a.job_name,
            resource_id=a.resource_id,
            suggested_action=a.suggested_action,
            estimated_savings=a.estimated_savings,
        )
        for a in rows
    ]
