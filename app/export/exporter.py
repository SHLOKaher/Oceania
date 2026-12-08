"""Scientific Data Export Manager and Secure Storage Layer.

Coordinates CSV, JSON, and NetCDF serialization, manages secure export file storage,
prevents path traversal attacks, enforces atomic file writes, and cleans up expired files.
"""

from __future__ import annotations

import logging
import os
import re
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import settings
from app.core.errors import QueryTooLargeError, SecurityViolationError
from app.export.csv_exporter import CSVExporter
from app.export.json_exporter import JSONExporter
from app.export.models import (
    AnalysisExportRequest,
    ExportFormat,
    ExportRequest,
    ExportResult,
)
from app.export.netcdf_exporter import NetCDFExporter
from app.export.provenance import ExportProvenanceBuilder
from app.query.engine import QueryEngine

logger = logging.getLogger("oceania.export.manager")


class DataExporter:
    """Central scientific data exporter managing file generation, security, and streaming."""

    def __init__(self, export_dir: Optional[Path] = None):
        self.export_dir = export_dir or settings.EXPORTS_DIR
        self.export_dir.mkdir(parents=True, exist_ok=True)
        self._export_registry: Dict[str, ExportResult] = {}
        self.cleanup_expired_exports()

    def _sanitize_id(self, export_id: str) -> str:
        """Validate export ID format strictly to prevent directory traversal."""
        if not re.match(r"^[a-zA-Z0-9_-]+$", export_id):
            raise SecurityViolationError(f"Invalid export ID format: '{export_id}'")
        return export_id

    def cleanup_expired_exports(self) -> int:
        """Remove export files older than configured retention period."""
        count = 0
        cutoff = time.time() - (settings.EXPORT_RETENTION_HOURS * 3600)
        try:
            for item in self.export_dir.glob("oceania_*"):
                if item.is_file() and item.stat().st_mtime < cutoff:
                    try:
                        item.unlink()
                        count += 1
                    except Exception:
                        pass
        except Exception as exc:
            logger.warning(f"Error during export cleanup: {exc}")
        return count

    def create_query_export(self, req: ExportRequest) -> ExportResult:
        """Generate and save scientific export from a validated QueryRequest."""
        # 1. Execute query
        query_resp = QueryEngine.execute_query(req.query)

        export_id = f"exp_{uuid.uuid4().hex[:12]}"
        created_at = datetime.now(timezone.utc).isoformat()
        records = query_resp.records
        source = req.query.source.value

        # Build provenance
        prov_list = ExportProvenanceBuilder.build_export_provenance(
            export_id=export_id,
            source=source,
            query_params=req.query.model_dump(exclude_none=True),
            provider_provenance=query_resp.provenance,
        )

        ext = req.format.value
        filename = f"oceania_{source}_{export_id}.{ext}"
        filepath = (self.export_dir / filename).resolve()

        # Security check: Ensure filepath is strictly inside export_dir
        if not str(filepath).startswith(str(self.export_dir.resolve())):
            raise SecurityViolationError("Path traversal attempt detected.")

        # Atomic write to temporary file first
        temp_file = Path(tempfile.NamedTemporaryFile(dir=str(self.export_dir), delete=False, suffix=f".tmp_{ext}").name)

        try:
            if req.format == ExportFormat.CSV:
                content_str = CSVExporter.export_records(
                    records=records,
                    provenance=prov_list,
                    include_provenance=req.include_provenance,
                    include_qc=req.include_qc,
                )
                with open(temp_file, "w", encoding="utf-8") as f:
                    f.write(content_str)

            elif req.format == ExportFormat.JSON:
                content_str = JSONExporter.export_records(
                    records=records,
                    query=req.query.model_dump(exclude_none=True),
                    metadata=query_resp.query_metadata.model_dump(),
                    provenance=prov_list,
                    include_provenance=req.include_provenance,
                    include_qc=req.include_qc,
                )
                with open(temp_file, "w", encoding="utf-8") as f:
                    f.write(content_str)

            elif req.format == ExportFormat.NETCDF:
                NetCDFExporter.export_records_to_file(
                    records=records,
                    output_filepath=temp_file,
                    provenance=prov_list,
                    include_provenance=req.include_provenance,
                    include_qc=req.include_qc,
                )

            # Check file size limit
            file_size = temp_file.stat().st_size if temp_file.exists() else 0
            max_bytes = settings.MAX_EXPORT_FILE_SIZE_MB * 1024 * 1024
            if file_size > max_bytes:
                temp_file.unlink(missing_ok=True)
                raise QueryTooLargeError(len(records), settings.MAX_SYNCHRONOUS_QUERY_RECORDS)

            # Atomic move to final destination
            os.replace(str(temp_file), str(filepath))

        except Exception:
            temp_file.unlink(missing_ok=True)
            raise

        result = ExportResult(
            export_id=export_id,
            format=req.format,
            filename=filename,
            download_url=f"/api/export/{export_id}/download",
            record_count=len(records),
            file_size_bytes=file_size,
            created_at=created_at,
            provenance=prov_list if req.include_provenance else [],
            metadata={
                "source": source,
                "query_id": query_resp.query_metadata.query_id,
                "parameters": req.query.model_dump(exclude_none=True),
            },
        )

        self._export_registry[export_id] = result
        logger.info(f"Export {export_id} ({req.format.value}) generated with {len(records)} records ({file_size} bytes).")
        return result

    def create_analysis_export(self, req: AnalysisExportRequest) -> ExportResult:
        """Generate and save scientific export directly from active analysis workspace payload."""
        export_id = f"exp_{uuid.uuid4().hex[:12]}"
        created_at = datetime.now(timezone.utc).isoformat()
        analysis_type = req.analysis_type.lower()
        data = req.analysis_data

        ext = req.format.value
        filename = f"oceania_{analysis_type}_{export_id}.{ext}"
        filepath = (self.export_dir / filename).resolve()

        if not str(filepath).startswith(str(self.export_dir.resolve())):
            raise SecurityViolationError("Path traversal attempt detected.")

        prov = data.get("provenance", {})
        prov_list = [prov] if prov else []

        temp_file = Path(tempfile.NamedTemporaryFile(dir=str(self.export_dir), delete=False, suffix=f".tmp_{ext}").name)

        try:
            if req.format == ExportFormat.CSV:
                content_str = CSVExporter.export_analysis(
                    analysis_type=analysis_type,
                    data=data,
                    include_provenance=req.include_provenance,
                    include_qc=req.include_qc,
                )
                with open(temp_file, "w", encoding="utf-8") as f:
                    f.write(content_str)

            elif req.format == ExportFormat.JSON:
                content_str = JSONExporter.export_analysis(
                    analysis_type=analysis_type,
                    data=data,
                    include_provenance=req.include_provenance,
                    include_qc=req.include_qc,
                )
                with open(temp_file, "w", encoding="utf-8") as f:
                    f.write(content_str)

            elif req.format == ExportFormat.NETCDF:
                NetCDFExporter.export_analysis_to_file(
                    analysis_type=analysis_type,
                    data=data,
                    output_filepath=temp_file,
                    include_provenance=req.include_provenance,
                    include_qc=req.include_qc,
                )

            file_size = temp_file.stat().st_size if temp_file.exists() else 0
            max_bytes = settings.MAX_EXPORT_FILE_SIZE_MB * 1024 * 1024
            if file_size > max_bytes:
                temp_file.unlink(missing_ok=True)
                raise QueryTooLargeError(0, settings.MAX_SYNCHRONOUS_QUERY_RECORDS)

            os.replace(str(temp_file), str(filepath))

        except Exception:
            temp_file.unlink(missing_ok=True)
            raise

        rec_count = 0
        if "points" in data:
            rec_count = len(data["points"])
        elif "comparison_points" in data:
            rec_count = len(data["comparison_points"])
        elif "grid_points" in data:
            rec_count = len(data["grid_points"])
        elif "profiles_by_variable" in data:
            for pts in data["profiles_by_variable"].values():
                rec_count += len(pts)

        result = ExportResult(
            export_id=export_id,
            format=req.format,
            filename=filename,
            download_url=f"/api/export/{export_id}/download",
            record_count=rec_count,
            file_size_bytes=file_size,
            created_at=created_at,
            provenance=prov_list if req.include_provenance else [],
            metadata={
                "analysis_type": analysis_type,
                "analysis_id": req.analysis_id,
            },
        )

        self._export_registry[export_id] = result
        logger.info(f"Analysis export {export_id} ({analysis_type}) created.")
        return result

    def get_export_result(self, export_id: str) -> Optional[ExportResult]:
        """Retrieve export metadata by export_id."""
        clean_id = self._sanitize_id(export_id)
        return self._export_registry.get(clean_id)

    def get_export_filepath(self, export_id: str) -> Optional[Path]:
        """Retrieve absolute path to generated export file with path traversal protection."""
        clean_id = self._sanitize_id(export_id)
        result = self._export_registry.get(clean_id)
        if not result:
            # Check on disk
            for ext in ["csv", "json", "netcdf", "nc"]:
                for prefix in ["oceania_argo_", "oceania_copernicus_", "oceania_combined_", "oceania_profile_", "oceania_timeseries_", "oceania_comparison_", "oceania_transect_"]:
                    candidate = (self.export_dir / f"{prefix}{clean_id}.{ext}").resolve()
                    if candidate.exists() and str(candidate).startswith(str(self.export_dir.resolve())):
                        return candidate
            return None

        filepath = (self.export_dir / result.filename).resolve()
        if filepath.exists() and str(filepath).startswith(str(self.export_dir.resolve())):
            return filepath
        return None


# Global Singleton Exporter Instance
data_exporter = DataExporter()
