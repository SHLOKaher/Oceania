"""Unit and Forensic Tests for Scientific Query Engine.

Verifies spatial, temporal, depth, variable, QC flag, and data mode filtering,
bounding box antimeridian handling, pagination, safety limits, and provenance preservation.
"""

import unittest
from fastapi.testclient import TestClient

from app.main import app
from app.query.depth import DepthFilter
from app.query.engine import QueryEngine
from app.query.models import QueryRequest, QuerySource
from app.query.spatial import SpatialFilter
from app.query.temporal import TemporalFilter


class TestScientificQueryEngine(unittest.TestCase):
    """Test suite for spatial, temporal, depth, and provider querying."""

    def setUp(self):
        self.client = TestClient(app)

    def test_01_spatial_valid_and_invalid_coordinates(self):
        """Test strict validation of coordinates and distance calculation."""
        # Valid
        SpatialFilter.validate_coordinates(45.0, -20.0)
        SpatialFilter.validate_coordinates(-90.0, 180.0)

        # Invalid latitudes
        with self.assertRaises(ValueError):
            SpatialFilter.validate_coordinates(91.0, 0.0)
        with self.assertRaises(ValueError):
            SpatialFilter.validate_coordinates(-95.0, 0.0)

        # Invalid longitudes
        with self.assertRaises(ValueError):
            SpatialFilter.validate_coordinates(0.0, 185.0)
        with self.assertRaises(ValueError):
            SpatialFilter.validate_coordinates(0.0, -190.0)

    def test_02_spatial_haversine_distance(self):
        """Test Haversine distance calculation accuracy."""
        # Distance between (0, 0) and (0, 1) degrees is ~111.19 km
        dist = SpatialFilter.haversine_distance_km(0.0, 0.0, 0.0, 1.0)
        self.assertAlmostEqual(dist, 111.19, delta=1.0)

        # Distance to same point is 0
        self.assertEqual(SpatialFilter.haversine_distance_km(30.0, -40.0, 30.0, -40.0), 0.0)

    def test_03_spatial_bounding_box_and_antimeridian(self):
        """Test bounding box containment and antimeridian wrapping."""
        bbox_standard = [-50.0, 20.0, -30.0, 40.0]
        self.assertTrue(SpatialFilter.is_point_in_bbox(30.0, -40.0, bbox_standard))
        self.assertFalse(SpatialFilter.is_point_in_bbox(10.0, -40.0, bbox_standard))

        # Antimeridian wrap: 170°E to -170°W (190°E)
        bbox_antimeridian = [170.0, -10.0, -170.0, 10.0]
        self.assertTrue(SpatialFilter.is_point_in_bbox(0.0, 175.0, bbox_antimeridian))
        self.assertTrue(SpatialFilter.is_point_in_bbox(0.0, -175.0, bbox_antimeridian))
        self.assertFalse(SpatialFilter.is_point_in_bbox(0.0, 0.0, bbox_antimeridian))

    def test_04_temporal_validation_and_range(self):
        """Test ISO-8601 temporal range parsing and ordering."""
        # Valid range
        TemporalFilter.validate_range("2026-01-01T00:00:00Z", "2026-08-21T00:00:00Z")

        # Invalid range (start after end)
        with self.assertRaises(ValueError):
            TemporalFilter.validate_range("2026-08-22T00:00:00Z", "2026-01-01T00:00:00Z")

        # Range filtering
        t_sample = "2026-05-15T12:00:00Z"
        self.assertTrue(TemporalFilter.is_time_in_range(t_sample, "2026-01-01T00:00:00Z", "2026-08-01T00:00:00Z"))
        self.assertFalse(TemporalFilter.is_time_in_range(t_sample, "2026-06-01T00:00:00Z", "2026-08-01T00:00:00Z"))

    def test_05_depth_filtering(self):
        """Test depth and pressure range filtering."""
        DepthFilter.validate_range(0.0, 2000.0)

        with self.assertRaises(ValueError):
            DepthFilter.validate_range(500.0, 100.0)

        self.assertTrue(DepthFilter.is_depth_in_range(depth_m=50.0, depth_min_m=0.0, depth_max_m=100.0))
        self.assertFalse(DepthFilter.is_depth_in_range(depth_m=150.0, depth_min_m=0.0, depth_max_m=100.0))

    def test_06_argo_query_execution(self):
        """Test querying ARGO observations with spatial and depth filters."""
        req = QueryRequest(
            source=QuerySource.ARGO,
            depth_min_m=0.0,
            depth_max_m=200.0,
            limit=50,
        )
        resp = QueryEngine.execute_query(req)
        self.assertIsNotNone(resp)
        self.assertGreaterEqual(resp.record_count, 0)
        self.assertEqual(resp.query_metadata.source, "argo")

        for r in resp.records:
            self.assertEqual(r["source"], "ARGO")
            self.assertIn("pressure_dbar", r)
            self.assertIn("temp_qc", r)
            self.assertIn("sal_qc", r)
            self.assertIn("data_mode", r)

    def test_07_copernicus_query_execution(self):
        """Test querying Copernicus Marine catalogue metadata."""
        req = QueryRequest(
            source=QuerySource.COPERNICUS,
            variables=["temperature", "salinity"],
            limit=10,
        )
        resp = QueryEngine.execute_query(req)
        self.assertIsNotNone(resp)
        self.assertGreater(resp.record_count, 0)
        self.assertEqual(resp.query_metadata.source, "copernicus")

        for r in resp.records:
            self.assertIn("product_id", r)
            self.assertIn("dataset_id", r)
            self.assertIn("provenance_tier", r)
            self.assertTrue(r["is_authentic"])

    def test_08_combined_query_execution(self):
        """Test combined ARGO and Copernicus query execution."""
        req = QueryRequest(
            source=QuerySource.COMBINED,
            limit=20,
        )
        resp = QueryEngine.execute_query(req)
        self.assertIsNotNone(resp)
        self.assertGreaterEqual(resp.record_count, 0)
        self.assertGreater(len(resp.provenance), 0)

    def test_09_qc_flag_filtering(self):
        """Test filtering ARGO observations strictly for good QC flags (e.g. 1)."""
        req = QueryRequest(
            source=QuerySource.ARGO,
            qc_flags=[1],
            limit=50,
        )
        resp = QueryEngine.execute_query(req)
        for r in resp.records:
            # Check temp_qc or sal_qc matches
            self.assertIn(1, [r.get("temp_qc"), r.get("sal_qc")])

    def test_10_api_query_endpoint(self):
        """Test POST /api/query HTTP endpoint."""
        payload = {
            "source": "argo",
            "limit": 25,
            "depth_min_m": 0.0,
            "depth_max_m": 500.0,
        }
        res = self.client.post("/api/query", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("records", data)
        self.assertIn("query_metadata", data)
        self.assertIn("provenance", data)

    def test_11_api_query_invalid_latitude_rejected(self):
        """Test POST /api/query rejects invalid latitude with HTTP 422 or 400."""
        payload = {
            "source": "argo",
            "latitude": 105.0,
            "longitude": 0.0,
            "radius_km": 100.0,
        }
        res = self.client.post("/api/query", json=payload)
        self.assertIn(res.status_code, [400, 422])

    def test_12_api_query_invalid_temporal_range_rejected(self):
        """Test POST /api/query rejects start_time > end_time with HTTP 400."""
        payload = {
            "source": "argo",
            "start_time": "2026-12-01T00:00:00Z",
            "end_time": "2026-01-01T00:00:00Z",
        }
        res = self.client.post("/api/query", json=payload)
        self.assertEqual(res.status_code, 400)


if __name__ == "__main__":
    unittest.main()
