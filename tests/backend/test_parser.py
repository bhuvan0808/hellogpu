"""Tests for the CSV parser and validation rules."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.services.parser import CsvValidationError, REQUIRED_COLUMNS, parse_csv  # noqa: E402

HEADER = ",".join(REQUIRED_COLUMNS + ["team", "status", "tags", "start_time", "end_time"])


def _row(**over) -> str:
    base = {
        "date": "2025-01-06",
        "project": "p1",
        "gpu_type": "A100",
        "duration_hours": "2",
        "hourly_rate": "3.2",
        "total_cost": "6.4",
        "utilization_percent": "80",
        "team": "ml",
        "status": "completed",
        "tags": "env:prod",
        "start_time": "2025-01-06T01:00:00",
        "end_time": "2025-01-06T03:00:00",
    }
    base.update({k: str(v) for k, v in over.items()})
    order = REQUIRED_COLUMNS + ["team", "status", "tags", "start_time", "end_time"]
    return ",".join(base[c] for c in order)


def _csv(*rows: str) -> str:
    return HEADER + "\n" + "\n".join(rows) + "\n"


def test_parse_success():
    result = parse_csv(_csv(_row(), _row(project="p2")))
    assert len(result.records) == 2
    assert result.rejected == 0
    assert result.records[0].gpu_type == "A100"
    assert result.records[0].total_cost == 6.4


def test_missing_required_columns_raises():
    bad = "date,project,notes\n2025-01-06,p1,hello\n"
    with pytest.raises(CsvValidationError) as exc:
        parse_csv(bad)
    assert "Missing required columns" in str(exc.value)


def test_empty_file_raises():
    with pytest.raises(CsvValidationError):
        parse_csv("")


def test_negative_numbers_rejected():
    result = parse_csv(_csv(_row(total_cost=-5), _row()))
    assert result.rejected == 1
    assert len(result.records) == 1
    assert any("total_cost" in e for e in result.errors)


def test_utilization_out_of_range_rejected():
    result = parse_csv(_csv(_row(utilization_percent=150)))
    assert result.rejected == 1
    assert any("utilization_percent" in e for e in result.errors)


def test_end_before_start_rejected():
    result = parse_csv(
        _csv(_row(start_time="2025-01-06T05:00:00", end_time="2025-01-06T01:00:00"))
    )
    assert result.rejected == 1
    assert any("end_time" in e for e in result.errors)


def test_malformed_date_rejected():
    result = parse_csv(_csv(_row(date="not-a-date")))
    assert result.rejected == 1
    assert any("date" in e for e in result.errors)


def test_null_like_values_coerced():
    # empty optional fields and "N/A" tags should not crash; default to 0/empty
    result = parse_csv(_csv(_row(team="", tags="N/A")))
    assert len(result.records) == 1
    assert result.records[0].team == ""
    assert result.records[0].tags == ""


def test_alternate_date_format_normalised():
    result = parse_csv(_csv(_row(date="01/06/2025")))
    assert result.records[0].date == "2025-01-06"
