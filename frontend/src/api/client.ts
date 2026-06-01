import type {
  Anomaly,
  DashboardSummary,
  LowUtilJob,
  TimePoint,
  UploadResult,
} from "./types";

// All requests use relative /api URLs; Vite proxies them to the backend in dev.
const BASE = import.meta.env.VITE_API_BASE ?? "";

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) {
    throw new Error(`Request failed (${res.status}): ${path}`);
  }
  return (await res.json()) as T;
}

export async function getSummary(): Promise<DashboardSummary> {
  return getJson<DashboardSummary>("/api/dashboard/summary");
}

export async function getCostOverTime(): Promise<TimePoint[]> {
  return getJson<TimePoint[]>("/api/dashboard/cost-over-time");
}

export async function getLowUtilization(): Promise<LowUtilJob[]> {
  return getJson<LowUtilJob[]>("/api/dashboard/low-utilization");
}

export async function getAlerts(severity?: string): Promise<Anomaly[]> {
  const q = severity ? `?severity=${encodeURIComponent(severity)}` : "";
  return getJson<Anomaly[]>(`/api/alerts${q}`);
}

export async function loadDemo(): Promise<{ rows_imported: number; anomalies_found: number }> {
  const res = await fetch(`${BASE}/api/demo/load`, { method: "POST" });
  if (!res.ok) throw new Error("Failed to load demo data");
  return res.json();
}

export async function uploadCsv(file: File): Promise<UploadResult> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${BASE}/api/upload`, { method: "POST", body: form });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(body.detail || `Upload failed (${res.status})`);
  }
  return body as UploadResult;
}

export async function getMarkdownReport(): Promise<string> {
  const res = await fetch(`${BASE}/api/reports/markdown`);
  if (!res.ok) throw new Error("Failed to generate report");
  return res.text();
}

export function anomaliesCsvUrl(): string {
  return `${BASE}/api/reports/anomalies.csv`;
}
