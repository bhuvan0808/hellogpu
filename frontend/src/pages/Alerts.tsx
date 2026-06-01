import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import SeverityBadge from "../components/SeverityBadge";
import { getAlerts } from "../api/client";
import type { Anomaly } from "../api/types";

const FILTERS = ["all", "high", "medium", "low"] as const;
const money = (n: number) => `$${n.toLocaleString(undefined, { maximumFractionDigits: 2 })}`;

export default function Alerts() {
  const [alerts, setAlerts] = useState<Anomaly[]>([]);
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>("all");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    getAlerts(filter === "all" ? undefined : filter)
      .then(setAlerts)
      .finally(() => setLoading(false));
  }, [filter]);

  return (
    <div data-testid="alerts-page">
      <h1 className="page-title">Alerts</h1>
      <p className="page-sub">Rule-based anomalies with plain-English explanations and fixes.</p>

      <div className="filter-bar">
        {FILTERS.map((f) => (
          <button
            key={f}
            className={`chip ${filter === f ? "active" : ""}`}
            onClick={() => setFilter(f)}
            data-testid={`filter-${f}`}
          >
            {f}
          </button>
        ))}
      </div>

      {loading ? (
        <p className="muted">Loading…</p>
      ) : alerts.length === 0 ? (
        <div className="empty">
          <h2>No alerts</h2>
          <p>No anomalies for this filter. Load data from the <Link to="/">home page</Link>.</p>
        </div>
      ) : (
        <div className="card">
          {alerts.map((a) => (
            <div className="alert-item" key={a.id} data-testid="alert-item">
              <SeverityBadge severity={a.severity} />
              <div className="body">
                <div className="title">{a.title}</div>
                <div className="explain">{a.explanation}</div>
                <div className="action">
                  <strong>Suggested action:</strong> {a.suggested_action}
                </div>
                {(a.project || a.team || a.job_name) && (
                  <div className="action muted">
                    {[a.project && `project: ${a.project}`, a.team && `team: ${a.team}`, a.job_name && `job: ${a.job_name}`]
                      .filter(Boolean)
                      .join(" · ")}
                  </div>
                )}
              </div>
              {a.estimated_savings > 0 && (
                <div className="savings">~{money(a.estimated_savings)}</div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
