"""Unit & Forensic Tests for Scientific Data Provenance and Synthetic Data Isolation (Prompt 3A)."""

import unittest
from fastapi.testclient import TestClient
from app.main import app
from app.copernicus.inventory import copernicus_inventory
from app.copernicus.mapping import VARIABLE_MAPPINGS, VariableMapper
from app.copernicus.models import ProvenanceTier, ProvenanceType
from app.argo.inventory import argo_inventory
from app.analytics.point_series import TimeSeriesAnalyzer
from app.analytics.profiles import ProfileAnalyzer
from app.analytics.cross_section import CrossSectionEngine
from app.analytics.comparison import ComparisonEngine

client = TestClient(app)


class ProvenanceIntegrityTestCase(unittest.TestCase):
    """Test scientific data provenance, authenticity classifications, and synthetic data isolation."""

    def test_copernicus_inventory_is_authentic(self):
        """Verify the active Copernicus catalogue is authentic and not synthetic."""
        summary = copernicus_inventory.get_summary()
        self.assertTrue(summary.is_authentic)
        self.assertIn(summary.provenance_tier, [ProvenanceTier.VERIFIED_OFFLINE_FIXTURE, ProvenanceTier.AUTHENTIC_FIXTURE, ProvenanceTier.AUTHENTIC_STAC])
        for prod in copernicus_inventory.products.values():
            self.assertTrue(prod.authoritative)
            self.assertTrue(prod.is_authentic)

    def test_all_13_variables_have_authentic_provenance(self):
        """Verify all 13 core Oceania variables have complete authentic provenance."""
        self.assertEqual(len(VARIABLE_MAPPINGS), 13)
        for var_id in VARIABLE_MAPPINGS.keys():
            prov = VariableMapper.get_provenance(var_id)
            self.assertIsNotNone(prov, f"Provenance missing for {var_id}")
            self.assertTrue(prov.authoritative, f"Variable {var_id} must be authoritative")
            self.assertTrue(prov.is_authentic, f"Variable {var_id} must be authentic")
            self.assertTrue(prov.product_id.startswith(("GLOBAL_", "SEAICE_", "SST_", "SEALEVEL_", "OCEANCOLOUR_", "WIND_", "INSITU_")))

    def test_synthetic_argo_is_explicitly_labeled(self):
        """Verify ARGO float inventory explicitly tags synthetic dev fixtures."""
        for fl in argo_inventory.floats.values():
            self.assertIn(fl.provenance_status, [ProvenanceType.SYNTHETIC_FIXTURE, ProvenanceType.SYNTHETIC_DEV_FIXTURE, ProvenanceType.SYNTHETIC])
            self.assertFalse(fl.authoritative)

    def test_nonexistent_profile_returns_404_not_fabricated_data(self):
        """Verify requesting a non-existent ARGO profile returns 404 rather than fabricating data."""
        res = client.get("/api/analytics/profile/nonexistent_float_9999999_99")
        self.assertEqual(res.status_code, 404)
        self.assertIn("could not be analyzed", res.json()["detail"])

    def test_timeseries_provenance_is_explicitly_derived(self):
        """Verify point time-series analytical responses are explicitly tagged as DERIVED."""
        res = client.post("/api/analytics/timeseries", json={
            "latitude": 35.0,
            "longitude": -40.0,
            "variable": "temperature",
            "depth_m": 0,
            "step_days": 15,
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["provenance_status"], "DERIVED")
        self.assertFalse(data["authoritative"])
        self.assertIn("provenance", data)
        self.assertEqual(data["provenance"]["provenance_status"], "DERIVED")

    def test_cross_section_provenance_is_explicitly_derived(self):
        """Verify transect cross-sections are explicitly tagged as DERIVED."""
        res = client.post("/api/analytics/cross-section", json={
            "transect_points": [
                {"lat": 30.0, "lon": -60.0},
                {"lat": 35.0, "lon": -40.0},
                {"lat": 40.0, "lon": -20.0},
            ],
            "variable": "salinity",
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["provenance_status"], "DERIVED")
        self.assertFalse(data["authoritative"])
        self.assertIn("provenance", data)

    def test_comparison_provenance_is_explicitly_derived(self):
        """Verify ARGO vs Copernicus model comparisons are explicitly tagged as DERIVED."""
        res = client.post("/api/analytics/compare", json={
            "profile_id": "6903240_184",
            "variable": "temperature",
            "spatial_tolerance_km": 50.0,
            "temporal_tolerance_hours": 24.0,
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["provenance_status"], "DERIVED")
        self.assertFalse(data["authoritative"])
        self.assertIn("provenance", data)


if __name__ == "__main__":
    unittest.main()
