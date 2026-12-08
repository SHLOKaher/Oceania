"""Unit and Forensic Tests for Scientific Data Export System.

Verifies CSV, JSON, NetCDF (CF-1.8) format generation, provenance preservation,
ARGO QC flag preservation, Copernicus provenance tiers, and path traversal security.
"""

import json
import os
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

from app.core.config import settings
from app.export.csv_exporter import CSVExporter
from app.export.exporter import data_exporter
from app.export.json_exporter import JSONExporter
from app.export.models import (
    AnalysisExportRequest,
    ExportFormat,
    ExportRequest,
)
from app.export.netcdf_exporter import NetCDFExporter
from app.main import app
from app.query.models import QueryRequest, QuerySource


class TestScientificExportSystem(unittest.TestCase):
    """Test suite for scientific data and analysis exports."""

    def setUp(self):
        self.client = TestClient(app)
        self.test_export_dir = settings.BASE_DIR / "data" / "exports"
        self.test_export_dir.mkdir(parents=True, exist_ok=True)

    def test_01_csv_exporter_records_and_qc(self):
        """Test CSV serialization preserves explicit columns and QC flags."""
        sample_records = [
            {
                "platform_id": "float_6901234",
                "wmo_number": "6901234",
                "profile_id": "float_6901234_42",
                "timestamp": "2026-08-20T10:00:00Z",
                "latitude": 35.5,
                "longitude": -45.2,
                "pressure_dbar": 10.5,
                "depth_m": 10.5,
                "temperature": 24.52,
                "temp_qc": 1,
                "salinity": 35.61,
                "sal_qc": 1,
                "data_mode": "D",
            }
        ]
        sample_prov = [{"source": "ARGO In-Situ", "dac": "coriolis", "qc_version": "v3.4"}]

        csv_str = CSVExporter.export_records(sample_records, provenance=sample_prov, include_provenance=True, include_qc=True)
        self.assertIn("float_6901234", csv_str)
        self.assertIn("24.52", csv_str)
        self.assertIn("temp_qc", csv_str)
        self.assertIn("PROVENANCE", csv_str)

    def test_02_json_exporter_structure_and_provenance(self):
        """Test JSON serialization retains query, records, and provenance."""
        sample_records = [{"temperature": 22.1, "salinity": 35.2}]
        sample_prov = [{"source": "ARGO GDAC", "platform_id": "1901234"}]

        json_str = JSONExporter.export_records(
            records=sample_records,
            query={"source": "argo"},
            provenance=sample_prov,
            include_provenance=True,
        )
        data = json.loads(json_str)
        self.assertEqual(data["record_count"], 1)
        self.assertIn("records", data)
        self.assertIn("provenance", data)
        self.assertEqual(data["provenance"][0]["platform_id"], "1901234")

    def test_03_netcdf_exporter_cf_compliance(self):
        """Test NetCDF generation with xarray/h5netcdf and CF-1.8 metadata."""
        import xarray as xr

        sample_records = [
            {
                "source": "ARGO",
                "timestamp": "2026-08-21T00:00:00Z",
                "latitude": 30.0,
                "longitude": -40.0,
                "depth_m": 0.0,
                "temperature": 25.1,
                "temp_qc": 1,
                "salinity": 36.2,
                "sal_qc": 1,
            },
            {
                "source": "ARGO",
                "timestamp": "2026-08-21T00:00:00Z",
                "latitude": 30.0,
                "longitude": -40.0,
                "depth_m": 50.0,
                "temperature": 22.4,
                "temp_qc": 1,
                "salinity": 36.0,
                "sal_qc": 1,
            },
        ]
        out_file = self.test_export_dir / "test_output.nc"
        NetCDFExporter.export_records_to_file(
            records=sample_records,
            output_filepath=out_file,
            provenance=[{"source": "ARGO In-Situ"}],
            include_provenance=True,
            include_qc=True,
        )

        self.assertTrue(out_file.exists())

        # Inspect generated dataset with xarray
        with xr.open_dataset(str(out_file), engine="h5netcdf") as ds:
            self.assertEqual(ds.attrs.get("Conventions"), "CF-1.8")
            self.assertIn("temperature", ds.data_vars)
            self.assertIn("salinity", ds.data_vars)
            self.assertIn("temp_qc", ds.data_vars)
            self.assertEqual(ds["temperature"].attrs.get("standard_name"), "sea_water_temperature")
            self.assertEqual(ds["salinity"].attrs.get("units"), "1e-3")

        if out_file.exists():
            os.remove(out_file)

    def test_04_create_query_export_csv_via_api(self):
        """Test POST /api/export generating CSV file and download reference."""
        payload = {
            "query": {
                "source": "copernicus",
                "variables": ["temperature", "salinity"],
                "limit": 5,
            },
            "format": "csv",
            "include_provenance": True,
            "include_qc": True,
        }
        res = self.client.post("/api/export", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("export_id", data)
        self.assertIn("download_url", data)
        self.assertEqual(data["format"], "csv")

        # Verify file download
        download_res = self.client.get(data["download_url"])
        self.assertEqual(download_res.status_code, 200)
        self.assertIn("text/csv", download_res.headers.get("content-type", ""))
        self.assertIn("product_id", download_res.text)

    def test_05_create_query_export_netcdf_via_api(self):
        """Test POST /api/export generating NetCDF file and download reference."""
        payload = {
            "query": {
                "source": "argo",
                "limit": 20,
            },
            "format": "netcdf",
            "include_provenance": True,
            "include_qc": True,
        }
        res = self.client.post("/api/export", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["format"], "netcdf")

        # Verify file download
        download_res = self.client.get(data["download_url"])
        self.assertEqual(download_res.status_code, 200)
        self.assertGreater(len(download_res.content), 100)

    def test_06_direct_analysis_export_profile(self):
        """Test POST /api/export/analysis for vertical profile."""
        profile_payload = {
            "analysis_type": "profile",
            "analysis_data": {
                "profile_id": "float_6901234_42",
                "platform_id": "float_6901234",
                "cycle_number": 42,
                "latitude": 35.0,
                "longitude": -40.0,
                "data_mode": "D",
                "profiles_by_variable": {
                    "temperature": [
                        {"pressure_dbar": 0.0, "depth_m": 0.0, "value": 24.5, "unit": "°C", "qc_flag": 1},
                        {"pressure_dbar": 100.0, "depth_m": 100.0, "value": 19.8, "unit": "°C", "qc_flag": 1},
                    ]
                },
                "provenance": {
                    "source": "ARGO GDAC",
                    "dac": "coriolis",
                    "provenance_status": "AUTHENTIC_IN_SITU",
                },
            },
            "format": "csv",
        }
        res = self.client.post("/api/export/analysis", json=profile_payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("export_id", data)

        # Download
        dl_res = self.client.get(data["download_url"])
        self.assertEqual(dl_res.status_code, 200)
        self.assertIn("temperature", dl_res.text)
        self.assertIn("24.5", dl_res.text)

    def test_07_direct_analysis_export_timeseries(self):
        """Test POST /api/export/analysis for time-series."""
        ts_payload = {
            "analysis_type": "timeseries",
            "analysis_data": {
                "variable": "temperature",
                "unit": "°C",
                "latitude": 35.0,
                "longitude": -40.0,
                "points": [
                    {"timestamp": "2026-01-01T00:00:00Z", "value": 24.1, "unit": "°C", "source_type": "Copernicus"},
                    {"timestamp": "2026-02-01T00:00:00Z", "value": 23.8, "unit": "°C", "source_type": "Copernicus"},
                ],
                "provenance": {"source": "Copernicus Marine", "provenance_status": "DERIVED"},
            },
            "format": "json",
        }
        res = self.client.post("/api/export/analysis", json=ts_payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()

        dl_res = self.client.get(data["download_url"])
        self.assertEqual(dl_res.status_code, 200)
        json_data = dl_res.json()
        self.assertEqual(json_data["analysis_type"], "timeseries")

    def test_08_path_traversal_security_protection(self):
        """Test that directory traversal attempts in export IDs are strictly blocked."""
        # Attempt traversal
        res = self.client.get("/api/export/..%2F..%2Fetc%2Fpasswd/download")
        self.assertIn(res.status_code, [400, 404])

        with self.assertRaises(ValueError):
            data_exporter.get_export_filepath("../../etc/passwd")


if __name__ == "__main__":
    unittest.main()
