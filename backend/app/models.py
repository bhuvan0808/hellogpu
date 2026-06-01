"""SQLModel table definitions for HelloGPU.

Four simple tables, easy to inspect with `sqlite3 hellogpu.db`:
  - uploads               one row per CSV file uploaded / demo load
  - gpu_usage_records     one row per usage/cost line item
  - anomalies             one row per detected issue
  - generated_reports     stored markdown reports
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class Upload(SQLModel, table=True):
    __tablename__ = "uploads"

    id: Optional[int] = Field(default=None, primary_key=True)
    filename: str
    row_count: int = 0
    source: str = "upload"  # "upload" or "demo"
    created_at: datetime = Field(default_factory=datetime.utcnow)


class GpuUsageRecord(SQLModel, table=True):
    __tablename__ = "gpu_usage_records"

    id: Optional[int] = Field(default=None, primary_key=True)
    upload_id: Optional[int] = Field(default=None, foreign_key="uploads.id", index=True)

    date: str = Field(index=True)  # ISO date (YYYY-MM-DD)
    project: str = Field(default="", index=True)
    team: str = ""
    gpu_provider: str = ""
    gpu_type: str = Field(default="", index=True)
    job_name: str = ""
    resource_id: str = ""
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    duration_hours: float = 0.0
    hourly_rate: float = 0.0
    total_cost: float = 0.0
    utilization_percent: float = 0.0
    region: str = ""
    status: str = ""
    tags: str = ""


class Anomaly(SQLModel, table=True):
    __tablename__ = "anomalies"

    id: Optional[int] = Field(default=None, primary_key=True)
    upload_id: Optional[int] = Field(default=None, foreign_key="uploads.id", index=True)

    rule: str  # machine key, e.g. "low_utilization_waste"
    title: str
    severity: str  # "low" | "medium" | "high"
    explanation: str
    project: str = ""
    team: str = ""
    job_name: str = ""
    resource_id: str = ""
    suggested_action: str = ""
    estimated_savings: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)


class GeneratedReport(SQLModel, table=True):
    __tablename__ = "generated_reports"

    id: Optional[int] = Field(default=None, primary_key=True)
    content_markdown: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
