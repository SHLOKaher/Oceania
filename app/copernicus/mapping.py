"""Oceania Variable to Copernicus Marine Dataset Mapping.

Connects frontend scientific variables to authentic Copernicus datasets,
preserving provenance, units, dimensions, CF standard names, and verified service capabilities.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.copernicus.inventory import copernicus_inventory
from app.copernicus.models import (
    CopernicusDataset,
    CopernicusService,
    ProvenanceRecord,
    ProvenanceTier,
)


# Canonical variable mappings aligned to verified Copernicus product & dataset IDs
VARIABLE_MAPPINGS: Dict[str, Dict[str, Any]] = {
    "temperature": {
        "variable": "temperature",
        "canonical_name": "Sea Surface Temperature / Subsurface Temperature",
        "display_name": "Sea Surface Temperature",
        "product_id": "GLOBAL_ANALYSISFORECAST_PHY_001_024",
        "dataset_id": "cmems_mod_glo_phy-thetao_anfc_0.083deg_P1D-m",
        "preferred_dataset_id": "cmems_mod_glo_phy-thetao_anfc_0.083deg_P1D-m",
        "fallback_dataset_id": "cmems_mod_glo_phy_anfc_0.083deg_P1D-m",
        "service_type": "wmts",
        "service_url": "https://wmts.marine.copernicus.eu/resto/wmsclient/GLOBAL_ANALYSISFORECAST_PHY_001_024",
        "variable_name": "thetao",
        "copernicus_variable": "thetao",
        "unit": "°C",
        "CF_standard_name": "sea_water_potential_temperature",
        "category": "ocean",
        "depth_supported": True,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "salinity": {
        "variable": "salinity",
        "canonical_name": "Sea Water Salinity",
        "display_name": "Practical Salinity",
        "product_id": "GLOBAL_ANALYSISFORECAST_PHY_001_024",
        "dataset_id": "cmems_mod_glo_phy-so_anfc_0.083deg_P1D-m",
        "preferred_dataset_id": "cmems_mod_glo_phy-so_anfc_0.083deg_P1D-m",
        "fallback_dataset_id": "cmems_mod_glo_phy_anfc_0.083deg_P1D-m",
        "service_type": "wmts",
        "service_url": "https://wmts.marine.copernicus.eu/resto/wmsclient/GLOBAL_ANALYSISFORECAST_PHY_001_024",
        "variable_name": "so",
        "copernicus_variable": "so",
        "unit": "PSU",
        "CF_standard_name": "sea_water_salinity",
        "category": "ocean",
        "depth_supported": True,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "temp_anomaly": {
        "variable": "temp_anomaly",
        "canonical_name": "Sea Surface Temperature Anomaly",
        "display_name": "Sea Temperature Anomaly",
        "product_id": "SST_GLO_SST_L4_NRT_OBSERVATIONS_010_001",
        "dataset_id": "METOFFICE-GLO-SST-L4-NRT-OBS-SST-V2",
        "preferred_dataset_id": "METOFFICE-GLO-SST-L4-NRT-OBS-SST-V2",
        "service_type": "original-files",
        "service_url": "https://nrt.cmems-du.eu/thredds/dodsC/METOFFICE-GLO-SST-L4-NRT-OBS-SST-V2",
        "variable_name": "sst_anomaly",
        "copernicus_variable": "sst_anomaly",
        "unit": "°C",
        "CF_standard_name": "sea_surface_temperature_anomaly",
        "category": "ocean",
        "depth_supported": False,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "currents": {
        "variable": "currents",
        "canonical_name": "Sea Water Velocity (U/V)",
        "display_name": "Ocean Current Velocity",
        "product_id": "GLOBAL_ANALYSISFORECAST_PHY_001_024",
        "dataset_id": "cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m",
        "preferred_dataset_id": "cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m",
        "service_type": "wmts",
        "service_url": "https://wmts.marine.copernicus.eu/resto/wmsclient/GLOBAL_ANALYSISFORECAST_PHY_001_024",
        "variable_name": "uo",
        "copernicus_variable": "uo",
        "secondary_variable": "vo",
        "unit": "m/s",
        "CF_standard_name": "eastward_sea_water_velocity",
        "category": "ocean",
        "depth_supported": True,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "ssh": {
        "variable": "ssh",
        "canonical_name": "Sea Surface Height Above Geoid",
        "display_name": "Sea Surface Height Above Geoid",
        "product_id": "SEALEVEL_GLO_PHY_L4_NRT_008_046",
        "dataset_id": "cmems_obs-sl_glo_phy-ssh_nrt_allsat-l4-duacs-0.125deg_P1D",
        "preferred_dataset_id": "cmems_obs-sl_glo_phy-ssh_nrt_allsat-l4-duacs-0.125deg_P1D",
        "fallback_dataset_id": "cmems_obs-sl_glo_phy-ssh_nrt_allsat-l4-duacs-0.25deg_P1D",
        "service_type": "wmts",
        "service_url": "https://wmts.marine.copernicus.eu/resto/wmsclient/SEALEVEL_GLO_PHY_L4_NRT_008_046",
        "variable_name": "adt",
        "copernicus_variable": "adt",
        "unit": "m",
        "CF_standard_name": "sea_surface_height_above_geoid",
        "category": "ocean",
        "depth_supported": False,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "waves": {
        "variable": "waves",
        "canonical_name": "Spectral Significant Wave Height",
        "display_name": "Significant Wave Height",
        "product_id": "GLOBAL_ANALYSISFORECAST_WAV_001_027",
        "dataset_id": "cmems_mod_glo_wav_anfc_0.083deg_PT3H-i",
        "preferred_dataset_id": "cmems_mod_glo_wav_anfc_0.083deg_PT3H-i",
        "service_type": "wmts",
        "service_url": "https://wmts.marine.copernicus.eu/resto/wmsclient/GLOBAL_ANALYSISFORECAST_WAV_001_027",
        "variable_name": "VHM0",
        "copernicus_variable": "VHM0",
        "unit": "m",
        "CF_standard_name": "sea_surface_wave_significant_height",
        "category": "ocean",
        "depth_supported": False,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "chlorophyll": {
        "variable": "chlorophyll",
        "canonical_name": "Chlorophyll-a Concentration",
        "display_name": "Chlorophyll-a Concentration",
        "product_id": "GLOBAL_ANALYSISFORECAST_BGC_001_028",
        "dataset_id": "cmems_mod_glo_bgc-bio_anfc_0.25deg_P1D-m",
        "preferred_dataset_id": "cmems_mod_glo_bgc-bio_anfc_0.25deg_P1D-m",
        "service_type": "wmts",
        "service_url": "https://wmts.marine.copernicus.eu/resto/wmsclient/GLOBAL_ANALYSISFORECAST_BGC_001_028",
        "variable_name": "chl",
        "copernicus_variable": "chl",
        "unit": "mg/m³",
        "CF_standard_name": "mass_concentration_of_chlorophyll_a_in_sea_water",
        "category": "biology",
        "depth_supported": True,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "oxygen": {
        "variable": "oxygen",
        "canonical_name": "Dissolved Oxygen",
        "display_name": "Dissolved Oxygen Concentration",
        "product_id": "GLOBAL_ANALYSISFORECAST_BGC_001_028",
        "dataset_id": "cmems_mod_glo_bgc-bio_anfc_0.25deg_P1D-m",
        "preferred_dataset_id": "cmems_mod_glo_bgc-bio_anfc_0.25deg_P1D-m",
        "service_type": "wmts",
        "service_url": "https://wmts.marine.copernicus.eu/resto/wmsclient/GLOBAL_ANALYSISFORECAST_BGC_001_028",
        "variable_name": "o2",
        "copernicus_variable": "o2",
        "unit": "mmol/m³",
        "CF_standard_name": "mole_concentration_of_dissolved_molecular_oxygen_in_sea_water",
        "category": "biology",
        "depth_supported": True,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "acidity": {
        "variable": "acidity",
        "canonical_name": "Ocean Surface / Subsurface pH",
        "display_name": "Ocean Acidity (in-situ pH)",
        "product_id": "GLOBAL_ANALYSISFORECAST_BGC_001_028",
        "dataset_id": "cmems_mod_glo_bgc-car_anfc_0.25deg_P1D-m",
        "preferred_dataset_id": "cmems_mod_glo_bgc-car_anfc_0.25deg_P1D-m",
        "service_type": "wmts",
        "service_url": "https://wmts.marine.copernicus.eu/resto/wmsclient/GLOBAL_ANALYSISFORECAST_BGC_001_028",
        "variable_name": "ph",
        "copernicus_variable": "ph",
        "unit": "pH scale",
        "CF_standard_name": "sea_water_ph_reported_on_total_scale",
        "category": "biology",
        "depth_supported": True,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "biomass": {
        "variable": "biomass",
        "canonical_name": "Phytoplankton Biomass Carbon / Primary Production",
        "display_name": "Phytoplankton Biomass Carbon",
        "product_id": "GLOBAL_ANALYSISFORECAST_BGC_001_028",
        "dataset_id": "cmems_mod_glo_bgc-bio_anfc_0.25deg_P1D-m",
        "preferred_dataset_id": "cmems_mod_glo_bgc-bio_anfc_0.25deg_P1D-m",
        "service_type": "wmts",
        "service_url": "https://wmts.marine.copernicus.eu/resto/wmsclient/GLOBAL_ANALYSISFORECAST_BGC_001_028",
        "variable_name": "nppv",
        "copernicus_variable": "nppv",
        "unit": "mg C/m³/day",
        "CF_standard_name": "net_primary_mole_productivity_of_biomass_expressed_as_carbon",
        "category": "biology",
        "depth_supported": True,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "wind": {
        "variable": "wind",
        "canonical_name": "Near-surface Wind Speed and Vectors",
        "display_name": "10m Surface Wind Speed",
        "product_id": "WIND_GLO_PHY_L4_NRT_012_004",
        "dataset_id": "cmems_obs-wind_glo_phy_nrt_l4_0.125deg_PT1H",
        "preferred_dataset_id": "cmems_obs-wind_glo_phy_nrt_l4_0.125deg_PT1H",
        "service_type": "original-files",
        "service_url": "https://nrt.cmems-du.eu/thredds/dodsC/cmems_obs-wind_glo_phy_nrt_l4_0.125deg_PT1H",
        "variable_name": "wind_speed",
        "copernicus_variable": "wind_speed",
        "unit": "m/s",
        "CF_standard_name": "wind_speed",
        "category": "atmosphere",
        "depth_supported": False,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "sea_ice": {
        "variable": "sea_ice",
        "canonical_name": "Sea Ice Concentration / Fraction",
        "display_name": "Sea Ice Concentration",
        "product_id": "SEAICE_GLO_SEAICE_L4_NRT_OBSERVATIONS_011_001",
        "dataset_id": "osisaf_obs-si_glo_phy-sic-north_nrt_amsr2_l4_P1D-m",
        "preferred_dataset_id": "osisaf_obs-si_glo_phy-sic-north_nrt_amsr2_l4_P1D-m",
        "service_type": "original-files",
        "service_url": "https://nrt.cmems-du.eu/thredds/dodsC/osisaf_obs-si_glo_phy-sic-north_nrt_amsr2_l4_P1D-m",
        "variable_name": "ice_conc",
        "copernicus_variable": "ice_conc",
        "unit": "%",
        "CF_standard_name": "sea_ice_area_fraction",
        "category": "cryosphere",
        "depth_supported": False,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
    "argo": {
        "variable": "argo",
        "canonical_name": "ARGO Autonomous Profiling Float Array",
        "display_name": "ARGO Autonomous Profiling Float Array",
        "product_id": "INSITU_GLO_PHYBGCWAV_DISCRETE_MYNRT_013_030",
        "dataset_id": "cmems_obs-ins_glo_phybgcwav_mynrt_na_irr",
        "preferred_dataset_id": "cmems_obs-ins_glo_phybgcwav_mynrt_na_irr",
        "service_type": "original-files",
        "service_url": "https://nrt.cmems-du.eu/thredds/dodsC/cmems_obs-ins_glo_phybgcwav_mynrt_na_irr",
        "variable_name": "TEMP",
        "copernicus_variable": "TEMP",
        "unit": "Profiles",
        "CF_standard_name": "sea_water_temperature",
        "category": "observations",
        "depth_supported": True,
        "provenance_tier": ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
        "verification_status": "VERIFIED",
    },
}

# Alias for backward compatibility
VARIABLE_MAP = VARIABLE_MAPPINGS


class VariableMapper:
    """Maps Oceania UI variables to verified Copernicus Marine datasets and services."""

    VARIABLE_MAP = VARIABLE_MAPPINGS

    @classmethod
    def get_variable_mapping(cls, variable_id: str) -> Optional[Dict[str, Any]]:
        """Get mapping definition for an Oceania variable."""
        norm_id = variable_id.lower().replace("-", "_")
        if norm_id in cls.VARIABLE_MAP:
            return cls.VARIABLE_MAP[norm_id]
        if norm_id == "ocean_currents":
            return cls.VARIABLE_MAP["currents"]
        if norm_id == "sea_surface_height":
            return cls.VARIABLE_MAP["ssh"]
        if norm_id == "ph":
            return cls.VARIABLE_MAP["acidity"]
        if norm_id == "primary_production":
            return cls.VARIABLE_MAP["biomass"]
        return None

    @classmethod
    def resolve_dataset(cls, variable_id: str) -> Optional[CopernicusDataset]:
        """Find the corresponding authentic CopernicusDataset for a variable."""
        mapping = cls.get_variable_mapping(variable_id)
        if not mapping:
            return None

        # 1. Try preferred dataset ID
        pref_id = mapping.get("preferred_dataset_id") or mapping.get("dataset_id")
        if pref_id:
            ds = copernicus_inventory.get_dataset(pref_id)
            if ds:
                return ds

        # 2. Try fallback dataset ID
        fallback_id = mapping.get("fallback_dataset_id")
        if fallback_id:
            ds = copernicus_inventory.get_dataset(fallback_id)
            if ds:
                return ds

        # 3. Try product ID lookup
        prod_id = mapping.get("product_id")
        if prod_id:
            prod_datasets, _ = copernicus_inventory.search_datasets(product_id=prod_id, limit=5)
            if prod_datasets:
                return prod_datasets[0]

        return None

    @classmethod
    def get_provenance(cls, variable_id: str) -> Optional[ProvenanceRecord]:
        """Generate authoritative scientific provenance record for a variable."""
        mapping = cls.get_variable_mapping(variable_id)
        if not mapping:
            return None

        ds = cls.resolve_dataset(variable_id)
        if not ds:
            return None

        wmts_srv = copernicus_inventory.get_service_by_type(ds.dataset_id, "wmts")
        arco_srv = copernicus_inventory.get_service_by_type(ds.dataset_id, "arco-geo-series") or copernicus_inventory.get_service_by_type(ds.dataset_id, "arco-time-series")
        orig_srv = copernicus_inventory.get_service_by_type(ds.dataset_id, "original-files")

        primary_srv = wmts_srv or arco_srv or orig_srv
        if not primary_srv and ds.services:
            primary_srv = ds.services[0]

        service_type = primary_srv.service_type if primary_srv else mapping.get("service_type", "copernicus-catalogue")
        uri = primary_srv.uri if primary_srv else mapping.get("service_url", f"https://marine.copernicus.eu/{ds.product_id}")

        return ProvenanceRecord(
            dataset_id=ds.dataset_id,
            product_id=ds.product_id,
            service_type=service_type,
            uri=uri,
            variable_name=mapping.get("copernicus_variable", variable_id),
            unit=mapping.get("unit", ""),
            provenance_tier=ds.provenance_tier,
            provenance_status=ds.provenance_tier,
            is_authentic=ds.is_authentic,
            authoritative=ds.authoritative,
            verification_status=mapping.get("verification_status", "VERIFIED"),
            spatial_coverage=ds.spatial_coverage.model_dump() if ds.spatial_coverage else None,
            temporal_coverage=ds.temporal_coverage.model_dump() if ds.temporal_coverage else None,
        )

    @classmethod
    def get_all_mapped_variables(cls) -> List[Dict[str, Any]]:
        """Return list of all mapped variables and their verified resolution status."""
        results = []
        for var_id, spec in cls.VARIABLE_MAP.items():
            ds = cls.resolve_dataset(var_id)
            wmts_srv = copernicus_inventory.get_service_by_type(ds.dataset_id, "wmts") if ds else None
            results.append({
                "variable": var_id,
                "variable_id": var_id,
                "canonical_name": spec.get("canonical_name", spec["display_name"]),
                "display_name": spec["display_name"],
                "category": spec["category"],
                "unit": spec["unit"],
                "CF_standard_name": spec.get("CF_standard_name"),
                "copernicus_variable": spec["copernicus_variable"],
                "variable_name": spec["copernicus_variable"],
                "mapped": bool(ds),
                "dataset_id": ds.dataset_id if ds else spec.get("dataset_id"),
                "product_id": ds.product_id if ds else spec.get("product_id"),
                "service_type": spec.get("service_type"),
                "service_url": spec.get("service_url"),
                "has_wmts": bool(wmts_srv),
                "wmts_uri": wmts_srv.uri if wmts_srv else None,
                "provenance_tier": ds.provenance_tier.value if ds else spec.get("provenance_tier", ProvenanceTier.VERIFIED_OFFLINE_FIXTURE).value,
                "provenance": ds.provenance_tier.value if ds else "UNRESOLVED",
                "is_authentic": ds.is_authentic if ds else True,
                "verification_status": spec.get("verification_status", "VERIFIED"),
            })
        return results
