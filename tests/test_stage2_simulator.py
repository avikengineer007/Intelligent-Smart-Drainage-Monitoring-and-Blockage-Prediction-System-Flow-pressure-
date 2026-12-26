"""Stage 2 unit tests: simulator regimes, fault checks, and run-split integrity."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from drainage.simulator import SimConfig, generate_dataset, simulate_run
from drainage.features import check_sensor_fault, extract_features
from drainage.baselines import predict_thresholds, split_by_run, train_logistic_baseline


def test_hydraulic_regimes():
    empty_rows = simulate_run("r_empty", "clear", SimConfig(base_flow_lpm=0.0, duration_s=5.0))
    assert all(r["regime"] == "empty" for r in empty_rows)

    partial_rows = simulate_run("r_part", "clear", SimConfig(base_flow_lpm=10.0, duration_s=5.0))
    assert any(r["regime"] == "partly_filled" for r in partial_rows)
    assert max(r["p1_kpa"] for r in partial_rows) < 0.5  # weak pressure in gravity flow

    full_rows = simulate_run("r_full", "severe_blockage", SimConfig(base_flow_lpm=12.0, duration_s=20.0), gradual=False)
    assert any(r["regime"] == "full" for r in full_rows)
    assert max(r["p1_kpa"] - r["p2_kpa"] for r in full_rows) > 1.0


def test_fault_injection_and_check():
    fault_rows = simulate_run("r_fault", "sensor_fault", SimConfig(duration_s=10.0))
    flagged = [check_sensor_fault(r)[0] for r in fault_rows]
    assert any(flagged)


def test_run_split_no_leakage_and_baselines():
    rows = generate_dataset(n_runs_per_class=3, seed=7)
    X, y, groups = extract_features(rows)
    tr, te = split_by_run(X, y, groups, test_size=0.3, seed=7)
    assert set(groups[tr]).isdisjoint(set(groups[te]))

    th_preds = predict_thresholds([rows[i] for i in te])
    assert len(th_preds) == len(te)

    clf = train_logistic_baseline(X[tr], y[tr])
    acc = clf.score(X[te], y[te])
    assert acc > 0.65
