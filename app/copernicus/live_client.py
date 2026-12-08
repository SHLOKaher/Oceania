"""Live Copernicus Marine Service Catalogue Client & Version Resolver.

Provides versioned dataset ID resolution via known version registry
and copernicusmarine.describe() with in-memory caching and honest fallback.
"""

from __future__ import annotations

import logging
import re
from typing import Dict, Optional, Tuple

logger = logging.getLogger("oceania.copernicus.live_client")

# Pre-seeded known operational versions for instant resolution
_KNOWN_VERSIONS: Dict[Tuple[str, str], str] = {
    ("GLOBAL_ANALYSISFORECAST_PHY_001_024", "cmems_mod_glo_phy-thetao_anfc_0.083deg_P1D-m"): "cmems_mod_glo_phy-thetao_anfc_0.083deg_P1D-m_202406",
    ("GLOBAL_ANALYSISFORECAST_PHY_001_024", "cmems_mod_glo_phy-so_anfc_0.083deg_P1D-m"): "cmems_mod_glo_phy-so_anfc_0.083deg_P1D-m_202406",
    ("GLOBAL_ANALYSISFORECAST_PHY_001_024", "cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m"): "cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m_202406",
    ("GLOBAL_ANALYSISFORECAST_PHY_001_024", "cmems_mod_glo_phy_anfc_0.083deg_P1D-m"): "cmems_mod_glo_phy_anfc_0.083deg_P1D-m_202406",
    ("GLOBAL_ANALYSISFORECAST_WAV_001_027", "cmems_mod_glo_wav_anfc_0.083deg_PT3H-i"): "cmems_mod_glo_wav_anfc_0.083deg_PT3H-i_202406",
}

# Runtime dynamic cache: (product_id, base_dataset_id) -> versioned_dataset_id
_VERSION_CACHE: Dict[Tuple[str, str], str] = dict(_KNOWN_VERSIONS)


def resolve_versioned_dataset_id(product_id: str, base_dataset_id: str) -> Tuple[str, bool]:
    """Resolve the authentic version-suffixed dataset ID from Copernicus Marine live catalogue.

    Returns:
        (resolved_dataset_id, is_version_resolved: bool)
    """
    cache_key = (product_id, base_dataset_id)
    if cache_key in _VERSION_CACHE:
        return _VERSION_CACHE[cache_key], True

    # If the base ID already contains a 6-digit version suffix (e.g. _202406, _202411), it is already versioned
    if re.search(r"_\d{6}$", base_dataset_id):
        _VERSION_CACHE[cache_key] = base_dataset_id
        return base_dataset_id, True

    try:
        import copernicusmarine

        cat = copernicusmarine.describe(contains=[product_id])
        if cat and hasattr(cat, "products"):
            for prod in cat.products:
                if prod.product_id == product_id and hasattr(prod, "datasets"):
                    for ds in prod.datasets:
                        ds_id = getattr(ds, "dataset_id", "")
                        if ds_id.startswith(base_dataset_id):
                            _VERSION_CACHE[cache_key] = ds_id
                            logger.info(f"Resolved live versioned dataset ID: {base_dataset_id} -> {ds_id}")
                            return ds_id, True
    except Exception as exc:
        logger.warning(f"Could not resolve live dataset version for '{base_dataset_id}' via copernicusmarine: {exc}")

    # Honest fallback: return base dataset ID without fabricating a version
    return base_dataset_id, False
