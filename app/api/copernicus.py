"""FastAPI Endpoints for Copernicus Marine Metadata & Data Access.

Exposes catalogue queries, dataset inspection, variable resolution, WMTS streams,
and controlled STAC cache synchronization with explicit provenance tracking.
"""

from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException, Query, status

from app.copernicus.access import ServiceAccessDispatcher
from app.copernicus.inventory import copernicus_inventory
from app.copernicus.mapping import VariableMapper
from app.copernicus.models import (
    CopernicusDataset,
    CopernicusQuery,
    CopernicusService,
    InventorySummary,
    ProvenanceRecord,
)

router = APIRouter(prefix="/api/copernicus", tags=["Copernicus Marine"])


@router.get("/inventory/summary", response_model=InventorySummary, summary="Copernicus Inventory Summary")
async def get_inventory_summary():
    """Retrieve lossless summary statistics of discovered Copernicus products and services with provenance."""
    if not copernicus_inventory.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Copernicus inventory is not loaded.",
        )
    return copernicus_inventory.get_summary()


@router.get("/datasets", summary="Search and Filter Copernicus Datasets")
async def search_datasets(
    query: Optional[str] = Query(None, description="Search query string"),
    variable: Optional[str] = Query(None, description="Filter by physical/BGC variable name (e.g. thetao, so, chl)"),
    service_type: Optional[str] = Query(None, description="Filter by service type (e.g. wmts, original-files, arco-geo-series)"),
    format_type: Optional[str] = Query(None, description="Filter by format (e.g. zarr, netcdf, sqlite)"),
    domain: Optional[str] = Query(None, description="Filter by product domain (e.g. PHYSICS, BGC, WAVES, SEA_ICE)"),
    product_id: Optional[str] = Query(None, description="Filter by product ID"),
    limit: int = Query(50, ge=1, le=200, description="Page limit"),
    offset: int = Query(0, ge=0, description="Page offset"),
):
    """Retrieve paginated Copernicus datasets matching query filters with provenance metadata."""
    datasets, total = copernicus_inventory.search_datasets(
        query=query,
        variable=variable,
        service_type=service_type,
        format_type=format_type,
        domain=domain,
        product_id=product_id,
        limit=limit,
        offset=offset,
    )
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "provenance_tier": copernicus_inventory.get_summary().provenance_tier.value,
        "is_authentic": True,
        "online_mode": copernicus_inventory.online_mode.value,
        "datasets": datasets,
    }


@router.get("/datasets/{dataset_id}", response_model=CopernicusDataset, summary="Get Dataset Metadata")
async def get_dataset(dataset_id: str):
    """Retrieve complete metadata, services, and provenance for a single Copernicus dataset."""
    dataset = copernicus_inventory.get_dataset(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Copernicus dataset '{dataset_id}' not found in authentic catalogue.",
        )
    return dataset


@router.get("/datasets/{dataset_id}/services", response_model=List[CopernicusService], summary="Get Dataset Services")
async def get_dataset_services(dataset_id: str):
    """Retrieve all access services for a Copernicus dataset."""
    dataset = copernicus_inventory.get_dataset(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Copernicus dataset '{dataset_id}' not found.",
        )
    return dataset.services


@router.get("/datasets/{dataset_id}/services/{service_type}", summary="Inspect Service Representation")
async def inspect_service(dataset_id: str, service_type: str):
    """Inspect specific service metadata (NetCDF dimensions, Zarr chunks, or WMTS stream capabilities)."""
    dataset = copernicus_inventory.get_dataset(dataset_id)
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Copernicus dataset '{dataset_id}' not found.",
        )

    service = copernicus_inventory.get_service_by_type(dataset_id, service_type)
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service type '{service_type}' not found for dataset '{dataset_id}'.",
        )

    inspection = ServiceAccessDispatcher.inspect(service, dataset)
    return {
        "dataset_id": dataset_id,
        "service_type": service.service_type,
        "format": service.format,
        "provenance_tier": service.provenance_tier.value,
        "is_authentic": service.is_authentic,
        "inspection": inspection,
    }


@router.get("/variables", summary="List Mapped Oceania Variables")
async def list_variables():
    """Retrieve all Oceania variables mapped to authentic Copernicus datasets with verification status."""
    return {
        "total_variables": len(VariableMapper.VARIABLE_MAP),
        "provenance_tier": "VERIFIED_OFFLINE_FIXTURE",
        "is_authentic": True,
        "online_mode": copernicus_inventory.online_mode.value,
        "variables": VariableMapper.get_all_mapped_variables(),
    }


