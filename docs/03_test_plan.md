# Stage 1: Verification & Test Plan

## 1. Stage-by-Stage Verification Gates

| Stage | Deliverable | Verification / Pass Criteria |
|-------|-------------|------------------------------|
| **1** | Design Doc, BOM, Test Plan | Reviewed against all prompt requirements (regimes, sensors, ML, evaluation, safety). |
| **2** | Simulator & Baselines | Unit tests pass for hydraulic regimes (empty, partial, full), fault injection, and run-split integrity; threshold & logistic baselines run end-to-end on simulated data. |
| **3** | Sensor Firmware & Calibration | ESP32 firmware compiles; time-synced frames verified; calibration & fault-check unit tests pass. |
| **4** | Rig Data Collection | Recorded CSV/Parquet dataset with `run_id` metadata across clear, partial, severe, leak, and fault runs. |
| **5** | Models & Alerts | Models trained with strict `run_id` GroupKFold/split; alerts include explanation + uncertainty; no data leakage. |
| **6** | Dashboard, Evaluation & Report | Live/replay dashboard works; full evaluation table (precision, recall, false alarms, lead time, location error, power) reported separately for sim vs. rig. |

---

## 2. Core Test Cases

### 2.1 Hydraulic & Sensing Tests (Simulator & Rig)
- **T1 — Empty Pipe:** Zero flow, zero pressure, baseline level, ambient noise $\rightarrow$ classified `clear` (or `idle`), no false alarms.
- **T2 — Gravity Flow (Partly Filled):** Nominal flow with weak/near-zero gauge pressure $\rightarrow$ system relies on level, flow lag, and acoustics without triggering pressure-fault false positives.
- **T3 — Partial Blockage (Early):** 25–40% obstruction $\rightarrow$ detected before water reaches critical level; positive warning lead time.
- **T4 — Severe Blockage (Surcharged):** 70–85% obstruction $\rightarrow$ pipe transitions to full/surcharged; $\Delta P$ and $h$ rise sharply; classified `severe_blockage`.
- **T5 — Leak:** Controlled bypass/valve open between inlet and outlet $\rightarrow$ $Q_{\text{in}} - Q_{\text{out}} > \text{threshold}$ without level rise; classified `leak`.
- **T6 — Sensor Faults:** Stuck sensor, out-of-range rail, or dropped frames $\rightarrow$ flagged as `sensor_fault` by pre-ML checks and/or classifier.

### 2.2 ML & Evaluation Protocol
- **Leakage Prevention:** Split strictly by `run_id`.
- **Ablation Study:** Compare each sensor alone (Flow-only, Pressure-only, Level-only, Acoustic-only) against **Full Fusion**.
- **Metrics Reported:** Precision, Recall, False Alarm Rate (per hour/run), Warning Lead Time (seconds before critical level), Location Error (% of pipe length), and Estimated/Measured Power Use (mW).
