# 🛡️ Data Quality Firewall

An automated data validation, machine learning anomaly detection, and downstream reporting protection platform built with **Python (Flask)**, **Pandas**, **Scikit-Learn**, and **React (Vite)**.

## Problem Statement
Bad data often enters company databases and BI pipelines because incoming CSV files are imported without automated validation. Schema changes, missing values, duplicates, and extreme outliers either break downstream pipelines or silently distort business KPIs.

**Data Quality Firewall** learns expected statistical patterns and multivariate relationships from a clean reference CSV, validates future files before ingestion, quarantines corrupted records, and simulates the impact on downstream reporting.

---

## Key Features

1. **Automated Reference Profiling (`backend/profiler.py`)**
   - Learns column names, data types, missing value baselines, duplicate counts, allowed categorical domains, and statistical bounds from any clean CSV file.
   - Saves reusable data contracts to `profiles/profile.json`.

2. **Rule-Based Data Validation (`backend/validator.py`)**
   - Detects **Schema Drift** (missing or unexpected columns).
   - Flags **Data Type Mismatches** (e.g., text strings inside numeric columns).
   - Identifies **Missing Values**, **Duplicate Rows**, **Unexpected Categorical Values**, and **Numeric Outliers**.

3. **Machine Learning Anomaly Detection (`backend/ml_detector.py`)**
   - Trains an **Isolation Forest** model (`StandardScaler` + `IsolationForest`) on numerical features from the clean dataset and persists it to `profiles/anomaly_model.joblib`.
   - Scores incoming rows (`0–100` anomaly score) to catch multivariate anomalies that pass individual column rules.
   - Projects numerical features into 2D using **PCA** for visual inspection.

4. **Downstream Reporting Impact & Quarantine (`backend/impact_analyzer.py`)**
   - Translates technical validation findings into business reporting risks (*Pipeline/Query Crash*, *Silent KPI Distortion*, *Broken Group-By Slices*).
   - Simulates **Unfiltered vs. Firewall-Protected** totals (`SUM`) and averages (`AVG`) to quantify the exact KPI distortion prevented.
   - Splits incoming datasets into **Clean Rows** (ready for import) and **Quarantined Rows** (annotated with rejection reasons), exportable as CSV files.

5. **Full-Stack Web Application (`backend/app.py` & `frontend/`)**
   - **REST API Backend (Flask):** Handles file uploads, model training, validation runs, impact simulation, and quarantine exports.
   - **Interactive Frontend (React + Vite):** Multi-view dashboard covering *Data Validation*, *Dashboard*, *Data Profiling*, *ML Detection*, *Quarantine*, and *Reports*.

---

## Project Structure

```text
Data-Quality-Firewall/
├── backend/
│   ├── app.py                  # Flask REST API server
│   ├── profiler.py             # Reference schema & statistical profiler
│   ├── validator.py            # Rule-based validation engine
│   ├── ml_detector.py          # Isolation Forest training, scoring & PCA visualization
│   └── impact_analyzer.py      # Downstream BI impact simulator & quarantine splitter
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── App.jsx             # Main React interface & navigation views
│       └── App.css             # Styling
├── examples/
│   ├── clean.csv               # Sample clean dataset
│   └── corrupted.csv           # Sample corrupted dataset for demo
├── profiles/
│   ├── profile.json            # Generated reference profile
│   └── anomaly_model.joblib    # Saved ML anomaly detection model
├── requirements.txt            # Python dependencies
└── README.md