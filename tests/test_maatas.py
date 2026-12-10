"""Comprehensive unit and integration tests for the MAATAS Multi-ASV system."""

import math
import numpy as np
import pytest

from maatas.comms import LoRaNetworkBus, LoRaPacket, PacketType
from maatas.config import ASVConfig, HydrodynamicConfig, MissionConfig
from maatas.hydrodynamics import (
    compute_drag_force,
    compute_froude_number,
    compute_reynolds_number,
    generate_performance_table,
)
from maatas.magnetometer import MagneticTarget, RM3100Processor
from maatas.navigation import NavigationEstimator, mix_differential_thrust
from maatas.planner import generate_lawnmower_waypoints, partition_search_area
from maatas.simulation import run_cooperative_mission
from maatas.vehicle import ASVState, CooperativeASV


def test_hydrodynamic_calculations_match_pdr_table():
    hydro = HydrodynamicConfig()
    # PDR Section 6.1 exact baseline figures
    assert math.isclose(compute_drag_force(1.0, hydro), 27.0, abs_tol=0.1)
    assert math.isclose(compute_drag_force(1.2, hydro), 38.88, abs_tol=0.1)
    assert math.isclose(compute_drag_force(1.5, hydro), 60.75, abs_tol=0.1)
    assert math.isclose(compute_drag_force(2.0, hydro), 108.0, abs_tol=0.1)

    re_cruise = compute_reynolds_number(1.2, hydro)
    fr_cruise = compute_froude_number(1.2, hydro)
    assert math.isclose(re_cruise, 1.437e6, rel_tol=0.01)
    assert math.isclose(fr_cruise, 0.35, abs_tol=0.01)

    table = generate_performance_table(hydro)
    assert len(table) == 4
    assert table[1].thrust_margin_ratio > 1.8  # PDR Sec 5.8.3: >1.8x margin


def test_rm3100_baseline_calibration_and_emi_filtering():
    proc = RM3100Processor(threshold_nt=22.0, window_size=5, consecutive_required=3)
    for _ in range(5):
        proc.calibrate_sample(41500.0)

    # Single EMI spike should be suppressed by median filter + consecutive hit check
    r_spike = proc.process(41560.0)
    assert not r_spike.is_candidate

    # Sustained 50 nT anomaly triggers candidate flag
    hits = [proc.process(41550.0).is_candidate for _ in range(4)]
    assert hits[-1] is True


def test_lawnmower_zone_partitioning():
    mission = MissionConfig()
    zones = partition_search_area(mission)
    assert len(zones) == 3
    assert math.isclose(zones[0].x_min, 0.0)
    assert math.isclose(zones[2].x_max, 1000.0)
    wps = generate_lawnmower_waypoints(zones[0], track_spacing_m=50.0)
    assert len(wps) >= 36


def test_differential_thrust_and_propulsion_redundancy():
    cfg = ASVConfig()
    normal = mix_differential_thrust(1.0, 0.0, True, True, cfg)
    assert normal.left_pwm_us == cfg.pwm_max_us
    assert normal.right_pwm_us == cfg.pwm_max_us

    # Single thruster fault (PDR Sec 5.7.4)
    limp = mix_differential_thrust(1.0, 0.2, True, False, cfg)
    assert limp.right_pwm_us == cfg.pwm_neutral_us
    assert limp.left_pwm_us > cfg.pwm_neutral_us

    # Dual thruster failure (PDR Sec 5.7.7)
    dead = mix_differential_thrust(1.0, 0.0, False, False, cfg)
    assert dead.left_pwm_us == cfg.pwm_neutral_us
    assert dead.right_pwm_us == cfg.pwm_neutral_us


def test_failsafes_gps_loss_lora_recovery_low_voltage_and_beacon():
    bus = LoRaNetworkBus()
    asv = CooperativeASV("ASV-1", 250.0, 250.0, [(300.0, 300.0)], bus)

    # 1. GPS loss -> IMU dead-reckoning (Sec 5.7.1)
    asv.gps_outage_until_s = 10.0
    asv.step(1.0, 1.0, 41500.0)
    assert asv.nav.dead_reckoning_active is True

    # 2. LoRa drop & automatic reconnect (Sec 5.7.2)
    asv.lora.simulate_link_drop(1.0, 2.0)
    assert asv.lora.link_up is False
    asv.step(3.5, 1.0, 41500.0)
    assert asv.lora.link_up is True
    assert asv.lora.reconnect_count >= 1

    # 3. Low voltage abort -> FAILSAFE_RTH (Sec 5.7.3)
    asv.battery_wh = 10.0
    asv.step(4.5, 1.0, 41500.0)
    assert asv.state == ASVState.FAILSAFE_RTH
    assert any(p.packet_type == PacketType.RTH_DISTRESS for p in bus.packet_log)

    # 4. Dual thruster failure -> 5s GPS Emergency Beacon Mode (Sec 5.7.7)
    asv.left_thruster_ok = False
    asv.right_thruster_ok = False
    asv.step(10.0, 1.0, 41500.0)
    assert asv.state == ASVState.EMERGENCY_GPS_BEACON
    beacons = [p for p in bus.packet_log if p.packet_type == PacketType.GPS_BEACON_EMERGENCY]
    assert len(beacons) == 1


def test_cooperative_mission_rejects_false_positive_and_confirms_real_target():
    out = run_cooperative_mission(target_x_m=495.0, target_y_m=285.0, max_duration_s=3000.0)
    assert out.false_positives_rejected >= 1
    assert len(out.confirmed_targets) >= 1
    assert out.localization_error_m < 35.0
