# Data Quality Firewall

An automated data validation, anomaly detection, and downstream reporting protection tool built with **Python**, **Pandas**, **NumPy**, **Scikit-Learn**, **Flask**, and **React**.

## Problem Statement

Bad data often enters company databases and BI pipelines because incoming CSV files are imported without automated validation. Schema changes, missing values, duplicates, and extreme outliers either break downstream pipelines or silently distort business KPIs.

**Data Quality Firewall** learns expected statistical patterns and multivariate relationships from a clean reference CSV, validates future files before ingestion, quarantines corrupted records, and simulates the impact on downstream reporting.

---

## Key Features

1. **Automated Reference Profiling (`profiler.py`)**
   - Learns column names, data types, missing value baselines, duplicate counts, allowed categorical domains, and statistical bounds from any clean CSV file.
   - Saves reusable data contracts to `profiles/profile.json`.

2. **Rule-Based Data Validation (`validator.py`)**
   - Detects **Schema Drift** (missing or unexpected columns).
   - Flags **Data Type Mismatches** (e.g., text strings inside numeric columns).
   - Identifies **Missing Values**, **Duplicate Rows**, **Unexpected Categorical Values**, and **Numeric Outliers**.

3. **Machine Learning Anomaly Detection (`ml_detector.py`)**
   - Trains an **Isolation Forest** model (`StandardScaler` + `IsolationForest`) on numerical features from the clean dataset and persists it to `profiles/anomaly_model.joblib`.
   - Scores incoming rows (`0–100` anomaly score) to catch multivariate anomalies that pass individual column rules.
   - Projects numerical features into 2D using **PCA** for visual inspection.

4. **Downstream Reporting Impact & Quarantine (`impact_analyzer.py`)**
   - Translates technical validation findings into business reporting risks (_Pipeline/Query Crash_, _Silent KPI Distortion_, _Broken Group-By Slices_).
   - Simulates **Unfiltered vs. Firewall-Protected** totals (`SUM`) and averages (`AVG`) to quantify the exact KPI distortion prevented.
   - Splits incoming datasets into **Clean Rows** (ready for import) and **Quarantined Rows** (annotated with rejection reasons).

5. **Interactive Web Dashboard (React + Flask)**
   - Provides an interactive web interface built with **React** and a **Flask REST API**.
   - Includes Data Validation, Data Profiling, ML Detection, Quarantine, Dashboard, and Reports sections.
   - Displays validation findings, anomaly detection results, quarantined records, downstream impact alerts, and KPI comparisons.

---

## Installation and Running the Application

### Prerequisites

- Python 3
- Node.js & npm

### Frontend (React)

Open a terminal in the project directory and run:

```bash
cd frontend
npm install
npm run dev
```

The frontend will be available at:

```text
http://localhost:5173/
```

### Backend (Flask)

Open a **second terminal** in the main project directory.

Create and activate the virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the Python dependencies:

```bash
pip install -r requirements.txt
```

Start the Flask backend:

```bash
python3 backend/app.py
```

The backend will run at:

```text
http://127.0.0.1:5000
```

**Important:** Both the React frontend and Flask backend must be running at the same time. Open `http://localhost:5173/` in your browser to use the application.

---

## Project Structure

```text
Data-Quality-Firewall-main/
├── app.py                  # Original Streamlit interface
├── backend/
│   ├── app.py              # Flask REST API
│   ├── profiler.py         # Reference schema & statistical profiler
│   ├── validator.py        # Rule-based validation engine
│   ├── ml_detector.py      # Isolation Forest training, scoring & PCA visualization
│   └── impact_analyzer.py  # Downstream BI impact simulator & quarantine splitter
├── frontend/
│   ├── src/
│   │   ├── App.jsx         # Main React application
│   │   ├── App.css         # Application styling
│   │   └── index.css       # Global styling
│   └── package.json        # Frontend dependencies
├── requirements.txt        # Python dependencies
├── examples/
│   ├── clean.csv           # Sample clean dataset
│   └── corrupted.csv       # Sample corrupted dataset for demo
└── profiles/
    ├── profile.json        # Generated reference profile
    └── anomaly_model.joblib # Saved ML anomaly detection model
```
