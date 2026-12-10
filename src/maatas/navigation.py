"""Pixhawk MAVLink interface, differential-thrust mixing, and GPS-loss IMU dead-reckoning (PDR Sec 5.5 & 5.7)."""

from dataclasses import dataclass
import math
from typing import Tuple

from .config import ASVConfig


@dataclass(frozen=True)
class DifferentialThrustPWM:
    """Left and right marine ESC PWM commands (microseconds)."""

    left_pwm_us: int
    right_pwm_us: int
    throttle_norm: float
    yaw_norm: float


def mix_differential_thrust(
    forward_cmd: float,
    yaw_cmd: float,
    left_healthy: bool = True,
    right_healthy: bool = True,
    cfg: ASVConfig = ASVConfig(),
) -> DifferentialThrustPWM:
    """Convert normalized forward [-1, 1] and yaw [-1, 1] commands to differential ESC PWM.

    Supports single-thruster propulsion redundancy (PDR Section 5.7.4): if one thruster fails,
    the failed channel is held at neutral (1500 us) while the remaining thruster provides
    reduced-speed limp-home capability.
    """
    forward = max(-1.0, min(1.0, forward_cmd))
    yaw = max(-1.0, min(1.0, yaw_cmd))

    if not left_healthy and not right_healthy:
        return DifferentialThrustPWM(cfg.pwm_neutral_us, cfg.pwm_neutral_us, 0.0, 0.0)

    if left_healthy and not right_healthy:
        # Limp-home on left thruster only (capped at 55% power to manage yaw torque)
        left_norm = max(-0.55, min(0.55, forward * 0.55))
        right_norm = 0.0
    elif right_healthy and not left_healthy:
        left_norm = 0.0
        right_norm = max(-0.55, min(0.55, forward * 0.55))
    else:
        raw_left = forward - yaw
        raw_right = forward + yaw
        peak = max(abs(raw_left), abs(raw_right), 1.0)
        left_norm = raw_left / peak
        right_norm = raw_right / peak

    half_span = (cfg.pwm_max_us - cfg.pwm_min_us) / 2.0
    left_pwm = int(round(cfg.pwm_neutral_us + left_norm * half_span))
    right_pwm = int(round(cfg.pwm_neutral_us + right_norm * half_span))
    return DifferentialThrustPWM(left_pwm, right_pwm, forward, yaw)


def wrap_angle_rad(angle: float) -> float:
    """Wrap angle to [-pi, pi]."""
    return (angle + math.pi) % (2.0 * math.pi) - math.pi


class NavigationEstimator:
    """GPS + 9-DOF IMU fusion with automatic dead-reckoning fallback on GPS loss (PDR Sec 5.7.1)."""

    def __init__(self, x_m: float, y_m: float, heading_rad: float = 0.0) -> None:
        self.est_x_m = x_m
        self.est_y_m = y_m
        self.est_heading_rad = heading_rad
        self.gps_valid = True
        self.dead_reckoning_active = False

    def update(
        self,
        dt_s: float,
        imu_heading_rad: float,
        estimated_speed_m_s: float,
        gps_fix: Tuple[float, float] | None,
    ) -> Tuple[float, float, float]:
        """Update position estimate; fall back to IMU dead-reckoning if gps_fix is None."""
        self.est_heading_rad = imu_heading_rad
        if gps_fix is not None:
            self.gps_valid = True
            self.dead_reckoning_active = False
            self.est_x_m, self.est_y_m = gps_fix
        else:
            self.gps_valid = False
            self.dead_reckoning_active = True
            self.est_x_m += estimated_speed_m_s * math.cos(imu_heading_rad) * dt_s
            self.est_y_m += estimated_speed_m_s * math.sin(imu_heading_rad) * dt_s
        return self.est_x_m, self.est_y_m, self.est_heading_rad
