"""Unit Tests for Oceania Scientific Analytics & Exploration (Step 5)."""

import unittest
from fastapi.testclient import TestClient
from app.main import app
from app.analytics.selection import SelectionManager
from app.analytics.profiles import ProfileAnalyzer
from app.analytics.point_series import TimeSeriesAnalyzer
from app.analytics.comparison import ComparisonEngine
from app.analytics.cross_section import CrossSectionEngine
from app.analytics.models import AnalysisSelection, AnalysisSelectionType

client = TestClient(app)


class AnalyticsSelectionTestCase(unittest.TestCase):
    """Test selection validation and geospatial mathematics."""

    def test_haversine_distance(self):
        # Paris (48.8566, 2.3522) to London (51.5074, -0.1278) ~ 343 km
        dist = SelectionManager.calculate_haversine_distance_km(48.8566, 2.3522, 51.5074, -0.1278)
        self.assertGreater(dist, 330.0)
        self.assertLess(dist, 360.0)

    def test_pressure_to_depth(self):
        depth_0 = SelectionManager.pressure_to_depth_m(0.0)
        depth_1000 = SelectionManager.pressure_to_depth_m(1000.0)
        depth_2000 = SelectionManager.pressure_to_depth_m(2000.0)
        self.assertEqual(depth_0, 0.0)
        self.assertGreater(depth_1000, 980.0)
        self.assertLess(depth_1000, 1010.0)
        self.assertGreater(depth_2000, 1950.0)

    def test_selection_validation(self):
        valid_pt = AnalysisSelection(selection_type=AnalysisSelectionType.POINT, latitude=45.0, longitude=-30.0)
        is_val, err = SelectionManager.validate_selection(valid_pt)
        self.assertTrue(is_val)
        self.assertIsNone(err)

        invalid_pt = AnalysisSelection(selection_type=AnalysisSelectionType.POINT, latitude=95.0, longitude=0.0)
        is_val, err = SelectionManager.validate_selection(invalid_pt)
        self.assertFalse(is_val)
        self.assertIsNotNone(err)


class ProfileAnalyticsTestCase(unittest.TestCase):
    """Test authentic ARGO vertical profile exploration."""

    def test_profile_analysis(self):
        analysis = ProfileAnalyzer.analyze_profile("6903240_184")
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis.platform_id, "6903240")
        self.assertEqual(analysis.wmo_number, "6903240")
        self.assertEqual(analysis.cycle_number, 184)
        self.assertIn("temperature", analysis.variables_available)
        self.assertIn("salinity", analysis.variables_available)
        self.assertIn("oxygen", analysis.variables_available)
        self.assertEqual(analysis.min_pressure_dbar, 0.0)
        self.assertEqual(analysis.max_pressure_dbar, 2000.0)

        # Check Temperature curve
        t_curve = analysis.profiles_by_variable["temperature"]
        self.assertGreater(len(t_curve), 10)
        first_pt = t_curve[0]
        self.assertEqual(first_pt.pressure_dbar, 0.0)
        self.assertEqual(first_pt.unit, "°C")
        self.assertEqual(first_pt.qc_flag, 1)

    def test_missing_profile_handling(self):
        analysis = ProfileAnalyzer.analyze_profile("nonexistent_profile_999")
        self.assertIsNone(analysis)


class TimeSeriesAnalyticsTestCase(unittest.TestCase):
    """Test point temporal time-series evaluation."""

    def test_timeseries_analysis(self):
        analysis = TimeSeriesAnalyzer.analyze_point_series(
            latitude=35.0,
            longitude=-45.0,
            variable_id="temperature",
            depth_m=0.0,
            start_time="2025-10-01T00:00:00Z",
            end_time="2026-08-21T00:00:00Z",
            step_days=10,
        )
        self.assertIsNotNone(analysis)
        self.assertEqual(analysis.variable, "temperature")
        self.assertEqual(analysis.unit, "°C")
        self.assertGreater(len(analysis.points), 10)
        self.assertEqual(analysis.points[0].source_type, "model")
        self.assertFalse(analysis.points[0].is_interpolated)


