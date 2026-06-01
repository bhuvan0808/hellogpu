# HelloGPU 🟢

**Local-first, open-source GPU cost & usage monitoring.**
Upload your GPU cost file and instantly see where the money is going — catch idle
waste, spend spikes, and untagged resources, with plain-English recommendations.

> No cloud account. No Kubernetes. **No AI API key.** Everything runs on your
> machine against CSV files you control.

---

## Why HelloGPU?

GPU spend is one of the fastest-growing line items for AI teams, and most of it is
invisible until the invoice arrives. HelloGPU gives small teams and solo builders
fast, friendly cost visibility:

- 💸 **Find avoidable waste** — idle expensive runs and low-utilization jobs.
- 📈 **Spot spend spikes** — daily and per-job cost anomalies via simple rules.
- 🏷️ **Fix attribution gaps** — surface untagged resources.
- 📝 **Share a report** — export a Markdown summary with estimated savings.

### Why no AI / API key in v1?

The MVP is intentionally **rule-based**. Cost anomaly detection (spend spikes,
idle runs, untagged resources) is well-handled by transparent, deterministic
rules — which are auditable, free, fully offline, and privacy-preserving (your
billing data never leaves your machine). Recommendations are template-based for
the same reasons. An optional LLM "explain this" layer is on the roadmap, but it
will never be required to use the product.

---

## Screenshots

> _Placeholder — capture these after running locally:_
>
> - `docs/screenshot-landing.png` — landing page with upload + demo CTAs
> - `docs/screenshot-dashboard.png` — metrics, charts, low-utilization table
> - `docs/screenshot-alerts.png` — anomaly list with severity badges
> - `docs/screenshot-report.png` — generated Markdown report
>
> To capture: run the app (below), load demo data, and screenshot each page.

---

## Tech stack

| Layer     | Choice                                  |
| --------- | --------------------------------------- |
| Backend   | FastAPI + Uvicorn                       |
| Database  | SQLite via SQLModel                     |
| Frontend  | React + Vite + TypeScript               |
| Charts    | Recharts                                |
| Testing   | Pytest (backend) + Playwright (E2E)     |
| Packaging | Docker Compose (optional)               |

---

## Project structure

```
hellogpu/
├── backend/            FastAPI app, services, routes
│   └── app/
│       ├── main.py            app + router wiring
│       ├── database.py        SQLite engine/session
│       ├── models.py          tables: uploads, gpu_usage_records, anomalies, generated_reports
│       ├── schemas.py         API response models
│       ├── services/          parser, anomaly_detection, recommendations, metrics, report
│       └── routes/            uploads, dashboard, alerts, reports, demo
├── frontend/           React + Vite + TS
│   └── src/
│       ├── pages/             Landing, Dashboard, Alerts, Reports
│       ├── components/        UploadBox, MetricCard, SeverityBadge, Nav, Charts/
│       └── api/               typed fetch client + types
│   └── e2e/            Playwright specs
├── sample_data/        6 synthetic CSVs (240 rows) + generator + invalid/ fixtures
├── tests/backend/      Pytest suite
├── docs/
├── docker-compose.yml
└── README.md
```

---

## Local setup

Prerequisites: **Python 3.11+** and **Node 20+**.

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Backend is now on **http://127.0.0.1:8000** (interactive docs at `/docs`).

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend is now on **http://localhost:5173** (it proxies `/api` → `:8000`).

### 3. Try it

Open http://localhost:5173 and click **“Try demo data”** — this loads the bundled
synthetic dataset and jumps to the dashboard. Or drag-and-drop a CSV.

---

## Using sample data

The `sample_data/` directory contains six synthetic CSVs (≈240 rows) with
**intentionally seeded anomalies** so you can see every feature immediately:

| File                        | Seeds                                       |
| --------------------------- | ------------------------------------------- |
| `normal_usage.csv`          | healthy baseline                            |
| `gpu_idle_spike.csv`        | idle expensive runs + low-utilization waste |
| `project_spend_spike.csv`   | a daily spend spike                         |
| `untagged_resources.csv`    | missing team/tags                           |
| `failed_expensive_jobs.csv` | expensive failed/stopped jobs               |
| `mixed_demo.csv`            | a bit of everything (used by demo mode)     |
| `invalid/malformed.csv`     | missing required columns (error-path tests) |

Regenerate them deterministically (seed = 42):

```bash
python sample_data/generate_sample_data.py
```

---

## CSV schema

