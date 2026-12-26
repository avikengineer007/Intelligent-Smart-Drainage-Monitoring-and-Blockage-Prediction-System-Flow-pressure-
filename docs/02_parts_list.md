# Stage 1: Benchtop Rig Parts List (Bill of Materials)

All electrical components are **low-voltage DC (3.3 V – 12 V)** and mounted clear of water.

| # | Category | Component | Qty | Key Specs / Notes |
|---|----------|-----------|-----|-------------------|
| 1 | Hydraulics | Transparent PVC/Acrylic Pipe | 1 | 50 mm ID (or 40 mm), 1.5–2.0 m length, clear for visual verification of flow & obstructions |
| 2 | Hydraulics | Recirculating Water Tank | 1 | 20–30 L plastic reservoir with lid |
| 3 | Hydraulics | Submersible/Inline DC Pump | 1 | 12 V DC brushless pump, adjustable flow (e.g., 5–20 L/min) via PWM/buck converter |
| 4 | Hydraulics | Pipe Fittings, Valves & Tee Junctions | 1 set | End caps, ball valve (for controlled leak/drain), sensor mounting tees, silicone sealant |
| 5 | Hydraulics | Removable Obstruction Inserts | 1 set | 3D-printed or rubber/plastic baffles (25%, 50%, 75% area blockage) |
| 6 | Flow Sensing | Hall-Effect Flow Sensors (Inlet & Outlet) | 2 | YF-S201 or similar (1–30 L/min), 5 V pulse output, level-shifted to 3.3 V for ESP32 |
| 7 | Pressure Sensing | Gauge Pressure Transducers (P1 & P2) | 2 | 0–5 psi (0–35 kPa) or 0–10 psi, 0.5–4.5 V analog or I2C, mounted via air-gap/snubber tap |
| 8 | Level Sensing | Ultrasonic Distance Sensor | 1 | JSN-SR04T (waterproof) or HC-SR04 mounted above a dry viewing port/riser |
| 9 | Acoustic Sensing | Contact Microphone (Piezo) or Hydrophone | 1 | Piezo disc clamped to pipe exterior + pre-amp (MAX4466 / INA219-style op-amp) to ESP32 ADC |
| 10 | Compute | ESP32 DevKit (ESP32-WROOM-32) | 1 | Dual-core, Wi-Fi, 12-bit ADC, hardware timers, USB-serial |
| 11 | Power & Safety | 12 V DC Power Supply + 5 V / 3.3 V Buck | 1 | Isolated DC adapter; fuse on 12 V rail; drip-shielded enclosure for electronics |
| 12 | Prototyping | Breadboard, Jumper Wires, Level Shifter | 1 set | 4-channel bidirectional logic level shifter (5 V $\leftrightarrow$ 3.3 V) |
