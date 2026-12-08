"""FastAPI Endpoints for Scientific Data & Analysis Export.

Exposes CSV, JSON, and NetCDF export generation, metadata lookup,
and secure file download streaming for query datasets and workspace analysis payloads.
"""

from pathlib import Path
from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.export.exporter import data_exporter
from app.export.models import (
    AnalysisExportRequest,
    ExportFormat,
    ExportRequest,
    ExportResult,
)

router = APIRouter(prefix="/api/export", tags=["Scientific Data Export"])

MEDIA_TYPES = {
    ExportFormat.CSV: "text/csv",
    ExportFormat.JSON: "application/json",
    ExportFormat.NETCDF: "application/x-netcdf",
}


@router.post("", response_model=ExportResult, summary="Generate Query Export")
async def create_query_export(req: ExportRequest):
    """Generate machine-readable CSV, JSON, or NetCDF export from a scientific query."""
    try:
        result = data_exporter.create_query_export(req)
        return result
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Export generation failed: {str(exc)}",
        )


@router.post("/analysis", response_model=ExportResult, summary="Export Direct Analysis Result")
async def create_analysis_export(req: AnalysisExportRequest):
    """Generate CSV, JSON, or NetCDF export directly from active analysis workspace payload."""
    try:
        result = data_exporter.create_analysis_export(req)
        return result
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analysis export failed: {str(exc)}",
        )


@router.get("/{export_id}", response_model=ExportResult, summary="Get Export Metadata")
async def get_export_metadata(export_id: str):
    """Retrieve metadata and download status for a generated export."""
    try:
        result = data_exporter.get_export_result(export_id)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Export '{export_id}' not found.",
            )
        return result
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )


@router.get("/{export_id}/download", summary="Download Exported File")
async def download_export_file(export_id: str):
    """Stream generated scientific export file (CSV, JSON, NetCDF)."""
    try:
        filepath = data_exporter.get_export_filepath(export_id)
        if not filepath or not filepath.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Export file for ID '{export_id}' not found or expired.",
            )

        filename = filepath.name
        ext = filepath.suffix.lstrip(".").lower()
        fmt = ExportFormat.NETCDF if ext in ["netcdf", "nc"] else ExportFormat(ext)
        media_type = MEDIA_TYPES.get(fmt, "application/octet-stream")

        return FileResponse(
            path=str(filepath),
            media_type=media_type,
            filename=filename,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"File download failed: {str(exc)}",
        )
