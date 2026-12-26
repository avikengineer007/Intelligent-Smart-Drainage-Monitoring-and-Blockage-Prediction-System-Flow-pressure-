"""Stage 5 unit tests: Gradient Boosting, localization, TTCL, and explainable alerts."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from drainage.simulator import generate_dataset
from drainage.features import extract_features
from drainage.baselines import split_by_run
from drainage.models import generate_alert, train_gradient_boosting


def test_gradient_boosting_and_alert():
    rows = generate_dataset(n_runs_per_class=4, seed=42)
    X, y, groups = extract_features(rows)
    tr, te = split_by_run(X, y, groups, test_size=0.25, seed=42)

    gb = train_gradient_boosting(X[tr], y[tr])
    acc = gb.score(X[te], y[te])
    assert acc > 0.70

    sample_row = rows[te[-1]]
    probs = gb.predict_proba(X[te[-1:]])[0]
    pred = gb.classes_[probs.argmax()]
    alert = generate_alert(pred, float(probs.max()), sample_row, dh_dt=0.5)
    assert "label" in alert and "reasons" in alert and len(alert["reasons"]) >= 1
