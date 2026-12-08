"""Scientific Provenance Engine for Analytical Objects.

Builds structured, verifiable provenance records for profiles,
time series, model-observation comparisons, and transects with explicit provenance tiers.
"""

from typing import Any, Dict, Optional


class AnalyticsProvenanceBuilder:
    """Builds machine-readable provenance metadata for analytical products."""

    @staticmethod
    def build_profile_provenance(
        profile_id: str,
        platform_id: str,
        dac: str,
        gdac_url: str,
        doi: str,
        provenance_status: str = "SYNTHETIC",
        authoritative: bool = False,
    ) -> Dict[str, Any]:
        return {
            "source_type": "in_situ_observation",
            "observation_network": "ARGO Autonomous Profiling Float Array",
            "platform_id": platform_id,
            "profile_id": profile_id,
            "dac": dac,
            "gdac_url": gdac_url,
            "doi": doi,
            "provenance_status": provenance_status,
            "authoritative": authoritative,
            "qc_standard": "ARGO Quality Control Manual v3.4",
            "license": "CC-BY-4.0 / ARGO Data Policy",
            "analysis_engine": "Oceania Analytics v0.1.0",
        }

    @staticmethod
    def build_timeseries_provenance(
        variable: str,
        dataset_id: str,
        product_id: str,
        source_type: str = "copernicus_model_analytical_approximation",
        provenance_status: str = "DERIVED",
        authoritative: bool = False,
    ) -> Dict[str, Any]:
        return {
            "source_type": source_type,
            "provider": "E.U. Copernicus Marine Service",
            "variable": variable,
            "dataset_id": dataset_id,
            "product_id": product_id,
            "provenance_status": provenance_status,
            "authoritative": authoritative,
            "scientific_disclaimer": "Time series points represent physical seasonal/depth model curves derived for point coordinates.",
            "license": "CC-BY-4.0 / Copernicus Marine Data Policy",
            "analysis_engine": "Oceania Analytics v0.1.0",
        }

    @staticmethod
    def build_comparison_provenance(
        platform_id: str,
        profile_id: str,
        model_dataset_id: str,
        spatial_dist_km: float,
        temporal_offset_h: float,
        matching_status: str,
        provenance_status: str = "DERIVED",
        authoritative: bool = False,
    ) -> Dict[str, Any]:
        return {
            "analysis_type": "in_situ_vs_model_comparison",
            "observation_source": {
                "network": "ARGO Autonomous Profiling Float Array",
                "platform_id": platform_id,
                "profile_id": profile_id,
            },
            "model_source": {
                "provider": "E.U. Copernicus Marine Service",
                "dataset_id": model_dataset_id,
            },
            "matching_parameters": {
                "spatial_distance_km": spatial_dist_km,
                "temporal_offset_hours": temporal_offset_h,
                "matching_status": matching_status,
                "spatial_tolerance_km": 50.0,
                "temporal_tolerance_hours": 24.0,
            },
            "provenance_status": provenance_status,
            "authoritative": authoritative,
            "scientific_disclaimer": "Comparisons represent spatial and temporal nearest-neighbor colocation. Observational point data may exhibit sub-mesoscale variability not resolved by gridded model products.",
            "analysis_engine": "Oceania Analytics v0.1.0",
        }
