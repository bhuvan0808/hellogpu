"""Pydantic schemas for API responses."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel


class UploadResult(BaseModel):
    upload_id: int
    filename: str
    rows_imported: int
    rows_rejected: int
    errors: List[str]
    anomalies_found: int


class NamedValue(BaseModel):
    name: str
    value: float


class TimePoint(BaseModel):
    date: str
    cost: float


class DashboardSummary(BaseModel):
    total_cost: float
    total_gpu_hours: float
    average_utilization: float
    record_count: int
    top_projects: List[NamedValue]
    top_gpu_types: List[NamedValue]
    anomaly_count_by_severity: dict
    estimated_avoidable_waste: float
    failed_job_cost_total: float


class LowUtilJob(BaseModel):
    job_name: str
    project: str
    gpu_type: str
    duration_hours: float
    utilization_percent: float
    total_cost: float


class AnomalyOut(BaseModel):
    id: int
    rule: str
    title: str
    severity: str
    explanation: str
    project: str
    team: str
    job_name: str
    resource_id: str
    suggested_action: str
    estimated_savings: float


class ReportOut(BaseModel):
    id: int
    content_markdown: str