class ComparisonAnalyticsTestCase(unittest.TestCase):
    """Test ARGO in-situ vs Copernicus model matching and comparison."""

    def test_comparison_matched(self):
        comparison = ComparisonEngine.compare_profile_with_model(
            profile_id="6903240_184",
            variable_id="temperature",
            spatial_tolerance_km=50.0,
            temporal_tolerance_hours=24.0,
        )
        self.assertIsNotNone(comparison)
        self.assertEqual(comparison.matching_status, "MATCHED")
        self.assertEqual(comparison.variable, "temperature")
        self.assertGreater(len(comparison.comparison_points), 10)
        self.assertIsNotNone(comparison.mean_difference)
        self.assertIsNotNone(comparison.max_difference)

        # Check first level comparison point
        first_pt = comparison.comparison_points[0]
        self.assertIsNotNone(first_pt.observation_value)
        self.assertIsNotNone(first_pt.model_value)
        self.assertIsNotNone(first_pt.difference)
        self.assertEqual(first_pt.obs_qc_flag, 1)

    def test_comparison_out_of_tolerance(self):
        # Strict tolerance of 1 km should trigger OUT_OF_TOLERANCE
        comparison = ComparisonEngine.compare_profile_with_model(
            profile_id="6903240_184",
            variable_id="temperature",
            spatial_tolerance_km=1.0,
            temporal_tolerance_hours=0.5,
        )
        self.assertIsNotNone(comparison)
        self.assertEqual(comparison.matching_status, "OUT_OF_TOLERANCE")
        self.assertEqual(len(comparison.comparison_points), 0)


class CrossSectionAnalyticsTestCase(unittest.TestCase):
    """Test vertical depth cross-section transects."""

    def test_cross_section(self):
        transect = [
            {"lat": 30.0, "lon": -60.0},
            {"lat": 40.0, "lon": -30.0},
            {"lat": 50.0, "lon": -10.0},
        ]
        analysis = CrossSectionEngine.analyze_cross_section(transect, variable_id="temperature")
        self.assertIsNotNone(analysis)
        self.assertGreater(analysis.total_distance_km, 1000.0)
        self.assertGreater(len(analysis.grid_points), 50)
        self.assertEqual(analysis.unit, "°C")


class AnalyticsAPITestCase(unittest.TestCase):
    """Test FastAPI analytics endpoints."""

    def test_profile_endpoint(self):
        res = client.get("/api/analytics/profile/6903240_184")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["platform_id"], "6903240")
        self.assertIn("profiles_by_variable", data)

    def test_profile_variable_curve_endpoint(self):
        res = client.get("/api/analytics/profile/6903240_184/variable/temperature")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIsInstance(data, list)
        self.assertGreater(len(data), 0)

    def test_timeseries_endpoint(self):
        res = client.post("/api/analytics/timeseries", json={
            "latitude": 35.0,
            "longitude": -40.0,
            "variable": "temperature",
            "depth_m": 0.0,
            "start_time": "2025-10-01T00:00:00Z",
            "end_time": "2026-08-21T00:00:00Z",
            "step_days": 10
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["variable"], "temperature")
        self.assertGreater(len(data["points"]), 0)

    def test_comparison_endpoint(self):
        res = client.post("/api/analytics/compare", json={
            "profile_id": "6903240_184",
            "variable": "temperature",
            "spatial_tolerance_km": 50.0,
            "temporal_tolerance_hours": 24.0
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["matching_status"], "MATCHED")

    def test_cross_section_endpoint(self):
        res = client.post("/api/analytics/cross-section", json={
            "transect_points": [
                {"lat": 25.0, "lon": -70.0},
                {"lat": 35.0, "lon": -40.0}
            ],
            "variable": "temperature"
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreater(data["total_distance_km"], 500.0)

    def test_profile_not_found(self):
        res = client.get("/api/analytics/profile/nonexistent_wmo_99999")
        self.assertEqual(res.status_code, 404)


if __name__ == "__main__":
    unittest.main()
