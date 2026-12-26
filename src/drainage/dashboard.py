"""Stage 6: Replay dashboard CLI for simulated or benchtop rig runs."""

from __future__ import annotations

from drainage.data_collection import load_runs_csv
from drainage.features import extract_features
from drainage.baselines import split_by_run
from drainage.models import generate_alert, train_gradient_boosting


def run_dashboard_demo(csv_path: str = "data/simulated_runs.csv", max_rows: int = 8) -> None:
    rows = load_runs_csv(csv_path)
    X, y, groups = extract_features(rows)
    tr, te = split_by_run(X, y, groups, test_size=0.25, seed=42)
    gb = train_gradient_boosting(X[tr], y[tr])

    print("=== SMART DRAINAGE DASHBOARD (REPLAY DEMO) ===")
    step = max(1, len(te) // max_rows)
    for idx in te[::step][:max_rows]:
        r = rows[idx]
        probs = gb.predict_proba(X[idx : idx + 1])[0]
        pred = gb.classes_[probs.argmax()]
        alert = generate_alert(pred, float(probs.max()), r, dh_dt=float(X[idx, 7]))
        print(
            f"[{r['run_id']} t={r['timestamp_s']:4.1f}s] regime={r['regime']:13s} "
            f"pred={alert['label']:16s} conf={alert['confidence']:.2f} "
            f"ttcl={alert['ttcl_s']}s | {alert['reasons'][0]}"
        )


if __name__ == "__main__":
    run_dashboard_demo()
