import json
from pathlib import Path

import pandas as pd


PROFILE_PATH = Path("profiles/profile.json")


def is_id_like(series, column):
    """Detecteaza coloane de tip ID dupa nume sau dupa structura valorilor."""
    name = str(column).lower()

    if name == "id" or name.endswith("_id") or name.startswith("id_"):
        return True

    non_null = series.dropna()

    return (
        pd.api.types.is_integer_dtype(series)
        and len(non_null) > 20
        and non_null.nunique() == len(non_null)
    )


def build_profile(df):
    column_profiles = {}

    for column in df.columns:
        series = df[column]
        non_null = series.dropna()

        column_info = {
            "type": str(series.dtype),
            "missing_percent": round(
                float(series.isna().mean() * 100), 2
            ),
        }

        if (
            pd.api.types.is_numeric_dtype(series)
            and not pd.api.types.is_bool_dtype(series)
        ):
            if is_id_like(series, column):
                column_info["role"] = "id"

            elif not non_null.empty:
                column_info["role"] = "numeric"

                q1 = float(non_null.quantile(0.25))
                q3 = float(non_null.quantile(0.75))
                iqr = q3 - q1

                if iqr == 0:
                    # Distributie aproape constanta: folosim min/max cu o marja,
                    # altfel orice valoare diferita ar fi outlier.
                    low = float(non_null.min())
                    high = float(non_null.max())
                    margin = 0.5 * (high - low)
                    lower, upper = low - margin, high + margin
                else:
                    lower = q1 - 1.5 * iqr
                    upper = q3 + 1.5 * iqr

                column_info["numeric"] = {
                    "lower_bound": lower,
                    "upper_bound": upper,
                }

        else:
            unique_values = non_null.astype(str).unique()
            ratio = len(unique_values) / max(len(non_null), 1)

            # Categoriala doar daca are putine valori unice SI acestea se repeta.
            if len(unique_values) <= 50 and ratio <= 0.5:
                column_info["role"] = "categorical"
                column_info["allowed_values"] = unique_values.tolist()
            else:
                column_info["role"] = "free_text"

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