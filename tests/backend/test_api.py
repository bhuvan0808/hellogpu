"""End-to-end API tests via FastAPI TestClient (upload, demo, dashboard, reports)."""
from __future__ import annotations

import io


def _good_csv() -> bytes:
    rows = [
        "date,project,team,gpu_type,job_name,resource_id,duration_hours,hourly_rate,total_cost,utilization_percent,status,tags",
        "2025-01-06,p1,ml,A100,train-a,r1,2,3.2,6.4,82,completed,env:prod",
        "2025-01-06,p1,ml,A100,idle-run,r2,12,3.2,38.4,6,completed,env:prod",  # idle expensive
        "2025-01-07,p1,ml,H100,failed-run,r3,15,5.5,82.5,40,failed,env:prod",  # failed expensive
    ]
    return ("\n".join(rows) + "\n").encode()


def test_health(app_client):
    r = app_client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_upload_success_and_dashboard(app_client):
    files = {"file": ("usage.csv", io.BytesIO(_good_csv()), "text/csv")}
    r = app_client.post("/api/upload", files=files)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["rows_imported"] == 3
    assert body["rows_rejected"] == 0
    assert body["anomalies_found"] >= 2

    s = app_client.get("/api/dashboard/summary").json()
    assert s["record_count"] == 3
    assert s["total_cost"] > 0
    assert s["failed_job_cost_total"] >= 82.5

    cot = app_client.get("/api/dashboard/cost-over-time").json()
    assert len(cot) == 2  # two distinct dates


def test_upload_malformed_returns_422(app_client):
    bad = b"date,project,notes\n2025-01-06,p1,oops\n"
    files = {"file": ("bad.csv", io.BytesIO(bad), "text/csv")}
    r = app_client.post("/api/upload", files=files)
    assert r.status_code == 422
    assert "Missing required columns" in r.json()["detail"]


def test_non_csv_rejected(app_client):
    files = {"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")}
    r = app_client.post("/api/upload", files=files)
    assert r.status_code == 400


def test_alerts_endpoint(app_client):
    files = {"file": ("usage.csv", io.BytesIO(_good_csv()), "text/csv")}
    app_client.post("/api/upload", files=files)
    alerts = app_client.get("/api/alerts").json()
    assert len(alerts) >= 2
    rules = {a["rule"] for a in alerts}
    assert "idle_expensive_run" in rules
    assert "failed_expensive_job" in rules
    # severity filter works
    high = app_client.get("/api/alerts?severity=high").json()
    assert all(a["severity"] == "high" for a in high)


def test_demo_load(app_client):
    r = app_client.post("/api/demo/load")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["files_loaded"] >= 5
    assert body["rows_imported"] >= 200  # 240 in the bundled samples
    assert body["anomalies_found"] > 0

    s = app_client.get("/api/dashboard/summary").json()
    assert s["record_count"] >= 200


def test_report_generation(app_client):
    app_client.post("/api/demo/load")
    md = app_client.get("/api/reports/markdown").text
    assert "# HelloGPU Cost & Usage Report" in md
    assert "## Anomalies found" in md
    assert "Estimated avoidable waste" in md

    csv_resp = app_client.get("/api/reports/anomalies.csv")
    assert csv_resp.status_code == 200
    assert "rule,title,severity" in csv_resp.text


def test_demo_reset_is_idempotent(app_client):
    app_client.post("/api/demo/load")
    first = app_client.get("/api/dashboard/summary").json()["record_count"]
    app_client.post("/api/demo/load")  # reset=True by default
    second = app_client.get("/api/dashboard/summary").json()["record_count"]
    assert first == second
