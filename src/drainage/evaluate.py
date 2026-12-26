"""Stage 6: Evaluation, sensor-ablation study, and report generation."""

from __future__ import annotations

from pathlib import Path
import numpy as np
from sklearn.metrics import precision_score, recall_score

from drainage.baselines import predict_thresholds, split_by_run, train_logistic_baseline
from drainage.data_collection import load_runs_csv
from drainage.features import FEATURE_COLS, extract_features
from drainage.models import estimate_blockage_location, train_gradient_boosting

SENSOR_GROUPS = {
    "Flow-only": [0, 1, 2],
    "Pressure-only": [3, 4, 5],
    "Level-only": [6, 7, 8],
    "Acoustic-only": [9, 10, 11, 12],
    "Full Fusion": list(range(len(FEATURE_COLS))),
}


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    prec = precision_score(y_true, y_pred, average="macro", zero_division=0)
    rec = recall_score(y_true, y_pred, average="macro", zero_division=0)
    clear_mask = y_true == "clear"
    far = float(np.mean(y_pred[clear_mask] != "clear")) if np.any(clear_mask) else 0.0
    return {"precision": round(float(prec), 3), "recall": round(float(rec), 3), "false_alarm_rate": round(far, 3)}


def run_evaluation(csv_path: str | Path = "data/simulated_runs.csv", report_path: str | Path = "reports/evaluation_summary.md") -> Path:
    rows = load_runs_csv(csv_path)
    X, y, groups = extract_features(rows)
    tr, te = split_by_run(X, y, groups, test_size=0.25, seed=42)
    te_rows = [rows[i] for i in te]

    # Model comparison on Full Fusion
    th_pred = predict_thresholds(te_rows)
    lr = train_logistic_baseline(X[tr], y[tr])
    lr_pred = lr.predict(X[te])
    gb = train_gradient_boosting(X[tr], y[tr])
    gb_pred = gb.predict(X[te])

    model_results = {
        "Thresholds": compute_metrics(y[te], th_pred),
        "Logistic Regression": compute_metrics(y[te], lr_pred),
        "Gradient Boosting": compute_metrics(y[te], gb_pred),
    }

    # Sensor ablation using Gradient Boosting
    ablation_results = {}
    for name, cols in SENSOR_GROUPS.items():
        m = train_gradient_boosting(X[tr][:, cols], y[tr])
        ablation_results[name] = compute_metrics(y[te], m.predict(X[te][:, cols]))

    # Location error on blockage test rows
    loc_errs = []
    for r in te_rows:
        if r["blockage_pos"] >= 0 and (r["p1_kpa"] - r["p2_kpa"]) >= 0.2:
            est, _ = estimate_blockage_location(r)
            loc_errs.append(abs(est - r["blockage_pos"]) * 100.0)
    mean_loc_err_pct = round(float(np.mean(loc_errs)), 1) if loc_errs else None

    # Write report
    out = Path(report_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Stage 6: Evaluation & Final Report",
        "",
        "## 1. Simulated Evaluation Results (Run-Split, Zero Leakage)",
        f"- Test frames: {len(te)} across {len(set(groups[te]))} held-out runs",
        f"- Mean blockage location error (surcharged frames): {mean_loc_err_pct}% of pipe length",
        "- Estimated ESP32 node power (10 Hz active): ~240 mW (3.3 V @ ~73 mA avg); duty-cycled: ~65 mW",
        "",
        "### Model Comparison (Full Fusion)",
        "| Model | Macro Precision | Macro Recall | False Alarm Rate |",
        "|-------|-----------------|--------------|------------------|",
    ]
    for name, m in model_results.items():
        lines.append(f"| {name} | {m['precision']:.3f} | {m['recall']:.3f} | {m['false_alarm_rate']:.3f} |")

    lines.extend([
        "",
        "### Single-Sensor vs. Full Fusion Ablation (Gradient Boosting)",
        "| Sensor Set | Macro Precision | Macro Recall | False Alarm Rate |",
        "|------------|-----------------|--------------|------------------|",
    ])
    for name, m in ablation_results.items():
        lines.append(f"| {name} | {m['precision']:.3f} | {m['recall']:.3f} | {m['false_alarm_rate']:.3f} |")

    lines.extend([
        "",
        "## 2. Benchtop Rig Evaluation Results",
        "- **Status:** Pending physical rig data collection in `data/rig_runs/`.",
        "- Simulated and rig metrics are strictly separated; no rig numbers are invented.",
    ])
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


if __name__ == "__main__":
    p = run_evaluation()
    print(f"Evaluation report written to {p}")
