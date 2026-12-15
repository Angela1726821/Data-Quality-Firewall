import pandas as pd


def parse_row_numbers(rows_str: str) -> set[int]:
    """Convertește șirul de rânduri CSV ('2, 5, 8') în indecși 0-based pentru DataFrame."""
    if not rows_str or rows_str == "—":
        return set()
    indices = set()
    for part in str(rows_str).split(","):
        part = part.strip()
        if part.isdigit():
            indices.add(int(part) - 2)
    return indices


def split_clean_and_quarantine(
    df: pd.DataFrame, findings: list[dict], ml_results: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separă rândurile sigure de cele corupte și explică motivul respingerii."""
    row_reasons: dict[int, list[str]] = {idx: [] for idx in df.index}

    # 1. Adăugăm erorile detectate de regulile statistice (validator.py)
    for item in findings:
        if item["Problem"] == "ML-Detected Anomaly":
            continue
        bad_indices = parse_row_numbers(item.get("Rows", ""))
        for idx in bad_indices:
            if idx in row_reasons:
                row_reasons[idx].append(f"[{item['Problem']}] {item['Column']}")

    # 2. Adăugăm anomaliile detectate de modelul ML (ml_detector.py)
    #    ml_results poate fi gol daca setul de referinta nu are coloane numerice.
    if not ml_results.empty:
        anomalies = ml_results[ml_results["Prediction"] == "Anomaly"]
        for _, row in anomalies.iterrows():
            idx = int(row["Row"]) - 2
            if idx in row_reasons:
                row_reasons[idx].append(
                    f"[ML Anomaly] Score {row['Anomaly Score']:.1f}/100"
                )

    quarantine_indices = [idx for idx, reasons in row_reasons.items() if reasons]
    clean_df = df.drop(index=quarantine_indices).copy()
    quarantine_df = df.loc[quarantine_indices].copy()

    if not quarantine_df.empty:
        quarantine_df["Firewall_Reasons"] = [
            "; ".join(row_reasons[idx]) for idx in quarantine_indices
        ]

    return clean_df, quarantine_df


def analyze_downstream_impact(
    raw_df: pd.DataFrame,
    clean_df: pd.DataFrame,
    findings: list[dict],
    profile: dict,
) -> tuple[list[dict], pd.DataFrame]:
    """Simulează ce s-ar strica în rapoartele BI / SQL dacă fișierul ar trece nefiltrat."""
    impact_alerts = []

    impact_map = {
        "Missing Columns": (
            "CRITICAL — Pipeline / Query Crash",
            "BI dashboards and SQL queries referencing these columns will fail at runtime (KeyError / Column not found).",
        ),
        "Data Type Change": (
            "CRITICAL — Aggregation & Cast Failure",
            "Math aggregations (SUM, AVG) or strict database imports will crash due to text values inside numeric columns.",
        ),
        "Numeric Outliers": (
            "HIGH — Silent KPI Distortion",
            "Reports will run without throwing errors, but averages (AVG) and totals (SUM) will be heavily skewed.",
        ),
        "Duplicate Rows": (
            "HIGH — Inflated Counts & Totals",
            "Record counts (COUNT) and financial/volume totals (SUM) will be artificially inflated.",
        ),
        "Missing Values": (
            "MEDIUM — Incomplete Group-By Slices",
            "Rows with missing values will drop out of GROUP BY charts or distort conversion/completion rates.",
        ),
        "Unexpected Values": (
            "MEDIUM — Broken Dashboard Filters",
            "Unrecognized categories will appear in pivot tables and break existing report filters.",
        ),
        "Unexpected Columns": (
            "LOW — Schema Drift Warning",
            "Strict ingestion pipelines may reject the file until schema mappings are updated.",
        ),
    }

    seen_problems = set()
    for item in findings:
        prob = item["Problem"]
        if prob in impact_map and (prob, item["Column"]) not in seen_problems:
            seen_problems.add((prob, item["Column"]))
            risk_level, consequence = impact_map[prob]
            impact_alerts.append({
                "Risk Level": risk_level,
                "Trigger Issue": f"{prob} ({item['Column']})",
                "Downstream Reporting Effect": consequence,
            })

    # Simulare numerică: Fără Firewall vs. Cu Firewall
    kpi_rows = []
    for col, col_info in profile["column_profiles"].items():
        if not col_info["type"].startswith(("int", "float")):
            continue
        # rolul "id" este stabilit de profiler (nume + structura valorilor)
        if col_info.get("role") == "id":
            continue
        if col not in raw_df.columns:
            continue

        raw_nums = pd.to_numeric(raw_df[col], errors="coerce")
        clean_nums = (
            pd.to_numeric(clean_df[col], errors="coerce")
            if col in clean_df.columns
            else pd.Series(dtype=float)
        )

        raw_sum = float(raw_nums.sum())
        clean_sum = float(clean_nums.sum())
        diff_pct = (
            ((raw_sum - clean_sum) / clean_sum * 100) if clean_sum != 0 else 0.0
        )

        kpi_rows.append({
            "Metric Column": col,
            "SUM (Unfiltered / Corrupted)": round(raw_sum, 2),
            "SUM (Protected by Firewall)": round(clean_sum, 2),
            "Sum Distortion Avoided": f"{diff_pct:+.1f}%",
            "AVG (Unfiltered)": round(float(raw_nums.mean()), 2)
            if raw_nums.notna().any()
            else 0.0,
            "AVG (Protected)": round(float(clean_nums.mean()), 2)
            if clean_nums.notna().any()
            else 0.0,
        })

    return impact_alerts, pd.DataFrame(kpi_rows)