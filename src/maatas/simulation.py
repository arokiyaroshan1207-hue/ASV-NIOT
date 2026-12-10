"""Full Multi-ASV cooperative mission simulation & telemetry exporter."""

from dataclasses import dataclass
import math
from typing import Dict, List
import numpy as np
import pandas as pd

from .comms import LoRaNetworkBus, PacketType
from .config import ASVConfig, MissionConfig
from .magnetometer import MagneticTarget, simulate_rm3100_measurement
from .planner import generate_lawnmower_waypoints, partition_search_area
from .vehicle import ASVState, CooperativeASV


@dataclass
class SimulationOutput:
    telemetry_df: pd.DataFrame
    packet_log: list
    confirmed_targets: list
    target_true_xy: tuple[float, float]
    localization_error_m: float
    false_positives_rejected: int
    total_mission_time_s: float


def run_cooperative_mission(
    target_x_m: float = 495.0,
    target_y_m: float = 285.0,
    max_duration_s: float = 2600.0,
    dt_s: float = 1.0,
    seed: int = 42,
) -> SimulationOutput:
    """Simulate 3 catamaran ASVs searching a 1 km^2 area with false-positive rejection and verification."""
    rng = np.random.default_rng(seed)
    mission_cfg = MissionConfig()
    asv_cfg = ASVConfig()
    target = MagneticTarget(
        x_m=target_x_m,
        y_m=target_y_m,
        depth_m=4.0,
        peak_surface_anomaly_nt=50.0,
        characteristic_radius_m=32.0,
    )

    bus = LoRaNetworkBus()
    zones = partition_search_area(mission_cfg)
    asvs: List[CooperativeASV] = []

    for idx, zone in enumerate(zones):
        wps = generate_lawnmower_waypoints(zone, track_spacing_m=mission_cfg.track_spacing_m)
        start_x = mission_cfg.home_x_m + idx * 8.0
        start_y = mission_cfg.home_y_m
        asv = CooperativeASV(
            asv_id=f"ASV-{idx + 1}",
            start_x_m=start_x,
            start_y_m=start_y,
            waypoints=wps,
            bus=bus,
            asv_cfg=asv_cfg,
            mission_cfg=mission_cfg,
        )
        asvs.append(asv)

    records: List[Dict] = []
    t_s = 0.0
    steps = int(max_duration_s / dt_s)

    for _ in range(steps):
        for asv in asvs:
            # Inject a transient false-positive magnetic disturbance on ASV-1 at t=140..145s
            # to demonstrate multi-ASV cooperative rejection (PDR Sec 5.6 & 5.7.5)
            emi = 34.0 if (asv.asv_id == "ASV-1" and 140.0 <= t_s <= 144.0) else 0.0
            raw_mag = simulate_rm3100_measurement(
                asv.true_x_m, asv.true_y_m, target, rng=rng, emi_spike_nt=emi
            )
            asv.step(t_s, dt_s, raw_mag)

            records.append(
                {
                    "time_s": t_s,
                    "asv_id": asv.asv_id,
                    "x_m": asv.true_x_m,
                    "y_m": asv.true_y_m,
                    "heading_rad": asv.heading_rad,
                    "speed_m_s": asv.speed_m_s,
                    "state": asv.state.value,
                    "anomaly_nt": asv.last_anomaly_nt,
                    "battery_v": asv.battery_v,
                    "battery_wh": asv.battery_wh,
                    "pwm_left": asv.last_pwm.left_pwm_us,
                    "pwm_right": asv.last_pwm.right_pwm_us,
                    "distance_m": asv.distance_traveled_m,
                }
            )

        t_s += dt_s
        # Stop early once target is confirmed and all vehicles have completed or confirmed
        if bus.gcs_confirmed_targets and t_s > bus.gcs_confirmed_targets[0].timestamp_s + 120.0:
            break

    df = pd.DataFrame(records)
    rejected = sum(1 for p in bus.packet_log if p.packet_type == PacketType.VERIFY_REJECTED)
    if bus.gcs_confirmed_targets:
        c = bus.gcs_confirmed_targets[0]
        err = math.hypot(c.x_m - target_x_m, c.y_m - target_y_m)
    else:
        err = float("nan")

    return SimulationOutput(
        telemetry_df=df,
        packet_log=bus.packet_log,
        confirmed_targets=bus.gcs_confirmed_targets,
        target_true_xy=(target_x_m, target_y_m),
        localization_error_m=err,
        false_positives_rejected=rejected,
        total_mission_time_s=t_s,
    )
