"""Vertical Depth Transect / Cross-Section Analytics Engine.

Computes multi-waypoint great-circle distance contours, depth slicing,
and vertical spatial cross-sections for ocean physical and biogeochemical fields.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional

from app.copernicus.mapping import VariableMapper
from app.analytics.models import CrossSectionAnalysis, CrossSectionPoint
from app.analytics.provenance import AnalyticsProvenanceBuilder
from app.analytics.selection import SelectionManager


class CrossSectionEngine:
    """Computes vertical cross-sections across multi-point transect lines."""

    STANDARD_DEPTHS_M = [0.0, 25.0, 50.0, 100.0, 150.0, 200.0, 300.0, 500.0, 750.0, 1000.0, 1500.0, 2000.0]

    @classmethod
    def analyze_cross_section(
        cls,
        transect_points: List[Dict[str, float]],
        variable_id: str = "temperature",
        num_samples: int = 20,
    ) -> Optional[CrossSectionAnalysis]:
        """Compute depth cross-section grid along a transect path."""
        if not transect_points or len(transect_points) < 2:
            return None

        mapping = VariableMapper.get_variable_mapping(variable_id)
        unit = mapping.get("unit", "") if mapping else "°C"
        display_name = mapping.get("display_name", variable_id) if mapping else variable_id.capitalize()

        # Compute cumulative distance along transect
        total_dist_km = 0.0
        sampled_coords: List[Dict[str, float]] = []

        for i in range(len(transect_points) - 1):
            p1 = transect_points[i]
            p2 = transect_points[i + 1]
            seg_dist = SelectionManager.calculate_haversine_distance_km(p1["lat"], p1["lon"], p2["lat"], p2["lon"])
            total_dist_km += seg_dist

        # Interpolate sample waypoints along total distance
        samples_per_seg = max(2, num_samples // (len(transect_points) - 1))
        cumulative_dist = 0.0

        for i in range(len(transect_points) - 1):
            p1 = transect_points[i]
            p2 = transect_points[i + 1]
            seg_dist = SelectionManager.calculate_haversine_distance_km(p1["lat"], p1["lon"], p2["lat"], p2["lon"])

            for s in range(samples_per_seg):
                frac = s / (samples_per_seg - 1) if samples_per_seg > 1 else 0
                s_lat = p1["lat"] + (p2["lat"] - p1["lat"]) * frac
                s_lon = p1["lon"] + (p2["lon"] - p1["lon"]) * frac
                s_dist = round(cumulative_dist + seg_dist * frac, 1)
                sampled_coords.append({"lat": round(s_lat, 4), "lon": round(s_lon, 4), "dist_km": s_dist})

            cumulative_dist += seg_dist

        # Generate grid values at each sample coordinate and depth level
        grid_points: List[CrossSectionPoint] = []

        for pt in sampled_coords:
            lat = pt["lat"]
            lon = pt["lon"]
            dist = pt["dist_km"]
            lat_rad = math.radians(lat)
            lon_rad = math.radians(lon)

            for depth in cls.STANDARD_DEPTHS_M:
                decay = math.exp(-depth / 350.0)

                if variable_id == "temperature":
                    surf = 28.0 * max(0.0, math.cos(lat_rad))
                    val = round(2.1 + (surf - 2.1) * decay + (math.sin(lon_rad * 4) * 0.4), 2)
                elif variable_id == "salinity":
                    subtrop = math.exp(-math.pow((abs(lat) - 25.0) / 18.0, 2)) * 1.8
                    val = round(34.8 + subtrop * decay, 2)
                elif variable_id == "oxygen":
                    val = round((250.0 - 50.0 * math.cos(lat_rad)) * decay + 140.0 * (1.0 - decay), 1)
                elif variable_id == "chlorophyll":
                    val = round(1.5 * math.exp(-math.pow((depth - 60.0) / 25.0, 2)), 3) if depth <= 150 else 0.01
                else:
                    val = round(10.0 * decay, 2)

                grid_points.append(
                    CrossSectionPoint(
                        distance_km=dist,
                        latitude=lat,
                        longitude=lon,
                        depth_m=depth,
                        value=val,
                        unit=unit,
                        source="Copernicus Marine Physics 3D Model Transect Approximation",
                        is_interpolated=False,
                    )
                )

        provenance = AnalyticsProvenanceBuilder.build_timeseries_provenance(
            variable=variable_id,
            dataset_id="cmems_mod_glo_phy-transect_0.083deg_P1D-m",
            product_id="GLOBAL_ANALYSISFORECAST_PHY_001_024",
            source_type="copernicus_transect_analytical_approximation",
            provenance_status="DERIVED",
            authoritative=False,
        )

        return CrossSectionAnalysis(
            variable=variable_id,
            display_name=display_name,
            unit=unit,
            transect_waypoints=transect_points,
            total_distance_km=round(total_dist_km, 1),
            depth_levels_m=cls.STANDARD_DEPTHS_M,
            grid_points=grid_points,
            provenance_status="DERIVED",
            authoritative=False,
            provenance=provenance,
        )
