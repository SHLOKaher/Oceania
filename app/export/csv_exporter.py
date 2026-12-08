"""Scientific CSV Exporter.

Serializes ARGO in-situ measurements, Copernicus Marine records, and
analytical results into explicit, machine-readable CSV format with native QC flags and provenance.
"""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict, List, Optional


class CSVExporter:
    """Serializes query records and analytical results to CSV."""

    @classmethod
    def export_records(
        cls,
        records: List[Dict[str, Any]],
        provenance: Optional[List[Dict[str, Any]]] = None,
        include_provenance: bool = True,
        include_qc: bool = True,
    ) -> str:
        """Export tabular records to CSV string."""
        if not records:
            output = io.StringIO()
            if include_provenance and provenance:
                output.write(f"# PROVENANCE: {json.dumps(provenance)}\n")
            output.write("status\nNO_DATA\n")
            return output.getvalue()

        output = io.StringIO()

        # Write provenance comment header if requested
        if include_provenance and provenance:
            output.write(f"# OCEANIA SCIENTIFIC DATA EXPORT\n")
            output.write(f"# PROVENANCE: {json.dumps(provenance[0] if provenance else {})}\n")

        # Determine columns dynamically from record schema
        fieldnames = []
        for r in records:
            for k in r.keys():
                if not include_qc and k.endswith("_qc"):
                    continue
                if k not in fieldnames:
                    fieldnames.append(k)

        writer = csv.DictWriter(output, fieldnames=fieldnames, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()

        for rec in records:
            row = {}
            for k in fieldnames:
                val = rec.get(k)
                row[k] = "" if val is None else val
            writer.writerow(row)

        return output.getvalue()

    @classmethod
    def export_analysis(
        cls,
        analysis_type: str,
        data: Dict[str, Any],
        include_provenance: bool = True,
        include_qc: bool = True,
    ) -> str:
        """Export direct analytical workspace payload (Profile, Timeseries, Comparison, Transect) to CSV."""
        output = io.StringIO()
        prov = data.get("provenance", {})

        if include_provenance and prov:
            output.write(f"# OCEANIA SCIENTIFIC ANALYSIS EXPORT: {analysis_type.upper()}\n")
            output.write(f"# PROVENANCE: {json.dumps(prov)}\n")

        writer = csv.writer(output, lineterminator="\n")

        if analysis_type == "profile":
            headers = ["variable", "pressure_dbar", "depth_m", "value", "unit"]
            if include_qc:
                headers.extend(["qc_flag", "data_mode"])
            writer.writerow(headers)

            profiles_by_var = data.get("profiles_by_variable", {})
            for var_name, points in profiles_by_var.items():
                for pt in points:
                    row = [
                        var_name,
                        pt.get("pressure_dbar"),
                        pt.get("depth_m"),
                        pt.get("value"),
                        pt.get("unit"),
                    ]
                    if include_qc:
                        row.extend([pt.get("qc_flag", 1), pt.get("data_mode", "D")])
                    writer.writerow(row)

        elif analysis_type == "timeseries":
            headers = ["timestamp", "value", "unit", "depth_m", "source_type", "dataset_id"]
            writer.writerow(headers)
            points = data.get("points", [])
            depth = data.get("depth_m", 0.0)
            for pt in points:
                writer.writerow([
                    pt.get("timestamp"),
                    pt.get("value"),
                    pt.get("unit"),
                    depth,
                    pt.get("source_type"),
                    pt.get("dataset_id"),
                ])

        elif analysis_type == "comparison":
            headers = ["depth_m", "pressure_dbar", "observation_value", "model_value", "difference", "unit", "spatial_distance_km", "temporal_offset_hours"]
            if include_qc:
                headers.extend(["obs_qc_flag", "obs_data_mode"])
            writer.writerow(headers)
            points = data.get("comparison_points", [])
            for pt in points:
                row = [
                    pt.get("depth_m"),
                    pt.get("pressure_dbar"),
                    pt.get("observation_value"),
                    pt.get("model_value"),
                    pt.get("difference"),
                    pt.get("unit"),
                    pt.get("spatial_distance_km"),
                    pt.get("temporal_offset_hours"),
                ]
                if include_qc:
                    row.extend([pt.get("obs_qc_flag", 1), pt.get("obs_data_mode", "D")])
                writer.writerow(row)

        elif analysis_type in ["transect", "cross_section"]:
            headers = ["distance_km", "latitude", "longitude", "depth_m", "value", "unit", "source"]
            writer.writerow(headers)
            points = data.get("grid_points", [])
            for pt in points:
                writer.writerow([
                    pt.get("distance_km"),
                    pt.get("latitude"),
                    pt.get("longitude"),
                    pt.get("depth_m"),
                    pt.get("value"),
                    pt.get("unit"),
                    pt.get("source"),
                ])
        else:
            writer.writerow(["key", "value"])
            for k, v in data.items():
                if k not in ["profiles_by_variable", "points", "comparison_points", "grid_points", "provenance"]:
                    writer.writerow([k, str(v)])

        return output.getvalue()
