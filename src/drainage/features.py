"""Feature extraction and pre-ML sensor fault checks."""

from __future__ import annotations

import numpy as np

FEATURE_COLS = [
    "q_in_lpm",
    "q_out_lpm",
    "dq_lpm",
    "p1_kpa",
    "p2_kpa",
    "dp_kpa",
    "level_mm",
    "dh_dt",
    "fill_ratio",
    "acoustic_rms",
    "acoustic_centroid_hz",
    "acoustic_hl_ratio",
    "acoustic_entropy",
]


def check_sensor_fault(row: dict, max_pressure_kpa: float = 34.0) -> tuple[bool, str]:
    """Return (is_fault, reason) for obvious rail/plausibility faults."""
    if row["p1_kpa"] >= max_pressure_kpa or row["p2_kpa"] >= max_pressure_kpa:
        return True, "pressure_rail_saturation"
    if row["q_in_lpm"] > 2.0 and row["q_out_lpm"] == 0.0 and row["level_mm"] < 5.0:
        return True, "outlet_flow_dropout"
    if row["level_mm"] < 0.0 or row["q_in_lpm"] < 0.0:
        return True, "negative_physical_reading"
    return False, "ok"


def extract_features(rows: list[dict], pipe_diameter_mm: float = 50.0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Convert raw frame dicts into (X, y, groups) arrays."""
    X_list: list[list[float]] = []
    y_list: list[str] = []
    g_list: list[str] = []

    prev_level_by_run: dict[str, float] = {}
    prev_t_by_run: dict[str, float] = {}

    for r in rows:
        rid = r["run_id"]
        t = r["timestamp_s"]
        lvl = r["level_mm"]
        if rid in prev_level_by_run:
            dt = max(1e-3, t - prev_t_by_run[rid])
            dh_dt = (lvl - prev_level_by_run[rid]) / dt
        else:
            dh_dt = 0.0
        prev_level_by_run[rid] = lvl
        prev_t_by_run[rid] = t

        dq = r["q_in_lpm"] - r["q_out_lpm"]
        dp = r["p1_kpa"] - r["p2_kpa"]
        fill_ratio = lvl / pipe_diameter_mm

        X_list.append(
            [
                r["q_in_lpm"],
                r["q_out_lpm"],
                dq,
                r["p1_kpa"],
                r["p2_kpa"],
                dp,
                lvl,
                dh_dt,
                fill_ratio,
                r["acoustic_rms"],
                r["acoustic_centroid_hz"],
                r["acoustic_hl_ratio"],
                r["acoustic_entropy"],
            ]
        )
        y_list.append(r["label"])
        g_list.append(rid)

    return np.asarray(X_list, dtype=float), np.asarray(y_list), np.asarray(g_list)
