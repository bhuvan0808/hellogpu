"""Demo data loader: ingests the bundled sample CSVs without an upload."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, delete

from ..database import get_session
from ..models import Anomaly, GeneratedReport, GpuUsageRecord, Upload
from ..services import anomaly_detection
from ..services.parser import CsvValidationError, parse_csv

router = APIRouter(prefix="/api/demo", tags=["demo"])

# sample_data lives at repo_root/sample_data ; backend/app/routes -> up 4.
# Override with HELLOGPU_SAMPLE_DIR (used by the Docker image, which mounts
# the samples at /sample_data).
_DEFAULT_SAMPLE_DIR = Path(__file__).resolve().parents[3] / "sample_data"
SAMPLE_DIR = Path(os.environ.get("HELLOGPU_SAMPLE_DIR", str(_DEFAULT_SAMPLE_DIR)))


@router.post("/load")
def load_demo(reset: bool = True, session: Session = Depends(get_session)) -> dict:
    if not SAMPLE_DIR.exists():
        raise HTTPException(status_code=500, detail=f"sample_data not found at {SAMPLE_DIR}")

    csv_files = sorted(SAMPLE_DIR.glob("*.csv"))
    if not csv_files:
        raise HTTPException(status_code=500, detail="No sample CSV files found.")

    if reset:
        for model in (Anomaly, GpuUsageRecord, GeneratedReport, Upload):
            session.exec(delete(model))
        session.commit()

    total_rows = 0
    total_anoms = 0
    loaded = []
    skipped = []
    for path in csv_files:
        try:
            result = parse_csv(path.read_bytes())
        except CsvValidationError as exc:
            # never let one bad sample file break demo mode
            skipped.append({"file": path.name, "reason": str(exc)})
            continue
        upload = Upload(filename=path.name, source="demo", row_count=len(result.records))
        session.add(upload)
        session.commit()
        session.refresh(upload)

        for r in result.records:
            r.upload_id = upload.id
            session.add(r)
        session.commit()

        anomalies = anomaly_detection.detect_anomalies(result.records, upload_id=upload.id)
        for a in anomalies:
            session.add(a)
        session.commit()

        total_rows += len(result.records)
        total_anoms += len(anomalies)
        loaded.append({"file": path.name, "rows": len(result.records), "anomalies": len(anomalies)})

    return {
        "files_loaded": len(loaded),
        "rows_imported": total_rows,
        "anomalies_found": total_anoms,
        "details": loaded,
        "skipped": skipped,
    }
