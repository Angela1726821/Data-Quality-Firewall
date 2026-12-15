import { useRef, useState } from "react";
import "./App.css";

const API_URL = "http://127.0.0.1:5000";

function App() {
  const [activePage, setActivePage] = useState("Data Validation");

  // Reference dataset
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadStatus, setUploadStatus] = useState("");
  const [uploadMessage, setUploadMessage] = useState("");
  const [uploadResult, setUploadResult] = useState(null);
  const [loading, setLoading] = useState(false);

  // Validation dataset
  const [validationFile, setValidationFile] = useState(null);
  const [validationStatus, setValidationStatus] = useState("");
  const [validationMessage, setValidationMessage] = useState("");
  const [validationResult, setValidationResult] = useState(null);
  const [validationLoading, setValidationLoading] = useState(false);

  const referenceInput = useRef(null);
  const validationInput = useRef(null);

  const menuItems = [
    { name: "Data Validation", icon: "⌕" },
    { name: "Dashboard", icon: "▦" },
    { name: "Data Profiling", icon: "▤" },
    { name: "ML Detection", icon: "◈" },
    { name: "Quarantine", icon: "⬡" },
    { name: "Reports", icon: "▧" },
  ];

  // Select reference CSV
  const handleFileSelection = (event) => {
    const file = event.target.files[0];
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".csv")) {
      setSelectedFile(null);
      setUploadStatus("error");
      setUploadMessage("Please select a CSV file.");
      return;
    }

    setSelectedFile(file);
    setUploadStatus("");
    setUploadMessage("");
    setUploadResult(null);
    setValidationResult(null);
  };

  // Upload reference dataset and train model
  const uploadReference = async () => {
    if (!selectedFile) {
      setUploadStatus("error");
      setUploadMessage("Please select a CSV file first.");
      return;
    }

    const formData = new FormData();
    formData.append("file", selectedFile);

    setLoading(true);
    setUploadStatus("");
    setUploadMessage("");
    setUploadResult(null);
    setValidationResult(null);

    try {
      const response = await fetch(`${API_URL}/api/reference`, {
        method: "POST",
        body: formData,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || "Upload failed.");
      }

      setUploadStatus("success");
      setUploadMessage(result.message);
      setUploadResult(result);
    } catch (error) {
      setUploadStatus("error");
      setUploadMessage(
        error.message === "Failed to fetch"
          ? "Cannot connect to the Flask server. Check that the backend is running."
          : error.message
      );
    } finally {
      setLoading(false);
    }
  };

  // Select validation CSV
  const handleValidationFileSelection = (event) => {
    const file = event.target.files[0];
    if (!file) return;

    if (!file.name.toLowerCase().endsWith(".csv")) {
      setValidationFile(null);
      setValidationStatus("error");
      setValidationMessage("Please select a CSV file.");
      return;
    }

    setValidationFile(file);
    setValidationStatus("");
    setValidationMessage("");
    setValidationResult(null);
  };

  // Validate uploaded dataset
  const validateDataset = async () => {
    if (!uploadResult) {
      setValidationStatus("error");
      setValidationMessage("Please upload a reference dataset first.");
      return;
    }

    if (!validationFile) {
      setValidationStatus("error");
      setValidationMessage("Please select a CSV file first.");
      return;
    }

    const formData = new FormData();
    formData.append("file", validationFile);

    setValidationLoading(true);
    setValidationStatus("");
    setValidationMessage("");
    setValidationResult(null);

    try {
      const response = await fetch(`${API_URL}/api/validate`, {
        method: "POST",
        body: formData,
      });

      const result = await response.json();

      if (!response.ok) {
        throw new Error(result.error || "Validation failed.");
      }

      setValidationStatus("success");
      setValidationMessage(result.message);
      setValidationResult(result);
    } catch (error) {
      setValidationStatus("error");
      setValidationMessage(
        error.message === "Failed to fetch"
          ? "Cannot connect to the Flask server."
          : error.message
      );
    } finally {
      setValidationLoading(false);
    }
  };

  // Reference profile
  const profile = uploadResult?.profile;

  const averageMissing =
    profile && profile.columns.length > 0
      ? (
          Object.values(profile.column_profiles).reduce(
            (sum, column) => sum + column.missing_percent,
            0
          ) / profile.columns.length
        ).toFixed(2)
      : "0.00";

  // >>> MODIFICAT: rolul coloanei vine din profil (role). Fallback pentru
  // profiluri vechi, generate inainte sa existe campul "role".
  const getColumnRole = (column) =>
    column.role ??
    (column.numeric
      ? "numeric"
      : column.allowed_values
      ? "categorical"
      : "free_text");

  const countByRole = (role) =>
    profile
      ? Object.values(profile.column_profiles).filter(
          (column) => getColumnRole(column) === role
        ).length
      : 0;

  const numericColumns = countByRole("numeric");
  const categoricalColumns = countByRole("categorical");
  const idColumns = countByRole("id");
  const freeTextColumns = countByRole("free_text");

  //  Data Quality Score
  const qualityScore = (() => {
    if (!validationResult || !validationResult.rows) return null;

    // baza: procentul de randuri care trec de firewall
    let score =
      (validationResult.clean_count / validationResult.rows) * 100;

    // penalizari structurale (nu apar in randuri)
    const problems = (validationResult.findings || []).map(
      (finding) => finding.Problem
    );
    if (problems.includes("Missing Columns")) score -= 15;
    if (problems.includes("Unexpected Columns")) score -= 5;

    return Math.max(0, Math.round(score));
  })();

  const qualityLabel =
    qualityScore === null
      ? "No dataset analyzed yet"
      : qualityScore >= 90
      ? "Excellent: safe to import"
      : qualityScore >= 70
      ? "Acceptable: review quarantined rows"
      : "Poor: do not import without cleaning";

  // Dashboard
  const renderDashboard = () => (
    <>
      <section className="welcome-section">
        <div>
          <h2>Data Quality Overview</h2>
          <p>
            Monitor, validate and protect your data before it reaches
            downstream systems.
          </p>
        </div>

        <button
          className="primary-button"
          onClick={() => setActivePage("Data Validation")}
        >
          + New Validation
        </button>
      </section>

      <section className="stats-grid">
        {/*  cardul Data Quality Score */}
        <div className="stat-card">
          <div className="stat-top">
            <span>Data Quality Score</span>
            <span className="stat-icon blue">◈</span>
          </div>
          <h2>
            {qualityScore ?? "--"}
            <small>/100</small>
          </h2>
          <p className="stat-description">{qualityLabel}</p>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Rows Analyzed</span>
            <span className="stat-icon purple">▤</span>
          </div>
          <h2>{validationResult?.rows ?? "--"}</h2>
          <p className="stat-description">
            {validationResult
              ? "Validation dataset analyzed"
              : "No dataset analyzed yet"}
          </p>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>Total Issues</span>
            <span className="stat-icon orange">⚠</span>
          </div>
          <h2>{validationResult?.total_issues ?? "--"}</h2>
          <p className="stat-description">
            Rule-based findings
          </p>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>ML Anomalies</span>
            <span className="stat-icon green">◉</span>
          </div>
          <h2>{validationResult?.ml_anomalies ?? "--"}</h2>
          <p className="stat-description">
            Detected by ML model
          </p>
        </div>
      </section>

      {/* Detected Data Quality Issues */}
      {validationResult && (
        <section className="panel results-panel">
          <div className="panel-heading">
            <div>
              <h3>Detected Data Quality Issues</h3>
              <p>Problems identified by the validation rules.</p>
            </div>
          </div>

          {validationResult.findings?.length > 0 ? (
            <div className="table-container">
              <table className="results-table">
                <thead>
                  <tr>
                    <th>Severity</th>
                    <th>Problem</th>
                    <th>Column</th>
                    <th>Rows</th>
                    <th>Details</th>
                  </tr>
                </thead>
                <tbody>
                  {validationResult.findings.map((finding, index) => (
                    <tr key={index}>
                      <td>{finding.Severity}</td>
                      <td>{finding.Problem}</td>
                      <td>{finding.Column}</td>
                      <td>{finding.Rows}</td>
                      <td>{finding.Details}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p>No rule-based data quality issues were found.</p>
          )}
        </section>
      )}

      <section className="content-grid bottom-grid">
        <div className="panel">
          <div className="panel-heading">
            <div>
              <h3>Recent Validation Activity</h3>
              <p>Your latest data quality check.</p>
            </div>
          </div>

          {validationResult ? (
            <div className="empty-state">
              <span>✓</span>
              <p>Validation completed for {validationFile?.name}</p>
              <p>
                {validationResult.rows} rows analyzed
              </p>
            </div>
          ) : (
            <div className="empty-state">
              <span>◷</span>
              <p>No recent activity</p>
            </div>
          )}
        </div>

        <div className="panel protection-panel">
          <div className="protection-icon">🛡</div>
          <h3>Your data is protected</h3>
          <p>
            Data Quality Firewall helps identify suspicious records,
            prevent reporting distortions and protect downstream systems.
          </p>
          <div className="protection-status">
            <span className="status-dot"></span>
            Firewall ready
          </div>
        </div>
      </section>
    </>
  );
    // Data Profiling
  const renderDataProfiling = () => {
    if (!profile) {
      return (
        <section className="panel">
          <div className="empty-chart">
            <div className="empty-chart-icon">▤</div>
            <h4>No reference profile available</h4>
            <p>
              Upload a clean reference CSV dataset from Data Validation
              to generate its profile.
            </p>
            <button
              className="primary-button"
              onClick={() => setActivePage("Data Validation")}
            >
              Go to Data Validation
            </button>
          </div>
        </section>
      );
    }

    return (
      <>
        <section className="welcome-section">
          <div>
            <h2>Reference Dataset Profile</h2>
            <p>
              Explore the structure and characteristics of your reference data.
            </p>
          </div>
          <span className="environment">
            <span className="status-dot"></span>
            Profile generated
          </span>
        </section>

        <section className="stats-grid">
          <div className="stat-card">
            <div className="stat-top">
              <span>Total Rows</span>
              <span className="stat-icon blue">▤</span>
            </div>
            <h2>{profile.row_count}</h2>
            <p className="stat-description">Reference records</p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Total Columns</span>
              <span className="stat-icon purple">▥</span>
            </div>
            <h2>{profile.columns.length}</h2>
            <p className="stat-description">Dataset attributes</p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Duplicate Rows</span>
              <span className="stat-icon orange">⚠</span>
            </div>
            <h2>{profile.duplicate_rows}</h2>
            <p className="stat-description">Identical records</p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Average Missing</span>
              <span className="stat-icon green">◉</span>
            </div>
            <h2>{averageMissing}%</h2>
            <p className="stat-description">Average across columns</p>
          </div>
        </section>

        <section className="content-grid">
          <div className="panel">
            <div className="panel-heading">
              <div>
                <h3>Column Types</h3>
                <p>Distribution of dataset attributes.</p>
              </div>
            </div>
            {/* >>> MODIFICAT: afisam si ID-uri si text liber */}
            <div className="validation-summary">
              <p><strong>Numeric columns:</strong> {numericColumns}</p>
              <p><strong>Categorical columns:</strong> {categoricalColumns}</p>
              <p><strong>Identifier columns:</strong> {idColumns}</p>
              <p><strong>Free text columns:</strong> {freeTextColumns}</p>
              <p><strong>Total columns:</strong> {profile.columns.length}</p>
            </div>
          </div>

          <div className="panel">
            <div className="panel-heading">
              <div>
                <h3>Dataset Information</h3>
                <p>Reference dataset details.</p>
              </div>
            </div>
            <div className="validation-summary">
              <p><strong>Rows:</strong> {profile.row_count}</p>
              <p><strong>Columns:</strong> {profile.columns.length}</p>
              <p><strong>Duplicates:</strong> {profile.duplicate_rows}</p>
            </div>
          </div>
        </section>

        <section className="panel results-panel">
          <div className="panel-heading">
            <div>
              <h3>Column Profiles</h3>
              <p>Detailed information about each dataset column.</p>
            </div>
          </div>

          <div className="table-container">
            <table className="results-table">
              <thead>
                <tr>
                  <th>Column Name</th>
                  <th>Data Type</th>
                  <th>Missing Values</th>
                  <th>Category</th>
                  <th>Additional Information</th>
                </tr>
              </thead>
              <tbody>
                {/* >>> MODIFICAT: categoria si informatiile depind de role */}
                {profile.columns.map((name) => {
                  const column = profile.column_profiles[name];
                  const role = getColumnRole(column);

                  let category = "Free text";
                  let additionalInfo = "Not validated by value";

                  if (role === "numeric" && column.numeric) {
                    category = "Numeric";
                    additionalInfo =
                      `Expected range: ${column.numeric.lower_bound.toFixed(2)} – ${column.numeric.upper_bound.toFixed(2)}`;
                  } else if (role === "numeric") {
                    category = "Numeric";
                    additionalInfo = "No values to build a range";
                  } else if (role === "id") {
                    category = "Identifier";
                    additionalInfo =
                      "Excluded from outlier, ML and KPI checks";
                  } else if (role === "categorical") {
                    category = "Categorical";
                    additionalInfo =
                      `${column.allowed_values?.length ?? 0} allowed values`;
                  }

                  return (
                    <tr key={name}>
                      <td><strong>{name}</strong></td>
                      <td>{column.type}</td>
                      <td>{column.missing_percent}%</td>
                      <td>{category}</td>
                      <td>{additionalInfo}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel results-panel">
          <div className="panel-heading">
            <div>
              <h3>Allowed Categorical Values</h3>
              <p>Reference values identified for non-numeric columns.</p>
            </div>
          </div>

          {profile.columns.some(
            (name) =>
              profile.column_profiles[name].allowed_values
          ) ? (
            <div className="table-container">
              <table className="results-table">
                <thead>
                  <tr>
                    <th>Column</th>
                    <th>Allowed Values</th>
                  </tr>
                </thead>
                <tbody>
                  {profile.columns.map((name) => {
                    const values =
                      profile.column_profiles[name].allowed_values;

                    if (!values) return null;

                    return (
                      <tr key={name}>
                        <td><strong>{name}</strong></td>
                        <td>{values.join(", ") || "No values"}</td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : (
            <p>No categorical values available.</p>
          )}
        </section>
      </>
    );
  };

  // Data Validation
  const renderDataValidation = () => (
    <>
      <section className="welcome-section">
        <div>
          <h2>Data Validation</h2>
          <p>
            Compare new datasets against the reference profile
            and identify data quality issues.
          </p>
        </div>
      </section>

      <section className="content-grid">
        <div className="panel upload-panel">
          <div className="panel-heading">
            <div>
              <h3>Dataset Upload</h3>
              <p>Prepare your reference and validation datasets.</p>
            </div>
            <span className="panel-icon">⇧</span>
          </div>

          {/* Reference upload */}
          <div className="upload-box">
            <div className="upload-icon">⇧</div>
            <h4>Upload Reference Dataset</h4>
            <p>
              Select a clean CSV file to create the reference profile
              and train the ML model.
            </p>

            <input
              ref={referenceInput}
              type="file"
              accept=".csv,text/csv"
              onChange={handleFileSelection}
              hidden
            />

            <button
              className="secondary-button"
              onClick={() => referenceInput.current?.click()}
              disabled={loading}
            >
              Browse Files
            </button>

            {selectedFile && (
              <p className="selected-file">
                Selected: {selectedFile.name}
              </p>
            )}

            <button
              className="primary-button upload-action"
              onClick={uploadReference}
              disabled={!selectedFile || loading}
            >
              {loading ? "Processing..." : "Upload & Train Model"}
            </button>

            <span className="file-info">CSV files supported</span>

            {uploadMessage && (
              <div className={`upload-message ${uploadStatus}`}>
                {uploadMessage}
              </div>
            )}

            {/*  afisam numele referintei active */}
            {uploadResult && (
              <div className="upload-result">
                <strong>Reference dataset processed successfully</strong>
                {uploadResult.reference_name && (
                  <p>Active reference: {uploadResult.reference_name}</p>
                )}
                <p>Rows: {uploadResult.rows}</p>
                <p>Columns: {uploadResult.columns}</p>
                <p>
                  ML features:{" "}
                  {uploadResult.features_used?.length > 0
                    ? uploadResult.features_used.join(", ")
                    : "None"}
                </p>
              </div>
            )}
          </div>

          {/* Validation upload */}
          <div className="upload-box">
            <div className="upload-icon purple-bg">⇧</div>
            <h4>Upload Dataset for Validation</h4>
            <p>
              Select a new CSV file to detect data quality issues.
            </p>

            <input
              ref={validationInput}
              type="file"
              accept=".csv,text/csv"
              onChange={handleValidationFileSelection}
              hidden
            />

            <button
              className="secondary-button"
              onClick={() => validationInput.current?.click()}
              disabled={!uploadResult || validationLoading}
            >
              Browse Files
            </button>

            {validationFile && (
              <p className="selected-file">
                Selected: {validationFile.name}
              </p>
            )}

            <button
              className="primary-button upload-action"
              onClick={validateDataset}
              disabled={
                !uploadResult ||
                !validationFile ||
                validationLoading
              }
            >
              {validationLoading ? "Validating..." : "Validate Dataset"}
            </button>

            <span className="file-info">
              {uploadResult
                ? "CSV files supported"
                : "Upload a reference dataset first"}
            </span>

            {validationMessage && (
              <div className={`upload-message ${validationStatus}`}>
                {validationMessage}
              </div>
            )}
          </div>
        </div>

        <div className="panel issues-panel">
          <div className="panel-heading">
            <div>
              <h3>Validation Summary</h3>
              <p>Overview of rule-based findings.</p>
            </div>
          </div>

          {validationResult ? (
            <div className="validation-summary">
              <h4>Validation completed</h4>
              <p>Total findings: {validationResult.total_issues}</p>
              <p>Rows analyzed: {validationResult.rows}</p>
              <p>Columns: {validationResult.columns}</p>
            </div>
          ) : (
            <div className="empty-chart">
              <div className="empty-chart-icon">▥</div>
              <h4>No validation data yet</h4>
              <p>
                Upload a dataset and run validation to see the results.
              </p>
            </div>
          )}
        </div>
      </section>
    </>
  );
    // ML Detection
  const renderMLDetection = () => (
    <>
      <section className="welcome-section">
        <div>
          <h2>Machine Learning Detection</h2>
          <p>
            Explore predictions and anomaly scores generated
            by the trained Isolation Forest model.
          </p>
        </div>
      </section>

      {validationResult ? (
        <>
          <section className="stats-grid">
            <div className="stat-card">
              <div className="stat-top">
                <span>Rows Analyzed</span>
                <span className="stat-icon blue">▤</span>
              </div>
              <h2>{validationResult.rows}</h2>
              <p className="stat-description">Validation dataset</p>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>ML Anomalies</span>
                <span className="stat-icon orange">⚠</span>
              </div>
              <h2>{validationResult.ml_anomalies}</h2>
              <p className="stat-description">Detected anomalies</p>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>Normal Records</span>
                <span className="stat-icon green">◉</span>
              </div>
              <h2>
                {validationResult.rows - validationResult.ml_anomalies}
              </h2>
              <p className="stat-description">Classified as normal</p>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>Anomaly Rate</span>
                <span className="stat-icon purple">%</span>
              </div>
              <h2>
                {validationResult.rows > 0
                  ? (
                      (validationResult.ml_anomalies /
                        validationResult.rows) *
                      100
                    ).toFixed(2)
                  : "0.00"}%
              </h2>
              <p className="stat-description">Of analyzed records</p>
            </div>
          </section>

          <section className="panel results-panel">
            <div className="panel-heading">
              <div>
                <h3>ML Anomaly Detection Results</h3>
                <p>
                  Predictions and anomaly scores for each analyzed row.
                </p>
              </div>
            </div>

            {validationResult.ml_results?.length > 0 ? (
              <div className="table-container">
                <table className="results-table">
                  <thead>
                    <tr>
                      <th>Row</th>
                      <th>Prediction</th>
                      <th>Raw Score</th>
                      <th>Anomaly Score</th>
                    </tr>
                  </thead>
                  <tbody>
                    {validationResult.ml_results.map((item, index) => (
                      <tr key={index}>
                        <td>{item.Row}</td>
                        <td>
                          <span
                            className={
                              item.Prediction === "Anomaly"
                                ? "anomaly-label"
                                : "normal-label"
                            }
                          >
                            {item.Prediction}
                          </span>
                        </td>
                        <td>
                          {Number(item["Raw Score"]).toFixed(4)}
                        </td>
                        <td>
                          {Number(item["Anomaly Score"]).toFixed(2)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              /* mesaj clar cand ML este dezactivat */
              <p>
                {validationResult.ml_enabled === false
                  ? "ML detection is disabled: the reference dataset has no numeric columns."
                  : "No ML results available."}
              </p>
            )}
          </section>
        </>
      ) : (
        <section className="panel">
          <div className="empty-chart">
            <div className="empty-chart-icon">◈</div>
            <h4>No ML results available</h4>
            <p>
              Upload a reference dataset and validate a new CSV dataset
              to view anomaly detection results.
            </p>
            <button
              className="primary-button"
              onClick={() => setActivePage("Data Validation")}
            >
              Go to Data Validation
            </button>
          </div>
        </section>
      )}
    </>
  );

  // Quarantine
  const renderQuarantine = () => {
    if (!validationResult) {
      return (
        <section className="panel">
          <div className="empty-chart">
            <div className="empty-chart-icon">⬡</div>
            <h4>No quarantine data available</h4>
            <p>
              Upload a reference dataset and validate a new CSV dataset
              to see which records need to be quarantined.
            </p>
            <button
              className="primary-button"
              onClick={() => setActivePage("Data Validation")}
            >
              Go to Data Validation
            </button>
          </div>
        </section>
      );
    }

    const quarantinedRecords = validationResult.quarantined_records || [];
    const cleanCount =
      validationResult.clean_count ??
      validationResult.clean_records?.length ??
      0;
    const quarantinedCount =
      validationResult.quarantined_count ?? quarantinedRecords.length;
    const quarantineColumns =
      quarantinedRecords.length > 0
        ? Object.keys(quarantinedRecords[0]).filter(
            (column) => column !== "Firewall_Reasons"
          )
        : [];

    const formatValue = (value) => {
      if (value === null || value === undefined || value === "") {
        return "—";
      }
      if (typeof value === "object") {
        return JSON.stringify(value);
      }
      return String(value);
    };

    return (
      <>
        <section className="welcome-section">
          <div>
            <h2>Quarantined Records</h2>
            <p>
              Review records flagged by validation rules or the machine
              learning anomaly detector.
            </p>
          </div>
        </section>

        <section className="stats-grid">
          <div className="stat-card">
            <div className="stat-top">
              <span>Total Records</span>
              <span className="stat-icon blue">▤</span>
            </div>
            <h2>{validationResult.rows}</h2>
            <p className="stat-description">Records analyzed</p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Clean Records</span>
              <span className="stat-icon green">✓</span>
            </div>
            <h2>{cleanCount}</h2>
            <p className="stat-description">Records not flagged</p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Quarantined Records</span>
              <span className="stat-icon orange">⚠</span>
            </div>
            <h2>{quarantinedCount}</h2>
            <p className="stat-description">Records requiring review</p>
          </div>
        </section>

        <section className="panel results-panel">
          <div className="panel-heading">
            <div>
              <h3>Quarantine Details</h3>
              <p>
                Each row includes the reason it was flagged by the firewall.
              </p>
            </div>
          </div>

          <div className="info-notice">
            <strong>Important:</strong>
            Numeric outliers are values that fall outside the statistical
            range learned from the reference dataset. They are flagged
            for review because they may be unusual, but they are not
            necessarily invalid. A value can be legitimate depending
            on the business context.
          </div>

          {quarantinedRecords.length > 0 ? (
            <div className="table-container">
              <table className="results-table">
                <thead>
                  <tr>
                    {quarantineColumns.map((column) => (
                      <th key={column}>{column}</th>
                    ))}
                    <th>Firewall Reasons</th>
                  </tr>
                </thead>
                <tbody>
                  {quarantinedRecords.map((record, index) => (
                    <tr key={index}>
                      {quarantineColumns.map((column) => (
                        <td key={column}>{formatValue(record[column])}</td>
                      ))}
                      <td>{record.Firewall_Reasons || "Flagged for review"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="empty-chart">
              <div className="empty-chart-icon">✓</div>
              <h4>No records in quarantine</h4>
              <p>
                The latest validation did not identify any records that need
                to be quarantined.
              </p>
            </div>
          )}
        </section>
      </>
    );
  };

  // Reports
  const renderReports = () => {
    if (!validationResult) {
      return (
        <section className="panel">
          <div className="empty-chart">
            <div className="empty-chart-icon">▧</div>
            <h4>No report available</h4>
            <p>
              Upload a reference dataset and validate a CSV dataset first.
              Your validation report will appear here.
            </p>
            <button
              className="primary-button"
              onClick={() => setActivePage("Data Validation")}
            >
              Go to Data Validation
            </button>
          </div>
        </section>
      );
    }

    const cleanCount =
      validationResult.clean_count ??
      validationResult.clean_records?.length ??
      0;
    const quarantinedRecords = validationResult.quarantined_records || [];
    const quarantinedCount =
      validationResult.quarantined_count ?? quarantinedRecords.length;
    const findings = validationResult.findings || [];
    const mlResults = validationResult.ml_results || [];
    const impactAlerts = validationResult.impact_alerts || [];
    const kpiComparison = validationResult.kpi_comparison || [];

    const downloadReport = () => {
      const report = {
        report_title: "Data Quality Firewall - Validation Report",
        generated_at: new Date().toISOString(),
        dataset: validationFile?.name || "Validation dataset",
        summary: {
          //  scorul apare si in raportul exportat
          data_quality_score: qualityScore,
          rows_analyzed: validationResult.rows,
          columns: validationResult.columns,
          total_rule_based_issues: validationResult.total_issues,
          ml_anomalies: validationResult.ml_anomalies,
          clean_records: cleanCount,
          quarantined_records: quarantinedCount,
        },
        findings,
        ml_results: mlResults,
        quarantined_records: quarantinedRecords,
        impact_alerts: impactAlerts,
        kpi_comparison: kpiComparison,
      };

      const blob = new Blob([JSON.stringify(report, null, 2)], {
        type: "application/json",
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `data-quality-report-${new Date()
        .toISOString()
        .slice(0, 10)}.json`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    };

    const displayValue = (value) => {
      if (value === null || value === undefined || value === "") return "—";
      if (typeof value === "object") return JSON.stringify(value);
      return String(value);
    };

    const alertList = Array.isArray(impactAlerts) ? impactAlerts : [];
    const kpiRows = Array.isArray(kpiComparison) ? kpiComparison : [];
    const kpiColumns =
      kpiRows.length > 0 ? Object.keys(kpiRows[0]) : [];

    return (
      <>
        <section className="welcome-section">
          <div>
            <h2>Validation Report</h2>
            <p>
              Consolidated overview of data quality findings, ML detection,
              quarantine and downstream impact.
            </p>
            <p className="stat-description">
              Dataset: {validationFile?.name || "Validation dataset"}
            </p>
          </div>
          <button className="primary-button" onClick={downloadReport}>
            ↓ Export Report (JSON)
          </button>
        </section>

        <section className="stats-grid">
          <div className="stat-card">
            <div className="stat-top">
              <span>Rows Analyzed</span>
              <span className="stat-icon blue">▤</span>
            </div>
            <h2>{validationResult.rows}</h2>
            <p className="stat-description">Records in validation dataset</p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Rule-based Issues</span>
              <span className="stat-icon orange">⚠</span>
            </div>
            <h2>{validationResult.total_issues}</h2>
            <p className="stat-description">Validation findings</p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>ML Anomalies</span>
              <span className="stat-icon purple">◈</span>
            </div>
            <h2>{validationResult.ml_anomalies}</h2>
            <p className="stat-description">Flagged by Isolation Forest</p>
          </div>

          <div className="stat-card">
            <div className="stat-top">
              <span>Quarantined</span>
              <span className="stat-icon green">⬡</span>
            </div>
            <h2>{quarantinedCount}</h2>
            <p className="stat-description">Records requiring review</p>
          </div>
        </section>

        <section className="content-grid">
          <div className="panel">
            <div className="panel-heading">
              <div>
                <h3>Record Distribution</h3>
                <p>Clean and quarantined records.</p>
              </div>
            </div>
            <div className="validation-summary">
              <p><strong>Total records:</strong> {validationResult.rows}</p>
              <p><strong>Clean records:</strong> {cleanCount}</p>
              <p><strong>Quarantined records:</strong> {quarantinedCount}</p>
              <p>
                <strong>Clean record rate:</strong>{" "}
                {validationResult.rows > 0
                  ? ((cleanCount / validationResult.rows) * 100).toFixed(2)
                  : "0.00"}%
              </p>
              {/* >>> NOU: scorul si in Reports */}
              <p>
                <strong>Data Quality Score:</strong>{" "}
                {qualityScore ?? "--"}/100
              </p>
            </div>
          </div>

          <div className="panel">
            <div className="panel-heading">
              <div>
                <h3>Report Information</h3>
                <p>Details about this validation run.</p>
              </div>
            </div>
            <div className="validation-summary">
              <p><strong>Dataset:</strong> {validationFile?.name || "—"}</p>
              <p><strong>Columns:</strong> {validationResult.columns}</p>
              <p><strong>ML predictions:</strong> {mlResults.length}</p>
              <p><strong>Impact alerts:</strong> {alertList.length}</p>
            </div>
          </div>
        </section>

        <section className="panel results-panel">
          <div className="panel-heading">
            <div>
              <h3>Data Quality Findings</h3>
              <p>Issues identified by the validation rules.</p>
            </div>
          </div>
          {findings.length > 0 ? (
            <div className="table-container">
              <table className="results-table">
                <thead>
                  <tr>
                    <th>Severity</th>
                    <th>Problem</th>
                    <th>Column</th>
                    <th>Rows</th>
                    <th>Details</th>
                  </tr>
                </thead>
                <tbody>
                  {findings.map((finding, index) => (
                    <tr key={index}>
                      <td>{displayValue(finding.Severity)}</td>
                      <td>{displayValue(finding.Problem)}</td>
                      <td>{displayValue(finding.Column)}</td>
                      <td>{displayValue(finding.Rows)}</td>
                      <td>{displayValue(finding.Details)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p>No rule-based data quality issues were found.</p>
          )}
        </section>

        <section className="panel results-panel">
          <div className="panel-heading">
            <div>
              <h3>Downstream Impact Analysis</h3>
              <p>Potential effects of detected data quality problems.</p>
            </div>
          </div>
          {alertList.length > 0 ? (
            <div className="table-container">
              <table className="results-table">
                <thead>
                  <tr>
                    {Object.keys(
                      typeof alertList[0] === "object" && alertList[0] !== null
                        ? alertList[0]
                        : { alert: "" }
                    ).map((key) => <th key={key}>{key}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {alertList.map((alert, index) => (
                    <tr key={index}>
                      {typeof alert === "object" && alert !== null ? (
                        Object.values(alert).map((value, valueIndex) => (
                          <td key={valueIndex}>{displayValue(value)}</td>
                        ))
                      ) : (
                        <td>{displayValue(alert)}</td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p>No downstream impact alerts were returned for this validation.</p>
          )}
        </section>

        <section className="panel results-panel">
          <div className="panel-heading">
            <div>
              <h3>KPI Comparison</h3>
              <p>Comparison of the original and cleaned dataset metrics.</p>
            </div>
          </div>
          {kpiRows.length > 0 ? (
            <div className="table-container">
              <table className="results-table">
                <thead>
                  <tr>
                    {kpiColumns.map((column) => (
                      <th key={column}>{column}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {kpiRows.map((row, index) => (
                    <tr key={index}>
                      {kpiColumns.map((column) => (
                        <td key={column}>{displayValue(row[column])}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p>No KPI comparison data was returned for this validation.</p>
          )}
        </section>
      </>
    );
  };

  // Other sections not implemented yet
  const renderPlaceholder = () => (
    <section className="panel">
      <div className="empty-chart">
        <div className="empty-chart-icon">◈</div>
        <h4>{activePage}</h4>
        <p>
          This section will be implemented in the next development step.
        </p>
      </div>
    </section>
  );

  return (
    <div className="app-container">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">🛡</div>
          <div>
            <h2>DataGuard</h2>
            <span>QUALITY FIREWALL</span>
          </div>
        </div>

        <div className="menu-label">MAIN MENU</div>

        <nav>
          {menuItems.map((item) => (
            <button
              key={item.name}
              className={`menu-item ${
                activePage === item.name ? "active" : ""
              }`}
              onClick={() => setActivePage(item.name)}
            >
              <span className="menu-icon">{item.icon}</span>
              {item.name}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className="user-profile">
            <div className="avatar">DQ</div>
            <div>
              <strong>Data Quality Team</strong>
              <span>Administrator</span>
            </div>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="topbar">
          <div>
            <p className="breadcrumb">Workspace / {activePage}</p>
            <h1>{activePage}</h1>
          </div>

          <div className="topbar-right">
            <div className="notification">♧</div>
            <div className="avatar">DQ</div>
          </div>
        </header>

        {activePage === "Dashboard" && renderDashboard()}
        {activePage === "Data Profiling" && renderDataProfiling()}
        {activePage === "Data Validation" && renderDataValidation()}
        {activePage === "ML Detection" && renderMLDetection()}
        {activePage === "Quarantine" && renderQuarantine()}
        {activePage === "Reports" && renderReports()}

        <footer>
          Data Quality Firewall <span>•</span> Version 1.0
        </footer>
      </main>
    </div>
  );
}

export default App;