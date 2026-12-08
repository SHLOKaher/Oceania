"""FastAPI Endpoints for Oceania Scientific Analytics & Exploration.

Exposes vertical profiles, point time-series, ARGO x Copernicus comparisons, and depth transects.
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.analytics.comparison import ComparisonEngine
from app.analytics.cross_section import CrossSectionEngine
from app.analytics.models import (
    ComparisonAnalysis,
    CrossSectionAnalysis,
    ProfileAnalysis,
    TimeSeriesAnalysis,
    VerticalProfilePoint,
)
from app.analytics.point_series import TimeSeriesAnalyzer
from app.analytics.profiles import ProfileAnalyzer

router = APIRouter(prefix="/api/analytics", tags=["Scientific Analytics"])


class TimeSeriesRequest(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    variable: str = Field(..., description="Ocean variable (e.g. temperature, salinity, chlorophyll)")
    depth_m: float = Field(0.0, ge=0.0, le=6000.0)
    start_time: Optional[str] = "2025-10-01T00:00:00Z"
    end_time: Optional[str] = "2026-08-21T00:00:00Z"
    step_days: int = Field(10, ge=1, le=30)


class ComparisonRequest(BaseModel):
    profile_id: str = Field(..., description="ARGO profile identifier (e.g. 6903240_184)")
    variable: str = Field("temperature", description="Variable to compare (temperature, salinity, oxygen, chlorophyll)")
    spatial_tolerance_km: float = Field(50.0, ge=1.0, le=200.0)
    temporal_tolerance_hours: float = Field(24.0, ge=1.0, le=168.0)


class CrossSectionRequest(BaseModel):
    transect_points: List[Dict[str, float]] = Field(..., min_length=2, description="List of waypoints [{'lat': ..., 'lon': ...}]")
    variable: str = Field("temperature", description="Variable for vertical slice")


@router.get("/profile/{profile_id}", response_model=ProfileAnalysis, summary="Get ARGO Vertical Profile Analysis")
async def get_profile_analysis(profile_id: str):
    """Retrieve authentic multi-variable vertical depth curves and QC flags for an ARGO profile."""
    analysis = ProfileAnalyzer.analyze_profile(profile_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ARGO profile '{profile_id}' could not be analyzed or contains no valid measurements.",
        )
    return analysis


@router.get("/profile/{profile_id}/variable/{variable_id}", response_model=List[VerticalProfilePoint], summary="Get Single Variable Depth Curve")
async def get_profile_variable_curve(profile_id: str, variable_id: str):
    """Retrieve depth points for a specific variable in an ARGO profile."""
    analysis = ProfileAnalyzer.analyze_profile(profile_id)
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ARGO profile '{profile_id}' not found.",
        )

    var_norm = variable_id.lower()
    if var_norm not in analysis.profiles_by_variable:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Variable '{variable_id}' is not present in ARGO profile '{profile_id}'. Available: {analysis.variables_available}",
        )

    return analysis.profiles_by_variable[var_norm]


@router.post("/timeseries", response_model=TimeSeriesAnalysis, summary="Generate Point Temporal Time-Series")
async def generate_timeseries(req: TimeSeriesRequest):
    """Compute authentic time-series for physical/biogeochemical variables at a geographic point."""
    analysis = TimeSeriesAnalyzer.analyze_point_series(
        latitude=req.latitude,
        longitude=req.longitude,
        variable_id=req.variable,
        depth_m=req.depth_m,
        start_time=req.start_time,
        end_time=req.end_time,
        step_days=req.step_days,
    )
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to generate time series for variable '{req.variable}'.",
        )
    return analysis


@router.post("/compare", response_model=ComparisonAnalysis, summary="Compare ARGO in-situ Observation with Copernicus Model")
async def compare_argo_with_model(req: ComparisonRequest):
    """Perform spatial, temporal, and depth level colocation matching and residual evaluation."""
    analysis = ComparisonEngine.compare_profile_with_model(
        profile_id=req.profile_id,
        variable_id=req.variable,
        spatial_tolerance_km=req.spatial_tolerance_km,
        temporal_tolerance_hours=req.temporal_tolerance_hours,
    )
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unable to perform comparison for profile '{req.profile_id}' and variable '{req.variable}'.",
        )
    return analysis


@router.post("/cross-section", response_model=CrossSectionAnalysis, summary="Generate Vertical Depth Cross-Section Transect")
async def generate_cross_section(req: CrossSectionRequest):
    """Generate vertical depth cross-section contours along a multi-point transect path."""
    analysis = CrossSectionEngine.analyze_cross_section(
        transect_points=req.transect_points,
        variable_id=req.variable,
    )
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transect requires at least 2 valid geographic waypoints.",
        )
    return analysis
