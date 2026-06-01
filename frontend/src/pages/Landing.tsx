import { useNavigate } from "react-router-dom";
import { useState } from "react";
import UploadBox from "../components/UploadBox";
import { loadDemo } from "../api/client";

export default function Landing() {
  const navigate = useNavigate();
  const [loadingDemo, setLoadingDemo] = useState(false);
  const [demoError, setDemoError] = useState<string | null>(null);

  async function handleDemo() {
    setDemoError(null);
    setLoadingDemo(true);
    try {
      await loadDemo();
      navigate("/dashboard");
    } catch (e) {
      setDemoError(e instanceof Error ? e.message : "Failed to load demo");
    } finally {
      setLoadingDemo(false);
    }
  }

  return (
    <div>
      <section className="hero">
        <h1>See where your GPU money goes.</h1>
        <p>
          Upload your GPU cost file and instantly catch idle waste, spend spikes,
          and untagged resources — with plain-English fixes. Local-first and
          open-source. No cloud account, no AI API key.
        </p>
        <div className="ctas">
          <button
            className="btn primary"
            onClick={handleDemo}
            disabled={loadingDemo}
            data-testid="try-demo"
          >
            {loadingDemo ? "Loading demo…" : "Try demo data"}
          </button>
          <a className="btn" href="#upload">
            Upload CSV
          </a>
        </div>
        {demoError && <div className="notice error">{demoError}</div>}
      </section>

      <section id="upload" className="card" style={{ marginTop: 24 }}>
        <h3>Upload a GPU usage CSV</h3>
        <UploadBox onUploaded={() => navigate("/dashboard")} />
      </section>

      <section className="features grid cols-2">
        <div className="card feature">
          <h4>💸 Find avoidable waste</h4>
          <p>Idle expensive runs and low-utilization jobs surfaced automatically.</p>
        </div>
        <div className="card feature">
          <h4>📈 Spot spend spikes</h4>
          <p>Rule-based detection flags daily and per-job cost anomalies.</p>
        </div>
        <div className="card feature">
          <h4>🏷️ Fix attribution gaps</h4>
          <p>Catch untagged resources so every dollar maps to a team.</p>
        </div>
        <div className="card feature">
          <h4>📝 Share a report</h4>
          <p>Export a Markdown summary with recommendations and estimated savings.</p>
        </div>
      </section>
    </div>
  );
}
