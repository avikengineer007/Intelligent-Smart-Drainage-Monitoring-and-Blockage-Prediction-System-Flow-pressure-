"""Stage 3: Sensor calibration and ESP32 JSON telemetry parsing."""

from __future__ import annotations

from dataclasses import dataclass
import json


@dataclass
class CalibrationProfile:
    flow_in_scale: float = 1.0
    flow_out_scale: float = 1.0
    p1_offset_kpa: float = 0.0
    p2_offset_kpa: float = 0.0
    level_offset_mm: float = 0.0


def apply_calibration(raw: dict, cal: CalibrationProfile) -> dict:
    """Apply zero-point offsets and scale factors to a raw sensor frame."""
    return {
        "timestamp_s": round(raw["t_us"] / 1e6, 3),
        "q_in_lpm": max(0.0, raw["q_in"] * cal.flow_in_scale),
        "q_out_lpm": max(0.0, raw["q_out"] * cal.flow_out_scale),
        "p1_kpa": max(0.0, raw["p1"] - cal.p1_offset_kpa),
        "p2_kpa": max(0.0, raw["p2"] - cal.p2_offset_kpa),
        "level_mm": max(0.0, raw["lvl"] - cal.level_offset_mm),
        "acoustic_rms": float(raw["ac_rms"]),
        "hw_fault": bool(raw.get("fault", False)),
    }


def parse_telemetry_line(line: str, cal: CalibrationProfile | None = None) -> dict:
    """Parse one JSON line from ESP32 serial and apply calibration."""
    raw = json.loads(line.strip())
    return apply_calibration(raw, cal or CalibrationProfile())
