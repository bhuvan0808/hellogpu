"""Coverage for each anomaly detection rule using crafted records."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.models import GpuUsageRecord  # noqa: E402
from app.services import anomaly_detection as ad  # noqa: E402


def rec(**kw) -> GpuUsageRecord:
    defaults = dict(
        date="2025-01-06", project="p1", team="ml", gpu_type="A100",
        job_name="j", resource_id="r1", duration_hours=2.0, hourly_rate=3.2,
        total_cost=6.4, utilization_percent=80.0, status="completed", tags="env:prod",
    )
    defaults.update(kw)
    return GpuUsageRecord(**defaults)


def rules(records):
    return {a.rule for a in ad.detect_anomalies(records)}


def test_low_utilization_waste():
    r = rec(duration_hours=6.0, utilization_percent=12.0, total_cost=20)
    found = [a for a in ad.detect_anomalies([r]) if a.rule == "low_utilization_waste"]
    assert found
    assert found[0].estimated_savings > 0


def test_idle_expensive_run_supersedes_low_util():
    r = rec(duration_hours=12.0, utilization_percent=5.0, total_cost=60)
    found = rules([r])
    assert "idle_expensive_run" in found
    # the idle case should not also be double-counted as low_utilization_waste
    assert "low_utilization_waste" not in found


def test_failed_expensive_job():
    r = rec(status="failed", total_cost=120, duration_hours=10, utilization_percent=40)
    found = [a for a in ad.detect_anomalies([r]) if a.rule == "failed_expensive_job"]
    assert found
    assert found[0].severity == "high"


def test_cheap_failed_job_not_flagged():
    r = rec(status="failed", total_cost=5, duration_hours=0.5)
    assert "failed_expensive_job" not in rules([r])


def test_untagged_resource():
    r = rec(team="", tags="", resource_id="orphan")
    assert "untagged_resource" in rules([r])


def test_daily_spend_spike():
    records = []
    # 7 baseline days at ~$10/day
    for d in range(1, 8):
        records.append(rec(date=f"2025-01-0{d}", total_cost=10, utilization_percent=70))
    # spike day far above baseline
    records.append(rec(date="2025-01-08", total_cost=100, utilization_percent=70))
    assert "daily_spend_spike" in rules(records)


def test_job_cost_spike():
    records = [rec(total_cost=5) for _ in range(5)]
    records.append(rec(total_cost=80, job_name="whale"))
    found = [a for a in ad.detect_anomalies(records) if a.rule == "job_cost_spike"]
    assert any(a.job_name == "whale" for a in found)


def test_gpu_type_surge():
    records = []
    # week 1 (Jan 6 = Monday): low H100 spend
    records.append(rec(date="2025-01-06", gpu_type="H100", total_cost=20))
    # week 2 (Jan 13 = Monday): big jump
    records.append(rec(date="2025-01-13", gpu_type="H100", total_cost=200))
    assert "gpu_type_surge" in rules(records)


def test_clean_data_has_no_waste_anomalies():
    records = [rec(utilization_percent=85, duration_hours=2, total_cost=6.4) for _ in range(3)]
    found = rules(records)
    assert "low_utilization_waste" not in found
    assert "idle_expensive_run" not in found
