"""ARGO Vertical Profile Analytics Engine.

Processes ARGO vertical profile measurements, derives pressure/depth ranges,
preserves QC flags and data modes, and organizes variable depth curves with explicit provenance.
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from app.argo.access import argo_access
from app.argo.inventory import argo_inventory
from app.analytics.models import ProfileAnalysis, VerticalProfilePoint
from app.analytics.provenance import AnalyticsProvenanceBuilder
from app.analytics.selection import SelectionManager

logger = logging.getLogger("oceania.analytics.profiles")


class ProfileAnalyzer:
    """Analytical processor for ARGO vertical profiling curves."""

    VARIABLE_UNITS = {
        "temperature": "°C",
        "salinity": "PSU",
        "oxygen": "µmol/kg",
        "chlorophyll": "mg/m³",
    }

    @classmethod
    def analyze_profile(cls, profile_id: str) -> Optional[ProfileAnalysis]:
        """Inspect and structure an ARGO vertical profile lazily."""
        profile = argo_access.get_profile(profile_id)
        if not profile:
            logger.warning(f"Profile {profile_id} not found.")
            return None

        measurements = profile.measurements or []
        if not measurements:
            logger.warning(f"Profile {profile_id} has no vertical measurements.")
            return None

        # Derive actual pressure domain from genuine measurements
        pressures = [m.pressure_dbar for m in measurements]
        min_pres = min(pressures) if pressures else 0.0
        max_pres = max(pressures) if pressures else 2000.0

        # Discover which variables actually have measurements in this profile
        has_temp = any(m.temperature_c is not None for m in measurements)
        has_sal = any(m.salinity_psu is not None for m in measurements)
        has_o2 = any(m.oxygen_umol_kg is not None for m in measurements)
        has_chl = any(m.chlorophyll_mg_m3 is not None for m in measurements)

        variables_available = []
        profiles_by_variable: Dict[str, List[VerticalProfilePoint]] = {}

        if has_temp:
            variables_available.append("temperature")
            profiles_by_variable["temperature"] = [
                VerticalProfilePoint(
                    pressure_dbar=m.pressure_dbar,
                    depth_m=SelectionManager.pressure_to_depth_m(m.pressure_dbar, profile.latitude),
                    value=m.temperature_c,
                    unit=cls.VARIABLE_UNITS["temperature"],
                    qc_flag=m.temp_qc,
                    data_mode=profile.data_mode,
                    source="ARGO",
                    is_missing=m.temperature_c is None,
                )
                for m in measurements
                if m.temperature_c is not None
            ]

        if has_sal:
            variables_available.append("salinity")
            profiles_by_variable["salinity"] = [
                VerticalProfilePoint(
                    pressure_dbar=m.pressure_dbar,
                    depth_m=SelectionManager.pressure_to_depth_m(m.pressure_dbar, profile.latitude),
                    value=m.salinity_psu,
                    unit=cls.VARIABLE_UNITS["salinity"],
                    qc_flag=m.sal_qc,
                    data_mode=profile.data_mode,
                    source="ARGO",
                    is_missing=m.salinity_psu is None,
                )
                for m in measurements
                if m.salinity_psu is not None
            ]

        if has_o2:
            variables_available.append("oxygen")
            profiles_by_variable["oxygen"] = [
                VerticalProfilePoint(
                    pressure_dbar=m.pressure_dbar,
                    depth_m=SelectionManager.pressure_to_depth_m(m.pressure_dbar, profile.latitude),
                    value=m.oxygen_umol_kg,
                    unit=cls.VARIABLE_UNITS["oxygen"],
                    qc_flag=m.doxy_qc if m.doxy_qc is not None else 1,
                    data_mode=profile.data_mode,
                    source="ARGO",
                    is_missing=m.oxygen_umol_kg is None,
                )
                for m in measurements
                if m.oxygen_umol_kg is not None
            ]

        if has_chl:
            variables_available.append("chlorophyll")
            profiles_by_variable["chlorophyll"] = [
                VerticalProfilePoint(
                    pressure_dbar=m.pressure_dbar,
                    depth_m=SelectionManager.pressure_to_depth_m(m.pressure_dbar, profile.latitude),
                    value=m.chlorophyll_mg_m3,
                    unit=cls.VARIABLE_UNITS["chlorophyll"],
                    qc_flag=m.chl_qc if m.chl_qc is not None else 1,
                    data_mode=profile.data_mode,
                    source="ARGO",
                    is_missing=m.chlorophyll_mg_m3 is None,
                )
                for m in measurements
                if m.chlorophyll_mg_m3 is not None
            ]

        # Retrieve float platform metadata for provenance
        fl = argo_inventory.get_float(profile.platform_id)
        dac = fl.dac if fl else "coriolis"
        doi = fl.doi if fl and fl.doi else f"https://doi.org/10.17882/42182#{profile.platform_id}"
        gdac_url = profile.provenance.gdac_url if profile.provenance else f"https://data-argo.ifremer.fr/dac/{dac}/{profile.platform_id}/profiles/D{profile.platform_id}_{profile.cycle_number:03d}.nc"

        is_auth = profile.authoritative
        prov_status = profile.provenance_status.value if hasattr(profile.provenance_status, "value") else str(profile.provenance_status)

        provenance = AnalyticsProvenanceBuilder.build_profile_provenance(
            profile_id=profile_id,
            platform_id=profile.platform_id,
            dac=dac,
            gdac_url=gdac_url,
            doi=doi,
            provenance_status=prov_status,
            authoritative=is_auth,
        )

        return ProfileAnalysis(
            platform_id=profile.platform_id,
            wmo_number=profile.platform_id,
            cycle_number=profile.cycle_number,
            profile_id=profile_id,
            time=profile.time,
            latitude=profile.latitude,
            longitude=profile.longitude,
            data_mode=profile.data_mode,
            min_pressure_dbar=min_pres,
            max_pressure_dbar=max_pres,
            variables_available=variables_available,
            profiles_by_variable=profiles_by_variable,
            provenance_status=prov_status,
            authoritative=is_auth,
            provenance=provenance,
        )
