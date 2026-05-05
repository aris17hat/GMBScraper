from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, List, Tuple


EARTH_RADIUS_METERS = 6_371_000


@dataclass(frozen=True)
class BoundingBox:
    min_lat: float
    max_lat: float
    min_lng: float
    max_lng: float


def meters_to_lat_delta(meters: float) -> float:
    """Convert meters to latitude delta in degrees."""
    return (meters / EARTH_RADIUS_METERS) * (180 / math.pi)


def meters_to_lng_delta(meters: float, lat: float) -> float:
    """Convert meters to longitude delta in degrees at a given latitude."""
    lat_rad = math.radians(lat)
    divisor = EARTH_RADIUS_METERS * math.cos(lat_rad)
    if abs(divisor) < 1e-9:
        return 360.0
    return (meters / divisor) * (180 / math.pi)


def make_grid_points(
    bbox: BoundingBox,
    spacing_meters: int = 500,
) -> List[Tuple[float, float]]:
    """Create a regular (lat, lng) grid inside a bounding box."""
    if spacing_meters <= 0:
        raise ValueError("spacing_meters must be > 0")

    points: List[Tuple[float, float]] = []
    lat = bbox.min_lat

    while lat <= bbox.max_lat:
        lng_step = meters_to_lng_delta(spacing_meters, lat)
        lng = bbox.min_lng
        while lng <= bbox.max_lng:
            points.append((round(lat, 6), round(lng, 6)))
            lng += lng_step
        lat += meters_to_lat_delta(spacing_meters)

    return points


def estimate_bbox(center_lat: float, center_lng: float, radius_meters: int) -> BoundingBox:
    """Estimate a square bounding box centered on coordinates."""
    lat_delta = meters_to_lat_delta(radius_meters)
    lng_delta = meters_to_lng_delta(radius_meters, center_lat)
    return BoundingBox(
        min_lat=center_lat - lat_delta,
        max_lat=center_lat + lat_delta,
        min_lng=center_lng - lng_delta,
        max_lng=center_lng + lng_delta,
    )
