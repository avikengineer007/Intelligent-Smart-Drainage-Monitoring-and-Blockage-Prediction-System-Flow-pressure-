"""Stage 4: Rig & simulated data collection, CSV persistence, and run-split utilities."""

from __future__ import annotations

import csv
from pathlib import Path
from drainage.simulator import generate_dataset


def save_runs_csv(rows: list[dict], path: str | Path) -> Path:
    """Save recorded or simulated frames to CSV."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise ValueError("No rows to save")
    fieldnames = list(rows[0].keys())
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return out


def load_runs_csv(path: str | Path) -> list[dict]:
    """Load frames from CSV and cast numeric fields."""
    p = Path(path)
    rows: list[dict] = []
    numeric_cols = {
        "timestamp_s",
        "q_in_lpm",
        "q_out_lpm",
        "p1_kpa",
        "p2_kpa",
        "level_mm",
        "acoustic_rms",
        "acoustic_centroid_hz",
        "acoustic_hl_ratio",
        "acoustic_entropy",
        "blockage_pos",
    }
    with p.open("r", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for k in numeric_cols:
                if k in r and r[k] != "":
                    r[k] = float(r[k])
            rows.append(r)
    return rows


if __name__ == "__main__":
    sim_rows = generate_dataset(n_runs_per_class=6, seed=42)
    out_path = save_runs_csv(sim_rows, "data/simulated_runs.csv")
    print(f"Saved {len(sim_rows)} simulated frames across {len({r['run_id'] for r in sim_rows})} runs to {out_path}")
