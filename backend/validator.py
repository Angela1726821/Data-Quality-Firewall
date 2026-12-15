#validator.py
import json
from pathlib import Path

import pandas as pd


PROFILE_PATH = Path("profiles/profile.json")


def load_profile():
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(
            "No reference profile found. "
            "Upload a clean CSV file and create a profile first."
        )

    with PROFILE_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def format_rows(indexes):
    # The CSV header is row 1, so the first data row is row 2.
    return ", ".join(
        str(int(index) + 2) for index in indexes
    )


def validate_data(df, profile):
    findings = []

    expected_columns = set(profile["columns"])
    actual_columns = set(df.columns)

    missing_columns = sorted(
        expected_columns - actual_columns
    )

    extra_columns = sorted(
        actual_columns - expected_columns
    )

    # Check missing columns
    if missing_columns:
        findings.append({
            "Severity": "High",
            "Problem": "Missing Columns",
            "Column": ", ".join(missing_columns),
            "Rows": "—",
            "Details": (
                "These columns existed in the reference dataset."
            ),
        })

    # Check unexpected columns
    if extra_columns:
        findings.append({
            "Severity": "Medium",
            "Problem": "Unexpected Columns",
            "Column": ", ".join(extra_columns),
            "Rows": "—",
            "Details": (
                "These columns were not present in the reference dataset."
            ),
        })

    # Validate individual columns
    for column, column_info in profile["column_profiles"].items():

        if column not in df.columns:
            continue

        series = df[column]

        # Check missing values (baseline scaled to the size of the new file)
        missing_mask = series.isna()
        missing_count = int(missing_mask.sum())

        baseline_missing = round(
            len(df)
            * column_info["missing_percent"]
            / 100
        )

        if missing_count > baseline_missing:
            findings.append({
                "Severity": "Medium",
                "Problem": "Missing Values",
                "Column": column,
                "Rows": format_rows(
                    series.index[missing_mask]
                ),
                "Details": (
                    f"{missing_count} missing values detected; "
                    f"the reference rate allows about "
                    f"{baseline_missing}."
                ),
            })

        # Check data type changes
        expected_type = column_info["type"]

        expected_numeric = expected_type.startswith(
            ("int", "float")
        )

        actual_numeric = pd.api.types.is_numeric_dtype(
            series
        )

        if expected_numeric and not actual_numeric:

            converted = pd.to_numeric(
                series,
                errors="coerce",
            )

            invalid_mask = (
                series.notna() & converted.isna()
            )

            findings.append({
                "Severity": "High",
                "Problem": "Data Type Change",
                "Column": column,
                "Rows": format_rows(
                    series.index[invalid_mask]
                ),
                "Details": (
                    f"Expected a numeric column ({expected_type}), "
                    f"but received {series.dtype}."
                ),
            })

            continue

        # Check unexpected categorical values
        if "allowed_values" in column_info:

            allowed = set(
                column_info["allowed_values"]
            )

            values_as_text = series.astype(str)

            unexpected_mask = (
                series.notna()
                & ~values_as_text.isin(allowed)
            )

            unexpected = series[unexpected_mask]

            if not unexpected.empty:

                examples = ", ".join(
                    unexpected.astype(str)
                    .unique()
                    .tolist()[:5]
                )

                findings.append({
                    "Severity": "Medium",
                    "Problem": "Unexpected Values",
                    "Column": column,
                    "Rows": format_rows(
                        series.index[unexpected_mask]
                    ),
                    "Details": (
                        f"{len(unexpected)} unexpected values. "
                        f"Examples: {examples}."
                    ),
                })

        # Check numeric outliers
        if expected_numeric and "numeric" in column_info:

            values = pd.to_numeric(
                series,
                errors="coerce",
            )

            bounds = column_info["numeric"]

            outlier_mask = (
                values.notna()
                & (
                    (values < bounds["lower_bound"])
                    | (values > bounds["upper_bound"])
                )
            )

            outliers = values[outlier_mask]

            if not outliers.empty:

                findings.append({
                    "Severity": "Medium",
                    "Problem": "Numeric Outliers",
                    "Column": column,
                    "Rows": format_rows(
                        series.index[outlier_mask]
                    ),
                    "Details": (
                        f"{len(outliers)} values are outside "
                        f"the expected range "
                        f"{bounds['lower_bound']:.2f} – "
                        f"{bounds['upper_bound']:.2f}."
                    ),
                })

    # Check duplicate rows (baseline scaled to the size of the new file)
    duplicate_mask = df.duplicated(keep="first")

    duplicate_count = int(duplicate_mask.sum())

    baseline_duplicates = round(
        len(df)
        * profile["duplicate_rows"]
        / max(profile["row_count"], 1)
    )

    if duplicate_count > baseline_duplicates:

        findings.append({
            "Severity": "Medium",
            "Problem": "Duplicate Rows",
            "Column": "—",
            "Rows": format_rows(
                df.index[duplicate_mask]
            ),
            "Details": (
                f"{duplicate_count} duplicate rows detected; "
                f"the reference rate allows about "
                f"{baseline_duplicates}."
            ),
        })

    return findings