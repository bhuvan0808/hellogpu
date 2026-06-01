"""Generate synthetic GPU usage CSVs for HelloGPU.

Deterministic (fixed seed) so the test suite can assert exact anomalies.
Run:  python sample_data/generate_sample_data.py
Produces 6 CSV files (200+ rows total) in this directory, each seeding a
specific anomaly pattern, plus a mixed demo file used by demo mode.
"""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
OUT_DIR = Path(__file__).resolve().parent

COLUMNS = [
    "date", "project", "team", "gpu_provider", "gpu_type", "job_name",
    "resource_id", "start_time", "end_time", "duration_hours", "hourly_rate",
    "total_cost", "utilization_percent", "region", "status", "tags",
]

GPU_RATES = {
    "A100": 3.20, "H100": 5.50, "T4": 0.55, "L4": 0.80, "RTX4090": 1.10,
}
PROJECTS = ["search-ranking", "vision-pretrain", "llm-finetune", "rec-sys", "speech-asr"]
TEAMS = ["ml-platform", "research", "applied-ai", "infra"]
PROVIDERS = ["self-hosted", "lambda", "coreweave", "runpod"]
REGIONS = ["us-east-1", "us-west-2", "eu-west-1"]

_rng = random.Random(SEED)


def _rid(prefix: str = "gpu") -> str:
    return f"{prefix}-{_rng.randint(10000, 99999)}"


def _row(date, project, gpu_type, util, duration, *, team=None, tags="env:prod",
         job_name=None, status="completed", provider=None, rate=None, cost=None):
    rate = GPU_RATES[gpu_type] if rate is None else rate
    cost = round(duration * rate, 2) if cost is None else cost
    start = datetime.strptime(date, "%Y-%m-%d") + timedelta(hours=_rng.randint(0, 12))
    end = start + timedelta(hours=duration)
    return {
        "date": date,
        "project": project,
        "team": team if team is not None else _rng.choice(TEAMS),
        "gpu_provider": provider or _rng.choice(PROVIDERS),
        "gpu_type": gpu_type,
        "job_name": job_name or f"{project}-run-{_rng.randint(1, 999)}",
        "resource_id": _rid(),
        "start_time": start.strftime("%Y-%m-%dT%H:%M:%S"),
        "end_time": end.strftime("%Y-%m-%dT%H:%M:%S"),
        "duration_hours": round(duration, 2),
        "hourly_rate": rate,
        "total_cost": cost,
        "utilization_percent": round(util, 1),
        "region": _rng.choice(REGIONS),
        "status": status,
        "tags": tags,
    }


def _day(offset: int, base="2025-01-06") -> str:
    return (datetime.strptime(base, "%Y-%m-%d") + timedelta(days=offset)).strftime("%Y-%m-%d")


def _write(name: str, rows: list[dict]) -> None:
    path = OUT_DIR / name
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows):>3} rows -> {name}")


def normal_usage() -> list[dict]:
    """Healthy baseline: decent utilization, tagged, completed."""
    rows = []
    for i in range(70):
        rows.append(_row(
            _day(i % 14),
            _rng.choice(PROJECTS),
            _rng.choice(list(GPU_RATES)),
            util=_rng.uniform(55, 92),
            duration=_rng.uniform(1.0, 6.0),
            tags="env:prod,owner:teamA",
        ))
    return rows


def gpu_idle_spike() -> list[dict]:
    """Seeds low_utilization_waste and idle_expensive_run."""
    rows = []
    # 3 clear idle-expensive runs: >8h, <10% util
    rows.append(_row(_day(1), "vision-pretrain", "A100", util=8.0, duration=11.5,
                     job_name="vision-idle-overnight", tags="env:prod"))
    rows.append(_row(_day(2), "llm-finetune", "H100", util=6.0, duration=14.0,
                     job_name="llm-stuck-loader", tags="env:prod"))
    rows.append(_row(_day(3), "rec-sys", "A100", util=4.5, duration=9.2,
                     job_name="recsys-hung-eval", tags="env:prod"))
    # 2 low-utilization (not idle-expensive): <20% util, >4h, <8h
    rows.append(_row(_day(4), "speech-asr", "L4", util=15.0, duration=5.5,
                     job_name="asr-underused", tags="env:prod"))
    rows.append(_row(_day(5), "search-ranking", "T4", util=12.0, duration=6.0,
                     job_name="search-lowutil", tags="env:prod"))
    # filler healthy rows
    for i in range(25):
        rows.append(_row(_day(i % 10), _rng.choice(PROJECTS),
                         _rng.choice(list(GPU_RATES)),
                         util=_rng.uniform(60, 90), duration=_rng.uniform(1, 4)))
    return rows


