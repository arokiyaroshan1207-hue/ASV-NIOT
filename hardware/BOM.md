# MAATAS ASV Bill of Materials (Per Vehicle, 3x Fleet)

Derived from PDR Sections 5.2–5.4 & 5.8.3 (`NSCP/2026/REG/0056`).

| Subsystem | Component | Specification | Qty / ASV | Voltage / Interface |
| :--- | :--- | :--- | :---: | :--- |
| Hull & Structure | Catamaran Twin Pontoons | FRP (Fibreglass-Reinforced Plastic), 1.20 m × 0.16 m × 0.18 m | 2 | Structural |
| Hull & Structure | Cross-Frame & Deck | Rigid aluminum/FRP bridge deck, 0.75 m beam, waterproof enclosure | 1 | Structural |
| Propulsion | Waterproof BLDC Thrusters | 12–24 V, 300–500 W, MCR ≥ 55 N (Max 59–78 N), 3-blade prop | 2 | 22.2 V 3-Phase |
| Propulsion | Marine ESCs | 30–40 A Waterproof Bidirectional ESC | 2 | 22.2 V / PWM (50 Hz) |
| Flight Control | Pixhawk Flight Controller | ArduPilot Rover Firmware, integrated 9-DOF IMU | 1 | 5 V / MAVLink, PWM |
| Companion Compute | Raspberry Pi 5 | Quad-core ARM, mission logic, RM3100 DSP, LoRa coordinator | 1 | 5.1 V (USB-C/GPIO) |
| Magnetometry | PNI RM3100 Geomagnetic Sensor | 3-axis precision magnetometer (~13 nT resolution), bow boom mounted | 1 | 3.3 V / SPI0 |
| Positioning | GNSS / GPS Receiver | Multi-constellation GPS + external compass mast | 1 | 5 V / UART + I2C |
| Wireless Comms | LoRa Transceiver Module | Long-range RF (433/868/915 MHz) + omnidirectional whip antenna | 1 | 3.3 V / SPI or UART |
| Power | 6S Li-Po Battery Bank | 22.2 V nominal, 20 Ah, 444 Wh | 1 | 19.8–25.2 V DC |
| Power | DC-DC Step-Down Regulators | 22.2 V → 5.1 V (5 A) buck + 3.3 V LDO + Power Module/Voltage Sensor | 1 set | Power Bus |
| Safety | Main Fuse & E-Stop Kill Switch | 60 A inline marine fuse + waterproof magnetic/rotary kill switch | 1 | 22.2 V Main |
