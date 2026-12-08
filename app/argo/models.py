"""ARGO In-Situ Autonomous Profiling Float Data Models.

Defines Pydantic models for Platforms, Trajectories, Vertical Profiles,
Measurements, QC flags, Queries, and Provenance records with explicit
authenticity tagging (AUTHENTIC_LIVE, AUTHENTIC_FIXTURE, SYNTHETIC_FIXTURE).
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field

from app.copernicus.models import ProvenanceType


class ArgoDataMode(str, Enum):
    """ARGO Data Quality Modes according to GDAC specifications."""
    REAL_TIME = "R"
    DELAYED_MODE = "D"
    REAL_TIME_ADJUSTED = "A"
    UNKNOWN = "U"


class ArgoQCFlag(int, Enum):
    """Standard ARGO Quality Control Flags."""
    NO_QC = 0
    GOOD = 1
    PROBABLY_GOOD = 2
    PROBABLY_BAD = 3
    BAD = 4
    CHANGED = 5
    INTERPOLATED = 8
    MISSING = 9


class ArgoTrajectoryPoint(BaseModel):
    """Geospatial point along a float's multi-cycle drift trajectory."""
    cycle_number: int
    time: str
    latitude: float
    longitude: float
    position_qc: int = 1


class ArgoMeasurement(BaseModel):
    """Single vertical measurement level within an ARGO CTD/BGC profile."""
    pressure_dbar: float
    temperature_c: Optional[float] = None
    salinity_psu: Optional[float] = None
    oxygen_umol_kg: Optional[float] = None
    chlorophyll_mg_m3: Optional[float] = None
    pres_qc: int = 1
    temp_qc: int = 1
    sal_qc: int = 1
    doxy_qc: Optional[int] = None
    chl_qc: Optional[int] = None


class ArgoProvenance(BaseModel):
    """Scientific data provenance trace for ARGO in-situ profiling floats."""
    platform_id: str
    cycle_number: int
    dac: str
    data_centre: str
    gdac_url: str
    doi: str
    qc_version: str = "ARGO Quality Control Manual v3.4"
    license: str = "CC-BY-4.0 / ARGO Data Policy"
    source: str = "Global Data Assembly Centre (GDAC) / Ifremer & US-NODC"
    provenance_status: ProvenanceType = ProvenanceType.SYNTHETIC_FIXTURE
    authoritative: bool = False


class ArgoFloat(BaseModel):
    """Autonomous ARGO profiling float platform metadata."""
    platform_id: str
    wmo_number: str
    dac: str
    float_model: str
    basin: str
    status: str = "ACTIVE"
    deployment_date: str
    deployment_lat: float
    deployment_lon: float
    latest_lat: float
    latest_lon: float
    latest_time: str
    latest_cycle: int
    total_cycles: int
    sensors: List[str] = Field(default_factory=list)
    data_centre: str
    data_mode: str = "D"
    doi: Optional[str] = None
    trajectory: List[ArgoTrajectoryPoint] = Field(default_factory=list)
    provenance_status: ProvenanceType = ProvenanceType.SYNTHETIC_FIXTURE
    authoritative: bool = False


class ArgoProfile(BaseModel):
    """Vertical observation profile performed during a float ascending cycle."""
    profile_id: str
    platform_id: str
    cycle_number: int
    time: str
    latitude: float
    longitude: float
    data_mode: str = "D"
    max_pressure_dbar: float = 2000.0
    sensors: List[str] = Field(default_factory=list)
    measurements_count: int = 0
    qc_summary: Optional[str] = None
    measurements: Optional[List[ArgoMeasurement]] = None
    provenance: Optional[ArgoProvenance] = None
    provenance_status: ProvenanceType = ProvenanceType.SYNTHETIC_FIXTURE
    authoritative: bool = False


class ArgoQuery(BaseModel):
    """Standardized parameter query for ARGO spatial/temporal subsetting."""
    platform_id: Optional[str] = None
    bbox: Optional[List[float]] = None
    dac: Optional[str] = None
    has_bgc: Optional[bool] = None
    basin: Optional[str] = None
    status: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    limit: int = 50
    offset: int = 0


class ArgoSummary(BaseModel):
    """Summary statistics for global ARGO float array."""
    total_floats: int
    active_floats: int
    total_profiles: int
    bgc_floats: int
    deep_floats: int
    floats_by_dac: Dict[str, int]
    floats_by_basin: Dict[str, int]
    data_mode_distribution: Dict[str, int]
    provenance_status: ProvenanceType = ProvenanceType.SYNTHETIC_FIXTURE
    is_synthetic: bool = True
