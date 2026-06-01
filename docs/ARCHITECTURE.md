# HelloGPU architecture

HelloGPU is a small two-tier app: a FastAPI backend over SQLite, and a React +
Vite single-page frontend. Everything runs locally; there are no external
services, no cloud SDKs, and no AI API calls.

## Data flow

```
CSV file ──► parser.parse_csv ──► validation ──► SQLite (gpu_usage_records)
                                                       │
                                                       ▼
                                          anomaly_detection.detect_anomalies
                                                       │
                                                       ▼
                                              SQLite (anomalies)
                                                       │
        ┌──────────────────────────────┬──────────────┴───────────────┐
        ▼                               ▼                              ▼
 metrics.summary()            alerts endpoint               report.build_markdown()
        │                               │                              │
        ▼                               ▼                              ▼
   /dashboard/*                     /alerts                     /reports/markdown
        └───────────────► React frontend (Recharts) ◄───────────────────┘
```

## Backend layers

- **routes/** — thin HTTP handlers; parse request, call a service, shape response.
- **services/** — all logic, framework-free and unit-testable:
  - `parser.py` — CSV decode, schema check, per-row validation & coercion.
  - `anomaly_detection.py` — seven independent rule functions; thresholds are
    module constants so tests and tuning reference one source of truth.
  - `recommendations.py` — plain-English templates (the "no-AI" engine).
  - `metrics.py` — dashboard aggregations from stored records.
  - `report.py` — Markdown + CSV report builders.
- **models.py** — four SQLModel tables: `uploads`, `gpu_usage_records`,
  `anomalies`, `generated_reports`.
- **database.py** — SQLite engine. `HELLOGPU_DB_PATH` overrides the file (tests
  use a temp DB; Docker uses a mounted volume).

## Frontend

- `api/client.ts` is the single fetch layer; all calls use relative `/api` URLs
  so the Vite dev proxy (and the nginx prod proxy) route them to the backend.
- Pages: Landing (upload + demo), Dashboard (metrics/charts/tables), Alerts
  (filterable anomaly list), Reports (generate/download Markdown, export CSV).

## Design choices

- **Rule-based, not ML.** Transparent, deterministic, offline, free, auditable.
- **Stateless detection on import.** Anomalies are computed when data is loaded
  and persisted, so reads are cheap and reproducible.
- **Deterministic sample data.** A fixed seed lets the test suite assert exact
  seeded anomalies.
- **One bad row never breaks a file.** Rejected rows are reported, not fatal.
