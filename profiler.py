
import json
from pathlib import Path

import pandas as pd


PROFILE_PATH = Path("profiles/profile.json")


def build_profile(df):
    column_profiles = {}

    for column in df.columns:
        series = df[column]

        column_info = {
            "type": str(series.dtype),
            "missing_percent": round(
                float(series.isna().mean() * 100), 2
            ),
        }

        if pd.api.types.is_numeric_dtype(series):
            values = series.dropna()

            if not values.empty:
                q1 = float(values.quantile(0.25))
                q3 = float(values.quantile(0.75))
                iqr = q3 - q1

                column_info["numeric"] = {
                    "lower_bound": q1 - 1.5 * iqr,
                    "upper_bound": q3 + 1.5 * iqr,
                }

        else:
            unique_values = (
                series.dropna().astype(str).unique()
            )

            if len(unique_values) <= 50:
                column_info["allowed_values"] = (
                    unique_values.tolist()
                )

        column_profiles[column] = column_info

    return {
        "row_count": len(df),
        "columns": df.columns.tolist(),
        "duplicate_rows": int(df.duplicated().sum()),
        "column_profiles": column_profiles,
    }


def save_profile(profile):
    PROFILE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with PROFILE_PATH.open("w", encoding="utf-8") as file:
        json.dump(
            profile,
            file,
            ensure_ascii=False,
            indent=2,
        )
