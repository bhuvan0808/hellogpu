"""Upload endpoint: accept a CSV, validate, store, detect anomalies."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlmodel import Session

from ..database import get_session
from ..models import Upload
from ..schemas import UploadResult
from ..services import anomaly_detection
from ..services.parser import CsvValidationError, parse_csv

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload", response_model=UploadResult)
async def upload_csv(
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
) -> UploadResult:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a .csv file.")

    content = await file.read()
    try:
        result = parse_csv(content)
    except CsvValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    upload = Upload(filename=file.filename, source="upload", row_count=len(result.records))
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

    return UploadResult(
        upload_id=upload.id,
        filename=upload.filename,
        rows_imported=len(result.records),
        rows_rejected=result.rejected,
        errors=result.errors,
        anomalies_found=len(anomalies),
    )
