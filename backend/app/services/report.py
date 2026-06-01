"""Human-readable Markdown report generation."""
from __future__ import annotations

import io
from datetime import datetime

from sqlmodel import Session, select

from ..models import Anomaly
from . import metrics


def build_markdown(session: Session) -> str:
    s = metrics.summary(session)
    anomalies = list(session.exec(select(Anomaly)).all())
    cot = metrics.cost_over_time(session)

    lines: list[str] = []
    w = lines.append

    w("# HelloGPU Cost & Usage Report")
    w("")
    w(f"_Generated {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}_")
    w("")

    # --- Overview ---
    w("## Overview")
    w("")
    w(f"- **Total spend:** ${s.total_cost:,.2f}")
    w(f"- **Total GPU hours:** {s.total_gpu_hours:,.1f}")
    w(f"- **Average utilization (cost-weighted):** {s.average_utilization:.1f}%")
    w(f"- **Records analysed:** {s.record_count}")
    w(f"- **Estimated avoidable waste:** ${s.estimated_avoidable_waste:,.2f}")
    w(f"- **Failed / stopped job cost:** ${s.failed_job_cost_total:,.2f}")
    if cot:
        w(f"- **Date range:** {cot[0].date} → {cot[-1].date}")
    w("")

    # --- Top cost drivers ---
    w("## Top cost drivers")
    w("")
    w("### By project")
    w("")
    if s.top_projects:
        w("| Project | Spend |")
        w("| --- | ---: |")
        for p in s.top_projects:
            w(f"| {p.name} | ${p.value:,.2f} |")
    else:
        w("_No project data._")
    w("")
    w("### By GPU type")
    w("")
    if s.top_gpu_types:
        w("| GPU type | Spend |")
        w("| --- | ---: |")
        for g in s.top_gpu_types:
            w(f"| {g.name} | ${g.value:,.2f} |")
    else:
        w("_No GPU data._")
    w("")

    # --- Anomalies ---
    w("## Anomalies found")
    w("")
    if not anomalies:
        w("No anomalies detected. 🎉")
    else:
        sev = s.anomaly_count_by_severity
        w(
            f"**{len(anomalies)} total** — "
            f"{sev.get('high', 0)} high, {sev.get('medium', 0)} medium, "
            f"{sev.get('low', 0)} low."
        )
        w("")
        for a in sorted(anomalies, key=lambda x: _sev_rank(x.severity)):
            w(f"### [{a.severity.upper()}] {a.title}")
            w("")
            w(a.explanation)
            w("")
            w(f"- **Suggested action:** {a.suggested_action}")
            if a.estimated_savings:
                w(f"- **Estimated savings:** ${a.estimated_savings:,.2f}")
            w("")

    # --- Recommendations summary ---
    w("## Recommendations summary")
    w("")
    if s.estimated_avoidable_waste > 0:
        w(
            f"Addressing the issues above could recover roughly "
            f"**${s.estimated_avoidable_waste:,.2f}** in avoidable GPU spend."
        )
    else:
        w("No obvious avoidable waste detected in this dataset.")
    w("")

    return "\n".join(lines)


def _sev_rank(severity: str) -> int:
    return {"high": 0, "medium": 1, "low": 2}.get(severity, 3)


def anomalies_csv(session: Session) -> str:
    import csv

    anomalies = list(session.exec(select(Anomaly)).all())
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "rule",
            "title",
            "severity",
            "project",
            "team",
            "job_name",
            "resource_id",
            "estimated_savings",
            "explanation",
            "suggested_action",
        ]
    )
    for a in anomalies:
        writer.writerow(
            [
                a.rule,
                a.title,
                a.severity,
                a.project,
                a.team,
                a.job_name,
                a.resource_id,
                a.estimated_savings,
                a.explanation,
                a.suggested_action,
            ]
        )
    return buf.getvalue()
