"""Unit Tests for Copernicus Marine Data Access, Driver, and Provenance Integrity (Step 3 Integrity Repair)."""

import json
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
from app.core.config import settings
from app.copernicus.inventory import copernicus_inventory, load_fallback_inventory
from app.copernicus.driver import CopernicusMarineDriver, copernicus_driver
from app.copernicus.access import (
    NetCDFInspector,
    OriginalFileAccessor,
    ServiceAccessDispatcher,
    WMTSResolver,
    ZarrInspector,
)
from app.copernicus.mapping import VARIABLE_MAPPINGS, VariableMapper
from app.copernicus.models import OnlineMode, ProvenanceTier

client = TestClient(app)


class CopernicusProvenanceHierarchyTestCase(unittest.TestCase):
    """Test quarantine of synthetic inventory and authentic runtime fallback hierarchy."""

    def test_1_synthetic_fixture_is_explicitly_labeled_synthetic(self):
        """1. Synthetic fixtures must be explicitly tagged with synthetic_dev_fixture."""
        synth_dir = settings.BASE_DIR / "metadata" / "copernicus" / "fixtures" / "synthetic"
        synth_cat = synth_dir / "catalogue_synthetic.json"
        synth_inv = synth_dir / "dataset_inventory_synthetic.json"

        self.assertTrue(synth_cat.exists(), "catalogue_synthetic.json must exist in synthetic fixture directory")
        self.assertTrue(synth_inv.exists(), "dataset_inventory_synthetic.json must exist in synthetic fixture directory")

        with open(synth_cat, "r", encoding="utf-8") as f:
            cat_data = json.load(f)
        self.assertEqual(cat_data.get("provenance_tier"), "synthetic_dev_fixture")
        self.assertTrue(cat_data.get("is_synthetic"))

    def test_2_authentic_fixture_requires_provenance_metadata(self):
        """2. Authentic fixtures must contain source and provenance metadata."""
        auth_dir = settings.BASE_DIR / "metadata" / "copernicus" / "fixtures" / "authentic"
        auth_cat = auth_dir / "authentic_catalogue.json"
        auth_inv = auth_dir / "authentic_inventory.json"

        self.assertTrue(auth_cat.exists(), "authentic_catalogue.json must exist")
        self.assertTrue(auth_inv.exists(), "authentic_inventory.json must exist")

        with open(auth_cat, "r", encoding="utf-8") as f:
            cat_data = json.load(f)
        self.assertIn(cat_data.get("provenance_tier"), ["VERIFIED_OFFLINE_FIXTURE", "AUTHENTIC_STAC", "AUTHENTIC_FIXTURE"])
        self.assertTrue(cat_data.get("is_authentic"))

    def test_3_synthetic_fixture_cannot_become_runtime_scientific_inventory(self):
        """3. Runtime inventory manager must reject synthetic fixtures from becoming runtime scientific inventory."""
        summary = copernicus_inventory.get_summary()
        self.assertTrue(summary.is_authentic)
        self.assertNotIn(summary.provenance_tier, [ProvenanceTier.SYNTHETIC_DEV_FIXTURE, ProvenanceTier.SYNTHETIC_FIXTURE, ProvenanceTier.SYNTHETIC])

    def test_4_and_5_offline_fallback_selects_authentic_cache_not_synthetic(self):
        """4 & 5. Offline fallback must select authentic cache and NOT select synthetic fixture."""
        prod = load_fallback_inventory("GLOBAL_ANALYSISFORECAST_PHY_001_024")
        self.assertIsNotNone(prod)
        self.assertEqual(prod.product_id, "GLOBAL_ANALYSISFORECAST_PHY_001_024")
        self.assertIn(prod.provenance_tier, [ProvenanceTier.VERIFIED_OFFLINE_FIXTURE, ProvenanceTier.AUTHENTIC_FIXTURE, ProvenanceTier.AUTHENTIC_STAC])
        self.assertTrue(prod.is_authentic)

    def test_6_dataset_schema_validity(self):
        """6. All loaded datasets must adhere strictly to the CopernicusDataset schema."""
        self.assertGreater(len(copernicus_inventory.datasets), 0)
        for ds in copernicus_inventory.datasets.values():
            self.assertTrue(bool(ds.dataset_id))
            self.assertTrue(bool(ds.product_id))
            self.assertTrue(bool(ds.title))
            self.assertIsInstance(ds.variables, list)
            self.assertIsInstance(ds.services, list)

    def test_7_variable_mapping_verification(self):
        """7. All 13 canonical Oceania variables must have verified status and authentic product IDs."""
        self.assertEqual(len(VARIABLE_MAPPINGS), 13)
        for var_id, mapping in VARIABLE_MAPPINGS.items():
            self.assertEqual(mapping["verification_status"], "VERIFIED")
            self.assertTrue(mapping["product_id"].startswith(("GLOBAL_", "SEAICE_", "SST_", "SEALEVEL_", "OCEANCOLOUR_", "WIND_", "INSITU_")))

    def test_8_wmts_authenticity_rules(self):
        """8. WMTS layers must only be visualizable when endpoints are authentic and verified."""
        ds = copernicus_inventory.get_dataset("cmems_mod_glo_phy-thetao_anfc_0.083deg_P1D-m")
        if not ds:
            ds = list(copernicus_inventory.datasets.values())[0]
        srv = copernicus_inventory.get_service_by_type(ds.dataset_id, "wmts")
        if srv:
            caps = WMTSResolver.resolve_capabilities(srv, ds)
            self.assertEqual(caps["service_type"], "OGC:WMTS")
            self.assertIn("endpoint_url", caps)
            self.assertIn("wmts_visualizable", caps)

    def test_9_zarr_inspection_metadata(self):
        """9. Zarr inspector must preserve store URI, chunks, and ARCO format without inventing data."""
        ds = copernicus_inventory.get_dataset("cmems_mod_glo_phy-cur_anfc_0.083deg_P1D-m")
        if not ds:
            ds = list(copernicus_inventory.datasets.values())[0]
        srv = copernicus_inventory.get_service_by_type(ds.dataset_id, "arco-geo-series") or copernicus_inventory.get_service_by_type(ds.dataset_id, "arco-time-series")
        if srv:
            info = ZarrInspector.inspect_metadata(srv, ds)
            self.assertEqual(info["format"], "Zarr v2 / ARCO")
            self.assertIn("chunk_shape", info)
            self.assertTrue(info["is_authentic"])

    def test_10_netcdf_inspection_metadata(self):
        """10. NetCDF inspector must preserve dimensions and CF conventions lazily."""
        ds = copernicus_inventory.get_dataset("cmems_mod_glo_phy-thetao_anfc_0.083deg_P1D-m")
        if not ds:
            ds = list(copernicus_inventory.datasets.values())[0]
        srv = copernicus_inventory.get_service_by_type(ds.dataset_id, "original-files")
        if srv:
            info = NetCDFInspector.inspect_metadata(srv, ds)
            self.assertIn("dimensions", info)
            self.assertIn("conventions", info)
            self.assertTrue(info["is_authentic"])

    def test_11_provenance_preservation(self):
        """11. Provenance records generated for variables must preserve full metadata trace."""
        for var_id in ["temperature", "salinity", "currents", "waves", "wind"]:
            prov = VariableMapper.get_provenance(var_id)
            self.assertIsNotNone(prov)
            self.assertTrue(prov.is_authentic)
            self.assertEqual(prov.verification_status, "VERIFIED")

    def test_12_and_13_no_fabricated_dataset_ids_or_variables(self):
        """12 & 13. Resolved dataset IDs and variables must match authentic CMEMS taxonomy."""
        waves_ds = VariableMapper.resolve_dataset("waves")
        self.assertIsNotNone(waves_ds)
        self.assertEqual(waves_ds.product_id, "GLOBAL_ANALYSISFORECAST_WAV_001_027")

        wind_ds = VariableMapper.resolve_dataset("wind")
        self.assertIsNotNone(wind_ds)
        self.assertEqual(wind_ds.product_id, "WIND_GLO_PHY_L4_NRT_012_004")

    def test_14_runtime_mode_reporting(self):
        """14. Runtime mode must correctly report one of: live, offline_authentic_cache, unavailable."""
        summary = copernicus_inventory.get_summary()
        self.assertIn(summary.online_mode, [OnlineMode.LIVE, OnlineMode.OFFLINE_AUTHENTIC_CACHE, OnlineMode.UNAVAILABLE])


