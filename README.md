# MAATAS — Cooperative Multi-ASV System for Submerged Magnetic Target Search

> **National Institute of Ocean Technology (NIOT) — National Student Challenge Programme in Ocean Technology (NSCOT) 2026**
>
> - **Team Registration ID:** `NSCP/2026/REG/0056`
> - **Institute:** Vels Institute of Science, Technology & Advanced Studies (VISTAS), Chennai
> - **Student Team:** Madhumitha M, Dhanalakshmi S, Roshan J, Prem N, Paras Singh
> - **Faculty Mentor:** Dr. V. Rajendran

---

## 1. Project Overview

**MAATAS** is a cooperative fleet of **three identical catamaran Autonomous Surface Vehicles (ASVs)** designed to autonomously search a **1 km²** water body and localize a submerged ferromagnetic target generating a weak **~50 nT** surface magnetic anomaly without visual cues.

### Key Highlights
- **Cooperative Zone Partitioning & Verification:** Splits the 1 km² search zone into three equal strips (`ASV-1`, `ASV-2`, `ASV-3`) executing GPS/IMU lawnmower sweeps. Candidate detections are broadcast over **LoRa**; peer ASVs divert to independently re-measure the field before confirming the target, rejecting sensor noise and EMI false positives.
- **Dual-Compute Embedded Architecture:**
  - **Pixhawk Flight Controller (ArduPilot Rover):** Real-time GPS/IMU navigation, heading stabilization, and differential-thrust PWM control for twin marine ESCs.
  - **Raspberry Pi 5 Companion Computer:** PNI RM3100 magnetometer DSP & baseline calibration, cooperative search state machine, LoRa networking, and fail-safe orchestration.
- **EMI-Isolated Magnetometry:** Bow-mounted **PNI RM3100** (~13 nT resolution) physically separated from aft propulsion wiring and 30–40 A ESCs.
- **Comprehensive Fail-Safe Suite (PDR Section 5.7):**
  1. GPS-loss IMU dead-reckoning fallback
  2. Automatic LoRa link recovery & packet buffering
  3. Low-voltage abort & autonomous Return-to-Home (RTH)
  4. Single-thruster propulsion redundancy (limp-home mode)
  5. Multi-vehicle false-detection filtering
  6. Emergency distress beacon & autonomous RTH
  7. Dual-thruster failure low-power **5 s Emergency GPS Beacon Mode**

---

## 2. System Architecture, Circuit & Mechanical Layout

### System Block Architecture
![System Architecture](diagrams/system_architecture.png)

### Electrical Wiring & Power Distribution Schematic
![Circuit Schematic](diagrams/circuit_schematic.png)

### Catamaran Hull Structural Layout (`1.20 m × 0.75 m × 0.35 m`)
![Catamaran Mechanical Layout](diagrams/catamaran_mechanical_layout.png)

Full component specifications and pinout tables are documented in [hardware/BOM.md](hardware/BOM.md) and [hardware/pinout_mapping.csv](hardware/pinout_mapping.csv).

---

## 3. Hydrodynamic Baseline & Calculated Results (PDR Section 5.8 & 6.1)

Baseline parameters: $\rho = 1000\text{ kg/m}^3$, $C_D = 0.9$, $A = 0.06\text{ m}^2$, $L = 1.20\text{ m}$, $\mu = 1.002 \times 10^{-3}\text{ Pa}\cdot\text{s}$, 6S Li-Po (`22.2 V`, `20 Ah`, `444 Wh`), twin BLDC thrusters (`MCR ≥ 55 N`, `Max 59–78 N` each).

| Speed $V$ (m/s) | Calculated Drag $F_D$ (N) | Required Thrust / Thruster (N) | Froude Number $Fr$ | Reynolds Number $Re$ | Operating Mode |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **1.0 m/s** | 27.0 N | 13.5 N | 0.29 | $1.20 \times 10^6$ | Eco / Low-power search |
| **1.2 m/s** | 38.9 N | 19.4 N | 0.35 | $1.44 \times 10^6$ | **Design Cruise Speed** |
| **1.5 m/s** | 60.8 N | 30.4 N | 0.44 | $1.80 \times 10^6$ | Maximum Speed |
| **2.0 m/s** | 108.0 N | 54.0 N | 0.58 | $2.40 \times 10^6$ | High-speed dash / Emergency return |

![Hydrodynamic Performance](results/hydrodynamic_performance.png)

---

## 4. Cooperative Search Simulation Results & 3D Visualization

### 3D Simulation Video & Preview
- Full 1280×720 3D Simulation Video: [`simulation/maatas_3d_simulation.mp4`](simulation/maatas_3d_simulation.mp4)
- Keyframe Preview:
![MAATAS 3D Simulation Preview](simulation/maatas_3d_preview.gif)

### Cooperative Search & Verification Outputs
![Cooperative Search Results](results/cooperative_search_results.png)

- **Raw Telemetry & Logs:** [`results/mission_telemetry.csv`](results/mission_telemetry.csv), [`results/lora_packets.json`](results/lora_packets.json), [`results/mission_summary.json`](results/mission_summary.json), [`results/hydrodynamic_performance.csv`](results/hydrodynamic_performance.csv)

---

## 5. Repository Structure

```text
MAATAS-Multi-ASV/
├── docs/
│   └── MAATAS_PDR_NSCP_REG_0056.pdf      # Official NIOT NSCOT 2026 Preliminary Design Report
├── diagrams/
│   ├── system_architecture.png           # Cooperative Multi-ASV block diagram
│   ├── circuit_schematic.png             # Power bus, ESC, Pixhawk, RPi 5, RM3100, LoRa wiring
│   └── catamaran_mechanical_layout.png   # 3-view 1.20 m x 0.75 m hull CAD layout
├── hardware/
│   ├── BOM.md                            # Per-vehicle Bill of Materials
│   └── pinout_mapping.csv                # Full electrical & signal pinout matrix
├── src/maatas/
│   ├── config.py                         # Hydrodynamic, hardware & mission constants
│   ├── hydrodynamics.py                  # Drag, Re, Fr, power & endurance model
│   ├── magnetometer.py                   # PNI RM3100 dipole model, calibration & EMI filter
│   ├── planner.py                        # 3-zone partitioning & lawnmower waypoint planner
│   ├── comms.py                          # LoRa packet protocol & link-loss auto-recovery
│   ├── navigation.py                     # Differential-thrust PWM mixer & IMU dead-reckoning
│   ├── vehicle.py                        # ASV cooperative state machine & fail-safes
│   └── simulation.py                     # Multi-ASV cooperative mission simulator
├── scripts/
│   ├── generate_diagrams.py              # Regenerates diagrams/
│   ├── generate_results.py               # Runs simulation & exports results/
│   └── generate_3d_video.py              # Renders 3D MP4 & GIF simulation
├── results/                              # Simulation telemetry, CSVs, JSON summaries & plots
├── simulation/                           # 3D simulation MP4, GIF preview & keyframe PNG
└── tests/
    └── test_maatas.py                    # Unit & integration test suite
```

---

## 6. Quick Start & Verification

```bash
pip install -r requirements.txt
pytest -v
python scripts/generate_diagrams.py
python scripts/generate_results.py
python scripts/generate_3d_video.py
```
