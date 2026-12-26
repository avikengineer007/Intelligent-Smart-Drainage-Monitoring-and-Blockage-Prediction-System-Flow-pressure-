"""Stage 3 unit tests: calibration and ESP32 telemetry parsing."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from drainage.calibration import CalibrationProfile, parse_telemetry_line


def test_parse_and_calibrate():
    line = '{"t_us":1500000,"q_in":10.0,"q_out":9.5,"p1":1.2,"p2":0.8,"lvl":22.5,"ac_rms":0.12,"fault":false}'
    cal = CalibrationProfile(flow_in_scale=1.05, p1_offset_kpa=0.2, level_offset_mm=1.5)
    frame = parse_telemetry_line(line, cal)
    assert frame["timestamp_s"] == 1.5
    assert abs(frame["q_in_lpm"] - 10.5) < 1e-6
    assert abs(frame["p1_kpa"] - 1.0) < 1e-6
    assert abs(frame["level_mm"] - 21.0) < 1e-6
    assert frame["hw_fault"] is False
