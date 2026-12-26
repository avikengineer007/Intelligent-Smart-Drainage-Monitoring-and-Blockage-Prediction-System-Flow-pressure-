"""Stage 6 unit tests: evaluation pipeline and report generation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from drainage.evaluate import run_evaluation


def test_evaluation_generates_report(tmp_path):
    out = run_evaluation("data/simulated_runs.csv", tmp_path / "eval.md")
    text = out.read_text(encoding="utf-8")
    assert "Model Comparison (Full Fusion)" in text
    assert "Single-Sensor vs. Full Fusion Ablation" in text
    assert "Benchtop Rig Evaluation Results" in text
