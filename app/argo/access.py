"""ARGO Lazy Data Access & Quality Control Layer.

Provides on-demand retrieval of vertical CTD and BGC profiles with explicit provenance tagging.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.copernicus.models import ProvenanceType
from app.argo.inventory import argo_inventory
from app.argo.models import (
    ArgoMeasurement,
    ArgoProfile,
    ArgoProvenance,
    ArgoTrajectoryPoint,
)

logger = logging.getLogger("oceania.argo.access")


class ArgoAccessManager:
    """Lazy retriever for detailed profile measurements and trajectories."""

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = data_dir or (settings.DATA_DIR / "argo")
        self._cached_profiles: Dict[str, ArgoProfile] = {}

    def get_profile(self, profile_id: str) -> Optional[ArgoProfile]:
        """Retrieve full vertical measurements and QC flags for a single profile on demand."""
        if profile_id in self._cached_profiles:
            return self._cached_profiles[profile_id]

        profiles_file = self.data_dir / "sample_profiles.json"
        if not profiles_file.exists():
            profiles_file = self.data_dir / "fixtures" / "synthetic" / "sample_profiles_synthetic.json"

        if not profiles_file.exists():
            logger.warning(f"ARGO profile measurements file not found at {profiles_file}")
            header = argo_inventory.profiles_index.get(profile_id)
            return header

        try:
            with open(profiles_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            is_synth = data.get("provenance_status") == "SYNTHETIC" or data.get("is_synthetic", True)
            prov_type = ProvenanceType.SYNTHETIC_FIXTURE if is_synth else ProvenanceType.AUTHENTIC_FIXTURE

            profiles_map = data.get("profiles", {})
            if profile_id in profiles_map:
                p_dict = profiles_map[profile_id]
                measurements = [ArgoMeasurement(**m) for m in p_dict.get("measurements", [])]
                prov_dict = p_dict.get("provenance")
                prov = ArgoProvenance(**prov_dict) if prov_dict else None
                if prov:
                    prov.provenance_status = prov_type
                    prov.authoritative = not is_synth

                profile = ArgoProfile(
                    profile_id=p_dict["profile_id"],
                    platform_id=p_dict["platform_id"],
                    cycle_number=p_dict["cycle_number"],
                    time=p_dict["time"],
                    latitude=p_dict["latitude"],
                    longitude=p_dict["longitude"],
                    data_mode=p_dict.get("data_mode", "D"),
                    max_pressure_dbar=p_dict.get("max_pressure_dbar", 2000.0),
                    measurements_count=len(measurements),
                    measurements=measurements,
                    provenance=prov,
                    provenance_status=prov_type,
                    authoritative=not is_synth,
                )
                self._cached_profiles[profile_id] = profile
                return profile
            else:
                # Return profile header from index if present, else None
                return argo_inventory.profiles_index.get(profile_id)
        except Exception as e:
            logger.error(f"Error loading ARGO profile {profile_id}: {e}", exc_info=True)
            return None

    def get_trajectory(self, platform_id: str) -> List[ArgoTrajectoryPoint]:
        """Retrieve multi-cycle drift track for a float platform."""
        return argo_inventory.get_trajectory(platform_id)


# Global Singleton Instance
argo_access = ArgoAccessManager()
