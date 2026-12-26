"""Stage 4 unit tests: CSV persistence and run_id integrity."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from drainage.simulator import generate_dataset
from drainage.data_collection import load_runs_csv, save_runs_csv


def test_save_and_load_runs(tmp_path):
    rows = generate_dataset(n_runs_per_class=2, seed=11)
    csv_path = tmp_path / "runs.csv"
    save_runs_csv(rows, csv_path)
    loaded = load_runs_csv(csv_path)
    assert len(loaded) == len(rows)
    assert loaded[0]["run_id"] == rows[0]["run_id"]
    assert isinstance(loaded[0]["q_in_lpm"], float)
