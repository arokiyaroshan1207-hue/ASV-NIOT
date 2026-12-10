"""PNI RM3100 precision magnetometer simulation, calibration, and anomaly detection (PDR Sec 5.4-5.7)."""

from collections import deque
from dataclasses import dataclass
import math
from typing import Deque, Optional, Tuple
import numpy as np


@dataclass(frozen=True)
class MagneticTarget:
    """Submerged ferromagnetic target generating a weak surface magnetic anomaly (~50 nT)."""

    x_m: float
    y_m: float
    depth_m: float = 4.0
    peak_surface_anomaly_nt: float = 50.0
    characteristic_radius_m: float = 28.0

    def field_anomaly_nt(self, x_m: float, y_m: float) -> float:
        """Compute spatial magnetic anomaly magnitude (nT) at surface coordinates (x, y).

        Models dipole-like 1/r^3 falloff regularized by target burial/submersion depth.
        """
        dx = x_m - self.x_m
        dy = y_m - self.y_m
        r2 = dx * dx + dy * dy
        # Normalized so at r=0 (directly above target), anomaly equals peak_surface_anomaly_nt
        denom = (1.0 + r2 / (self.characteristic_radius_m ** 2)) ** 1.5
        return self.peak_surface_anomaly_nt / denom


@dataclass(frozen=True)
class MagnetometerReading:
    """Single filtered PNI RM3100 sample."""

    raw_nt: float
    baseline_nt: float
    anomaly_nt: float
    filtered_anomaly_nt: float
    is_candidate: bool


class RM3100Processor:
    """Baseline-calibrated magnetic anomaly detector with spike/EMI rejection (PDR Sec 5.5 & 5.7.5)."""

    def __init__(
        self,
        ambient_field_nt: float = 41500.0,
        threshold_nt: float = 22.0,
        window_size: int = 5,
        consecutive_required: int = 3,
    ) -> None:
        self.ambient_field_nt = ambient_field_nt
        self.threshold_nt = threshold_nt
        self.window_size = window_size
        self.consecutive_required = consecutive_required

        self.baseline_nt: Optional[float] = None
        self._calib_samples: list[float] = []
        self._window: Deque[float] = deque(maxlen=window_size)
        self._consecutive_hits: int = 0

    def calibrate_sample(self, raw_total_nt: float) -> None:
        """Accumulate ambient baseline samples at mission start."""
        self._calib_samples.append(raw_total_nt)
        self.baseline_nt = float(np.mean(self._calib_samples))

    def process(self, raw_total_nt: float) -> MagnetometerReading:
        """Filter raw RM3100 magnitude against calibrated baseline and flag sustained anomalies."""
        if self.baseline_nt is None:
            self.baseline_nt = raw_total_nt

        anomaly_nt = abs(raw_total_nt - self.baseline_nt)
        self._window.append(anomaly_nt)
        # Median filtering rejects single-sample electrical/thruster EMI glitches
        filtered_anomaly = float(np.median(self._window))

        if filtered_anomaly >= self.threshold_nt:
            self._consecutive_hits += 1
        else:
            self._consecutive_hits = 0

        is_candidate = self._consecutive_hits >= self.consecutive_required
        return MagnetometerReading(
            raw_nt=raw_total_nt,
            baseline_nt=self.baseline_nt,
            anomaly_nt=anomaly_nt,
            filtered_anomaly_nt=filtered_anomaly,
            is_candidate=is_candidate,
        )


def simulate_rm3100_measurement(
    x_m: float,
    y_m: float,
    target: MagneticTarget,
    ambient_nt: float = 41500.0,
    noise_std_nt: float = 2.5,
    rng: Optional[np.random.Generator] = None,
    emi_spike_nt: float = 0.0,
) -> float:
    """Synthesize a PNI RM3100 total-field sample with sensor noise and optional EMI spike."""
    if rng is None:
        rng = np.random.default_rng()
    sensor_noise = float(rng.normal(0.0, noise_std_nt))
    target_signal = target.field_anomaly_nt(x_m, y_m)
    return ambient_nt + target_signal + sensor_noise + emi_spike_nt
