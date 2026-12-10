"""ASV Cooperative Search State Machine & Fail-Safe Manager (PDR Sec 5.1, 5.6, 5.7)."""

from dataclasses import dataclass, field
from enum import Enum
import math
from typing import List, Optional, Tuple

from .comms import LoRaNetworkBus, LoRaPacket, LoRaTransceiver, PacketType
from .config import ASVConfig, MissionConfig
from .hydrodynamics import evaluate_operating_point
from .magnetometer import RM3100Processor
from .navigation import DifferentialThrustPWM, NavigationEstimator, mix_differential_thrust, wrap_angle_rad
from .planner import Waypoint


class ASVState(str, Enum):
    DEPLOY = "DEPLOY"
    TRANSIT_TO_ZONE = "TRANSIT_TO_ZONE"
    LAWNMOWER_SEARCH = "LAWNMOWER_SEARCH"
    VERIFY_CANDIDATE = "VERIFY_CANDIDATE"
    RETURN_TO_HOME = "RETURN_TO_HOME"
    FAILSAFE_RTH = "FAILSAFE_RTH"
    EMERGENCY_GPS_BEACON = "EMERGENCY_GPS_BEACON"
    MISSION_COMPLETE = "MISSION_COMPLETE"


@dataclass
class CandidateRecord:
    candidate_id: str
    origin_asv: str
    x_m: float
    y_m: float
    peak_nt: float
    corroborated_by: set[str] = field(default_factory=set)
    resolved: bool = False
    confirmed: bool = False


