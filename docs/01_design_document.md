# Intelligent Smart Drainage Monitoring and Blockage Prediction System
## Stage 1: System Design Document

### 1. Purpose & Scope
This system is a benchtop prototype for early detection of partial pipe blockages, severity classification, blockage localization, and time-to-critical-level prediction using synchronized **flow**, **pressure**, **ultrasonic water level**, and **acoustic** sensing.

- **Environment:** Indoor benchtop recirculating hydraulic rig with low-voltage electronics (3.3 V / 5 V / 12 V DC) kept physically clear of water.
- **Exclusions:** No work in live sewers, confined spaces, or mains-voltage submerged equipment.
- **Development Approach:** Simulation-first (Stage 2) so all signal processing, fault detection, ML models, and dashboard pipelines run without hardware before benchtop integration.

---

### 2. System Architecture

```
+-----------------------------------------------------------------------+
|                        BENCHTOP HYDRAULIC RIG                         |
|  [Tank] -> [Pump] -> [Inlet Flow] -> [P1] -> [Test Pipe] -> [P2] ->   |
|                      [Level US]   [Acoustic]      [Outlet Flow] ->    |
+-----------------------------------------------------------------------+
                                  |
                                  v (Isolated low-voltage wiring)
+-----------------------------------------------------------------------+
|                         ESP32 SENSOR NODE                             |
|  - Synchronized sampling (100 Hz control / 8–16 kHz acoustic)         |
|  - Calibration offsets & scale factors                                |
|  - Sensor fault & plausibility checks                                 |
|  - Serial / Wi-Fi (MQTT or WebSocket) telemetry frames                |
+-----------------------------------------------------------------------+
                                  |
                                  v
+-----------------------------------------------------------------------+
|                    PYTHON INGESTION & ML PIPELINE                     |
|  - Ring buffer & feature extraction (time + spectral)                 |
|  - Regime detector (empty / partly filled / full pipe)                |
|  - Classifier (clear, partial, severe, leak, sensor_fault)            |
|  - Localization & time-to-critical-level estimator                    |
|  - Explainability (feature attributions) & uncertainty (conformal/MC) |
+-----------------------------------------------------------------------+
                                  |
                                  v
+-----------------------------------------------------------------------+
|                         PYTHON DASHBOARD                              |
|  - Live waveforms, regime indicator, alert feed with explanations     |
|  - Single-sensor vs. fusion comparison & evaluation metrics           |
+-----------------------------------------------------------------------+
```

---

### 3. Hydraulic Regimes & Sensing Physics
A drainage pipe operates in three distinct regimes that must be handled explicitly:

1. **Empty / Dry Pipe:**
   - $Q_{\text{in}} \approx 0$, $Q_{\text{out}} \approx 0$, level $h \approx 0$, gauge pressure $P_1, P_2 \approx 0$.
   - Acoustic energy is limited to ambient/background noise.
2. **Partly Filled (Gravity / Open-Channel Flow):**
   - Water flows with a free surface ($0 < h < D$, where $D$ is pipe inner diameter).
   - **Key physical constraint:** Gauge pressure at the pipe crown or side tap is weak/near-zero in gravity flow until a downstream restriction causes water to back up and surcharge the pipe.
   - Early partial blockages are therefore primarily visible via **ultrasonic level rise** ($\Delta h$), **flow-rate attenuation / inlet-outlet lag** ($\Delta Q = Q_{\text{in}} - Q_{\text{out}}$), and **acoustic spectral shifts** (turbulence/vortex shedding around the obstruction).
3. **Full / Pressurized (Surcharged) Pipe:**
   - $h \ge D$; the pipe runs full.
   - **Darcy–Weisbach / Minor Loss:** Pressure drop $\Delta P = P_1 - P_2$ scales with $Q^2$ and rises sharply with blockage area ratio ($A_b / A$).
   - **Leak signature:** $Q_{\text{out}} < Q_{\text{in}}$ sustained over time without corresponding storage/level rise, accompanied by a pressure drop and broadband acoustic hiss.

---

### 4. Time Synchronization, Calibration & Fault Checks
- **Time Synchronization:** All sensors are sampled against a monotonic ESP32 microsecond clock (`esp_timer_get_time()`), packaged into fixed-epoch frames (e.g., 10 Hz summary frames + 1 s acoustic FFT/bandpower frames) with sequence numbers.
- **Calibration:**
  - Flow sensors: K-factor (pulses/L) verified by timed volumetric catch-can test.
  - Pressure sensors: Zero-point offset at atmospheric pressure + 2-point hydrostatic head check.
  - Ultrasonic level: Speed-of-sound temperature compensation + empty-pipe baseline distance $d_0$.
  - Acoustic: Baseline noise floor spectrum recorded at zero flow and nominal flow.
- **Sensor Fault Checks (Pre-ML):**
  - **Stuck / Flatline:** Variance $\approx 0$ over $N$ samples when pump is active.
  - **Out-of-Range / Rail:** ADC/voltage saturated at 0 V or $V_{\text{ref}}$, or physically impossible negative flow/level.
  - **Dropout / Timeout:** Missing frame or NaN/CRC failure.
  - **Cross-sensor plausibility:** e.g., $Q_{\text{in}} > 0$ with $h = 0$ and $Q_{\text{out}} = 0$ beyond transit time flags a sensor fault or major leak.

---

### 5. Feature Engineering & Prediction Models
- **Features:**
  - Flow: $Q_{\text{in}}$, $Q_{\text{out}}$, $\Delta Q = Q_{\text{in}} - Q_{\text{out}}$, rolling mean/std, $\Delta Q / Q_{\text{in}}$.
  - Pressure: $P_1$, $P_2$, $\Delta P = P_1 - P_2$, normalized head loss $\Delta P / (Q_{\text{in}}^2 + \epsilon)$.
  - Level: $h$, $dh/dt$ (rate of rise), fill ratio $h/D$.
  - Acoustic: RMS energy, spectral centroid, bandpower ratios (low-freq turbulence vs. high-freq hiss/cavitation), spectral entropy.
- **Prediction Tasks:**
  1. **Classification:** `clear`, `partial_blockage`, `severe_blockage`, `leak`, `sensor_fault`.
  2. **Localization:** Estimate normalized position $x \in [0, 1]$ between $P_1$ and $P_2$ using hydraulic grade line / pressure ratio and acoustic amplitude/arrival cues (reported with uncertainty interval).
  3. **Time-to-Critical-Level (TTCL):** Extrapolate $h(t)$ using recent $dh/dt$ (Kalman/exponentially weighted slope) to critical threshold $h_{\text{crit}}$ with confidence bounds.
- **Model Progression:**
  - Thresholds (rule-based baseline) $\rightarrow$ Logistic Regression $\rightarrow$ Gradient Boosting (e.g., HistGradientBoosting / XGBoost).
  - A compact neural model (1D-CNN / MLP) is added **only** if it demonstrably outperforms Gradient Boosting on held-out runs.
- **Explainability & Uncertainty:**
  - Every alert includes top contributing features (e.g., SHAP/tree-contrib or linear weights) and calibrated probability / prediction interval.

---

### 6. Data Splitting & Leakage Prevention
- **Strict Run-Based Splitting:** Data is grouped by `run_id` (each experimental run with a specific obstruction, flow rate, and noise profile). Train, validation, and test sets never share samples from the same `run_id`.
- **Simulated vs. Rig Separation:** All metrics are reported separately for simulated runs and benchtop rig runs.
