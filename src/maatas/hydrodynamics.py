"""Hydrodynamic resistance, Reynolds/Froude analysis, and endurance model (PDR Section 5.8 & 6.1)."""

from dataclasses import dataclass
import math
from typing import List

from .config import ASVConfig, HydrodynamicConfig


@dataclass(frozen=True)
class OperatingPoint:
    """Calculated hydrodynamic and propulsion metrics at a given forward speed."""

    speed_m_s: float
    operating_mode: str
    drag_n: float
    thrust_per_thruster_n: float
    reynolds_number: float
    froude_number: float
    mechanical_power_w: float
    electrical_power_w: float
    estimated_endurance_h: float
    estimated_range_km: float
    thrust_margin_ratio: float


def compute_drag_force(
    speed_m_s: float, hydro: HydrodynamicConfig = HydrodynamicConfig()
) -> float:
    """Compute steady-state hull hydrodynamic drag: F_D = 0.5 * rho * C_D * A * V^2."""
    if speed_m_s < 0:
        raise ValueError("speed_m_s must be non-negative")
    return 0.5 * hydro.water_density_kg_m3 * hydro.drag_coefficient * hydro.frontal_area_m2 * (speed_m_s ** 2)


def compute_reynolds_number(
    speed_m_s: float, hydro: HydrodynamicConfig = HydrodynamicConfig()
) -> float:
    """Compute hull Reynolds number: Re = (rho * V * L) / mu."""
    if speed_m_s < 0:
        raise ValueError("speed_m_s must be non-negative")
    return (hydro.water_density_kg_m3 * speed_m_s * hydro.hull_length_m) / hydro.dynamic_viscosity_pa_s


def compute_froude_number(
    speed_m_s: float, hydro: HydrodynamicConfig = HydrodynamicConfig()
) -> float:
    """Compute hull Froude number: Fr = V / sqrt(g * L)."""
    if speed_m_s < 0:
        raise ValueError("speed_m_s must be non-negative")
    return speed_m_s / math.sqrt(hydro.gravity_m_s2 * hydro.hull_length_m)


def evaluate_operating_point(
    speed_m_s: float,
    operating_mode: str = "Custom",
    hydro: HydrodynamicConfig = HydrodynamicConfig(),
    asv: ASVConfig = ASVConfig(),
) -> OperatingPoint:
    """Evaluate drag, per-thruster load, dimensionless numbers, power, and endurance."""
    drag_n = compute_drag_force(speed_m_s, hydro)
    thrust_per_thruster_n = drag_n / asv.num_thrusters
    re = compute_reynolds_number(speed_m_s, hydro)
    fr = compute_froude_number(speed_m_s, hydro)

    mech_power_w = drag_n * speed_m_s
    prop_elec_power_w = mech_power_w / max(asv.propulsion_efficiency, 1e-6)
    total_elec_power_w = prop_elec_power_w + asv.hotel_load_w

    # Usable 85% DoD of 444 Wh 6S Li-Po to prevent deep discharge (PDR Section 5.7.3)
    usable_wh = asv.battery_energy_wh * 0.85
    endurance_h = usable_wh / total_elec_power_w if total_elec_power_w > 0 else 0.0
    range_km = (speed_m_s * endurance_h * 3600.0) / 1000.0
    thrust_margin = (
        asv.thruster_mcr_n / thrust_per_thruster_n if thrust_per_thruster_n > 0 else float("inf")
    )

    return OperatingPoint(
        speed_m_s=speed_m_s,
        operating_mode=operating_mode,
        drag_n=drag_n,
        thrust_per_thruster_n=thrust_per_thruster_n,
        reynolds_number=re,
        froude_number=fr,
        mechanical_power_w=mech_power_w,
        electrical_power_w=total_elec_power_w,
        estimated_endurance_h=endurance_h,
        estimated_range_km=range_km,
        thrust_margin_ratio=thrust_margin,
    )


def generate_performance_table(
    hydro: HydrodynamicConfig = HydrodynamicConfig(),
    asv: ASVConfig = ASVConfig(),
) -> List[OperatingPoint]:
    """Generate the four baseline operating modes defined in PDR Section 6.1."""
    modes = [
        (1.0, "Eco / Low-power search"),
        (1.2, "Design Cruise Speed"),
        (1.5, "Maximum Speed"),
        (2.0, "High-speed dash / Emergency return"),
    ]
    return [evaluate_operating_point(speed, label, hydro, asv) for speed, label in modes]
