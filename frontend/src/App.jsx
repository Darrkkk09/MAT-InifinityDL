import { useState } from "react";
import axios from "axios";

const API_URL = "http://127.0.0.1:8000";

function App() {
  const [requirementsFile, setRequirementsFile] = useState(null);
  const [openapiFile, setOpenapiFile] = useState(null);
  const [scenariosFile, setScenariosFile] = useState(null);
  const [frontendUrl, setFrontendUrl] = useState("http://localhost:5173");
  const [backendUrl, setBackendUrl] = useState("http://localhost:8000");

  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [report, setReport] = useState("");
  const [logs, setLogs] = useState(null);
  const [loading, setLoading] = useState(false);

  // Used to upload input files, run the agents, and show results
  async function handleRunTests(event) {
    event.preventDefault();
    setError("");
    setReport("");
    setLogs(null);

    if (!requirementsFile || !openapiFile || !scenariosFile) {
      setError("Please select all three input files.");
      return;
    }

    setLoading(true);
    setStatus("Uploading input files...");

    try {
      const formData = new FormData();
      formData.append("requirements_file", requirementsFile);
      formData.append("openapi_file", openapiFile);
      formData.append("scenarios_file", scenariosFile);
      formData.append("frontend_url", frontendUrl);
      formData.append("backend_url", backendUrl);

      const uploadResponse = await axios.post(`${API_URL}/upload-inputs`, formData);
      const runId = uploadResponse.data.run_id;

      setStatus("Running multi-agent tests...");
      await axios.post(`${API_URL}/run-tests/${runId}`);

      const resultsResponse = await axios.get(`${API_URL}/results/${runId}`);
      setReport(resultsResponse.data.report);
      setLogs(resultsResponse.data.logs);
      setStatus(`Completed! Run ID: ${runId}`);
    } catch (err) {
      const message = err.response?.data?.detail || err.message;
      setError(message);
      setStatus("");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div style={{ maxWidth: "800px", margin: "40px auto", padding: "0 20px", fontFamily: "sans-serif" }}>
      <h1>Multi-Agent Testing </h1>
      <p>Upload your test inputs, enter the target URLs, and run the automated test suite.</p>

      <form onSubmit={handleRunTests} style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
        <label>
          requirements.md:
          <br />
          <input type="file" accept=".md" onChange={(e) => setRequirementsFile(e.target.files[0])} />
        </label>

        <label>
          openapi.json:
          <br />
          <input type="file" accept=".json" onChange={(e) => setOpenapiFile(e.target.files[0])} />
        </label>

        <label>
          scenarios.json:
          <br />
          <input type="file" accept=".json" onChange={(e) => setScenariosFile(e.target.files[0])} />
        </label>

        <label>
          Frontend URL:
          <br />
          <input
            type="text"
            value={frontendUrl}
            onChange={(e) => setFrontendUrl(e.target.value)}
            style={{ width: "100%", padding: "6px" }}
          />
        </label>

        <label>
          Backend URL:
          <br />
          <input
            type="text"
            value={backendUrl}
            onChange={(e) => setBackendUrl(e.target.value)}
            style={{ width: "100%", padding: "6px" }}
          />
        </label>

        <button type="submit" disabled={loading} style={{ padding: "10px", cursor: "pointer" }}>
          {loading ? "Running..." : "Run Tests"}
        </button>
      </form>

      {status && <p style={{ color: "green", marginTop: "16px" }}>{status}</p>}
      {error && <p style={{ color: "red", marginTop: "16px" }}>{error}</p>}

      {report && (
        <div style={{ marginTop: "24px" }}>
          <h2>Report (report.md)</h2>
          <pre style={{ background: "#f4f4f4", padding: "12px", whiteSpace: "pre-wrap" }}>
            {report}
          </pre>
        </div>
      )}

      {logs && (
        <div style={{ marginTop: "24px" }}>
          <h2>Execution Log (execution_log.json)</h2>
          <pre style={{ background: "#f4f4f4", padding: "12px", overflowX: "auto" }}>
            {JSON.stringify(logs, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

export default App;
