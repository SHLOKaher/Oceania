"""CF-1.8 Compliant NetCDF Exporter.

Generates NetCDF4/HDF5 datasets using xarray and h5netcdf,
preserving standard CF dimensions, coordinates, attributes, QC variables, and provenance.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
import numpy as np

logger = logging.getLogger("oceania.export.netcdf")


class NetCDFExporter:
    """Serializes query records and analytical results into CF-1.8 compliant NetCDF datasets."""

    CF_VARIABLE_SPECS = {
        "temperature": {"standard_name": "sea_water_temperature", "units": "degC", "long_name": "Sea Water Temperature"},
        "salinity": {"standard_name": "sea_water_salinity", "units": "1e-3", "long_name": "Sea Water Practical Salinity"},
        "oxygen": {"standard_name": "mole_concentration_of_dissolved_molecular_oxygen_in_sea_water", "units": "umol/kg", "long_name": "Dissolved Oxygen"},
        "chlorophyll": {"standard_name": "mass_concentration_of_chlorophyll_a_in_sea_water", "units": "mg/m3", "long_name": "Chlorophyll-a Concentration"},
    }

    @classmethod
    def export_records_to_file(
        cls,
        records: List[Dict[str, Any]],
        output_filepath: Path,
        provenance: Optional[List[Dict[str, Any]]] = None,
        include_provenance: bool = True,
        include_qc: bool = True,
    ) -> bool:
        """Write query records to NetCDF file using xarray and h5netcdf."""
        import xarray as xr

        if not records:
            # Minimal empty dataset
            ds = xr.Dataset(
                attrs={
                    "title": "Oceania Empty Dataset",
                    "Conventions": "CF-1.8",
                    "source": "Oceania Data Export",
                }
            )
            ds.to_netcdf(str(output_filepath), engine="h5netcdf")
            return True

        # Extract coordinate points
        timestamps = []
        depths = []
        lats = []
        lons = []
        temp_vals = []
        sal_vals = []
        o2_vals = []
        chl_vals = []
        temp_qc_vals = []
        sal_qc_vals = []

        for r in records:
            timestamps.append(r.get("timestamp", "2026-01-01T00:00:00Z"))
            depths.append(float(r.get("depth_m", r.get("pressure_dbar", 0.0)) or 0.0))
            lats.append(float(r.get("latitude", 0.0) or 0.0))
            lons.append(float(r.get("longitude", 0.0) or 0.0))

            temp_vals.append(float(r["temperature"]) if r.get("temperature") is not None else np.nan)
            sal_vals.append(float(r["salinity"]) if r.get("salinity") is not None else np.nan)
            o2_vals.append(float(r["oxygen"]) if r.get("oxygen") is not None else np.nan)
            chl_vals.append(float(r["chlorophyll"]) if r.get("chlorophyll") is not None else np.nan)

            if include_qc:
                temp_qc_vals.append(int(r.get("temp_qc", 1) or 1))
                sal_qc_vals.append(int(r.get("sal_qc", 1) or 1))

        n_pts = len(records)
        dim_name = "obs"

        data_vars: Dict[str, Any] = {}

        if any(not np.isnan(v) for v in temp_vals):
            data_vars["temperature"] = (
                [dim_name],
                np.array(temp_vals, dtype=np.float32),
                cls.CF_VARIABLE_SPECS["temperature"],
            )
            if include_qc:
                data_vars["temp_qc"] = (
                    [dim_name],
                    np.array(temp_qc_vals, dtype=np.int32),
                    {"long_name": "Quality control flag for temperature", "conventions": "ARGO QC Standard"},
                )

        if any(not np.isnan(v) for v in sal_vals):
            data_vars["salinity"] = (
                [dim_name],
                np.array(sal_vals, dtype=np.float32),
                cls.CF_VARIABLE_SPECS["salinity"],
            )
            if include_qc:
                data_vars["sal_qc"] = (
                    [dim_name],
                    np.array(sal_qc_vals, dtype=np.int32),
                    {"long_name": "Quality control flag for salinity", "conventions": "ARGO QC Standard"},
                )

        if any(not np.isnan(v) for v in o2_vals):
            data_vars["oxygen"] = (
                [dim_name],
                np.array(o2_vals, dtype=np.float32),
                cls.CF_VARIABLE_SPECS["oxygen"],
            )

        if any(not np.isnan(v) for v in chl_vals):
            data_vars["chlorophyll"] = (
                [dim_name],
                np.array(chl_vals, dtype=np.float32),
                cls.CF_VARIABLE_SPECS["chlorophyll"],
            )

        coords = {
            "time": ([dim_name], timestamps, {"standard_name": "time", "long_name": "Observation Time"}),
            "latitude": ([dim_name], np.array(lats, dtype=np.float32), {"standard_name": "latitude", "units": "degrees_north"}),
            "longitude": ([dim_name], np.array(lons, dtype=np.float32), {"standard_name": "longitude", "units": "degrees_east"}),
            "depth": ([dim_name], np.array(depths, dtype=np.float32), {"standard_name": "depth", "units": "m", "positive": "down"}),
        }

        global_attrs = {
            "title": "Oceania Scientific Dataset Export",
            "institution": "Oceania Global Ocean Platform",
            "source": records[0].get("source", "ARGO / Copernicus Marine"),
            "Conventions": "CF-1.8",
            "featureType": "trajectoryProfile",
        }

        if include_provenance and provenance:
            global_attrs["provenance_json"] = json.dumps(provenance)

        ds = xr.Dataset(data_vars, coords=coords, attrs=global_attrs)
        ds.to_netcdf(str(output_filepath), engine="h5netcdf")
        return True

    @classmethod
    def export_analysis_to_file(
        cls,
        analysis_type: str,
        data: Dict[str, Any],
        output_filepath: Path,
        include_provenance: bool = True,
        include_qc: bool = True,
    ) -> bool:
        """Write direct analysis payload (Profile, Timeseries, Comparison, Transect) to NetCDF."""
        import xarray as xr

        if analysis_type == "profile":
            profiles_by_var = data.get("profiles_by_variable", {})
            dim_name = "level"

            # Use first variable to extract depths
            var_keys = list(profiles_by_var.keys())
            if not var_keys:
                return cls.export_records_to_file([], output_filepath)

            primary_pts = profiles_by_var[var_keys[0]]
            depths = [float(p.get("depth_m", 0.0)) for p in primary_pts]
            pressures = [float(p.get("pressure_dbar", 0.0)) for p in primary_pts]

            data_vars: Dict[str, Any] = {
                "pressure": ([dim_name], np.array(pressures, dtype=np.float32), {"standard_name": "sea_water_pressure", "units": "dbar"}),
            }

            for vname, pts in profiles_by_var.items():
                vals = [float(p.get("value", np.nan)) if p.get("value") is not None else np.nan for p in pts]
                vspec = cls.CF_VARIABLE_SPECS.get(vname, {"units": pts[0].get("unit", ""), "long_name": vname})
                data_vars[vname] = ([dim_name], np.array(vals, dtype=np.float32), vspec)

                if include_qc:
                    qc_vals = [int(p.get("qc_flag", 1) or 1) for p in pts]
                    data_vars[f"{vname}_qc"] = ([dim_name], np.array(qc_vals, dtype=np.int32), {"long_name": f"QC for {vname}"})

            coords = {
                "depth": ([dim_name], np.array(depths, dtype=np.float32), {"standard_name": "depth", "units": "m", "positive": "down"}),
                "latitude": float(data.get("latitude", 0.0)),
                "longitude": float(data.get("longitude", 0.0)),
            }

            attrs = {
                "title": f"ARGO Vertical Profile Export ({data.get('profile_id', 'profile')})",
                "platform_id": str(data.get("platform_id", "")),
                "cycle_number": int(data.get("cycle_number", 0)),
                "observation_time": str(data.get("time", "")),
                "data_mode": str(data.get("data_mode", "D")),
                "Conventions": "CF-1.8",
                "source": "ARGO Autonomous Float Array",
            }

            if include_provenance and "provenance" in data:
                attrs["provenance_json"] = json.dumps(data["provenance"])

            ds = xr.Dataset(data_vars, coords=coords, attrs=attrs)
            ds.to_netcdf(str(output_filepath), engine="h5netcdf")
            return True

        elif analysis_type == "timeseries":
            points = data.get("points", [])
            dim_name = "time"
            times = [p.get("timestamp", "") for p in points]
            vals = [float(p.get("value", np.nan)) if p.get("value") is not None else np.nan for p in points]
            var_name = data.get("variable", "value")

            vspec = cls.CF_VARIABLE_SPECS.get(var_name, {"units": data.get("unit", ""), "long_name": data.get("display_name", var_name)})
            data_vars = {
                var_name: ([dim_name], np.array(vals, dtype=np.float32), vspec),
            }

            coords = {
                "time": ([dim_name], times, {"standard_name": "time"}),
                "latitude": float(data.get("latitude", 0.0)),
                "longitude": float(data.get("longitude", 0.0)),
                "depth": float(data.get("depth_m", 0.0)),
            }

            attrs = {
                "title": f"Oceania Point Temporal Time-Series ({var_name})",
                "dataset_id": str(data.get("dataset_id", "")),
                "source": str(data.get("source", "Copernicus Marine")),
                "Conventions": "CF-1.8",
            }

            if include_provenance and "provenance" in data:
                attrs["provenance_json"] = json.dumps(data["provenance"])

            ds = xr.Dataset(data_vars, coords=coords, attrs=attrs)
            ds.to_netcdf(str(output_filepath), engine="h5netcdf")
            return True

        elif analysis_type == "comparison":
            points = data.get("comparison_points", [])
            dim_name = "level"
            depths = [float(p.get("depth_m", 0.0)) for p in points]
            obs_vals = [float(p.get("observation_value", np.nan)) if p.get("observation_value") is not None else np.nan for p in points]
            mod_vals = [float(p.get("model_value", np.nan)) if p.get("model_value") is not None else np.nan for p in points]
            diff_vals = [float(p.get("difference", np.nan)) if p.get("difference") is not None else np.nan for p in points]
            var_name = data.get("variable", "temperature")

            data_vars = {
                f"{var_name}_observation": ([dim_name], np.array(obs_vals, dtype=np.float32), {"units": data.get("unit", ""), "long_name": "In-Situ Observation"}),
                f"{var_name}_model": ([dim_name], np.array(mod_vals, dtype=np.float32), {"units": data.get("unit", ""), "long_name": "Copernicus Model Analysis"}),
                f"{var_name}_difference": ([dim_name], np.array(diff_vals, dtype=np.float32), {"units": data.get("unit", ""), "long_name": "Observation minus Model Residual"}),
            }

            coords = {
                "depth": ([dim_name], np.array(depths, dtype=np.float32), {"standard_name": "depth", "units": "m", "positive": "down"}),
                "latitude": float(data.get("latitude", 0.0)),
                "longitude": float(data.get("longitude", 0.0)),
            }

            attrs = {
                "title": f"ARGO in-situ vs Copernicus Model Comparison ({var_name})",
                "platform_id": str(data.get("platform_id", "")),
                "model_dataset_id": str(data.get("model_dataset_id", "")),
                "matching_status": str(data.get("matching_status", "MATCHED")),
                "spatial_distance_km": float(data.get("spatial_distance_km", 0.0)),
                "temporal_offset_hours": float(data.get("temporal_offset_hours", 0.0)),
                "Conventions": "CF-1.8",
            }

            if include_provenance and "provenance" in data:
                attrs["provenance_json"] = json.dumps(data["provenance"])

            ds = xr.Dataset(data_vars, coords=coords, attrs=attrs)
            ds.to_netcdf(str(output_filepath), engine="h5netcdf")
            return True

        elif analysis_type in ["transect", "cross_section"]:
            points = data.get("grid_points", [])
            dim_name = "sample"
            distances = [float(p.get("distance_km", 0.0)) for p in points]
            depths = [float(p.get("depth_m", 0.0)) for p in points]
            lats = [float(p.get("latitude", 0.0)) for p in points]
            lons = [float(p.get("longitude", 0.0)) for p in points]
            vals = [float(p.get("value", np.nan)) if p.get("value") is not None else np.nan for p in points]
            var_name = data.get("variable", "temperature")

            data_vars = {
                var_name: ([dim_name], np.array(vals, dtype=np.float32), {"units": data.get("unit", ""), "long_name": data.get("display_name", var_name)}),
            }

            coords = {
                "distance_km": ([dim_name], np.array(distances, dtype=np.float32), {"long_name": "Cumulative Transect Distance", "units": "km"}),
                "depth": ([dim_name], np.array(depths, dtype=np.float32), {"standard_name": "depth", "units": "m", "positive": "down"}),
                "latitude": ([dim_name], np.array(lats, dtype=np.float32), {"standard_name": "latitude", "units": "degrees_north"}),
                "longitude": ([dim_name], np.array(lons, dtype=np.float32), {"standard_name": "longitude", "units": "degrees_east"}),
            }

            attrs = {
                "title": f"Vertical Depth Transect Cross-Section ({var_name})",
                "total_distance_km": float(data.get("total_distance_km", 0.0)),
                "Conventions": "CF-1.8",
            }

            if include_provenance and "provenance" in data:
                attrs["provenance_json"] = json.dumps(data["provenance"])

            ds = xr.Dataset(data_vars, coords=coords, attrs=attrs)
            ds.to_netcdf(str(output_filepath), engine="h5netcdf")
            return True

        return cls.export_records_to_file([], output_filepath)
