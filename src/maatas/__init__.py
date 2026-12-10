"""MAATAS Cooperative Multi-ASV System for Submerged Magnetic Target Search."""

from .config import ASVConfig, MissionConfig, HydrodynamicConfig
from .hydrodynamics import (
    compute_drag_force,
    compute_reynolds_number,
    compute_froude_number,
    evaluate_operating_point,
    generate_performance_table,
)

__all__ = [
    "ASVConfig",
    "MissionConfig",
    "HydrodynamicConfig",
    "compute_drag_force",
    "compute_reynolds_number",
    "compute_froude_number",
    "evaluate_operating_point",
    "generate_performance_table",
]
