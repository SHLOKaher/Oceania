"""Oceania Scientific Analytics & Exploration Domain Models.

Defines Pydantic models for Universal Selection, Vertical Profiles,
Point Time Series, ARGO x Copernicus Comparisons, and Depth Transects
with explicit provenance classifications (AUTHENTIC, DERIVED, SYNTHETIC, UNKNOWN).
"""

from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class AnalysisSelectionType(str, Enum):
    """Types of geographic/observational selection."""
    POINT = "point"
    FLOAT = "float"
    PROFILE = "profile"
    TRANSECT = "transect"


class AnalysisSelection(BaseModel):
    """Centralized analytical selection state."""
    selection_type: AnalysisSelectionType = AnalysisSelectionType.POINT
    longitude: Optional[float] = None
    latitude: Optional[float] = None
    platform_id: Optional[str] = None
    profile_id: Optional[str] = None
    variable: Optional[str] = None
    depth_m: Optional[float] = 0.0
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    spatial_tolerance_km: float = 50.0
    temporal_tolerance_hours: float = 24.0
    transect_points: Optional[List[Dict[str, float]]] = None


class VerticalProfilePoint(BaseModel):
    """Single level in a vertical depth profile curve."""
    pressure_dbar: float
    depth_m: float
    value: Optional[float] = None
    unit: str
    qc_flag: int = 1
    data_mode: str = "D"
    source: str = "ARGO"
    is_missing: bool = False


class ProfileAnalysis(BaseModel):
    """Complete analytical inspection of an ARGO vertical profile."""
    platform_id: str
    wmo_number: str
    cycle_number: int
    profile_id: str
    time: str
    latitude: float
    longitude: float
    data_mode: str
    min_pressure_dbar: float
    max_pressure_dbar: float
    variables_available: List[str]
    profiles_by_variable: Dict[str, List[VerticalProfilePoint]]
    provenance_status: str = "SYNTHETIC"
    authoritative: bool = False
    provenance: Dict[str, Any]


class TimeSeriesPoint(BaseModel):
    """Single point in a temporal time-series."""
    timestamp: str
    value: Optional[float] = None
    unit: str
    source_type: str = "model"  # "observation", "model", "interpolated"
    dataset_id: Optional[str] = None
    platform_id: Optional[str] = None
    qc_flag: Optional[int] = None
    is_interpolated: bool = False


class TimeSeriesAnalysis(BaseModel):
    """Complete analytical temporal time series at a geographic point."""
    variable: str
    display_name: str
    latitude: float
    longitude: float
    depth_m: float
    unit: str
    source: str
    dataset_id: str
    time_range: Dict[str, str]
    points: List[TimeSeriesPoint]
    provenance_status: str = "DERIVED"
    authoritative: bool = False
    provenance: Dict[str, Any]


class ComparisonPoint(BaseModel):
    """Matched observation vs model level comparison."""
    depth_m: float
    pressure_dbar: float
    observation_value: Optional[float] = None
    model_value: Optional[float] = None
    difference: Optional[float] = None
    unit: str
    obs_qc_flag: int = 1
    obs_data_mode: str = "D"
    model_source: str
    obs_source: str
    spatial_distance_km: float
    temporal_offset_hours: float
    is_depth_interpolated: bool = False


class ComparisonAnalysis(BaseModel):
    """Analytical evaluation of ARGO in-situ observation vs Copernicus model."""
    variable: str
    display_name: str
    platform_id: str
    profile_id: str
    model_dataset_id: str
    unit: str
    observation_time: str
    model_time: str
    latitude: float
    longitude: float
    spatial_distance_km: float
    temporal_offset_hours: float
    matching_status: str  # "MATCHED", "OUT_OF_TOLERANCE", "INSUFFICIENT_DATA"
    comparison_points: List[ComparisonPoint]
    mean_difference: Optional[float] = None
    max_difference: Optional[float] = None
    provenance_status: str = "DERIVED"
    authoritative: bool = False
    provenance: Dict[str, Any]


class CrossSectionPoint(BaseModel):
    """Grid point along a transect path at a specific depth."""
    distance_km: float
    latitude: float
    longitude: float
    depth_m: float
    value: Optional[float] = None
    unit: str
    source: str
    is_interpolated: bool = False


class CrossSectionAnalysis(BaseModel):
    """Vertical cross-section contour along a multi-waypoint transect."""
    variable: str
    display_name: str
    unit: str
    transect_waypoints: List[Dict[str, float]]
    total_distance_km: float
    depth_levels_m: List[float]
    grid_points: List[CrossSectionPoint]
    provenance_status: str = "DERIVED"
    authoritative: bool = False
    provenance: Dict[str, Any]
