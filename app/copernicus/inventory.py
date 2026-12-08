"""Copernicus Marine Inventory Manager & Indexing Engine.

Loads, indexes, filters, and searches authentic Copernicus catalogue inventory losslessly.
Supports fallback fixture retrieval for offline driver operation and dynamic STAC synchronization.
"""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings
from app.copernicus.models import (
    CopernicusDataset,
    CopernicusProduct,
    CopernicusService,
    DatasetMetadata,
    InventorySummary,
    OnlineMode,
    ProductMetadata,
    ProvenanceTier,
    ServiceRepresentation,
)

logger = logging.getLogger("oceania.copernicus.inventory")


class CopernicusInventoryManager:
    """Singleton Manager for loading and querying Copernicus Marine Inventory."""

    def __init__(self, metadata_dir: Optional[Path] = None):
        self.metadata_dir = metadata_dir or (settings.BASE_DIR / "metadata" / "copernicus")
        self.products: Dict[str, CopernicusProduct] = {}
        self.datasets: Dict[str, CopernicusDataset] = {}
        self.services_by_id: Dict[str, CopernicusService] = {}

        # Indexing for high-performance retrieval
        self._datasets_by_product: Dict[str, List[str]] = defaultdict(list)
        self._datasets_by_variable: Dict[str, List[str]] = defaultdict(list)
        self._datasets_by_service_type: Dict[str, List[str]] = defaultdict(list)
        self._datasets_by_format: Dict[str, List[str]] = defaultdict(list)
        self._products_by_domain: Dict[str, List[str]] = defaultdict(list)

        self._is_loaded = False
        self._current_online_mode: OnlineMode = OnlineMode.OFFLINE_AUTHENTIC_CACHE
        self.load_inventory()

    def load_inventory(self) -> bool:
        """Load and index catalogue and dataset inventories strictly from authentic fixtures."""
        # 1. Look for authentic fixtures
        auth_cat = self.metadata_dir / "fixtures" / "authentic" / "authentic_catalogue.json"
        auth_inv = self.metadata_dir / "fixtures" / "authentic" / "authentic_inventory.json"

        cat_file = auth_cat if auth_cat.exists() else (self.metadata_dir / "catalogue_complete.json")
        inv_file = auth_inv if auth_inv.exists() else (self.metadata_dir / "dataset_inventory.json")

        if not cat_file.exists() or not inv_file.exists():
            logger.warning(f"Authentic Copernicus metadata files not found at {self.metadata_dir}")
            self._current_online_mode = OnlineMode.UNAVAILABLE
            return False

        try:
            with open(cat_file, "r", encoding="utf-8") as f:
                cat_data = json.load(f)

            with open(inv_file, "r", encoding="utf-8") as f:
                inv_data = json.load(f)

            # Security Guard: NEVER load synthetic fixtures as scientific runtime
            if cat_data.get("provenance_tier") == "synthetic_dev_fixture" or cat_data.get("is_synthetic"):
                logger.error("Attempted to load synthetic fixture into scientific runtime! Aborting load.")
                self._current_online_mode = OnlineMode.UNAVAILABLE
                return False

            # Clear existing indices
            self.products.clear()
            self.datasets.clear()
            self.services_by_id.clear()
            self._datasets_by_product.clear()
            self._datasets_by_variable.clear()
            self._datasets_by_service_type.clear()
            self._datasets_by_format.clear()
            self._products_by_domain.clear()

            # Index Products
            for p_dict in cat_data.get("products", []):
                prod = CopernicusProduct(**p_dict)
                self.products[prod.product_id] = prod
                if prod.domain:
                    self._products_by_domain[prod.domain].append(prod.product_id)

            # Index Datasets & Services
            for d_dict in inv_data.get("datasets", []):
                dataset = CopernicusDataset(**d_dict)
                self.datasets[dataset.dataset_id] = dataset

                # Cross-reference with product
                self._datasets_by_product[dataset.product_id].append(dataset.dataset_id)

                # Variable index
                for var_name in dataset.variables:
                    self._datasets_by_variable[var_name.lower()].append(dataset.dataset_id)

                # Service index
                for srv in dataset.services:
                    self.services_by_id[srv.service_id] = srv
                    self._datasets_by_service_type[srv.service_type.lower()].append(dataset.dataset_id)
                    self._datasets_by_format[srv.format.lower()].append(dataset.dataset_id)

            self._is_loaded = True
            self._current_online_mode = OnlineMode.OFFLINE_AUTHENTIC_CACHE
            logger.info(
                f"Copernicus Authentic Inventory loaded: {len(self.products)} products, "
                f"{len(self.datasets)} datasets, {len(self.services_by_id)} services."
            )
            return True
        except Exception as e:
            logger.error(f"Failed to load Copernicus authentic inventory: {e}", exc_info=True)
            self._current_online_mode = OnlineMode.UNAVAILABLE
            return False

    @property
    def is_loaded(self) -> bool:
        return self._is_loaded

    @property
    def online_mode(self) -> OnlineMode:
        return self._current_online_mode

    def get_product(self, product_id: str) -> Optional[CopernicusProduct]:
        """Retrieve a catalogue product by product_id."""
        return self.products.get(product_id)

    def get_dataset(self, dataset_id: str) -> Optional[CopernicusDataset]:
        """Retrieve a dataset by dataset_id."""
        return self.datasets.get(dataset_id)

    def get_dataset_services(self, dataset_id: str) -> List[CopernicusService]:
        """Retrieve all services available for a given dataset."""
        ds = self.get_dataset(dataset_id)
        return ds.services if ds else []

    def get_service_by_type(self, dataset_id: str, service_type: str) -> Optional[CopernicusService]:
        """Find a specific service representation for a dataset."""
        services = self.get_dataset_services(dataset_id)
        st_lower = service_type.lower()
        for srv in services:
            if srv.service_type.lower() == st_lower:
                return srv
        return None

    def search_datasets(
        self,
        query: Optional[str] = None,
        variable: Optional[str] = None,
        service_type: Optional[str] = None,
        format_type: Optional[str] = None,
        product_id: Optional[str] = None,
        domain: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[CopernicusDataset], int]:
        """Search and filter datasets with pagination support."""
        if not self._is_loaded:
            return [], 0

        candidate_ids = set(self.datasets.keys())

        if product_id:
            candidate_ids &= set(self._datasets_by_product.get(product_id, []))

        if variable:
            candidate_ids &= set(self._datasets_by_variable.get(variable.lower(), []))

        if service_type:
            candidate_ids &= set(self._datasets_by_service_type.get(service_type.lower(), []))

        if format_type:
            candidate_ids &= set(self._datasets_by_format.get(format_type.lower(), []))

        if domain:
            matching_products = set(self._products_by_domain.get(domain, []))
            domain_ds_ids = set()
            for pid in matching_products:
                domain_ds_ids.update(self._datasets_by_product.get(pid, []))
            candidate_ids &= domain_ds_ids

        # Query text match
        results: List[CopernicusDataset] = []
        q_lower = query.lower().strip() if query else None

        for ds_id in candidate_ids:
            ds = self.datasets[ds_id]
            if q_lower:
                match = (
                    q_lower in ds.dataset_id.lower()
                    or q_lower in ds.title.lower()
                    or (ds.description and q_lower in ds.description.lower())
                    or any(q_lower in v.lower() for v in ds.variables)
                )
                if not match:
                    continue
            results.append(ds)

        results.sort(key=lambda d: d.dataset_id)
        total_count = len(results)
        paginated_results = results[offset : offset + limit]

        return paginated_results, total_count

    def get_summary(self) -> InventorySummary:
        """Generate comprehensive inventory statistics derived dynamically from loaded authentic records."""
        services_by_type = defaultdict(int)
        services_by_format = defaultdict(int)
        products_by_domain = defaultdict(int)
        supported_count = 0
        unsupported_count = 0

        for srv in self.services_by_id.values():
            services_by_type[srv.service_type] += 1
            services_by_format[srv.format] += 1
            if srv.supported:
                supported_count += 1
            else:
                unsupported_count += 1

        for prod in self.products.values():
            if prod.domain:
                products_by_domain[prod.domain] += 1

        return InventorySummary(
            total_products=len(self.products),
            total_datasets=len(self.datasets),
            total_services=len(self.services_by_id),
            supported_services=supported_count,
            unsupported_services=unsupported_count,
            services_by_type=dict(services_by_type),
            services_by_format=dict(services_by_format),
            products_by_domain=dict(products_by_domain),
            provenance_tier=ProvenanceTier.VERIFIED_OFFLINE_FIXTURE,
            is_authentic=True,
            online_mode=self._current_online_mode,
        )

    def sync_stac_catalogue(self) -> Dict[str, Any]:
        """Dynamically synchronize authentic catalogue from live Copernicus STAC."""
        try:
            from scripts.sync_copernicus_stac import sync_authentic_catalogue
            report = sync_authentic_catalogue()
            self.load_inventory()
            self._current_online_mode = OnlineMode.LIVE
            return {"status": "SUCCESS", "report": report}
        except Exception as exc:
            logger.error(f"Live STAC sync failed: {exc}")
            return {"status": "FAILED", "error": str(exc)}


