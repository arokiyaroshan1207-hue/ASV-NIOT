"""System configuration constants derived from the MAATAS PDR (NSCP/2026/REG/0056)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class HydrodynamicConfig:
    """Hull geometry and fluid baseline parameters (PDR Section 5.2 & 5.8)."""

    hull_length_m: float = 1.20
    overall_beam_m: float = 0.75
    overall_height_m: float = 0.35
    pontoon_width_m: float = 0.16
    pontoon_depth_m: float = 0.18
    frontal_area_m2: float = 0.06
    drag_coefficient: float = 0.9
    water_density_kg_m3: float = 1000.0
    dynamic_viscosity_pa_s: float = 1.002e-3
    gravity_m_s2: float = 9.81


@dataclass(frozen=True)
class ASVConfig:
    """Per-vehicle hardware, propulsion, and fail-safe parameters (PDR Section 5.3-5.8)."""

    asv_id: str = "ASV-1"
    cruise_speed_m_s: float = 1.2
    max_speed_m_s: float = 1.5
    dash_speed_m_s: float = 2.0
    num_thrusters: int = 2
    thruster_mcr_n: float = 55.0
    thruster_max_n: float = 78.0
    propulsion_efficiency: float = 0.55
    hotel_load_w: float = 18.0  # RPi 5 + Pixhawk + GPS + IMU + RM3100 + LoRa

    # 6S Li-Po Battery (22.2 V nominal, 20 Ah, 444 Wh)
    battery_nominal_v: float = 22.2
    battery_capacity_ah: float = 20.0
    battery_energy_wh: float = 444.0
    low_voltage_abort_v: float = 21.0  # 3.5 V/cell safe RTH threshold

    # PNI RM3100 precision magnetometer
    rm3100_resolution_nt: float = 13.0
    anomaly_threshold_nt: float = 22.0  # Candidate trigger above calibrated baseline
    expected_target_anomaly_nt: float = 50.0
    confirmation_min_vehicles: int = 2

    # LoRa & Fail-safe timings
    lora_reconnect_backoff_s: float = 2.0
    emergency_beacon_interval_s: float = 5.0
    pwm_neutral_us: int = 1500
    pwm_min_us: int = 1100
    pwm_max_us: int = 1900


@dataclass(frozen=True)
class MissionConfig:
    """Cooperative 1 km^2 search mission configuration (PDR Section 2 & 5.6)."""

    area_width_m: float = 1000.0
    area_height_m: float = 1000.0
    num_asvs: int = 3
    track_spacing_m: float = 50.0  # Effective RM3100 detection swath
    waypoint_acceptance_radius_m: float = 6.0
    verification_radius_m: float = 15.0
    home_x_m: float = 20.0
    home_y_m: float = 20.0
