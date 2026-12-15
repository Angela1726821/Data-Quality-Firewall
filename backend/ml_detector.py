#ml_detector.py
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from profiler import is_id_like


MODEL_PATH = Path("profiles/anomaly_model.joblib")


def train_anomaly_model(clean_df, contamination=0.01):
    """Antreneaza modelul. Returneaza None daca nu exista coloane numerice."""

    feature_columns = [
        column
        for column in clean_df.select_dtypes(include="number").columns
        if not is_id_like(clean_df[column], column)
    ]

    if not feature_columns:
        # Stergem modelul vechi, ca sa nu ramana cel de la alt dataset.
        if MODEL_PATH.exists():
            MODEL_PATH.unlink()
        return None

    training_data = clean_df[feature_columns].apply(
        pd.to_numeric,
        errors="coerce",
    )

    medians = training_data.median().fillna(0)

    training_data = training_data.fillna(medians)

    scaler = StandardScaler()
    scaled_data = scaler.fit_transform(training_data)

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=42,
    )

    model.fit(scaled_data)

    model_bundle = {
        "model": model,
        "scaler": scaler,
        "feature_columns": feature_columns,
        "medians": medians.to_dict(),
        "contamination": contamination,
    }

    MODEL_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(model_bundle, MODEL_PATH)

    return model_bundle


def load_anomaly_model():
    """Returneaza modelul sau None daca nu exista (ML este optional)."""

    if not MODEL_PATH.exists():
        return None

    return joblib.load(MODEL_PATH)


def score_with_model(new_df, model_bundle):

    feature_columns = model_bundle["feature_columns"]
    medians = model_bundle["medians"]

    aligned_data = {}

    for column in feature_columns:

        if column in new_df.columns:

            aligned_data[column] = pd.to_numeric(
                new_df[column],
                errors="coerce",
            )

        else:

            aligned_data[column] = np.nan

    features = pd.DataFrame(
        aligned_data,
        index=new_df.index,
    )

    features = features.fillna(
        pd.Series(medians)
    )

    scaler = model_bundle["scaler"]

    scaled_features = scaler.transform(features)

    model = model_bundle["model"]

    predictions = model.predict(scaled_features)

    raw_scores = model.score_samples(scaled_features)

    # Convert scores into an easier-to-understand
    # relative anomaly indicator.
    min_score = raw_scores.min()
    max_score = raw_scores.max()

    if max_score == min_score:
        normalized_scores = np.zeros(len(raw_scores))
    else:
        normalized_scores = (
            (max_score - raw_scores)
            / (max_score - min_score)
        ) * 100

    results = pd.DataFrame({
        "Row": np.arange(2, len(new_df) + 2),
        "Prediction": [
            "Anomaly" if prediction == -1 else "Normal"
            for prediction in predictions
        ],
        "Raw Score": raw_scores.round(4),
        "Anomaly Score": normalized_scores.round(2),
    })

    results["Prediction Code"] = predictions

    return results


def create_anomaly_visualization(results, new_df, model_bundle):

    feature_columns = model_bundle["feature_columns"]
    medians = model_bundle["medians"]

    aligned_data = {}

    for column in feature_columns:
        if column in new_df.columns:
            aligned_data[column] = pd.to_numeric(
                new_df[column],
                errors="coerce",
            )
        else:
            aligned_data[column] = pd.Series(
                medians[column],
                index=new_df.index,
            )

    feature_data = pd.DataFrame(
        aligned_data,
        index=new_df.index,
    ).fillna(pd.Series(medians))

    scaled_data = model_bundle["scaler"].transform(
        feature_data
    )

    if scaled_data.shape[1] >= 2 and scaled_data.shape[0] >= 2:

        pca = PCA(n_components=2)
        coordinates = pca.fit_transform(scaled_data)

        plot_df = pd.DataFrame({
            "Component 1": coordinates[:, 0],
            "Component 2": coordinates[:, 1],
        })

    else:

        plot_df = pd.DataFrame({
            "Component 1": scaled_data[:, 0],
            "Component 2": np.zeros(len(scaled_data)),
        })

    plot_df["Prediction"] = results["Prediction"].values
    plot_df["Row"] = results["Row"].values

    return plot_df