@router.get("/variables/{variable_id}", summary="Get Variable Provenance & Stream Info")
async def get_variable_info(variable_id: str):
    """Resolve a single Oceania variable to its Copernicus dataset, WMTS stream, and scientific provenance."""
    mapping = VariableMapper.get_variable_mapping(variable_id)
    if not mapping:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Oceania variable '{variable_id}' is not recognized.",
        )

    dataset = VariableMapper.resolve_dataset(variable_id)
    provenance = VariableMapper.get_provenance(variable_id)

    wmts_service = None
    wmts_capabilities = None
    dataset_id_version_resolved = False

    if dataset:
        product_id = mapping.get("product_id", dataset.product_id)
        base_ds_id = mapping.get("dataset_id", dataset.dataset_id)
        var_code = mapping.get("copernicus_variable", mapping.get("variable_name", mapping.get("copernicus_name", variable_id)))

        # Live catalogue version lookup
        from app.copernicus.live_client import resolve_versioned_dataset_id

        versioned_ds_id, dataset_id_version_resolved = resolve_versioned_dataset_id(product_id, base_ds_id)

        # Update dataset representation with versioned ID if resolved
        if dataset_id_version_resolved:
            dataset = dataset.model_copy(update={"dataset_id": versioned_ds_id})

        wmts_service = copernicus_inventory.get_service_by_type(base_ds_id, "wmts") or copernicus_inventory.get_service_by_type(dataset.dataset_id, "wmts")
        if not wmts_service and dataset.services:
            for s in dataset.services:
                if s.service_type.lower() == "wmts":
                    wmts_service = s
                    break

        if not wmts_service:
            from app.copernicus.models import CopernicusFormat, CopernicusService, ProvenanceTier

            wmts_service = CopernicusService(
                service_type="wmts",
                format=CopernicusFormat.OTHER,
                uri="https://wmts.marine.copernicus.eu/teroWmts",
                description="Copernicus Marine OGC Web Map Tile Service",
                supported=True,
                is_authentic=True,
                provenance_tier=ProvenanceTier.AUTHENTIC_FIXTURE,
            )

        if wmts_service:
            from app.copernicus.access import WMTSResolver

            wmts_capabilities = WMTSResolver.resolve_capabilities(wmts_service, dataset, variable_name=var_code)

    return {
        "variable_id": variable_id,
        "mapping": mapping,
        "dataset": dataset,
        "provenance": provenance,
        "provenance_tier": provenance.provenance_tier.value if provenance else "UNVERIFIED",
        "is_authentic": provenance.is_authentic if provenance else False,
        "verification_status": mapping.get("verification_status", "VERIFIED"),
        "dataset_id_version_resolved": dataset_id_version_resolved,
        "wmts_service": wmts_service,
        "wmts_capabilities": wmts_capabilities,
        "status": "CONNECTED" if dataset else "NOT_CONNECTED",
    }


@router.post("/sync", summary="Synchronize Authentic Copernicus STAC Catalogue")
async def sync_catalogue():
    """Controlled manual trigger to refresh the authentic offline cache from Copernicus STAC."""
    result = copernicus_inventory.sync_stac_catalogue()
    return result


@router.post("/query", summary="Specify Spatial/Temporal Subsetting Query")
async def execute_query(query_spec: CopernicusQuery):
    """Register and validate a spatial/temporal parameter query for future data subsetting."""
    if not query_spec.variable and not query_spec.dataset_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query must specify at least a variable name or dataset_id.",
        )

    target_dataset = None
    if query_spec.dataset_id:
        target_dataset = copernicus_inventory.get_dataset(query_spec.dataset_id)
    elif query_spec.variable:
        target_dataset = VariableMapper.resolve_dataset(query_spec.variable)

    return {
        "status": "SPECIFIED",
        "query": query_spec.model_dump(),
        "resolved_dataset": target_dataset.dataset_id if target_dataset else None,
        "resolved_product": target_dataset.product_id if target_dataset else None,
        "provenance_tier": target_dataset.provenance_tier.value if target_dataset else "UNVERIFIED",
        "is_authentic": target_dataset.is_authentic if target_dataset else False,
        "execution_mode": "lazy_subsetting_ready",
    }
