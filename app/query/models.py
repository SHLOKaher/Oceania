"""Oceania Advanced Query Domain Models.

Defines Pydantic models for spatial, temporal, depth, QC, and variable query specifications,
parameters, metadata, and responses for ARGO and Copernicus Marine data providers.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field, field_validator


class QuerySource(str, Enum):
    """Supported scientific data sources for querying."""
    ARGO = "argo"
    COPERNICUS = "copernicus"
    COMBINED = "combined"


class QueryRequest(BaseModel):
    """Standardized scientific parameter query request."""
    source: QuerySource = Field(default=QuerySource.ARGO, description="Data provider: 'argo', 'copernicus', or 'combined'")
    variables: Optional[List[str]] = Field(default=None, description="List of variable IDs (e.g. ['temperature', 'salinity'])")
    bbox: Optional[List[float]] = Field(default=None, description="Bounding box [min_lon, min_lat, max_lon, max_lat]")
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0, description="Center latitude for radius query")
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0, description="Center longitude for radius query")
    radius_km: Optional[float] = Field(default=None, ge=0.0, le=20000.0, description="Radial distance in kilometers from center")
    depth_min_m: Optional[float] = Field(default=None, ge=0.0, le=12000.0, description="Minimum depth in meters")
    depth_max_m: Optional[float] = Field(default=None, ge=0.0, le=12000.0, description="Maximum depth in meters")
    start_time: Optional[str] = Field(default=None, description="Start time ISO-8601 string (e.g. '2026-01-01T00:00:00Z')")
    end_time: Optional[str] = Field(default=None, description="End time ISO-8601 string (e.g. '2026-08-21T00:00:00Z')")
    platform_ids: Optional[List[str]] = Field(default=None, description="Filter by specific ARGO platform/WMO IDs")
    dataset_ids: Optional[List[str]] = Field(default=None, description="Filter by specific Copernicus dataset IDs")
    data_mode: Optional[str] = Field(default=None, description="ARGO data mode: 'R' (Real-time), 'D' (Delayed), 'A' (Adjusted)")
    qc_flags: Optional[List[int]] = Field(default=None, description="Filter for specific QC flags (e.g. [1, 2] for good observations)")
    limit: int = Field(default=100, ge=1, le=2500, description="Page limit (maximum synchronous limit: 2500)")
    offset: int = Field(default=0, ge=0, description="Pagination offset")
    include_synthetic: bool = Field(default=False, description="Explicit test/development flag; excluded by default")

    @field_validator("bbox")
    @classmethod
    def validate_bbox(cls, v: Optional[List[float]]) -> Optional[List[float]]:
        if v is not None:
            if len(v) != 4:
                raise ValueError("Bounding box must contain exactly 4 coordinates: [min_lon, min_lat, max_lon, max_lat]")
            min_lon, min_lat, max_lon, max_lat = v
            if not (-90.0 <= min_lat <= 90.0 and -90.0 <= max_lat <= 90.0):
                raise ValueError("Latitude bounds must be between -90 and 90 degrees")
            if min_lat > max_lat:
                raise ValueError("min_lat cannot be greater than max_lat")
            if not (-180.0 <= min_lon <= 180.0 and -180.0 <= max_lon <= 180.0):
                raise ValueError("Longitude bounds must be between -180 and 180 degrees")
        return v

    @field_validator("radius_km")
    @classmethod
    def validate_radius(cls, v: Optional[float], values: Any) -> Optional[float]:
        if v is not None and v < 0:
            raise ValueError("Radius must be non-negative")
        return v


class QueryMetadata(BaseModel):
    """Metadata describing query execution, filtering, semantics, and provenance."""
    query_id: str
    source: str
    retrieval_timestamp: str
    total_matching: int
    returned_records: int
    limit: int
    offset: int
    provenance_tier: str
    is_authentic: bool = True
    parameters_applied: Dict[str, Any] = Field(default_factory=dict)
    units: Dict[str, str] = Field(default_factory=dict)
    qc_semantics: Dict[str, str] = Field(default_factory=dict)
    execution_time_ms: float = 0.0


class QueryResponse(BaseModel):
    """Standardized response from the query engine."""
    records: List[Dict[str, Any]]
    record_count: int
    total_count: int
    query_metadata: QueryMetadata
    provenance: List[Dict[str, Any]] = Field(default_factory=list)
    requires_export_job: bool = False
    message: Optional[str] = None
