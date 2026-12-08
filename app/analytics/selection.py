"""Universal Analytical Selection Manager.

Manages coordinate validation, spatial bounding, and tolerance criteria for analytical queries.
"""

import math
from typing import Optional, Tuple
from app.analytics.models import AnalysisSelection, AnalysisSelectionType


class SelectionManager:
    """Validates and calculates spatial/temporal distances for analytical selections."""

    @staticmethod
    def calculate_haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate great-circle distance between two points in kilometers."""
        R = 6371.0  # Earth's mean radius in km

        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)

        a = (
            math.sin(delta_phi / 2.0) ** 2
            + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
        )
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

        return round(R * c, 2)

    @staticmethod
    def pressure_to_depth_m(pressure_dbar: float, latitude: float = 30.0) -> float:
        """Convert ocean pressure in dbar to depth in meters using UNESCO standard approximation."""
        lat_rad = math.radians(latitude)
        g = 9.780318 * (1.0 + 5.2788e-3 * math.sin(lat_rad) ** 2 + 2.36e-5 * math.sin(lat_rad) ** 4)
        depth = (pressure_dbar * 1.0e4) / (1025.0 * g)
        return round(depth, 1)

    @classmethod
    def validate_selection(cls, selection: AnalysisSelection) -> Tuple[bool, Optional[str]]:
        """Validate selection coordinates and bounds."""
        if selection.selection_type == AnalysisSelectionType.POINT:
            if selection.latitude is None or selection.longitude is None:
                return False, "Point selection requires latitude and longitude."
            if not (-90.0 <= selection.latitude <= 90.0):
                return False, f"Invalid latitude {selection.latitude}. Must be between -90 and 90."
            if not (-180.0 <= selection.longitude <= 180.0):
                return False, f"Invalid longitude {selection.longitude}. Must be between -180 and 180."

        elif selection.selection_type in [AnalysisSelectionType.FLOAT, AnalysisSelectionType.PROFILE]:
            if not selection.platform_id and not selection.profile_id:
                return False, "Float/Profile selection requires platform_id or profile_id."

        elif selection.selection_type == AnalysisSelectionType.TRANSECT:
            if not selection.transect_points or len(selection.transect_points) < 2:
                return False, "Transect selection requires at least 2 waypoints."

        return True, None
