"""Rule-based anomaly detection (no ML).

Each detector scans a list of GpuUsageRecord and yields Anomaly objects. The
public entry point ``detect_anomalies`` runs all detectors and returns the
combined list. Thresholds are module-level constants so they're easy to tune
and to reference from tests.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date as date_cls, datetime, timedelta
from typing import Dict, List

from ..models import Anomaly, GpuUsageRecord
from . import recommendations as rec

# --- tunable thresholds ---
DAILY_SPIKE_PCT = 0.30          # 30% above 7-day average
JOB_SPIKE_MULTIPLIER = 2.0      # 2x project average
LOW_UTIL_PCT = 20.0
LOW_UTIL_MIN_HOURS = 4.0
IDLE_MIN_HOURS = 8.0
IDLE_MAX_UTIL = 10.0
GPU_SURGE_PCT = 0.50            # 50% week-over-week
FAILED_JOB_COST_THRESHOLD = 50.0
DAILY_SPIKE_MIN_COST = 10.0     # ignore trivially small daily totals


def _week_key(d: str) -> str:
    """Return the Monday of the ISO week containing date string d."""
    dt = datetime.strptime(d, "%Y-%m-%d").date()
    monday = dt - timedelta(days=dt.weekday())
    return monday.isoformat()


def detect_anomalies(records: List[GpuUsageRecord], upload_id: int | None = None) -> List[Anomaly]:
    anomalies: List[Anomaly] = []
    anomalies += _daily_spend_spike(records)
    anomalies += _job_cost_spike(records)
    anomalies += _low_utilization_waste(records)
    anomalies += _idle_expensive_run(records)
    anomalies += _gpu_type_surge(records)
    anomalies += _untagged_resource(records)
    anomalies += _failed_expensive_job(records)
    for a in anomalies:
        a.upload_id = upload_id
    return anomalies


def _daily_spend_spike(records: List[GpuUsageRecord]) -> List[Anomaly]:
    # project -> {date -> cost}
    by_project: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for r in records:
        by_project[r.project][r.date] += r.total_cost

    out: List[Anomaly] = []
    for project, day_costs in by_project.items():
        days = sorted(day_costs)
        for day in days:
            cost = day_costs[day]
            if cost < DAILY_SPIKE_MIN_COST:
                continue
            d = datetime.strptime(day, "%Y-%m-%d").date()
            window = [
                day_costs[k]
                for k in day_costs
                if 0 < (d - datetime.strptime(k, "%Y-%m-%d").date()).days <= 7
            ]
            if len(window) < 2:
                continue
            baseline = sum(window) / len(window)
            if baseline <= 0:
                continue
            pct = (cost - baseline) / baseline
            if pct > DAILY_SPIKE_PCT:
                out.append(
                    Anomaly(
                        rule="daily_spend_spike",
                        title=f"Daily spend spike in {project}",
                        severity="high" if pct > 0.6 else "medium",
                        explanation=rec.explain_daily_spike(project, day, cost, baseline, pct * 100),
                        project=project,
                        suggested_action=rec.action_for("daily_spend_spike"),
                        estimated_savings=round(cost - baseline, 2),
                    )
                )
    return out


def _job_cost_spike(records: List[GpuUsageRecord]) -> List[Anomaly]:
    # group costs by project to compute a per-project average
    by_project: Dict[str, List[GpuUsageRecord]] = defaultdict(list)
    for r in records:
        by_project[r.project].append(r)

    out: List[Anomaly] = []
    for project, recs in by_project.items():
        if len(recs) < 3:
            continue
        avg = sum(r.total_cost for r in recs) / len(recs)
        if avg <= 0:
            continue
        for r in recs:
            if r.total_cost > JOB_SPIKE_MULTIPLIER * avg and r.total_cost > 1:
                out.append(
                    Anomaly(
                        rule="job_cost_spike",
                        title=f"Unusually expensive job in {project}",
                        severity="high" if r.total_cost > 3 * avg else "medium",
                        explanation=rec.explain_job_spike(r.job_name, project, r.total_cost, avg),
                        project=project,
                        team=r.team,
                        job_name=r.job_name,
                        resource_id=r.resource_id,
                        suggested_action=rec.action_for("job_cost_spike"),
                        estimated_savings=round(r.total_cost - avg, 2),
                    )
                )
    return out


def _low_utilization_waste(records: List[GpuUsageRecord]) -> List[Anomaly]:
    out: List[Anomaly] = []
    for r in records:
        if r.utilization_percent < LOW_UTIL_PCT and r.duration_hours > LOW_UTIL_MIN_HOURS:
            # don't double-report the more severe idle case
            if r.duration_hours > IDLE_MIN_HOURS and r.utilization_percent < IDLE_MAX_UTIL:
                continue
            wasted = r.total_cost * (1 - r.utilization_percent / 100.0)
            out.append(
                Anomaly(
                    rule="low_utilization_waste",
                    title=f"Low GPU utilization: {r.job_name or r.resource_id}",
                    severity="medium",
                    explanation=rec.explain_low_utilization(
                        r.job_name, r.duration_hours, r.utilization_percent
                    ),
                    project=r.project,
                    team=r.team,
                    job_name=r.job_name,
                    resource_id=r.resource_id,
                    suggested_action=rec.action_for("low_utilization_waste"),
                    estimated_savings=round(wasted, 2),
                )
            )
    return out


def _idle_expensive_run(records: List[GpuUsageRecord]) -> List[Anomaly]:
    out: List[Anomaly] = []
    for r in records:
        if r.duration_hours > IDLE_MIN_HOURS and r.utilization_percent < IDLE_MAX_UTIL:
            wasted = r.total_cost * (1 - r.utilization_percent / 100.0)
            out.append(
                Anomaly(
                    rule="idle_expensive_run",
                    title=f"Idle expensive run: {r.job_name or r.resource_id}",
                    severity="high",
                    explanation=rec.explain_idle_expensive(
                        r.job_name, r.duration_hours, r.utilization_percent, r.total_cost
                    ),
                    project=r.project,
                    team=r.team,
                    job_name=r.job_name,
                    resource_id=r.resource_id,
                    suggested_action=rec.action_for("idle_expensive_run"),
                    estimated_savings=round(wasted, 2),
                )
            )
    return out


def _gpu_type_surge(records: List[GpuUsageRecord]) -> List[Anomaly]:
    # gpu_type -> {week -> cost}
    by_type: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for r in records:
        if not r.gpu_type:
            continue
        by_type[r.gpu_type][_week_key(r.date)] += r.total_cost

    out: List[Anomaly] = []
    for gpu_type, week_costs in by_type.items():
        weeks = sorted(week_costs)
        for i in range(1, len(weeks)):
            prev, cur = week_costs[weeks[i - 1]], week_costs[weeks[i]]
            if prev <= 0:
                continue
            pct = (cur - prev) / prev
            if pct > GPU_SURGE_PCT and cur > 10:
                out.append(
                    Anomaly(
                        rule="gpu_type_surge",
                        title=f"{gpu_type} weekly spend surge",
                        severity="medium",
                        explanation=rec.explain_gpu_surge(gpu_type, weeks[i], cur, prev, pct * 100),
                        suggested_action=rec.action_for("gpu_type_surge"),
                        estimated_savings=round(cur - prev, 2),
                    )
                )
    return out


def _untagged_resource(records: List[GpuUsageRecord]) -> List[Anomaly]:
    out: List[Anomaly] = []
    seen: set = set()
    for r in records:
        if (not r.team) or (not r.tags):
            key = r.resource_id or r.job_name
            if key in seen:
                continue
            seen.add(key)
            out.append(
                Anomaly(
                    rule="untagged_resource",
                    title=f"Untagged resource: {r.resource_id or r.job_name or 'unknown'}",
                    severity="low",
                    explanation=rec.explain_untagged(r.resource_id),
                    project=r.project,
                    team=r.team,
                    job_name=r.job_name,
                    resource_id=r.resource_id,
                    suggested_action=rec.action_for("untagged_resource"),
                    estimated_savings=0.0,
                )
            )
    return out


def _failed_expensive_job(records: List[GpuUsageRecord]) -> List[Anomaly]:
    out: List[Anomaly] = []
    for r in records:
        if r.status.lower() in {"failed", "stopped", "error", "cancelled", "canceled"} and (
            r.total_cost > FAILED_JOB_COST_THRESHOLD
        ):
            out.append(
                Anomaly(
                    rule="failed_expensive_job",
                    title=f"Expensive {r.status} job: {r.job_name or r.resource_id}",
                    severity="high",
                    explanation=rec.explain_failed_job(r.job_name, r.status, r.total_cost),
                    project=r.project,
                    team=r.team,
                    job_name=r.job_name,
                    resource_id=r.resource_id,
                    suggested_action=rec.action_for("failed_expensive_job"),
                    estimated_savings=round(r.total_cost, 2),
                )
            )
    return out
