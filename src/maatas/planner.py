"""Cooperative zone partitioning and lawnmower waypoint planning (PDR Sec 5.6)."""

from dataclasses import dataclass
from typing import List, Tuple

from .config import MissionConfig


Waypoint = Tuple[float, float]


@dataclass(frozen=True)
class SearchZone:
    """Rectangular sub-zone assigned to an ASV."""

    zone_id: int
    x_min: float
    x_max: float
    y_min: float
    y_max: float


def partition_search_area(mission: MissionConfig) -> List[SearchZone]:
    """Divide the mission water body (~1 km^2) into equal vertical strips for the 3 ASVs."""
    strip_width = mission.area_width_m / mission.num_asvs
    zones: List[SearchZone] = []
    for idx in range(mission.num_asvs):
        x_min = idx * strip_width
        x_max = (idx + 1) * strip_width
        zones.append(
            SearchZone(
                zone_id=idx,
                x_min=x_min,
                x_max=x_max,
                y_min=0.0,
                y_max=mission.area_height_m,
            )
        )
    return zones


def generate_lawnmower_waypoints(
    zone: SearchZone,
    track_spacing_m: float = 50.0,
    margin_m: float = 15.0,
) -> List[Waypoint]:
    """Generate a boustrophedon (lawnmower) survey path inside the assigned SearchZone."""
    x_start = zone.x_min + margin_m
    x_end = zone.x_max - margin_m
    y_start = zone.y_min + margin_m
    y_end = zone.y_max - margin_m

    waypoints: List[Waypoint] = []
    y = y_start
    forward = True

    while y <= y_end + 1e-6:
        if forward:
            waypoints.append((x_start, y))
            waypoints.append((x_end, y))
        else:
            waypoints.append((x_end, y))
            waypoints.append((x_start, y))
        forward = not forward
        y += track_spacing_m

    return waypoints


def calculate_swath_coverage_stats(
    mission: MissionConfig,
    cruise_speed_m_s: float = 1.2,
) -> dict:
    """Estimate total path length and nominal cooperative search time across 3 ASVs."""
    zones = partition_search_area(mission)
    lengths = []
    for z in zones:
        wps = generate_lawnmower_waypoints(z, track_spacing_m=mission.track_spacing_m)
        dist = sum(
            ((wps[i + 1][0] - wps[i][0]) ** 2 + (wps[i + 1][1] - wps[i][1]) ** 2) ** 0.5
            for i in range(len(wps) - 1)
        )
        lengths.append(dist)
    max_len = max(lengths)
    return {
        "zone_path_lengths_m": lengths,
        "total_fleet_distance_m": sum(lengths),
        "nominal_mission_duration_min": (max_len / cruise_speed_m_s) / 60.0,
    }
