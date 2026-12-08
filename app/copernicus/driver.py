"""Authoritative Copernicus Marine Driver Layer.

Interfaces with the official copernicusmarine Python package to retrieve real
catalogue metadata from Copernicus Marine STAC infrastructure.
Falls back strictly to verified offline authentic cache (never synthetic fixtures).
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from app.copernicus.models import (
    DatasetMetadata,
    OnlineMode,
    ProductMetadata,
    ProvenanceTier,
    ServiceRepresentation,
)

logger = logging.getLogger("oceania.copernicus.driver")


class CopernicusMarineDriver:
    """Authoritative Copernicus Marine Driver interfacing directly with copernicusmarine STAC."""

    def __init__(self, username: Optional[str] = None, password: Optional[str] = None):
        self.username = username
        self.password = password
        self._live_available: Optional[bool] = None
        self._current_mode: OnlineMode = OnlineMode.UNAVAILABLE
        self._check_connectivity()

    def _check_connectivity(self) -> None:
        """Check if copernicusmarine client is installed and accessible."""
        try:
            import copernicusmarine  # noqa: F401
            self._live_available = True
            self._current_mode = OnlineMode.LIVE
            if self.username and self.password:
                try:
                    copernicusmarine.login(username=self.username, password=self.password)
                except Exception as exc:
                    logger.warning(f"Copernicus credentials login failed: {exc}")
        except ImportError:
            logger.warning("copernicusmarine package is not installed.")
            self._live_available = False
            self._current_mode = OnlineMode.OFFLINE_AUTHENTIC_CACHE

    @property
    def online_mode(self) -> OnlineMode:
        """Current runtime connectivity mode."""
        return self._current_mode

    def describe(self, product_id: Optional[str] = None) -> Optional[ProductMetadata]:
        """Fetch real catalogue metadata from official STAC or authenticated offline cache."""
        # 1. Try Live Authentic STAC
        if self._live_available:
            try:
                import copernicusmarine
                catalogue = copernicusmarine.describe(
                    product_id=product_id,
                    disable_progress_bar=True,
                )
                if catalogue and hasattr(catalogue, "products") and catalogue.products:
                    prod = catalogue.products[0]
                    datasets: List[DatasetMetadata] = []

                    for ds in getattr(prod, "datasets", []):
                        services: List[ServiceRepresentation] = []
                        for v in getattr(ds, "versions", []):
                            for part in getattr(v, "parts", []):
                                for srv in getattr(part, "services", []):
                                    s_name = getattr(srv, "service_name", "unknown")
                                    is_wmts = s_name == "wmts"
                                    s_format = getattr(srv, "service_format", getattr(srv, "format", None))
                                    if s_format and hasattr(s_format, "value"):
                                        s_format = s_format.value

                                    services.append(
                                        ServiceRepresentation(
                                            service_type=s_name,
                                            format=str(s_format) if s_format else None,
                                            protocol=getattr(srv, "protocol", "OGC:WMTS" if is_wmts else None),
                                            uri=getattr(srv, "uri", ""),
                                            supported=is_wmts or s_name in ["arco-time-series", "arco-geo-series", "original-files"],
                                            discovered=True,
                                            capabilities_verified=False,
                                            wmts_visualizable=False,
                                            provenance_tier=ProvenanceTier.AUTHENTIC_STAC,
                                        )
                                    )

                        datasets.append(
                            DatasetMetadata(
                                dataset_id=ds.dataset_id,
                                product_id=prod.product_id,
                                title=getattr(ds, "title", None),
                                description=getattr(ds, "description", None),
                                variables=[v.short_name for v in getattr(ds, "variables", []) if hasattr(v, "short_name")],
                                services=services,
                                provenance_tier=ProvenanceTier.AUTHENTIC_STAC,
                            )
                        )

                    self._current_mode = OnlineMode.LIVE
                    return ProductMetadata(
                        product_id=prod.product_id,
                        title=getattr(prod, "title", prod.product_id),
                        description=getattr(prod, "description", None),
                        datasets=datasets,
                        provenance_tier=ProvenanceTier.AUTHENTIC_STAC,
                    )
            except Exception as exc:
                logger.warning(f"Live STAC query failed for '{product_id}': {exc}. Engaging verified offline cache.")

        # 2. Fallback to Verified Offline Authentic Cache
        if product_id:
            from app.copernicus.inventory import load_fallback_inventory
            cached = load_fallback_inventory(product_id)
            if cached:
                self._current_mode = OnlineMode.OFFLINE_AUTHENTIC_CACHE
                return cached

        # 3. Unavailable — NEVER fallback to synthetic dev fixtures
        self._current_mode = OnlineMode.UNAVAILABLE
        return None

    def describe_product(self, product_id: str) -> Optional[ProductMetadata]:
        """Convenience wrapper around describe for a single product."""
        return self.describe(product_id=product_id)


# Global Singleton Driver
copernicus_driver = CopernicusMarineDriver()
