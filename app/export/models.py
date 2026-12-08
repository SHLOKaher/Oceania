"""Oceania Scientific Data Export Domain Models.

Defines Pydantic models for export formats (CSV, JSON, NetCDF), export requests,
export results, download links, and direct analysis export specifications.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.query.models import QueryRequest


class ExportFormat(str, Enum):
    """Supported scientific export file formats."""
    CSV = "csv"
    JSON = "json"
    NETCDF = "netcdf"


class ExportRequest(BaseModel):
    """Export generation request with query filters and metadata options."""
    query: QueryRequest
    format: ExportFormat = Field(default=ExportFormat.CSV, description="Export format: 'csv', 'json', or 'netcdf'")
    include_provenance: bool = Field(default=True, description="Include machine-readable provenance metadata trace")
    include_qc: bool = Field(default=True, description="Preserve numeric ARGO QC flags")
    include_metadata: bool = Field(default=True, description="Include execution and parameter metadata")


class AnalysisExportRequest(BaseModel):
    """Direct export request for currently active scientific analysis (Profile, Timeseries, Comparison, Transect)."""
    analysis_type: str = Field(..., description="'profile', 'timeseries', 'comparison', or 'cross_section'")
    analysis_id: Optional[str] = None
    analysis_data: Dict[str, Any] = Field(..., description="Active analytical payload from scientific workspace")
    format: ExportFormat = Field(default=ExportFormat.CSV, description="Export format: 'csv', 'json', or 'netcdf'")
    include_provenance: bool = Field(default=True, description="Include provenance record")
    include_qc: bool = Field(default=True, description="Include QC flags")


class ExportResult(BaseModel):
    """Export generation result metadata and secure download reference."""
    export_id: str
    format: ExportFormat
    filename: str
    download_url: str
    record_count: int
    file_size_bytes: int
    created_at: str
    provenance: List[Dict[str, Any]] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
