"""FastAPI Endpoints for Advanced Scientific Data Querying.

Provides spatial, temporal, depth, QC, and parameter-filtered queries across
authentic ARGO profiling float observations and Copernicus Marine datasets.
"""

from fastapi import APIRouter, HTTPException, status

from app.query.engine import QueryEngine
from app.query.models import QueryRequest, QueryResponse

router = APIRouter(prefix="/api/query", tags=["Scientific Querying"])


@router.post("", response_model=QueryResponse, summary="Execute Scientific Parameter Query")
async def execute_scientific_query(req: QueryRequest):
    """Execute spatial, temporal, depth, QC, and variable queries on oceanographic data."""
    try:
        response = QueryEngine.execute_query(req)
        return response
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query execution error: {str(exc)}",
        )
