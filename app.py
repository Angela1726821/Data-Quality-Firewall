
import hashlib
import io

import pandas as pd
import streamlit as st

from ml_detector import (
    load_anomaly_model,
    score_with_model,
    train_anomaly_model,
    create_anomaly_visualization,
)

from profiler import build_profile, save_profile
from validator import load_profile, validate_data
from impact_analyzer import (
    analyze_downstream_impact,
    split_clean_and_quarantine,
)

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Data Quality Firewall",
    page_icon="🛡️",
    layout="wide",
)


# ==================================================
# CUSTOM STYLE
# ==================================================

st.markdown(
    """
    <style>
    .main-title {
        font-size: 34px;
        font-weight: 700;
        margin-bottom: 0;
    }

    .subtitle {
        color: #888888;
        font-size: 15px;
        margin-bottom: 25px;
    }

    div[data-testid="stMetric"] {
        background-color: rgba(128, 128, 128, 0.08);
        padding: 18px;
        border-radius: 12px;
        border: 1px solid rgba(128, 128, 128, 0.15);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def calculate_quality_score(findings):

    penalties = {
        "High": 10,
        "Medium": 5,
        "Low": 2,
    }

    total_penalty = sum(
        penalties.get(item["Severity"], 5)
        for item in findings
    )

    return max(0, 100 - total_penalty)


def get_score_status(score):

    if score >= 90:
        return "Excellent"

    elif score >= 75:
        return "Good"

    elif score >= 50:
        return "Needs Improvement"

    return "Poor"


# ==================================================
# HEADER
# ==================================================

st.markdown(
    '<p class="main-title">🛡️ Data Quality Firewall</p>',
    unsafe_allow_html=True,
)

st.markdown(
    '<p class="subtitle">'
    'Data validation and machine learning anomaly detection platform'
    '</p>',
    unsafe_allow_html=True,
)

st.divider()


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:

    st.title("🛡️ Data Quality Firewall")

    st.markdown("### Navigation")

    st.markdown("📊 Dashboard")
    st.markdown("🗂️ Data Profiling")
    st.markdown("🔍 Data Validation")
    st.markdown("🤖 ML Anomaly Detection")
    st.markdown("⚙️ Validation Rules")
    st.markdown("🧹 Data Cleaning")
    st.markdown("📄 Reports & History")

    st.divider()

    st.caption("Version 1.0")
    st.caption("Data Quality Monitoring System")


# ==================================================
# SECTION 1 - REFERENCE DATA
# ==================================================

st.header("1. Reference Data")

st.write(
    "Upload a clean CSV file to create the reference profile "
    "and train the anomaly detection model."
)

clean_file = st.file_uploader(
    "Upload clean CSV file",
    type=["csv"],
    key="clean_file",
)

if clean_file is not None:

    try:

        clean_df = pd.read_csv(clean_file)

        if clean_df.columns.duplicated().any():
            raise ValueError(
                "The reference CSV contains duplicate column names."
            )

        col1, col2 = st.columns(2)

        col1.metric("Rows", len(clean_df))
        col2.metric("Columns", len(clean_df.columns))

        with st.expander("Preview reference data"):

            st.dataframe(
                clean_df.head(10),
                use_container_width=True,
            )

        if st.button(
            "Train Model & Save Profile",
            type="primary",
            use_container_width=True,
        ):

            try:

                if clean_df.empty:
                    raise ValueError(
                        "The reference CSV file is empty."
                    )

                profile = build_profile(clean_df)
                save_profile(profile)

                model_bundle = train_anomaly_model(clean_df)

                st.success(
                    "Reference profile and ML model saved successfully!"
                )

                st.write(
                    "**ML features:** "
                    + ", ".join(model_bundle["feature_columns"])
                )

                if len(clean_df) < 50:

                    st.warning(
                        "The reference dataset contains fewer than "
                        "50 rows. ML results should be considered "
                        "preliminary."
                    )

            except Exception as error:

                st.error(f"Training error: {error}")

    except Exception as error:

        st.error(f"Could not read the reference CSV: {error}")


st.divider()


# ==================================================
# SECTION 2 - DATA VALIDATION
# ==================================================

st.header("2. Data Validation")

st.write(
    "Upload a new CSV file to compare it against the saved "
    "reference profile."
)

new_file = st.file_uploader(
    "Upload CSV file for validation",
    type=["csv"],
    key="new_file",
)

if new_file is not None:

    try:

        file_bytes = new_file.getvalue()

        file_id = hashlib.sha256(file_bytes).hexdigest()

        new_df = pd.read_csv(io.BytesIO(file_bytes))

        if new_df.columns.duplicated().any():
            raise ValueError(
                "The uploaded CSV contains duplicate column names."
            )

        st.write(
            f"**Rows:** {len(new_df)}  |  "
            f"**Columns:** {len(new_df.columns)}"
        )

        with st.expander("Preview uploaded data"):

            st.dataframe(
                new_df.head(10),
                use_container_width=True,
            )

        if st.button(
            "Run Data Quality Check",
            type="primary",
            use_container_width=True,
        ):

            try:

                if new_df.empty:
                    raise ValueError(
                        "The uploaded CSV file is empty."
                    )

                # Load reference profile
                profile = load_profile()

                # Run statistical validation
                findings = validate_data(
                    new_df,
                    profile,
                )

                # Load ML model
                model_bundle = load_anomaly_model()

                # Run anomaly detection
                ml_results = score_with_model(
                    new_df,
                    model_bundle,
                )

                # Extract ML anomalies
                ml_anomalies = ml_results[
                    ml_results["Prediction"] == "Anomaly"
                ]

                feature_names = ", ".join(
                    model_bundle["feature_columns"]
                )

                # Add ML anomalies to the findings
                for _, anomaly in ml_anomalies.iterrows():

                    findings.append({
                        "Severity": "Medium",
                        "Problem": "ML-Detected Anomaly",
                        "Column": feature_names,
                        "Rows": str(anomaly["Row"]),
                        "Details": (
                            "The ML model detected an unusual combination "
                            "of numerical values. "
                            f"Anomaly score: {anomaly['Anomaly Score']:.2f}."
                        ),
                    })

                # Save results in session state
                st.session_state["findings"] = findings

                st.session_state["ml_results"] = ml_results

                st.session_state["validated_file_id"] = file_id

                st.session_state["validated_rows"] = len(new_df)

                st.session_state["validated_columns"] = len(
                    new_df.columns
                )

                st.success("Data validation completed!")

            except FileNotFoundError as error:

                st.error(str(error))

            except Exception as error:

                st.error(f"Validation error: {error}")


        # ==================================================
        # SECTION 3 - DASHBOARD
        # ==================================================

        if st.session_state.get("validated_file_id") == file_id:

            findings = st.session_state["findings"]

            ml_results = st.session_state["ml_results"]

            quality_score = calculate_quality_score(
                findings
            )

            score_status = get_score_status(
                quality_score
            )

            st.divider()

            st.header("3. Data Quality Dashboard")


            # ----------------------------------------------
            # KPI CARDS
            # ----------------------------------------------

            total_issues = len(findings)

            ml_anomaly_count = int(
                (ml_results["Prediction"] == "Anomaly").sum()
            )

            metric1, metric2, metric3, metric4 = st.columns(4)

            metric1.metric(
                "Data Quality Score",
                f"{quality_score}/100",
                score_status,
            )

            metric2.metric(
                "Rows Analyzed",
                st.session_state["validated_rows"],
            )

            metric3.metric(
                "Total Issues",
                total_issues,
            )

            metric4.metric(
                "ML Anomalies",
                ml_anomaly_count,
            )


            # ----------------------------------------------
            # QUALITY STATUS
            # ----------------------------------------------

            if quality_score >= 90:

                st.success(
                    f"Data quality status: {score_status}"
                )

            elif quality_score >= 75:

                st.info(
                    f"Data quality status: {score_status}"
                )

            else:

                st.warning(
                    f"Data quality status: {score_status}"
                )

            st.progress(
                quality_score / 100
            )


            # ----------------------------------------------
            # ISSUE ANALYSIS
            # ----------------------------------------------

            st.subheader("Issue Analysis")

            st.markdown("**Issues by Category**")

            if findings:

                issue_counts = (
                    pd.Series(
                        [
                            item["Problem"]
                            for item in findings
                        ]
                    )
                    .value_counts()
                    .rename_axis("Issue Type")
                    .to_frame("Count")
                )

                st.bar_chart(
                    issue_counts,
                    use_container_width=True,
                )

            else:

                st.success("No issues detected.")


            # ----------------------------------------------
            # DETECTED ISSUES
            # ----------------------------------------------

            st.subheader("Detected Issues")

            if findings:

                report_df = pd.DataFrame(findings)

                st.dataframe(
                    report_df,
                    use_container_width=True,
                    hide_index=True,
                )

                csv_report = report_df.to_csv(
                    index=False
                ).encode("utf-8-sig")

                st.download_button(
                    label="Download CSV Report",
                    data=csv_report,
                    file_name="data_quality_report.csv",
                    mime="text/csv",
                )

            else:

                st.success(
                    "No data quality issues were detected."
                )

            # ==================================================
            # SECTION 3B - DOWNSTREAM REPORTING IMPACT
            # ==================================================

            st.divider()
            st.header("3B. Downstream Reporting Impact")
            st.write(
                "Simulation of what would break or distort BI dashboards "
                "if this file entered production systems unvalidated."
            )

            profile = load_profile()
            clean_passed_df, quarantine_df = split_clean_and_quarantine(
                new_df, findings, ml_results
            )
            impact_alerts, kpi_comparison_df = analyze_downstream_impact(
                new_df, clean_passed_df, findings, profile
            )

            if impact_alerts:
                st.dataframe(
                    pd.DataFrame(impact_alerts),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.success("Downstream reports are safe. No breaking changes detected.")

            if not kpi_comparison_df.empty:
                st.subheader("KPI Simulation: Unfiltered vs. Firewall Protected")
                st.dataframe(
                    kpi_comparison_df,
                    use_container_width=True,
                    hide_index=True,
                )

            # ==================================================
            # SECTION 3C - QUARANTINE & CLEAN DATA EXPORT
            # ==================================================

            st.divider()
            st.header("3C. Quarantine & Clean Data Export")

            q_col1, q_col2 = st.columns(2)
            with q_col1:
                st.subheader(f"🚫 Quarantined Rows ({len(quarantine_df)})")
                if not quarantine_df.empty:
                    st.dataframe(quarantine_df, use_container_width=True, hide_index=True)
                    st.download_button(
                        label="Download Quarantined CSV",
                        data=quarantine_df.to_csv(index=False).encode("utf-8-sig"),
                        file_name="quarantined_rows.csv",
                        mime="text/csv",
                    )
                else:
                    st.success("No rows quarantined.")

            with q_col2:
                st.subheader(f"✅ Clean Rows Ready for Import ({len(clean_passed_df)})")
                st.dataframe(clean_passed_df.head(20), use_container_width=True, hide_index=True)
                st.download_button(
                    label="Download Clean CSV",
                    data=clean_passed_df.to_csv(index=False).encode("utf-8-sig"),
                    file_name="clean_for_import.csv",
                    mime="text/csv",
                )                


            # ==================================================
            # SECTION 4 - MACHINE LEARNING
            # ==================================================

            st.divider()

            st.header("4. Machine Learning - Anomaly Detection")

            st.write(
                "Isolation Forest identifies unusual numerical "
                "patterns in the uploaded dataset."
            )


            # ----------------------------------------------
            # ML METRICS
            # ----------------------------------------------

            total_rows = len(ml_results)

            anomaly_percentage = (
                ml_anomaly_count / total_rows * 100
                if total_rows > 0 else 0
            )

            ml_col1, ml_col2, ml_col3 = st.columns(3)

            ml_col1.metric(
                "Total Rows",
                total_rows,
            )

            ml_col2.metric(
                "Detected Anomalies",
                ml_anomaly_count,
            )

            ml_col3.metric(
                "Anomaly Rate",
                f"{anomaly_percentage:.1f}%",
            )


            # ----------------------------------------------
            # ANOMALY VISUALIZATION
            # ----------------------------------------------

            st.subheader("Anomaly Visualization")

            try:

                # Reload the model to support Streamlit reruns
                model_bundle = load_anomaly_model()

                plot_df = create_anomaly_visualization(
                    ml_results,
                    new_df,
                    model_bundle,
                )

                st.scatter_chart(
                    plot_df,
                    x="Component 1",
                    y="Component 2",
                    color="Prediction",
                    use_container_width=True,
                )

                st.caption(
                    "PCA projects numerical features into two "
                    "dimensions for visualization. The colors "
                    "represent the ML predictions."
                )

            except Exception as error:

                st.warning(
                    f"Could not generate anomaly visualization: {error}"
                )


            # ----------------------------------------------
            # ROW-LEVEL RESULTS
            # ----------------------------------------------

            st.subheader("Row-Level Anomaly Results")

            ml_display = ml_results.drop(
                columns=["Prediction Code"],
                errors="ignore",
            )

            st.dataframe(
                ml_display,
                use_container_width=True,
                hide_index=True,
            )


            # ----------------------------------------------
            # SUSPICIOUS RECORDS
            # ----------------------------------------------

            st.subheader("Suspicious Records")

            anomalies_df = ml_results[
                ml_results["Prediction"] == "Anomaly"
            ].copy()

            if not anomalies_df.empty:

                st.warning(
                    f"{len(anomalies_df)} potentially anomalous "
                    "records were detected."
                )

                st.dataframe(
                    anomalies_df.drop(
                        columns=["Prediction Code"],
                        errors="ignore",
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

            else:

                st.success(
                    "No anomalies were detected by the ML model."
                )


    except Exception as error:

        st.error(
            f"Could not process the uploaded CSV: {error}"
        )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "Data Quality Firewall | Data Validation & ML Anomaly Detection"
)
