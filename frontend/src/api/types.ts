export interface NamedValue {
  name: string;
  value: number;
}

export interface TimePoint {
  date: string;
  cost: number;
}

export interface DashboardSummary {
  total_cost: number;
  total_gpu_hours: number;
  average_utilization: number;
  record_count: number;
  top_projects: NamedValue[];
  top_gpu_types: NamedValue[];
  anomaly_count_by_severity: Record<string, number>;
  estimated_avoidable_waste: number;
  failed_job_cost_total: number;
}

export interface LowUtilJob {
  job_name: string;
  project: string;
  gpu_type: string;
  duration_hours: number;
  utilization_percent: number;
  total_cost: number;
}

export type Severity = "high" | "medium" | "low";

export interface Anomaly {
  id: number;
  rule: string;
  title: string;
  severity: Severity;
  explanation: string;
  project: string;
  team: string;
  job_name: string;
  resource_id: string;
  suggested_action: string;
  estimated_savings: number;
}

export interface UploadResult {
  upload_id: number;
  filename: string;
  rows_imported: number;
  rows_rejected: number;
  errors: string[];
  anomalies_found: number;
}