class CooperativeASV:
    """Simulated ASV combining Pixhawk motion control + Raspberry Pi 5 mission logic."""

    def __init__(
        self,
        asv_id: str,
        start_x_m: float,
        start_y_m: float,
        waypoints: List[Waypoint],
        bus: LoRaNetworkBus,
        asv_cfg: ASVConfig = ASVConfig(),
        mission_cfg: MissionConfig = MissionConfig(),
    ) -> None:
        self.asv_id = asv_id
        self.cfg = asv_cfg
        self.mission_cfg = mission_cfg

        # True physical kinematics
        self.true_x_m = start_x_m
        self.true_y_m = start_y_m
        self.heading_rad = math.pi / 2.0
        self.speed_m_s = 0.0

        # Hardware subsystems
        self.battery_wh = asv_cfg.battery_energy_wh
        self.battery_v = 25.2  # Fully charged 6S Li-Po
        self.left_thruster_ok = True
        self.right_thruster_ok = True
        self.gps_outage_until_s = 0.0

        self.nav = NavigationEstimator(start_x_m, start_y_m, self.heading_rad)
        self.rm3100 = RM3100Processor(threshold_nt=asv_cfg.anomaly_threshold_nt)
        self.lora = LoRaTransceiver(asv_id, asv_cfg.lora_reconnect_backoff_s)
        self.bus = bus
        self.bus.register(self.lora)

        # Mission state
        self.state = ASVState.TRANSIT_TO_ZONE if waypoints else ASVState.RETURN_TO_HOME
        self.search_waypoints = list(waypoints)
        self.wp_index = 0
        self.verify_target: Optional[Tuple[float, float, str]] = None
        self.last_beacon_tx_s = -999.0
        self.last_candidate_tx_s = -999.0
        self.distance_traveled_m = 0.0
        self.last_pwm = DifferentialThrustPWM(1500, 1500, 0.0, 0.0)
        self.last_anomaly_nt = 0.0
        self.local_candidates: dict[str, CandidateRecord] = {}

    def _sync_battery_voltage(self) -> None:
        soc = self.battery_wh / self.cfg.battery_energy_wh
        self.battery_v = 19.8 + 5.4 * soc  # 6S curve: 25.2V full -> 19.8V empty

    def _update_battery(self, dt_s: float, speed_m_s: float) -> None:
        op = evaluate_operating_point(speed_m_s, asv=self.cfg)
        if self.state == ASVState.EMERGENCY_GPS_BEACON:
            power_w = 6.0  # Motors disengaged, low-power GPS + LoRa beacon only
        else:
            power_w = op.electrical_power_w
        self.battery_wh = max(0.0, self.battery_wh - power_w * (dt_s / 3600.0))
        self._sync_battery_voltage()

    def _check_failsafes(self, t_s: float) -> None:
        self._sync_battery_voltage()
        # 5.7.7 Dual thruster failure -> disengage motors & enter 5 s Emergency GPS Beacon Mode
        if not self.left_thruster_ok and not self.right_thruster_ok:
            if self.state != ASVState.EMERGENCY_GPS_BEACON:
                self.state = ASVState.EMERGENCY_GPS_BEACON
            return

        # 5.7.3 & 5.7.6 Low-voltage abort -> Autonomous RTH + distress flag
        if self.battery_v < self.cfg.low_voltage_abort_v and self.state not in (
            ASVState.FAILSAFE_RTH,
            ASVState.EMERGENCY_GPS_BEACON,
            ASVState.MISSION_COMPLETE,
        ):
            self.state = ASVState.FAILSAFE_RTH
            self.bus.broadcast(
                LoRaPacket(
                    sender_id=self.asv_id,
                    packet_type=PacketType.RTH_DISTRESS,
                    timestamp_s=t_s,
                    x_m=self.nav.est_x_m,
                    y_m=self.nav.est_y_m,
                    battery_v=self.battery_v,
                    note="Low voltage abort -> Autonomous RTH",
                ),
                t_s,
            )

    def _process_inbox(self, t_s: float) -> None:
        while self.lora.rx_inbox:
            pkt = self.lora.rx_inbox.pop(0)
            if pkt.packet_type == PacketType.CANDIDATE_ANOMALY:
                cid = pkt.candidate_id
                if cid not in self.local_candidates:
                    self.local_candidates[cid] = CandidateRecord(
                        candidate_id=cid,
                        origin_asv=pkt.sender_id,
                        x_m=pkt.x_m,
                        y_m=pkt.y_m,
                        peak_nt=pkt.anomaly_nt,
                        corroborated_by={pkt.sender_id},
                    )
                # Divert one idle/searching peer to independently re-measure if not already verifying
                if self.state in (ASVState.LAWNMOWER_SEARCH, ASVState.TRANSIT_TO_ZONE) and self.verify_target is None:
                    self.verify_target = (pkt.x_m, pkt.y_m, cid)
                    self.state = ASVState.VERIFY_CANDIDATE
            elif pkt.packet_type == PacketType.TARGET_CONFIRMED:
                # Target already confirmed by cooperative fleet; resume lawnmower search
                if self.verify_target and self.verify_target[2] == pkt.candidate_id:
                    self.verify_target = None
                    self.state = ASVState.LAWNMOWER_SEARCH
            elif pkt.packet_type == PacketType.VERIFY_REJECTED:
                if self.verify_target and self.verify_target[2] == pkt.candidate_id:
                    self.verify_target = None
                    self.state = ASVState.LAWNMOWER_SEARCH

    def step(self, t_s: float, dt_s: float, raw_mag_nt: float) -> None:
        """Advance vehicle navigation, magnetometer pipeline, LoRa comms, and state machine."""
        self.lora.tick(t_s)
        self._process_inbox(t_s)

        # Magnetometer calibration & anomaly processing
        if t_s < 4.0:
            self.rm3100.calibrate_sample(raw_mag_nt)
            mag_reading = self.rm3100.process(raw_mag_nt)
        else:
            mag_reading = self.rm3100.process(raw_mag_nt)
        self.last_anomaly_nt = mag_reading.filtered_anomaly_nt

        self._check_failsafes(t_s)

        # Emergency GPS Beacon Mode (5 s interval LoRa distress broadcast)
        if self.state == ASVState.EMERGENCY_GPS_BEACON:
            self.speed_m_s = 0.0
            self.last_pwm = mix_differential_thrust(0.0, 0.0, False, False, self.cfg)
            if t_s - self.last_beacon_tx_s >= self.cfg.emergency_beacon_interval_s:
                self.last_beacon_tx_s = t_s
                self.bus.broadcast(
                    LoRaPacket(
                        sender_id=self.asv_id,
                        packet_type=PacketType.GPS_BEACON_EMERGENCY,
                        timestamp_s=t_s,
                        x_m=self.true_x_m,
                        y_m=self.true_y_m,
                        battery_v=self.battery_v,
                        note="Dual thruster failure - GPS Beacon Active",
                    ),
                    t_s,
                )
            self._update_battery(dt_s, 0.0)
            return

        # Candidate anomaly reporting during search
        if (
            self.state == ASVState.LAWNMOWER_SEARCH
            and mag_reading.is_candidate
            and (t_s - self.last_candidate_tx_s) > 25.0
        ):
            self.last_candidate_tx_s = t_s
            cid = f"{self.asv_id}-{int(t_s)}"
            self.local_candidates[cid] = CandidateRecord(
                candidate_id=cid,
                origin_asv=self.asv_id,
                x_m=self.nav.est_x_m,
                y_m=self.nav.est_y_m,
                peak_nt=mag_reading.filtered_anomaly_nt,
                corroborated_by={self.asv_id},
            )
            self.bus.broadcast(
                LoRaPacket(
                    sender_id=self.asv_id,
                    packet_type=PacketType.CANDIDATE_ANOMALY,
                    timestamp_s=t_s,
                    x_m=self.nav.est_x_m,
                    y_m=self.nav.est_y_m,
                    anomaly_nt=mag_reading.filtered_anomaly_nt,
                    battery_v=self.battery_v,
                    candidate_id=cid,
                    note="Candidate anomaly detected; requesting cooperative verification",
                ),
                t_s,
            )

        # Determine active navigation goal
        goal: Optional[Waypoint] = None
        target_speed = self.cfg.cruise_speed_m_s
        if self.state in (ASVState.TRANSIT_TO_ZONE, ASVState.LAWNMOWER_SEARCH):
            if self.wp_index < len(self.search_waypoints):
                goal = self.search_waypoints[self.wp_index]
            else:
                self.state = ASVState.RETURN_TO_HOME
                goal = (self.mission_cfg.home_x_m, self.mission_cfg.home_y_m)
        elif self.state == ASVState.VERIFY_CANDIDATE and self.verify_target is not None:
            goal = (self.verify_target[0], self.verify_target[1])
            target_speed = self.cfg.max_speed_m_s
        elif self.state in (ASVState.RETURN_TO_HOME, ASVState.FAILSAFE_RTH):
            goal = (self.mission_cfg.home_x_m, self.mission_cfg.home_y_m)
            target_speed = self.cfg.dash_speed_m_s if self.state == ASVState.FAILSAFE_RTH else self.cfg.cruise_speed_m_s

        if goal is None:
            self.speed_m_s = 0.0
            self.state = ASVState.MISSION_COMPLETE
            self._update_battery(dt_s, 0.0)
            return

        dx = goal[0] - self.nav.est_x_m
        dy = goal[1] - self.nav.est_y_m
        dist = math.hypot(dx, dy)
        desired_heading = math.atan2(dy, dx)
        heading_err = wrap_angle_rad(desired_heading - self.heading_rad)

        # Differential thrust guidance law
        yaw_cmd = max(-1.0, min(1.0, heading_err / 0.8))
        fwd_scale = 0.55 if (not self.left_thruster_ok or not self.right_thruster_ok) else 1.0
        fwd_cmd = min(1.0, target_speed / self.cfg.dash_speed_m_s) * max(0.25, math.cos(heading_err))
        self.last_pwm = mix_differential_thrust(
            fwd_cmd, yaw_cmd, self.left_thruster_ok, self.right_thruster_ok, self.cfg
        )

        # Integrate simplified 2D surface kinematics
        turn_rate = yaw_cmd * 1.4  # rad/s
        self.heading_rad = wrap_angle_rad(self.heading_rad + turn_rate * dt_s)
        self.speed_m_s = target_speed * fwd_scale
        step_dist = self.speed_m_s * dt_s
        self.true_x_m += step_dist * math.cos(self.heading_rad)
        self.true_y_m += step_dist * math.sin(self.heading_rad)
        self.distance_traveled_m += step_dist

        gps_fix = None if t_s < self.gps_outage_until_s else (self.true_x_m, self.true_y_m)
        self.nav.update(dt_s, self.heading_rad, self.speed_m_s, gps_fix)

        # Check waypoint / verification arrival
        if self.state == ASVState.TRANSIT_TO_ZONE and dist <= self.mission_cfg.waypoint_acceptance_radius_m:
            self.wp_index += 1
            self.state = ASVState.LAWNMOWER_SEARCH
        elif self.state == ASVState.LAWNMOWER_SEARCH and dist <= self.mission_cfg.waypoint_acceptance_radius_m:
            self.wp_index += 1
            if self.wp_index >= len(self.search_waypoints):
                self.state = ASVState.RETURN_TO_HOME
        elif self.state == ASVState.VERIFY_CANDIDATE and dist <= self.mission_cfg.verification_radius_m:
            cid = self.verify_target[2]
            if mag_reading.filtered_anomaly_nt >= self.cfg.anomaly_threshold_nt:
                self.bus.broadcast(
                    LoRaPacket(
                        sender_id=self.asv_id,
                        packet_type=PacketType.TARGET_CONFIRMED,
                        timestamp_s=t_s,
                        x_m=self.nav.est_x_m,
                        y_m=self.nav.est_y_m,
                        anomaly_nt=mag_reading.filtered_anomaly_nt,
                        battery_v=self.battery_v,
                        candidate_id=cid,
                        note="Target corroborated by secondary ASV",
                    ),
                    t_s,
                )
            else:
                self.bus.broadcast(
                    LoRaPacket(
                        sender_id=self.asv_id,
                        packet_type=PacketType.VERIFY_REJECTED,
                        timestamp_s=t_s,
                        x_m=self.nav.est_x_m,
                        y_m=self.nav.est_y_m,
                        anomaly_nt=mag_reading.filtered_anomaly_nt,
                        battery_v=self.battery_v,
                        candidate_id=cid,
                        note="False positive rejected upon re-measurement",
                    ),
                    t_s,
                )
            self.verify_target = None
            self.state = ASVState.LAWNMOWER_SEARCH
        elif self.state in (ASVState.RETURN_TO_HOME, ASVState.FAILSAFE_RTH) and dist <= 10.0:
            self.state = ASVState.MISSION_COMPLETE
            self.speed_m_s = 0.0

        self._update_battery(dt_s, self.speed_m_s)
