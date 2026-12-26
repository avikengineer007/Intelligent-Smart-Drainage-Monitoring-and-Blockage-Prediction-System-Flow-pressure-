"""Physics-informed benchtop hydraulic and acoustic simulator."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import numpy as np

ScenarioType = Literal[
    "clear",
    "partial_blockage",
    "severe_blockage",
    "leak",
    "sensor_fault",
]


@dataclass
class SimConfig:
    pipe_diameter_mm: float = 50.0
    pipe_length_m: float = 1.5
    sample_rate_hz: float = 10.0
    duration_s: float = 60.0
    base_flow_lpm: float = 10.0
    noise_level: float = 0.05
    seed: int = 42


def simulate_run(
    run_id: str,
    scenario: ScenarioType,
    config: SimConfig | None = None,
    blockage_pos: float = 0.5,
    gradual: bool = True,
) -> list[dict]:
    """Simulate a single time-synchronized benchtop run.

    Args:
        run_id: Unique identifier for the run (used for leakage-free splitting).
        scenario: Hydraulic/fault scenario to simulate.
        config: Simulation parameters.
        blockage_pos: Normalized position in [0, 1] between P1 and P2.
        gradual: Whether blockage builds gradually over the run.
    """
    cfg = config or SimConfig()
    rng = np.random.default_rng(cfg.seed)
    n_steps = int(cfg.duration_s * cfg.sample_rate_hz)
    dt = 1.0 / cfg.sample_rate_hz

    rows: list[dict] = []
    level_mm = 0.0 if cfg.base_flow_lpm <= 0.1 else 18.0

    for i in range(n_steps):
        t = i * dt
        frac = i / max(1, n_steps - 1)

        # Base inlet flow with mild pump ripple (0 when pump is off)
        if cfg.base_flow_lpm <= 0.05:
            q_in = 0.0
        else:
            q_in = max(0.0, cfg.base_flow_lpm + 0.15 * np.sin(2 * np.pi * 0.2 * t) + rng.normal(0, 0.1))

        # Obstruction severity in [0, 1]
        if scenario == "partial_blockage":
            sev = 0.45 * frac if gradual else 0.45
        elif scenario == "severe_blockage":
            sev = 0.85 * frac if gradual else 0.85
        else:
            sev = 0.0

        # Outlet flow & leak
        if scenario == "leak":
            leak_lpm = 0.28 * q_in
            q_out = max(0.0, q_in - leak_lpm + rng.normal(0, 0.1))
        else:
            q_out = max(0.0, q_in * (1.0 - 0.35 * sev) + rng.normal(0, 0.1))

        # Level dynamics (mm)
        if q_in <= 0.2:
            target_level = 0.0
        elif scenario == "leak":
            target_level = 14.0
        else:
            target_level = 18.0 + 42.0 * (sev ** 1.3)
        level_mm += (target_level - level_mm) * 0.12 + rng.normal(0, 0.25)
        level_mm = float(np.clip(level_mm, 0.0, cfg.pipe_diameter_mm * 1.4))

        # Regime classification
        if level_mm < 2.0 and q_in < 0.3:
            regime = "empty"
        elif level_mm < cfg.pipe_diameter_mm:
            regime = "partly_filled"
        else:
            regime = "full"

        # Pressure (kPa): weak in gravity flow until surcharged
        if regime == "empty":
            p1_kpa, p2_kpa = 0.0, 0.0
        elif regime == "partly_filled":
            p1_kpa = max(0.0, 0.08 * (level_mm / cfg.pipe_diameter_mm) + rng.normal(0, 0.03))
            p2_kpa = max(0.0, 0.05 * (level_mm / cfg.pipe_diameter_mm) + rng.normal(0, 0.03))
        else:
            dp = 1.2 + 8.5 * (sev ** 2) * ((q_in / 10.0) ** 2)
            p1_kpa = max(0.0, 0.8 + dp * (1.0 - 0.2 * blockage_pos) + rng.normal(0, 0.05))
            p2_kpa = max(0.0, 0.8 + dp * 0.15 + rng.normal(0, 0.05))

        # Acoustic spectral features
        bg = cfg.noise_level * (1.0 + 0.3 * rng.random())
        turb = sev * (q_in / 10.0)
        leak_hiss = 0.6 if scenario == "leak" else 0.0
        acoustic_rms = float(max(0.01, 0.05 + 0.25 * turb + 0.2 * leak_hiss + bg + rng.normal(0, 0.01)))
        acoustic_centroid_hz = float(np.clip(450.0 + 900.0 * turb + 1600.0 * leak_hiss + rng.normal(0, 35.0), 100.0, 4000.0))
        acoustic_hl_ratio = float(np.clip(0.2 + 1.4 * turb + 2.2 * leak_hiss + rng.normal(0, 0.05), 0.05, 5.0))
        acoustic_entropy = float(np.clip(0.45 + 0.35 * turb + 0.4 * leak_hiss + rng.normal(0, 0.02), 0.1, 1.0))

        # Label assignment (early partial vs severe)
        label = scenario
        if scenario == "partial_blockage" and gradual and frac < 0.15:
            label = "clear"
        elif scenario == "severe_blockage" and gradual:
            if frac < 0.15:
                label = "clear"
            elif frac < 0.55:
                label = "partial_blockage"

        # Inject sensor fault if requested
        if scenario == "sensor_fault" and frac > 0.25:
            q_out = 0.0  # stuck/flatline outlet flow
            p1_kpa = 35.0  # rail saturation
            label = "sensor_fault"

        rows.append(
            {
                "run_id": run_id,
                "timestamp_s": round(t, 3),
                "q_in_lpm": round(float(q_in), 4),
                "q_out_lpm": round(float(q_out), 4),
                "p1_kpa": round(float(p1_kpa), 4),
                "p2_kpa": round(float(p2_kpa), 4),
                "level_mm": round(float(level_mm), 4),
                "acoustic_rms": round(acoustic_rms, 4),
                "acoustic_centroid_hz": round(acoustic_centroid_hz, 2),
                "acoustic_hl_ratio": round(acoustic_hl_ratio, 4),
                "acoustic_entropy": round(acoustic_entropy, 4),
                "regime": regime,
                "blockage_pos": blockage_pos if "blockage" in scenario else -1.0,
                "label": label,
            }
        )
    return rows


def generate_dataset(n_runs_per_class: int = 4, seed: int = 42) -> list[dict]:
    """Generate a multi-run simulated dataset with varied flow, position, and noise."""
    rng = np.random.default_rng(seed)
    scenarios: list[ScenarioType] = [
        "clear",
        "partial_blockage",
        "severe_blockage",
        "leak",
        "sensor_fault",
    ]
    all_rows: list[dict] = []
    for sc in scenarios:
        for k in range(n_runs_per_class):
            cfg = SimConfig(
                base_flow_lpm=float(rng.uniform(6.0, 15.0)),
                noise_level=float(rng.uniform(0.02, 0.12)),
                duration_s=30.0,
                seed=int(rng.integers(0, 100_000)),
            )
            pos = float(rng.uniform(0.15, 0.85))
            run_id = f"sim_{sc}_{k:02d}"
            all_rows.extend(simulate_run(run_id, sc, cfg, blockage_pos=pos, gradual=True))
    return all_rows
