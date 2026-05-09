"""
pass_predictor.py
Logistic Regression classifier that predicts pass/fail for the technical round
based on features: similarity score, keyword ratio, response time, answer length.

On first use, trains on synthetic bootstrap data.
In production, retrain with real labelled data via retrain().
"""
from __future__ import annotations

import os
import pickle
import numpy as np

MODEL_PATH = os.path.join(os.path.dirname(__file__), "pass_predictor.pkl")


# ── Synthetic bootstrap data ──────────────────────────────────────────────────

def _generate_bootstrap_data():
    """Generate synthetic training samples."""
    rng = np.random.default_rng(42)
    n = 500

    # Features: [avg_similarity, avg_keyword, norm_time, norm_length]
    X = rng.uniform(0, 1, (n, 4))

    # Label: pass if weighted combo >= 0.55
    scores = X[:, 0] * 0.5 + X[:, 1] * 0.3 + (1 - X[:, 2]) * 0.1 + X[:, 3] * 0.1
    y = (scores >= 0.55).astype(int)
    return X, y


def _train() -> object:
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline

    X, y = _generate_bootstrap_data()
    model = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=500, random_state=42)),
    ])
    model.fit(X, y)
    return model


def _load_or_train():
    if os.path.exists(MODEL_PATH):
        with open(MODEL_PATH, "rb") as f:
            return pickle.load(f)
    model = _train()
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
    return model


_clf = None


def _get_clf():
    global _clf
    if _clf is None:
        _clf = _load_or_train()
    return _clf


# ── Public API ────────────────────────────────────────────────────────────────

def predict_pass(
    avg_similarity: float,
    avg_keyword: float,
    avg_response_time_s: float,
    avg_answer_length: float,
    max_time: float = 300.0,
    max_length: float = 500.0,
) -> dict:
    """
    Predict whether the candidate passes the technical round.

    Parameters normalised to [0, 1].
    Returns: {predicted_pass: bool, confidence: float}
    """
    clf = _get_clf()
    norm_time = min(avg_response_time_s / max_time, 1.0)
    norm_length = min(avg_answer_length / max_length, 1.0)

    features = np.array([[avg_similarity, avg_keyword, norm_time, norm_length]])
    pred = clf.predict(features)[0]
    proba = clf.predict_proba(features)[0]

    return {
        "predicted_pass": bool(pred),
        "confidence": round(float(max(proba)), 4),
        "pass_probability": round(float(proba[1]), 4),
    }


def retrain(X: np.ndarray, y: np.ndarray):
    """
    Retrain with real labelled data.
    X: shape (n_samples, 4) — [similarity, keyword, norm_time, norm_length]
    y: shape (n_samples,)  — 0=fail, 1=pass
    """
    global _clf
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline

    model = Pipeline([
        ("scaler", StandardScaler()),
        ("clf", LogisticRegression(max_iter=500, random_state=42)),
    ])
    model.fit(X, y)
    _clf = model
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(model, f)
    return model
