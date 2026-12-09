import json
from pathlib import Path

import pandas as pd


PROFILE_PATH = Path("profiles/profile.json")


def load_profile():
    if not PROFILE_PATH.exists():
        raise FileNotFoundError(
            "Nu există profil salvat. Încarcă mai întâi fișierul curat."
        )

    with PROFILE_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def validate_data(df, profile):
    findings = []

    expected_columns = set(profile["columns"])
    actual_columns = set(df.columns)

    missing_columns = sorted(expected_columns - actual_columns)
    extra_columns = sorted(actual_columns - expected_columns)

    if missing_columns:
        findings.append({
            "Severitate": "Ridicată",
            "Problemă": "Lipsesc coloane",
            "Coloană": ", ".join(missing_columns),
            "Detalii": "Coloanele existau în fișierul curat.",
        })

    if extra_columns:
        findings.append({
            "Severitate": "Medie",
            "Problemă": "Coloane noi",
            "Coloană": ", ".join(extra_columns),
            "Detalii": "Aceste coloane nu existau în fișierul curat.",
        })

    for column, column_info in profile["column_profiles"].items():
        if column not in df.columns:
            continue

        series = df[column]
        missing_count = int(series.isna().sum())

        baseline_missing = round(
            profile["row_count"] * column_info["missing_percent"] / 100
        )

        if missing_count > baseline_missing:
            findings.append({
                "Severitate": "Medie",
                "Problemă": "Valori lipsă",
                "Coloană": column,
                "Detalii": f"{missing_count} valori lipsă; "
                           f"în fișierul curat erau {baseline_missing}.",
            })

        expected_type = column_info["type"]
        expected_numeric = expected_type.startswith(("int", "float"))
        actual_numeric = pd.api.types.is_numeric_dtype(series)

        if expected_numeric and not actual_numeric:
            findings.append({
                "Severitate": "Ridicată",
                "Problemă": "Tip de date schimbat",
                "Coloană": column,
                "Detalii": f"Era numerică ({expected_type}), dar acum "
                           f"este {series.dtype}.",
            })
            continue

        if "allowed_values" in column_info:
            allowed = set(column_info["allowed_values"])
            actual_values = series.dropna().astype(str)
            unexpected = actual_values[~actual_values.isin(allowed)]

            if not unexpected.empty:
                examples = ", ".join(
                    unexpected.unique().tolist()[:5]
                )
                findings.append({
                    "Severitate": "Medie",
                    "Problemă": "Valori neașteptate",
                    "Coloană": column,
                    "Detalii": f"{len(unexpected)} valori noi. Exemple: "
                               f"{examples}.",
                })

        if expected_numeric and "numeric" in column_info:
            values = pd.to_numeric(series, errors="coerce").dropna()
            bounds = column_info["numeric"]

            outliers = values[
                (values < bounds["lower_bound"])
                | (values > bounds["upper_bound"])
            ]

            if not outliers.empty:
                findings.append({
                    "Severitate": "Medie",
                    "Problemă": "Valori numerice extreme",
                    "Coloană": column,
                    "Detalii": f"{len(outliers)} valori în afara intervalului "
                               f"{bounds['lower_bound']:.2f} – "
                               f"{bounds['upper_bound']:.2f}.",
                })

    duplicate_count = int(df.duplicated().sum())
    baseline_duplicates = profile["duplicate_rows"]

    if duplicate_count > baseline_duplicates:
        findings.append({
            "Severitate": "Medie",
            "Problemă": "Rânduri duplicate",
            "Coloană": "—",
            "Detalii": f"{duplicate_count} duplicate; în fișierul curat "
                       f"erau {baseline_duplicates}.",
        })

    return findings