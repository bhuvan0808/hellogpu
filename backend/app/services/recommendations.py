"""Template-based recommendation engine.

No AI, no external calls — just plain-English templates keyed by anomaly rule.
Each function returns a suggested action string. Keeping these separate from
detection makes the wording easy to tweak and to unit-test.
"""
from __future__ import annotations

SUGGESTED_ACTIONS = {
    "daily_spend_spike": (
        "Review recent training runs, scaling changes, or new jobs started on "
        "this day. Confirm the spend was intentional and not a runaway job."
    ),
    "job_cost_spike": (
        "Inspect this job's configuration. It cost far more than similar jobs "
        "in the same project — check for an oversized GPU, a longer-than-needed "
        "run, or a stuck process."
    ),
    "low_utilization_waste": (
        "Consider shutting the job down sooner, right-sizing to a smaller GPU, "
        "or batching work so the GPU stays busy."
    ),
    "idle_expensive_run": (
        "This long run sat mostly idle. Add auto-shutdown on idle, checkpoint and "
        "stop between phases, or move to a cheaper instance for the idle stages."
    ),
    "gpu_type_surge": (
        "Check why usage of this GPU type jumped this week. Validate that the "
        "increase maps to planned work and not accidental over-provisioning."
    ),
    "untagged_resource": (
        "Add a project/team tag to this resource so its cost can be attributed. "
        "Untagged spend is the first thing to disappear from budgets."
    ),
    "failed_expensive_job": (
        "A failed or stopped job still incurred meaningful cost. Add early "
        "failure detection / fail-fast checks so money isn't burned on doomed runs."
    ),
}


def action_for(rule: str) -> str:
    return SUGGESTED_ACTIONS.get(rule, "Review this resource for cost optimisation.")


def explain_low_utilization(job_name: str, duration: float, util: float) -> str:
    return (
        f"Job '{job_name or 'unnamed'}' ran for {duration:.1f} hours at only "
        f"{util:.0f}% utilization. That GPU time was largely paid for but unused."
    )


def explain_idle_expensive(job_name: str, duration: float, util: float, cost: float) -> str:
    return (
        f"Job '{job_name or 'unnamed'}' ran {duration:.1f} hours at {util:.0f}% "
        f"utilization, costing ${cost:,.2f}. A long, mostly-idle expensive run."
    )


def explain_daily_spike(project: str, day: str, cost: float, baseline: float, pct: float) -> str:
    return (
        f"Project '{project}' spent ${cost:,.2f} on {day}, {pct:.0f}% above its "
        f"recent 7-day baseline of ${baseline:,.2f}."
    )


def explain_job_spike(job_name: str, project: str, cost: float, avg: float) -> str:
    return (
        f"Job '{job_name or 'unnamed'}' in project '{project}' cost ${cost:,.2f}, "
        f"more than 2x the project average of ${avg:,.2f} for similar jobs."
    )


def explain_gpu_surge(gpu_type: str, week: str, cost: float, prev: float, pct: float) -> str:
    return (
        f"Weekly spend on {gpu_type} GPUs rose {pct:.0f}% (from ${prev:,.2f} to "
        f"${cost:,.2f}) in the week of {week}."
    )


def explain_untagged(resource_id: str) -> str:
    return (
        f"Resource '{resource_id or 'unknown'}' is missing a team or tags, making "
        f"cost attribution difficult."
    )


def explain_failed_job(job_name: str, status: str, cost: float) -> str:
    return (
        f"Job '{job_name or 'unnamed'}' ended with status '{status}' but still "
        f"cost ${cost:,.2f}."
    )
