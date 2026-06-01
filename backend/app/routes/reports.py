"""Report generation endpoints (Markdown + anomalies CSV)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse, Response
from sqlmodel import Session

from ..database import get_session
from ..models import GeneratedReport
from ..services import report

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/markdown", response_class=PlainTextResponse)
def get_markdown_report(session: Session = Depends(get_session)) -> str:
    md = report.build_markdown(session)
    # persist a copy for the generated_reports table
    session.add(GeneratedReport(content_markdown=md))
    session.commit()
    return md


@router.get("/anomalies.csv")
def get_anomalies_csv(session: Session = Depends(get_session)) -> Response:
    csv_text = report.anomalies_csv(session)
    return Response(
        content=csv_text,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=hellogpu_anomalies.csv"},
    )
