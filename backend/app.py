
from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import json

from profiler import build_profile, save_profile
from validator import load_profile, validate_data
from ml_detector import (
    train_anomaly_model,
    load_anomaly_model,
    score_with_model
)
from impact_analyzer import (
    split_clean_and_quarantine,
    analyze_downstream_impact,
)

app = Flask(__name__)
CORS(app)

app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024


# =====================================
# HOME AND HEALTH CHECK
# =====================================

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "message": "Data Quality Firewall API is running!",
        "status": "success"
    })


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "application": "Data Quality Firewall"
    })


# =====================================
# REFERENCE DATASET UPLOAD
# =====================================

@app.route("/api/reference", methods=["POST"])
def upload_reference():

    if "file" not in request.files:
        return jsonify({
            "error": "No file was uploaded."
        }), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({
            "error": "No file was selected."
        }), 400

    if not file.filename.lower().endswith(".csv"):
        return jsonify({
            "error": "Please upload a CSV file."
        }), 400

    try:
        # Read reference CSV
        df = pd.read_csv(file)

        if df.empty:
            return jsonify({
                "error": "The CSV file is empty."
            }), 400

        # Create reference profile
        profile = build_profile(df)
        save_profile(profile)

        # Train Machine Learning model
        model_bundle = train_anomaly_model(df)

        return jsonify({
            "status": "success",
            "message": (
                "Reference dataset uploaded successfully. "
                "ML model trained."
            ),
            "rows": len(df),
            "columns": len(df.columns),
            "column_names": df.columns.tolist(),
            "features_used": model_bundle["feature_columns"],

            # Complete data profile
            "profile": profile

        }), 200

    except Exception as error:
        return jsonify({
            "error": str(error)
        }), 500


# =====================================
# DATASET VALIDATION
# =====================================

@app.route("/api/validate", methods=["POST"])
def validate_dataset():

    if "file" not in request.files:
        return jsonify({
            "error": "No file was uploaded."
        }), 400

    file = request.files["file"]

    if file.filename == "":
        return jsonify({
            "error": "No file was selected."
        }), 400

    if not file.filename.lower().endswith(".csv"):
        return jsonify({
            "error": "Please upload a CSV file."
        }), 400

    try:
        # Read uploaded CSV
        df = pd.read_csv(file)

        if df.empty:
            return jsonify({
                "error": "The CSV file is empty."
            }), 400

        # Load reference profile
        profile = load_profile()

        # Rule-based validation
        findings = validate_data(df, profile)

        # Load trained ML model
        model_bundle = load_anomaly_model()

        # Detect anomalies
        ml_results = score_with_model(df, model_bundle)

        # Count detected anomalies
        anomalies = ml_results[
            ml_results["Prediction"] == "Anomaly"
        ]

        # Split records into clean and quarantined datasets
        clean_df, quarantine_df = split_clean_and_quarantine(
            df,
            findings,
            ml_results
        )

        # Analyze downstream reporting impact
        impact_alerts, kpi_comparison_df = analyze_downstream_impact(
            df,
            clean_df,
            findings,
            profile
        )

        # Convert DataFrames to JSON-compatible records
        clean_records = json.loads(
            clean_df.to_json(orient="records")
        )

        quarantine_records = json.loads(
            quarantine_df.to_json(orient="records")
        )

        kpi_records = json.loads(
            kpi_comparison_df.to_json(orient="records")
        )

        # Convert ML results to JSON-compatible records
        ml_results_json = json.loads(
            ml_results.drop(
                columns=["Prediction Code"]
            ).to_json(orient="records")
        )

        return jsonify({
            "status": "success",
            "message": "Dataset validation completed successfully.",
            "rows": len(df),
            "columns": len(df.columns),
            "column_names": df.columns.tolist(),

            # Rule-based validation results
            "total_issues": len(findings),
            "findings": findings,

            # Machine Learning results
            "ml_anomalies": int(len(anomalies)),
            "ml_results": ml_results_json,

            # Quarantine results
            "clean_records": clean_records,
            "quarantined_records": quarantine_records,
            "clean_count": len(clean_df),
            "quarantined_count": len(quarantine_df),

            # Downstream impact
            "impact_alerts": impact_alerts,
            "kpi_comparison": kpi_records

        }), 200

    except FileNotFoundError as error:
        return jsonify({
            "error": str(error)
        }), 400

    except Exception as error:
        return jsonify({
            "error": str(error)
        }), 500


# =====================================
# RUN APPLICATION
# =====================================

if __name__ == "__main__":
    app.run(
        debug=True,
        port=5000
    )