def load_fallback_inventory(product_id: str) -> Optional[ProductMetadata]:
    """Load product metadata from verified offline fixture when live STAC call fails."""
    prod = copernicus_inventory.get_product(product_id)
    if not prod:
        return None

    dataset_models: List[DatasetMetadata] = []
    ds_ids = copernicus_inventory._datasets_by_product.get(product_id, [])

    for ds_id in ds_ids:
        ds = copernicus_inventory.get_dataset(ds_id)
        if not ds:
            continue

        services = [
            ServiceRepresentation(
                service_type=srv.service_type,
                format=srv.format,
                protocol=srv.protocol,
                uri=srv.uri,
                supported=srv.supported,
                unsupported_reason=srv.unsupported_reason,
                discovered=srv.discovered,
                capabilities_verified=srv.capabilities_verified,
                wmts_visualizable=srv.wmts_visualizable,
                native_download_available=srv.native_download_available,
                provenance_tier=srv.provenance_tier,
                is_authentic=srv.is_authentic,
                metadata=srv.metadata,
            )
            for srv in ds.services
        ]

        dataset_models.append(
            DatasetMetadata(
                dataset_id=ds.dataset_id,
                product_id=ds.product_id,
                title=ds.title,
                description=ds.description,
                variables=ds.variables,
                time_coverage_start=ds.temporal_coverage.start if ds.temporal_coverage else None,
                time_coverage_end=ds.temporal_coverage.end if ds.temporal_coverage else None,
                spatial_bounds={
                    "west": ds.spatial_coverage.bbox[0],
                    "south": ds.spatial_coverage.bbox[1],
                    "east": ds.spatial_coverage.bbox[2],
                    "north": ds.spatial_coverage.bbox[3],
                } if ds.spatial_coverage else None,
                services=services,
                provenance_tier=ds.provenance_tier,
                is_authentic=ds.is_authentic,
            )
        )

    return ProductMetadata(
        product_id=prod.product_id,
        title=prod.title,
        description=prod.description,
        datasets=dataset_models,
        provenance_tier=prod.provenance_tier,
        is_authentic=prod.is_authentic,
    )


# Global Singleton Instance
copernicus_inventory = CopernicusInventoryManager()
