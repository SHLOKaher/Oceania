"""Spatial Filtering and Geodesic Query Engine.

Provides strict coordinate validation, Haversine distance computations,
point+radius queries, and antimeridian-safe bounding box evaluation.
"""

from __future__ import annotations

import math
from typing import List, Optional, Tuple


class SpatialFilter:
    """Geospatial validation and filtering utility."""

    EARTH_RADIUS_KM = 6371.0088

    @classmethod
    def validate_coordinates(cls, latitude: float, longitude: float) -> None:
        """Validate geographic coordinates strictly."""
        if not (-90.0 <= latitude <= 90.0):
            raise ValueError(f"Latitude {latitude} is outside valid range [-90.0, 90.0]")
        if not (-180.0 <= longitude <= 180.0):
            raise ValueError(f"Longitude {longitude} is outside valid range [-180.0, 180.0]")

    @classmethod
    def normalize_longitude(cls, lon: float) -> float:
        """Normalize longitude to [-180.0, 180.0]."""
        while lon > 180.0:
            lon -= 360.0
        while lon < -180.0:
            lon += 360.0
        return lon

    @classmethod
    def haversine_distance_km(cls, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate great-circle distance between two coordinates using Haversine formula."""
        cls.validate_coordinates(lat1, lon1)
        cls.validate_coordinates(lat2, lon2)

        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(cls.normalize_longitude(lon2 - lon1))

        a = math.sin(delta_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

        return cls.EARTH_RADIUS_KM * c

    @classmethod
    def is_point_in_bbox(cls, lat: float, lon: float, bbox: List[float]) -> bool:
        """Evaluate if coordinate (lat, lon) falls inside bbox [min_lon, min_lat, max_lon, max_lat]."""
        if len(bbox) != 4:
            return False

        min_lon, min_lat, max_lon, max_lat = bbox

        # Latitude check
        if not (min_lat <= lat <= max_lat):
            return False

        # Longitude check (with antimeridian wrap support)
        if min_lon <= max_lon:
            return min_lon <= lon <= max_lon
        else:
            # Crosses 180° / -180° antimeridian
            return lon >= min_lon or lon <= max_lon

    @classmethod
    def is_point_in_radius(
        cls,
        lat: float,
        lon: float,
        center_lat: float,
        center_lon: float,
        radius_km: float,
    ) -> bool:
        """Evaluate if coordinate is within radius_km from center point."""
        if radius_km < 0:
            raise ValueError(f"Radius {radius_km} km must be non-negative")
        dist = cls.haversine_distance_km(lat, lon, center_lat, center_lon)
        return dist <= radius_km
