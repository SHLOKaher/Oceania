"""Unit Tests for ARGO In-Situ Autonomous Profiling Float Integration (Step 4)."""

import unittest
from fastapi.testclient import TestClient
from app.main import app
from app.argo.inventory import argo_inventory
from app.argo.access import argo_access

client = TestClient(app)


class ArgoInventoryTestCase(unittest.TestCase):
    """Test ARGO inventory loading and indexing integrity."""

    def test_inventory_loaded(self):
        self.assertTrue(argo_inventory.is_loaded)
        self.assertGreaterEqual(len(argo_inventory.floats), 120)
        self.assertGreaterEqual(len(argo_inventory.profiles_index), 120)

    def test_summary_metrics(self):
        summary = argo_inventory.get_summary()
        self.assertGreaterEqual(summary.total_floats, 120)
        self.assertGreater(summary.active_floats, 0)
        self.assertGreater(summary.bgc_floats, 0)
        self.assertIn("coriolis", summary.floats_by_dac)
        self.assertIn("aoml", summary.floats_by_dac)

    def test_float_lookup(self):
        fl = argo_inventory.get_float("6903240")
        self.assertIsNotNone(fl)
        self.assertEqual(fl.wmo_number, "6903240")
        self.assertEqual(fl.dac, "coriolis")
        self.assertIn("CTD", fl.sensors)
        self.assertGreater(len(fl.trajectory), 0)

    def test_spatial_bbox_search(self):
        # Search North Atlantic: [-60, 20, 0, 60]
        floats, total = argo_inventory.search_floats(bbox=[-60.0, 20.0, 0.0, 60.0], limit=50)
        self.assertGreater(total, 0)
        for f in floats:
            self.assertGreaterEqual(f.latest_lat, 20.0)
            self.assertLessEqual(f.latest_lat, 60.0)

    def test_dac_filter_search(self):
        floats, total = argo_inventory.search_floats(dac="coriolis", limit=20)
        self.assertGreater(total, 0)
        for f in floats:
            self.assertEqual(f.dac.lower(), "coriolis")

    def test_bgc_filter_search(self):
        bgc_floats, total_bgc = argo_inventory.search_floats(has_bgc=True, limit=20)
        self.assertGreater(total_bgc, 0)
        for f in bgc_floats:
            self.assertTrue(any(s in ["DOXY", "CHLA", "BBP700", "PH"] for s in f.sensors))


class ArgoAccessTestCase(unittest.TestCase):
    """Test lazy access to vertical profile measurements and trajectories."""

    def test_trajectory_retrieval(self):
        traj = argo_access.get_trajectory("6903240")
        self.assertGreater(len(traj), 0)
        first_pt = traj[0]
        self.assertIsNotNone(first_pt.latitude)
        self.assertIsNotNone(first_pt.longitude)
        self.assertEqual(first_pt.position_qc, 1)

    def test_lazy_profile_measurements(self):
        # Find first profile ID
        fl = argo_inventory.get_float("6903240")
        profile_id = f"{fl.platform_id}_{fl.latest_cycle}"
        profile = argo_access.get_profile(profile_id)
        self.assertIsNotNone(profile)
        self.assertIsNotNone(profile.measurements)
        self.assertGreater(len(profile.measurements), 10)

        # Check first level (Surface)
        surf = profile.measurements[0]
        self.assertEqual(surf.pressure_dbar, 0.0)
        self.assertIsNotNone(surf.temperature_c)
        self.assertIsNotNone(surf.salinity_psu)
        self.assertEqual(surf.pres_qc, 1)
        self.assertEqual(surf.temp_qc, 1)
        self.assertEqual(surf.sal_qc, 1)

    def test_profile_provenance(self):
        fl = argo_inventory.get_float("6903240")
        profile_id = f"{fl.platform_id}_{fl.latest_cycle}"
        profile = argo_access.get_profile(profile_id)
        self.assertIsNotNone(profile.provenance)
        self.assertEqual(profile.provenance.platform_id, "6903240")
        self.assertEqual(profile.provenance.dac, "coriolis")
        self.assertIn("data-argo.ifremer.fr", profile.provenance.gdac_url)


class ArgoAPITestCase(unittest.TestCase):
    """Test FastAPI ARGO metadata endpoints."""

    def test_summary_endpoint(self):
        res = client.get("/api/argo/summary")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreaterEqual(data["total_floats"], 120)
        self.assertIn("active_floats", data)
        self.assertIn("floats_by_dac", data)

    def test_floats_list_endpoint(self):
        res = client.get("/api/argo/floats?limit=10")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data["floats"]), 10)
        self.assertGreaterEqual(data["total"], 120)

    def test_float_detail_endpoint(self):
        res = client.get("/api/argo/floats/6903240")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["platform_id"], "6903240")
        self.assertEqual(data["dac"], "coriolis")

    def test_float_trajectory_endpoint(self):
        res = client.get("/api/argo/floats/6903240/trajectory")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)

    def test_float_profiles_endpoint(self):
        res = client.get("/api/argo/floats/6903240/profiles")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)

    def test_profile_detail_endpoint(self):
        fl = argo_inventory.get_float("6903240")
        profile_id = f"{fl.platform_id}_{fl.latest_cycle}"
        res = client.get(f"/api/argo/profiles/{profile_id}")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["profile_id"], profile_id)
        self.assertIn("measurements", data)
        self.assertIn("provenance", data)

    def test_float_not_found_404(self):
        res = client.get("/api/argo/floats/nonexistent_wmo_9999999")
        self.assertEqual(res.status_code, 404)

    def test_query_endpoint(self):
        res = client.post("/api/argo/query", json={
            "bbox": [-180.0, -90.0, 180.0, 90.0],
            "dac": "coriolis",
            "limit": 5
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "SPECIFIED")
        self.assertGreater(data["total_matching_floats"], 0)


if __name__ == "__main__":
    unittest.main()