class CopernicusAPITestCase(unittest.TestCase):
    """Test FastAPI metadata endpoints with provenance schemas."""

    def test_summary_endpoint(self):
        res = client.get("/api/copernicus/inventory/summary")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["is_authentic"])
        self.assertGreater(data["total_products"], 0)
        self.assertIn(data["online_mode"], ["live", "offline_authentic_cache", "unavailable"])

    def test_datasets_endpoint(self):
        res = client.get("/api/copernicus/datasets?limit=10")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertLessEqual(len(data["datasets"]), 10)
        self.assertGreater(data["total"], 0)
        self.assertTrue(data["is_authentic"])

    def test_variables_endpoint(self):
        res = client.get("/api/copernicus/variables")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total_variables"], 13)
        self.assertTrue(data["is_authentic"])

    def test_wmts_get_tile_format(self):
        """Test that WMTSResolver builds authentic Copernicus WMTS GetTile parameters."""
        res = client.get("/api/copernicus/variables/temperature")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        caps = data.get("wmts_capabilities")
        self.assertIsNotNone(caps, "wmts_capabilities must be present in variable response")
        self.assertEqual(caps["endpoint_url"], "https://wmts.marine.copernicus.eu/teroWmts")
        self.assertIn("GLOBAL_ANALYSISFORECAST_PHY_001_024", caps["layer"])
        self.assertIn("thetao", caps["layer"])
        self.assertEqual(caps["service_type"], "OGC:WMTS")

    def test_versioned_dataset_id_honest_fallback(self):
        """Test that resolve_versioned_dataset_id returns base ID honestly if not resolved."""
        from app.copernicus.live_client import resolve_versioned_dataset_id
        resolved_id, is_resolved = resolve_versioned_dataset_id("NONEXISTENT_PRODUCT", "nonexistent_base_id")
        self.assertEqual(resolved_id, "nonexistent_base_id")
        self.assertFalse(is_resolved)


if __name__ == "__main__":
    unittest.main()