def project_spend_spike() -> list[dict]:
    """Seeds daily_spend_spike for 'llm-finetune' on a specific day."""
    rows = []
    # baseline week: modest daily spend (~ a couple of small jobs/day)
    for d in range(7):
        for _ in range(2):
            rows.append(_row(_day(d), "llm-finetune", "A100",
                             util=_rng.uniform(60, 85), duration=_rng.uniform(1.5, 2.5),
                             tags="env:prod"))
    # spike day (day 7): a big run that blows past the baseline
    rows.append(_row(_day(7), "llm-finetune", "H100", util=80, duration=20,
                     job_name="llm-finetune-MEGA-run", tags="env:prod"))
    rows.append(_row(_day(7), "llm-finetune", "H100", util=78, duration=18,
                     job_name="llm-finetune-MEGA-run-2", tags="env:prod"))
    return rows


def untagged_resources() -> list[dict]:
    """Seeds untagged_resource (missing team and/or tags)."""
    rows = []
    rows.append(_row(_day(1), "rec-sys", "T4", util=70, duration=3,
                     team="", tags="", job_name="orphan-job-1"))
    rows.append(_row(_day(2), "search-ranking", "L4", util=65, duration=2.5,
                     team="", tags="", job_name="orphan-job-2"))
    rows.append(_row(_day(3), "vision-pretrain", "RTX4090", util=72, duration=4,
                     team="research", tags="", job_name="missing-tags-job"))
    for i in range(20):
        rows.append(_row(_day(i % 7), _rng.choice(PROJECTS),
                         _rng.choice(list(GPU_RATES)),
                         util=_rng.uniform(60, 88), duration=_rng.uniform(1, 4),
                         tags="env:prod,owner:teamB"))
    return rows


def failed_expensive_jobs() -> list[dict]:
    """Seeds failed_expensive_job (failed/stopped with cost > $50)."""
    rows = []
    rows.append(_row(_day(1), "llm-finetune", "H100", util=40, duration=12,
                     status="failed", job_name="llm-oom-crash", tags="env:prod"))
    rows.append(_row(_day(2), "vision-pretrain", "A100", util=55, duration=20,
                     status="stopped", job_name="vision-killed", tags="env:prod"))
    rows.append(_row(_day(3), "rec-sys", "A100", util=30, duration=8,
                     status="failed", job_name="recsys-bad-config", tags="env:prod"))
    # a cheap failed job that should NOT trip the rule
    rows.append(_row(_day(4), "speech-asr", "T4", util=20, duration=0.5,
                     status="failed", job_name="asr-quick-fail", tags="env:prod"))
    for i in range(15):
        rows.append(_row(_day(i % 6), _rng.choice(PROJECTS),
                         _rng.choice(list(GPU_RATES)),
                         util=_rng.uniform(60, 85), duration=_rng.uniform(1, 4)))
    return rows


def mixed_demo() -> list[dict]:
    """A bit of everything — the polished demo-mode dataset."""
    rows = []
    rows += normal_usage()
    # idle / low util
    rows.append(_row(_day(8), "vision-pretrain", "H100", util=7, duration=13,
                     job_name="demo-idle-h100", tags="env:prod"))
    rows.append(_row(_day(9), "rec-sys", "A100", util=14, duration=5.5,
                     job_name="demo-lowutil", tags="env:prod"))
    # failed expensive
    rows.append(_row(_day(10), "llm-finetune", "H100", util=45, duration=15,
                     status="failed", job_name="demo-failed-train", tags="env:prod"))
    # untagged
    rows.append(_row(_day(11), "search-ranking", "L4", util=66, duration=3,
                     team="", tags="", job_name="demo-orphan"))
    # GPU type surge: H100 spend jumps week-over-week
    for _ in range(2):
        rows.append(_row(_day(2), "llm-finetune", "H100", util=75, duration=2, tags="env:prod"))
    for _ in range(6):
        rows.append(_row(_day(9), "llm-finetune", "H100", util=78, duration=6, tags="env:prod"))
    return rows


def main() -> None:
    _write("normal_usage.csv", normal_usage())
    _write("gpu_idle_spike.csv", gpu_idle_spike())
    _write("project_spend_spike.csv", project_spend_spike())
    _write("untagged_resources.csv", untagged_resources())
    _write("failed_expensive_jobs.csv", failed_expensive_jobs())
    _write("mixed_demo.csv", mixed_demo())


if __name__ == "__main__":
    main()
