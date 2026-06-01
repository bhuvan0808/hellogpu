"""CSV parsing and validation for GPU usage data.

The parser is deliberately tolerant of messy real-world exports:
  - extra columns are kept (ignored)
  - empty / null-like strings are coerced to sensible defaults
  - rows that fail hard validation are rejected with a clear message,
    but a single bad row never aborts the whole file.
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from ..models import GpuUsageRecord

REQUIRED_COLUMNS = [
    "date",
    "project",
    "gpu_type",
    "duration_hours",
    "hourly_rate",
    "total_cost",
    "utilization_percent",
]

# Strings we treat as "no value".
_NULL_LIKE = {"", "na", "n/a", "null", "none", "nan", "-"}


class CsvValidationError(Exception):
    """Raised when the file as a whole cannot be processed (e.g. bad header)."""


@dataclass
class ParseResult:
    records: List[GpuUsageRecord] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    rejected: int = 0


def _is_null(value: Optional[str]) -> bool:
    return value is None or value.strip().lower() in _NULL_LIKE


def _to_float(value: Optional[str], default: float = 0.0) -> float:
    if _is_null(value):
        return default
    return float(str(value).strip().replace(",", "").replace("$", ""))


def _to_str(value: Optional[str]) -> str:
    if _is_null(value):
        return ""
    return str(value).strip()


def _parse_date(value: str) -> str:
    """Accept a few common date formats, normalise to YYYY-MM-DD."""
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d-%m-%Y", "%Y/%m/%d", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(value[: len(fmt) + 4], fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    # last resort: try fromisoformat which handles full timestamps
    try:
        return datetime.fromisoformat(value).strftime("%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"unrecognised date format: {value!r}") from exc


def _parse_datetime(value: Optional[str]) -> Optional[datetime]:
    if _is_null(value):
        return None
    value = str(value).strip()
    for fmt in (
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%m/%d/%Y %H:%M",
        "%Y-%m-%d",
    ):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"unrecognised datetime: {value!r}")


def parse_csv(content: bytes | str) -> ParseResult:
    """Parse and validate CSV content.

    Raises CsvValidationError if required columns are missing or the file is
    empty. Otherwise returns a ParseResult; individual bad rows are recorded in
    ``errors`` and counted in ``rejected`` rather than aborting.
    """
    if isinstance(content, bytes):
        text = content.decode("utf-8-sig")  # tolerate BOM from Excel exports
    else:
        text = content

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise CsvValidationError("CSV file is empty or has no header row.")

    headers = {h.strip().lower() for h in reader.fieldnames}
    missing = [c for c in REQUIRED_COLUMNS if c not in headers]
    if missing:
        raise CsvValidationError(
            "Missing required columns: " + ", ".join(missing)
        )

    result = ParseResult()
    for line_no, raw in enumerate(reader, start=2):  # header is line 1
        # normalise keys to lowercase/stripped
        row = {(k.strip().lower() if k else k): v for k, v in raw.items()}
        try:
            record = _build_record(row)
        except ValueError as exc:
            result.rejected += 1
            if len(result.errors) < 50:  # cap error noise
                result.errors.append(f"Row {line_no}: {exc}")
            continue
        result.records.append(record)

    if not result.records and not result.errors:
        raise CsvValidationError("CSV file contained no data rows.")

    return result


def _build_record(row: dict) -> GpuUsageRecord:
    date = _parse_date(row.get("date", ""))

    duration = _to_float(row.get("duration_hours"))
    hourly_rate = _to_float(row.get("hourly_rate"))
    total_cost = _to_float(row.get("total_cost"))
    utilization = _to_float(row.get("utilization_percent"))

    # --- numeric validation rules ---
    if duration < 0:
        raise ValueError("duration_hours must be >= 0")
    if hourly_rate < 0:
        raise ValueError("hourly_rate must be >= 0")
    if total_cost < 0:
        raise ValueError("total_cost must be >= 0")
    if not (0 <= utilization <= 100):
        raise ValueError("utilization_percent must be between 0 and 100")

    start_raw = row.get("start_time")
    end_raw = row.get("end_time")
    start_dt = _parse_datetime(start_raw)
    end_dt = _parse_datetime(end_raw)
    if start_dt and end_dt and end_dt < start_dt:
        raise ValueError("end_time must be >= start_time")

    return GpuUsageRecord(
        date=date,
        project=_to_str(row.get("project")),
        team=_to_str(row.get("team")),
        gpu_provider=_to_str(row.get("gpu_provider")),
        gpu_type=_to_str(row.get("gpu_type")),
        job_name=_to_str(row.get("job_name")),
        resource_id=_to_str(row.get("resource_id")),
        start_time=_to_str(start_raw) or None,
        end_time=_to_str(end_raw) or None,
        duration_hours=duration,
        hourly_rate=hourly_rate,
        total_cost=total_cost,
        utilization_percent=utilization,
        region=_to_str(row.get("region")),
        status=_to_str(row.get("status")),
        tags=_to_str(row.get("tags")),
    )
