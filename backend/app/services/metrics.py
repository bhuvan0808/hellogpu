"""Dashboard metric aggregation computed from stored records."""
from __future__ import annotations

from collections import defaultdict
from typing import List

from sqlmodel import Session, select

from ..models import Anomaly, GpuUsageRecord
from ..schemas import (
    DashboardSummary,
    LowUtilJob,
    NamedValue,
    TimePoint,
)
from .anomaly_detection import IDLE_MAX_UTIL, IDLE_MIN_HOURS, LOW_UTIL_MIN_HOURS, LOW_UTIL_PCT


def _all_records(session: Session) -> List[GpuUsageRecord]:
    return list(session.exec(select(GpuUsageRecord)).all())


def summary(session: Session) -> DashboardSummary:
    records = _all_records(session)
    total_cost = sum(r.total_cost for r in records)
    total_hours = sum(r.duration_hours for r in records)

    # cost-weighted average utilization is more meaningful than a flat mean
    weight = sum(r.duration_hours for r in records) or 1.0
    avg_util = sum(r.utilization_percent * r.duration_hours for r in records) / weight

    by_project: dict = defaultdict(float)
    by_gpu: dict = defaultdict(float)
    for r in records:
        by_project[r.project or "(none)"] += r.total_cost
        by_gpu[r.gpu_type or "(none)"] += r.total_cost

    top_projects = [
        NamedValue(name=n, value=round(v, 2))
        for n, v in sorted(by_project.items(), key=lambda x: x[1], reverse=True)[:5]
    ]
    top_gpu_types = [
        NamedValue(name=n, value=round(v, 2))
        for n, v in sorted(by_gpu.items(), key=lambda x: x[1], reverse=True)[:5]
    ]

    anomalies = list(session.exec(select(Anomaly)).all())
    sev_counts = {"high": 0, "medium": 0, "low": 0}
    avoidable = 0.0
    for a in anomalies:
        sev_counts[a.severity] = sev_counts.get(a.severity, 0) + 1
        avoidable += a.estimated_savings

    failed_cost = sum(
        r.total_cost
        for r in records
        if r.status.lower() in {"failed", "stopped", "error", "cancelled", "canceled"}
    )

    return DashboardSummary(
        total_cost=round(total_cost, 2),
        total_gpu_hours=round(total_hours, 2),
        average_utilization=round(avg_util, 1),
        record_count=len(records),
        top_projects=top_projects,
        top_gpu_types=top_gpu_types,
        anomaly_count_by_severity=sev_counts,
        estimated_avoidable_waste=round(avoidable, 2),
        failed_job_cost_total=round(failed_cost, 2),
    )


def cost_over_time(session: Session) -> List[TimePoint]:
    by_day: dict = defaultdict(float)
    for r in _all_records(session):
        by_day[r.date] += r.total_cost
    return [TimePoint(date=d, cost=round(c, 2)) for d, c in sorted(by_day.items())]


def top_projects(session: Session, limit: int = 5) -> List[NamedValue]:
    by_project: dict = defaultdict(float)
    for r in _all_records(session):
        by_project[r.project or "(none)"] += r.total_cost
    return [
        NamedValue(name=n, value=round(v, 2))
        for n, v in sorted(by_project.items(), key=lambda x: x[1], reverse=True)[:limit]
    ]


def low_utilization_jobs(session: Session) -> List[LowUtilJob]:
    out: List[LowUtilJob] = []
    for r in _all_records(session):
        is_low = r.utilization_percent < LOW_UTIL_PCT and r.duration_hours > LOW_UTIL_MIN_HOURS
        is_idle = r.duration_hours > IDLE_MIN_HOURS and r.utilization_percent < IDLE_MAX_UTIL
        if is_low or is_idle:
            out.append(
                LowUtilJob(
                    job_name=r.job_name,
                    project=r.project,
                    gpu_type=r.gpu_type,
                    duration_hours=r.duration_hours,
                    utilization_percent=r.utilization_percent,
                    total_cost=round(r.total_cost, 2),
                )
            )
    out.sort(key=lambda j: j.total_cost, reverse=True)
    return out[:50]
