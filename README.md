# Data Quality Firewall

An automated data validation, anomaly detection, and downstream reporting protection tool built with **Python**, **Pandas**, **Scikit-Learn**, and **Streamlit**.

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
   - Translates technical validation findings into business reporting risks (*Pipeline/Query Crash*, *Silent KPI Distortion*, *Broken Group-By Slices*).
   - Simulates **Unfiltered vs. Firewall-Protected** totals (`SUM`) and averages (`AVG`) to quantify the exact KPI distortion prevented.
   - Splits incoming datasets into **Clean Rows** (ready for import) and **Quarantined Rows** (annotated with rejection reasons), both downloadable as CSV files.

5. **Interactive Web Dashboard (`app.py`)**
   - End-to-end Streamlit UI with Data Quality Score (`0–100`), category breakdown charts, PCA anomaly scatter plots, KPI impact comparison tables, and CSV report exports.

---

## Project Structure

```text
Data-Quality-Firewall/
├── app.py                  # Streamlit web interface
├── profiler.py             # Reference schema & statistical profiler
├── validator.py            # Rule-based validation engine
├── ml_detector.py          # Isolation Forest training, scoring & PCA visualization
├── impact_analyzer.py      # Downstream BI impact simulator & quarantine splitter
├── requirements.txt        # Python dependencies
├── examples/
│   ├── clean.csv           # Sample clean dataset
│   └── corrupted.csv       # Sample corrupted dataset for demo
└── profiles/
    ├── profile.json        # Generated reference profile
    └── anomaly_model.joblib # Saved ML anomaly detection model