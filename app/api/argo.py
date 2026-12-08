"""FastAPI Endpoints for ARGO Autonomous Profiling Float Observations.

Exposes global array summaries, float search, trajectories, and vertical profiles.
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, status

from app.argo.access import argo_access
from app.argo.inventory import argo_inventory
from app.argo.models import (
    ArgoFloat,
    ArgoProfile,
    ArgoQuery,
    ArgoSummary,
    ArgoTrajectoryPoint,
)

router = APIRouter(prefix="/api/argo", tags=["ARGO In-Situ Observations"])


@router.get("/summary", response_model=ArgoSummary, summary="ARGO Global Array Summary")
async def get_argo_summary():
    """Retrieve summary statistics of global ARGO autonomous profiling floats."""
    if not argo_inventory.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ARGO inventory is not loaded.",
        )
    return argo_inventory.get_summary()


@router.get("/floats", summary="Search and Filter ARGO Floats")
async def search_floats(
    min_lon: Optional[float] = Query(None, description="Minimum longitude (-180 to 180)"),
    min_lat: Optional[float] = Query(None, description="Minimum latitude (-90 to 90)"),
    max_lon: Optional[float] = Query(None, description="Maximum longitude (-180 to 180)"),
    max_lat: Optional[float] = Query(None, description="Maximum latitude (-90 to 90)"),
    dac: Optional[str] = Query(None, description="Data Assembly Centre (e.g. coriolis, aoml, jma, csiro)"),
    has_bgc: Optional[bool] = Query(None, description="Filter for Bio-Argo sensors (DOXY, CHLA, etc.)"),
    basin: Optional[str] = Query(None, description="Filter by ocean basin"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by float status (e.g. ACTIVE)"),
    limit: int = Query(100, ge=1, le=500, description="Page limit"),
    offset: int = Query(0, ge=0, description="Page offset"),
):
    """Retrieve paginated ARGO float platforms matching spatial and parameter filters."""
    bbox = None
    if None not in [min_lon, min_lat, max_lon, max_lat]:
        bbox = [min_lon, min_lat, max_lon, max_lat]

    floats, total = argo_inventory.search_floats(
        bbox=bbox,
        dac=dac,
        has_bgc=has_bgc,
        basin=basin,
        status=status_filter,
        limit=limit,
        offset=offset,
    )

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "floats": floats,
    }


@router.get("/floats/{platform_id}", response_model=ArgoFloat, summary="Get Float Platform Metadata")
async def get_float_details(platform_id: str):
    """Retrieve complete metadata and latest cycle information for a specific float platform."""
    argo_float = argo_inventory.get_float(platform_id)
    if not argo_float:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ARGO float '{platform_id}' not found.",
        )
    return argo_float


@router.get("/floats/{platform_id}/trajectory", response_model=List[ArgoTrajectoryPoint], summary="Get Float Drift Trajectory")
async def get_float_trajectory(platform_id: str):
    """Retrieve multi-cycle geospatial drift track for an ARGO float."""
    argo_float = argo_inventory.get_float(platform_id)
    if not argo_float:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ARGO float '{platform_id}' not found.",
        )
    return argo_access.get_trajectory(platform_id)


@router.get("/floats/{platform_id}/profiles", response_model=List[ArgoProfile], summary="Get Float Profile Headers")
async def get_float_profiles(platform_id: str):
    """Retrieve list of all profile headers generated during a float's mission."""
    argo_float = argo_inventory.get_float(platform_id)
    if not argo_float:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ARGO float '{platform_id}' not found.",
        )
    return argo_inventory.get_profiles_for_float(platform_id)


@router.get("/profiles/{profile_id}", response_model=ArgoProfile, summary="Get Full Vertical Profile Measurements")
async def get_profile_measurements(profile_id: str):
    """Retrieve lazy full vertical measurement levels and QC flags for a profile."""
    profile = argo_access.get_profile(profile_id)
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ARGO profile '{profile_id}' not found.",
        )
    return profile


@router.post("/query", summary="Specify ARGO Observation Query")
async def execute_argo_query(query_spec: ArgoQuery):
    """Register and validate an observational parameter query for float subsetting."""
    floats, total = argo_inventory.search_floats(
        bbox=query_spec.bbox,
        dac=query_spec.dac,
        has_bgc=query_spec.has_bgc,
        basin=query_spec.basin,
        status=query_spec.status,
        limit=query_spec.limit,
        offset=query_spec.offset,
    )

    return {
        "status": "SPECIFIED",
        "query": query_spec.model_dump(),
        "total_matching_floats": total,
        "returned_floats_count": len(floats),
        "execution_mode": "lazy_in_situ_access",
    }
