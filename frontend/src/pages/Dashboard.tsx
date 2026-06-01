import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import MetricCard from "../components/MetricCard";
import CostOverTimeChart from "../components/Charts/CostOverTimeChart";
import CostByProjectChart from "../components/Charts/CostByProjectChart";
import { getCostOverTime, getLowUtilization, getSummary } from "../api/client";
import type { DashboardSummary, LowUtilJob, TimePoint } from "../api/types";

const money = (n: number) => `$${n.toLocaleString(undefined, { maximumFractionDigits: 2 })}`;

export default function Dashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [cot, setCot] = useState<TimePoint[]>([]);
  const [lowUtil, setLowUtil] = useState<LowUtilJob[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([getSummary(), getCostOverTime(), getLowUtilization()])
      .then(([s, c, l]) => {
        setSummary(s);
        setCot(c);
        setLowUtil(l);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="muted">Loading dashboard…</p>;

  if (!summary || summary.record_count === 0) {
    return (
      <div className="empty" data-testid="dashboard-empty">
        <h2>No data yet</h2>
        <p>Upload a CSV or load the demo data to see your dashboard.</p>
        <Link className="btn primary" to="/">
          Get started
        </Link>
      </div>
    );
  }

  const sev = summary.anomaly_count_by_severity;
  const totalAnoms = (sev.high || 0) + (sev.medium || 0) + (sev.low || 0);

  return (
    <div data-testid="dashboard">
      <h1 className="page-title">Dashboard</h1>
      <p className="page-sub">{summary.record_count} usage records analysed</p>

      <div className="grid metrics">
        <MetricCard label="Total spend" value={money(summary.total_cost)} testId="metric-total-cost" />
        <MetricCard label="GPU hours" value={summary.total_gpu_hours.toLocaleString()} />
        <MetricCard label="Avg utilization" value={`${summary.average_utilization}%`} sub="cost-weighted" />
        <MetricCard
          label="Avoidable waste"
          value={money(summary.estimated_avoidable_waste)}
          sub="estimated"
        />
        <MetricCard
          label="Anomalies"
          value={String(totalAnoms)}
          sub={`${sev.high || 0} high · ${sev.medium || 0} med · ${sev.low || 0} low`}
        />
        <MetricCard label="Failed-job cost" value={money(summary.failed_job_cost_total)} />
      </div>

      <div className="grid cols-2" style={{ marginTop: 16 }}>
        <div className="card">
          <h3>Cost over time</h3>
          <CostOverTimeChart data={cot} />
        </div>
        <div className="card">
          <h3>Top projects by spend</h3>
          <CostByProjectChart data={summary.top_projects} />
        </div>
      </div>

      <div className="grid cols-2" style={{ marginTop: 16 }}>
        <div className="card">
          <h3>Top GPU types by spend</h3>
          <CostByProjectChart data={summary.top_gpu_types} />
        </div>
        <div className="card">
          <h3>Low-utilization jobs</h3>
          {lowUtil.length === 0 ? (
            <p className="muted">None found. 🎉</p>
          ) : (
            <table className="table">
              <thead>
                <tr>
                  <th>Job</th>
                  <th>Project</th>
                  <th>GPU</th>
                  <th className="num">Hrs</th>
                  <th className="num">Util</th>
                  <th className="num">Cost</th>
                </tr>
              </thead>
              <tbody>
                {lowUtil.slice(0, 8).map((j, i) => (
                  <tr key={i}>
                    <td>{j.job_name || "—"}</td>
                    <td>{j.project}</td>
                    <td>{j.gpu_type}</td>
                    <td className="num">{j.duration_hours.toFixed(1)}</td>
                    <td className="num">{j.utilization_percent.toFixed(0)}%</td>
                    <td className="num">{money(j.total_cost)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      <div style={{ marginTop: 20 }}>
        <Link className="btn" to="/alerts">
          View all alerts →
        </Link>
      </div>
    </div>
  );
}
