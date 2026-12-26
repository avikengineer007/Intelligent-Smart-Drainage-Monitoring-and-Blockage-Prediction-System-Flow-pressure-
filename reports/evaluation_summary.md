# Stage 6: Evaluation & Final Report

## 1. Simulated Evaluation Results (Run-Split, Zero Leakage)
- Test frames: 2400 across 8 held-out runs
- Mean blockage location error (surcharged frames): 29.4% of pipe length
- Estimated ESP32 node power (10 Hz active): ~240 mW (3.3 V @ ~73 mA avg); duty-cycled: ~65 mW

### Model Comparison (Full Fusion)
| Model | Macro Precision | Macro Recall | False Alarm Rate |
|-------|-----------------|--------------|------------------|
| Thresholds | 0.765 | 0.659 | 0.000 |
| Logistic Regression | 0.916 | 0.919 | 0.080 |
| Gradient Boosting | 0.879 | 0.893 | 0.209 |

### Single-Sensor vs. Full Fusion Ablation (Gradient Boosting)
| Sensor Set | Macro Precision | Macro Recall | False Alarm Rate |
|------------|-----------------|--------------|------------------|
| Flow-only | 0.653 | 0.660 | 0.307 |
| Pressure-only | 0.505 | 0.411 | 0.284 |
| Level-only | 0.762 | 0.763 | 0.347 |
| Acoustic-only | 0.720 | 0.702 | 0.520 |
| Full Fusion | 0.879 | 0.893 | 0.209 |

## 2. Benchtop Rig Evaluation Results
- **Status:** Pending physical rig data collection in `data/rig_runs/`.
- Simulated and rig metrics are strictly separated; no rig numbers are invented.