"""Copernicus Marine Data Models, Schemas, and Provenance Abstractions.

Defines Pydantic models for Products, Datasets, Services, Queries,
and Provenance records preserving all service representations losslessly
with explicit authenticity tagging and runtime mode tracking.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional, Union
from pydantic import BaseModel, Field


class ProvenanceTier(str, Enum):
    """Explicit runtime data provenance hierarchy."""
    AUTHENTIC_STAC = "AUTHENTIC_STAC"
    AUTHENTIC_LIVE = "AUTHENTIC_LIVE"
    VERIFIED_OFFLINE_FIXTURE = "VERIFIED_OFFLINE_FIXTURE"
    AUTHENTIC_FIXTURE = "AUTHENTIC_FIXTURE"
    SYNTHETIC_DEV_FIXTURE = "synthetic_dev_fixture"
    SYNTHETIC_FIXTURE = "SYNTHETIC_FIXTURE"
    SYNTHETIC = "SYNTHETIC"
    UNVERIFIED = "UNVERIFIED"
    UNKNOWN = "UNKNOWN"


# Backward compatibility alias
ProvenanceType = ProvenanceTier


class OnlineMode(str, Enum):
    """Runtime driver connectivity state."""
    LIVE = "live"
    OFFLINE_AUTHENTIC_CACHE = "offline_authentic_cache"
    UNAVAILABLE = "unavailable"


class CopernicusServiceType(str, Enum):
    """Recognized Copernicus Marine Service Representations."""
    ORIGINAL_FILES = "original-files"
    WMTS = "wmts"
    ARCO_GEO_SERIES = "arco-geo-series"
    ARCO_TIME_SERIES = "arco-time-series"
    OMI_ARCO = "omi-arco"
    STATIC_ARCO = "static-arco"
    ARCO_PLATFORM_SERIES = "arco-platform-series"
    UNKNOWN = "unknown"

    @classmethod
    def from_string(cls, val: str) -> "CopernicusServiceType":
        try:
            return cls(val.lower())
        except ValueError:
            return cls.UNKNOWN


class CopernicusFormat(str, Enum):
    """File/Store format representations."""
    ZARR = "zarr"
    NETCDF = "netcdf"
    SQLITE = "sqlite"
    GEOTIFF = "geotiff"
    UNKNOWN = "unknown"

    @classmethod
    def from_string(cls, val: str) -> "CopernicusFormat":
        try:
            return cls(val.lower())
        except ValueError:
            return cls.UNKNOWN


class ServiceRepresentation(BaseModel):
    """Represents a specific access method / service endpoint for a dataset."""
    service_type: str
    format: Optional[str] = None
    protocol: Optional[str] = None
    uri: str
    supported: bool = False
    unsupported_reason: Optional[str] = None
    discovered: bool = True
    reachable: bool = False
    capabilities_verified: bool = False
    wmts_visualizable: bool = False
    native_download_available: bool = False
    provenance_tier: ProvenanceTier = ProvenanceTier.SYNTHETIC_DEV_FIXTURE
    provenance: Optional[ProvenanceTier] = None
    is_authentic: bool = False
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def model_post_init(self, __context: Any) -> None:
        if self.provenance is None:
            self.provenance = self.provenance_tier
        if self.provenance_tier in [ProvenanceTier.AUTHENTIC_STAC, ProvenanceTier.AUTHENTIC_LIVE, ProvenanceTier.VERIFIED_OFFLINE_FIXTURE, ProvenanceTier.AUTHENTIC_FIXTURE]:
            self.is_authentic = True
        if self.service_type.lower() == "original-files":
            self.native_download_available = True


class CopernicusService(BaseModel):
    """Unified service model preserving all attributes and provenance status."""
    service_id: str
    service_type: str
    format: str
    uri: str
    protocol: Optional[str] = None
    description: Optional[str] = None
    supported: bool = True
    unsupported_reason: Optional[str] = None
    discovered: bool = True
    reachable: bool = False
    capabilities_verified: bool = False
    wmts_visualizable: bool = False
    native_download_available: bool = False
    provenance_tier: Optional[ProvenanceTier] = None
    provenance: Optional[ProvenanceTier] = None
    is_authentic: bool = True
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def model_post_init(self, __context: Any) -> None:
        if self.provenance_tier is None:
            self.provenance_tier = self.provenance or ProvenanceTier.VERIFIED_OFFLINE_FIXTURE
        if self.provenance is None:
            self.provenance = self.provenance_tier
        if self.provenance_tier in [ProvenanceTier.SYNTHETIC_DEV_FIXTURE, ProvenanceTier.SYNTHETIC_FIXTURE, ProvenanceTier.SYNTHETIC]:
            self.is_authentic = False
        else:
            self.is_authentic = True
        if self.service_type.lower() == "original-files":
            self.native_download_available = True


class SpatialCoverage(BaseModel):
    """Geospatial bounding box and resolution."""
    bbox: List[float] = Field(default_factory=lambda: [-180.0, -90.0, 180.0, 90.0])
    resolution: Optional[str] = None


class TemporalCoverage(BaseModel):
    """Temporal time range and frequency."""
    start: Optional[str] = None
    end: Optional[str] = None
    frequency: Optional[str] = None


class DatasetMetadata(BaseModel):
    """Dataset metadata contract model."""
    dataset_id: str
    product_id: str
    title: Optional[str] = None
    description: Optional[str] = None
    variables: List[str] = Field(default_factory=list)
    time_coverage_start: Optional[str] = None
    time_coverage_end: Optional[str] = None
    spatial_bounds: Optional[Dict[str, float]] = None
    services: List[ServiceRepresentation] = Field(default_factory=list)
    provenance_tier: ProvenanceTier = ProvenanceTier.SYNTHETIC_DEV_FIXTURE
    provenance: Optional[ProvenanceTier] = None
    is_authentic: bool = False

    def model_post_init(self, __context: Any) -> None:
        if self.provenance is None:
            self.provenance = self.provenance_tier
        self.is_authentic = self.provenance_tier in [ProvenanceTier.AUTHENTIC_STAC, ProvenanceTier.AUTHENTIC_LIVE, ProvenanceTier.VERIFIED_OFFLINE_FIXTURE, ProvenanceTier.AUTHENTIC_FIXTURE]


class CopernicusDataset(BaseModel):
    """Unified internal representation of a Copernicus Marine dataset."""
    dataset_id: str
    product_id: str
    title: str
    description: Optional[str] = None
    variables: List[str] = Field(default_factory=list)
    spatial_coverage: Optional[SpatialCoverage] = None
    temporal_coverage: Optional[TemporalCoverage] = None
    depth_levels: List[Union[int, float]] = Field(default_factory=list)
    versions: List[str] = Field(default_factory=list)
    services: List[CopernicusService] = Field(default_factory=list)
    provenance_tier: Optional[ProvenanceTier] = None
    provenance: Optional[ProvenanceTier] = None
    is_authentic: bool = True
    authoritative: bool = True

    def model_post_init(self, __context: Any) -> None:
        if self.provenance_tier is None:
            self.provenance_tier = self.provenance or ProvenanceTier.VERIFIED_OFFLINE_FIXTURE
        if self.provenance is None:
            self.provenance = self.provenance_tier
        if self.provenance_tier in [ProvenanceTier.SYNTHETIC_DEV_FIXTURE, ProvenanceTier.SYNTHETIC_FIXTURE, ProvenanceTier.SYNTHETIC]:
            self.is_authentic = False
            self.authoritative = False
        else:
            self.is_authentic = True
            self.authoritative = True


class ProductMetadata(BaseModel):
    """Product metadata contract model."""
    product_id: str
    title: str
    description: Optional[str] = None
    datasets: List[DatasetMetadata] = Field(default_factory=list)
    provenance_tier: ProvenanceTier = ProvenanceTier.SYNTHETIC_DEV_FIXTURE
    provenance: Optional[ProvenanceTier] = None
    is_authentic: bool = False

    def model_post_init(self, __context: Any) -> None:
        if self.provenance is None:
            self.provenance = self.provenance_tier
        self.is_authentic = self.provenance_tier in [ProvenanceTier.AUTHENTIC_STAC, ProvenanceTier.AUTHENTIC_LIVE, ProvenanceTier.VERIFIED_OFFLINE_FIXTURE, ProvenanceTier.AUTHENTIC_FIXTURE]


class CopernicusProduct(BaseModel):
    """Top-level Copernicus Marine Catalogue Product."""
    product_id: str
    title: str
    description: Optional[str] = None
    domain: Optional[str] = None
    region: Optional[str] = None
    source: Optional[str] = None
    license: Optional[str] = None
    doi: Optional[str] = None
    thumbnail_url: Optional[str] = None
    datasets: List[str] = Field(default_factory=list)
    provenance_tier: Optional[ProvenanceTier] = None
    provenance: Optional[ProvenanceTier] = None
    is_authentic: bool = True
    authoritative: bool = True

    def model_post_init(self, __context: Any) -> None:
        if self.provenance_tier is None:
            self.provenance_tier = self.provenance or ProvenanceTier.VERIFIED_OFFLINE_FIXTURE
        if self.provenance is None:
            self.provenance = self.provenance_tier
        if self.provenance_tier in [ProvenanceTier.SYNTHETIC_DEV_FIXTURE, ProvenanceTier.SYNTHETIC_FIXTURE, ProvenanceTier.SYNTHETIC]:
            self.is_authentic = False
            self.authoritative = False
        else:
            self.is_authentic = True
            self.authoritative = True


class CopernicusQuery(BaseModel):
    """Standardized parameter query specification for spatial/temporal subsetting."""
    variable: Optional[str] = None
    dataset_id: Optional[str] = None
    product_id: Optional[str] = None
    bbox: Optional[List[float]] = None
    lon: Optional[float] = None
    lat: Optional[float] = None
    depth: Optional[float] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None


class ProvenanceRecord(BaseModel):
    """Scientific data provenance trace for visualization, citation, and export."""
    dataset_id: str
    product_id: str
    service_type: str
    uri: str
    variable_name: str
    unit: str
    source: str = "Copernicus Marine Service (E.U. Copernicus Programme)"
    license: str = "CC-BY-4.0"
    provenance_tier: Optional[ProvenanceTier] = None
    provenance_status: Optional[ProvenanceTier] = None
    is_authentic: bool = True
    authoritative: bool = True
    verification_status: str = "VERIFIED"
    spatial_coverage: Optional[Dict[str, Any]] = None
    temporal_coverage: Optional[Dict[str, Any]] = None

    def model_post_init(self, __context: Any) -> None:
        if self.provenance_tier is None:
            self.provenance_tier = self.provenance_status or ProvenanceTier.VERIFIED_OFFLINE_FIXTURE
        if self.provenance_status is None:
            self.provenance_status = self.provenance_tier
        if self.provenance_tier in [ProvenanceTier.SYNTHETIC_DEV_FIXTURE, ProvenanceTier.SYNTHETIC_FIXTURE, ProvenanceTier.SYNTHETIC]:
            self.is_authentic = False
            self.authoritative = False
            self.verification_status = "SYNTHETIC"


class InventorySummary(BaseModel):
    """Summary metrics of the Copernicus Marine catalogue inventory."""
    total_products: int
    total_datasets: int
    total_services: int
    supported_services: int
    unsupported_services: int
    services_by_type: Dict[str, int]
    services_by_format: Dict[str, int]
    products_by_domain: Dict[str, int]
    provenance_tier: ProvenanceTier = ProvenanceTier.VERIFIED_OFFLINE_FIXTURE
    is_authentic: bool = True
    online_mode: OnlineMode = OnlineMode.OFFLINE_AUTHENTIC_CACHE
