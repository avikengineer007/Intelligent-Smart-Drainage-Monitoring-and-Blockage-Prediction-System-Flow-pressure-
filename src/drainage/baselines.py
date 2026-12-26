"""Stage 2 baselines: rule-based thresholds and Logistic Regression with run-based splits."""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

from drainage.features import check_sensor_fault


def split_by_run(
    X: np.ndarray, y: np.ndarray, groups: np.ndarray, test_size: float = 0.25, seed: int = 42
):
    """Split dataset strictly by run_id to prevent temporal leakage."""
    gss = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
    train_idx, test_idx = next(gss.split(X, y, groups))
    return train_idx, test_idx


def predict_thresholds(rows: list[dict]) -> np.ndarray:
    """Simple interpretable rule-based baseline."""
    preds: list[str] = []
    for r in rows:
        is_fault, _ = check_sensor_fault(r)
        if is_fault:
            preds.append("sensor_fault")
        elif r["level_mm"] >= 45.0 or (r["p1_kpa"] - r["p2_kpa"]) >= 2.0:
            preds.append("severe_blockage")
        elif (r["q_in_lpm"] - r["q_out_lpm"]) > 1.8 and r["level_mm"] < 20.0:
            preds.append("leak")
        elif r["level_mm"] >= 26.0:
            preds.append("partial_blockage")
        else:
            preds.append("clear")
    return np.asarray(preds)


def train_logistic_baseline(X_train: np.ndarray, y_train: np.ndarray):
    """Train a standardized multinomial Logistic Regression baseline."""
    clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42))
    clf.fit(X_train, y_train)
    return clf
