import { useState } from "react";
import { anomaliesCsvUrl, getMarkdownReport } from "../api/client";

export default function Reports() {
  const [markdown, setMarkdown] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function generate() {
    setError(null);
    setLoading(true);
    try {
      setMarkdown(await getMarkdownReport());
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to generate report");
    } finally {
      setLoading(false);
    }
  }

  function download() {
    const blob = new Blob([markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "hellogpu_report.md";
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div data-testid="reports-page">
      <h1 className="page-title">Reports</h1>
      <p className="page-sub">Generate a shareable Markdown summary, or export anomalies as CSV.</p>

      <div className="filter-bar">
        <button className="btn primary" onClick={generate} disabled={loading} data-testid="generate-report">
          {loading ? "Generating…" : "Generate Markdown report"}
        </button>
        {markdown && (
          <button className="btn" onClick={download}>
            Download .md
          </button>
        )}
        <a className="btn" href={anomaliesCsvUrl()}>
          Export anomalies CSV
        </a>
      </div>

      {error && <div className="notice error">{error}</div>}

      {markdown ? (
        <pre className="report-pre" data-testid="report-output">
          {markdown}
        </pre>
      ) : (
        <p className="muted">Click “Generate Markdown report” to build a report from the loaded data.</p>
      )}
    </div>
  );
}
