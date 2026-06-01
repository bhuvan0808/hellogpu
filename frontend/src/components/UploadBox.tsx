import { useRef, useState } from "react";
import { uploadCsv } from "../api/client";
import type { UploadResult } from "../api/types";

interface Props {
  onUploaded?: (result: UploadResult) => void;
}

export default function UploadBox({ onUploaded }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResult | null>(null);

  async function handleFile(file: File) {
    setError(null);
    setResult(null);
    setBusy(true);
    try {
      const res = await uploadCsv(file);
      setResult(res);
      onUploaded?.(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <div
        className={`dropzone ${drag ? "drag" : ""}`}
        data-testid="dropzone"
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDrag(true);
        }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDrag(false);
          const file = e.dataTransfer.files?.[0];
          if (file) handleFile(file);
        }}
      >
        <strong>{busy ? "Uploading…" : "Drop a CSV here or click to browse"}</strong>
        <p>Expected columns: date, project, gpu_type, duration_hours, hourly_rate, total_cost, utilization_percent…</p>
        <input
          ref={inputRef}
          type="file"
          accept=".csv,text/csv"
          data-testid="file-input"
          style={{ display: "none" }}
          onChange={(e) => {
            const file = e.target.files?.[0];
            if (file) handleFile(file);
          }}
        />
      </div>

      {error && (
        <div className="notice error" data-testid="upload-error">
          {error}
        </div>
      )}
      {result && (
        <div className="notice success" data-testid="upload-success">
          Imported <strong>{result.rows_imported}</strong> rows from{" "}
          {result.filename}
          {result.rows_rejected > 0 && <> · {result.rows_rejected} rejected</>} ·{" "}
          {result.anomalies_found} anomalies detected.
          {result.errors.length > 0 && (
            <ul>
              {result.errors.slice(0, 5).map((er, i) => (
                <li key={i}>{er}</li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
