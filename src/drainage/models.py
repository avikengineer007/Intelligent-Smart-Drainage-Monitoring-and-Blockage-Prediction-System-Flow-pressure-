"""Stage 5: Gradient Boosting model, localization, TTCL, and explainable alerts."""

from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from drainage.features import check_sensor_fault


def train_gradient_boosting(X_train: np.ndarray, y_train: np.ndarray) -> HistGradientBoostingClassifier:
    """Train a HistGradientBoostingClassifier on extracted features."""
    clf = HistGradientBoostingClassifier(
        max_iter=120,
        max_depth=6,
        learning_rate=0.08,
        random_state=42,
    )
    clf.fit(X_train, y_train)
    return clf


def estimate_blockage_location(row: dict) -> tuple[float, float]:
    """Estimate normalized blockage position in [0, 1] and +/- uncertainty."""
    dp = max(0.0, row["p1_kpa"] - row["p2_kpa"])
    if dp < 0.2:
        return 0.5, 0.35  # high uncertainty in gravity flow
    ratio = np.clip(row["p2_kpa"] / (row["p1_kpa"] + 1e-6), 0.0, 1.0)
    pos = float(np.clip(1.0 - ratio, 0.1, 0.9))
    return round(pos, 3), 0.15


def estimate_ttcl(level_mm: float, dh_dt: float, critical_mm: float = 45.0) -> tuple[float | None, float | None]:
    """Estimate time-to-critical-level (s) and +/- uncertainty (s)."""
    if level_mm >= critical_mm:
        return 0.0, 0.0
    if dh_dt <= 0.05:
        return None, None
    ttcl = (critical_mm - level_mm) / dh_dt
    unc = 0.25 * ttcl
    return round(float(ttcl), 1), round(float(unc), 1)


def generate_alert(
    pred_label: str,
    proba: float,
    row: dict,
    dh_dt: float,
) -> dict:
    """Build an explainable alert with uncertainty, localization, and TTCL."""
    is_fault, fault_reason = check_sensor_fault(row)
    if is_fault:
        pred_label = "sensor_fault"
        proba = 1.0

    reasons: list[str] = []
    if is_fault:
        reasons.append(f"Pre-ML fault check: {fault_reason}")
    if row["level_mm"] >= 26.0:
        reasons.append(f"Water level elevated ({row['level_mm']:.1f} mm)")
    if dh_dt > 0.2:
        reasons.append(f"Level rising at {dh_dt:.2f} mm/s")
    if (row["q_in_lpm"] - row["q_out_lpm"]) > 1.5:
        reasons.append(f"Flow deficit dQ={row['q_in_lpm'] - row['q_out_lpm']:.2f} L/min")
    if (row["p1_kpa"] - row["p2_kpa"]) > 1.0:
        reasons.append(f"Pressure drop dP={row['p1_kpa'] - row['p2_kpa']:.2f} kPa")
    if row["acoustic_hl_ratio"] > 0.8:
        reasons.append(f"High-freq acoustic ratio={row['acoustic_hl_ratio']:.2f}")
    if not reasons:
        reasons.append("Nominal hydraulic and acoustic baseline")

    loc, loc_unc = estimate_blockage_location(row) if "blockage" in pred_label else (None, None)
    ttcl, ttcl_unc = estimate_ttcl(row["level_mm"], dh_dt) if "blockage" in pred_label else (None, None)

    return {
        "label": pred_label,
        "confidence": round(float(proba), 3),
        "uncertainty": round(float(1.0 - proba), 3),
        "reasons": reasons[:3],
        "location_norm": loc,
        "location_unc": loc_unc,
        "ttcl_s": ttcl,
        "ttcl_unc_s": ttcl_unc,
    }