Required columns: **`date`, `project`, `gpu_type`, `duration_hours`,
`hourly_rate`, `total_cost`, `utilization_percent`**.

Recommended/optional: `team`, `gpu_provider`, `job_name`, `resource_id`,
`start_time`, `end_time`, `region`, `status`, `tags`. Extra columns are ignored.

**Validation rules**

- required columns must exist
- `duration_hours`, `hourly_rate`, `total_cost` ≥ 0
- `utilization_percent` between 0 and 100
- `end_time` ≥ `start_time` (when both present)
- malformed dates are rejected; empty / `N/A` / `null` values are coerced
- one bad row is rejected with a clear message; it never aborts the whole file

Example row:

```csv
date,project,team,gpu_provider,gpu_type,job_name,resource_id,start_time,end_time,duration_hours,hourly_rate,total_cost,utilization_percent,region,status,tags
2025-01-06,llm-finetune,research,coreweave,A100,train-run-12,gpu-48213,2025-01-06T01:00:00,2025-01-06T03:00:00,2.0,3.20,6.40,82.0,us-east-1,completed,env:prod
```

---

## Anomaly detection rules

All rule-based (see `backend/app/services/anomaly_detection.py`):

1. **Daily spend spike** — project daily cost > 30% above its 7-day average.
2. **Job cost spike** — a single job costs > 2× the project average.
3. **Low-utilization waste** — utilization < 20% and duration > 4h.
4. **Idle expensive run** — duration > 8h and utilization < 10%.
5. **GPU type surge** — a GPU type's weekly spend jumps > 50%.
6. **Untagged resource** — missing team or tags.
7. **Failed/stopped expensive job** — status failed/stopped with cost over threshold.

Each anomaly carries a title, severity, plain-English explanation, the affected
project/team/job, a suggested action, and (where meaningful) estimated savings.

---

## API endpoints

| Method | Path                          | Description                       |
| ------ | ----------------------------- | --------------------------------- |
| POST   | `/api/upload`                 | Upload + validate a CSV           |
| POST   | `/api/demo/load`              | Load bundled sample data          |
| GET    | `/api/dashboard/summary`      | Headline metrics                  |
| GET    | `/api/dashboard/cost-over-time` | Day-by-day spend                |
| GET    | `/api/dashboard/top-projects` | Top projects by spend             |
| GET    | `/api/dashboard/low-utilization` | Low-utilization jobs           |
| GET    | `/api/alerts`                 | Anomalies (optional `?severity=`) |
| GET    | `/api/reports/markdown`       | Human-readable Markdown report    |
| GET    | `/api/reports/anomalies.csv`  | Anomalies/recommendations as CSV  |
| GET    | `/api/health`                 | Health check                      |

---

## Running tests

### Backend (Pytest)

```bash
cd backend
.venv\Scripts\activate          # or source .venv/bin/activate
cd ..
python -m pytest tests/backend -q
```

Covers CSV parsing success/failure, numeric & date validation, every anomaly
rule, report generation, and the demo-load flow. **26 tests.**

### End-to-end (Playwright)

```bash
cd frontend
npm run test:e2e:install        # one-time: download the Chromium browser
npm run test:e2e
```

Playwright **auto-starts both servers** (backend via the venv, frontend via Vite)
and verifies: app loads, demo mode, CSV upload, dashboard metrics, alerts list,
and the malformed-CSV error path. **6 tests.**

> The E2E config assumes the backend venv exists at `backend/.venv`. Override the
> interpreter with `HELLOGPU_PYTHON=/path/to/python`.

---

## Run with Docker (optional)

```bash
docker compose up --build
```

- Frontend → http://localhost:8080
- Backend  → http://localhost:8000

Sample data is mounted read-only so demo mode works inside the container.

---

## Roadmap

- [ ] Optional LLM "explain this anomaly" layer (bring-your-own-key, never required)
- [ ] Provider CSV import presets (AWS CUR, GCP billing export, vast.ai, Lambda)
- [ ] Budget thresholds & email/Slack alerts
- [ ] Multi-upload comparison over time
- [ ] Per-team cost allocation views
- [ ] Auth + multi-user (v2)

---

## Contributing

1. Fork and create a feature branch.
2. Keep the MVP ethos: local-first, no required paid services, no AI key needed to run.
3. Add/adjust tests (`pytest` + Playwright) for any behavior change.
4. Run both test suites before opening a PR.
5. Open a PR with a clear description and, for UI changes, a screenshot.

Issues and ideas are welcome — especially provider CSV format samples.

## License

MIT — see `LICENSE`.
