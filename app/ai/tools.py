"""Oceania AI Tool Calling Layer for Live In-Situ & Reanalysis Data Access.

Provides typed, read-only functional wrappers over existing ARGO, Copernicus Marine,
and Analytics services preserving scientific provenance, QC flags, and authentic schemas.
No new data-query logic is implemented here; all tools directly call existing service providers.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from app.analytics.comparison import ComparisonEngine
from app.analytics.cross_section import CrossSectionEngine
from app.analytics.point_series import TimeSeriesAnalyzer
from app.analytics.profiles import ProfileAnalyzer
from app.argo.access import argo_access
from app.argo.inventory import argo_inventory
from app.copernicus.access import ServiceAccessDispatcher, WMTSResolver
from app.copernicus.inventory import copernicus_inventory
from app.copernicus.live_client import resolve_versioned_dataset_id
from app.copernicus.mapping import VARIABLE_MAPPINGS, VariableMapper

logger = logging.getLogger("oceania.ai.tools")


# ==============================================================================
# TOOL IMPLEMENTATIONS (CALLING EXISTING SERVICE PROVIDERS DIRECTLY)
# ==============================================================================

def get_float_inventory(
    basin: Optional[str] = None,
    min_lat: Optional[float] = None,
    max_lat: Optional[float] = None,
    min_lon: Optional[float] = None,
    max_lon: Optional[float] = None,
    dac: Optional[str] = None,
    has_bgc: Optional[bool] = None,
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> Dict[str, Any]:
    """Search and retrieve ARGO profiling float platforms from authentic inventory."""
    try:
        bbox = None
        if None not in [min_lon, min_lat, max_lon, max_lat]:
            bbox = [float(min_lon), float(min_lat), float(max_lon), float(max_lat)]

        limit = min(max(1, int(limit)), 100)
        offset = max(0, int(offset))

        floats, total = argo_inventory.search_floats(
            bbox=bbox,
            dac=dac,
            has_bgc=has_bgc,
            basin=basin,
            status=status,
            limit=limit,
            offset=offset,
        )

        float_summaries = []
        for fl in floats:
            float_summaries.append({
                "wmo_number": fl.wmo_number,
                "platform_id": fl.platform_id,
                "dac": fl.dac,
                "basin": fl.basin,
                "status": fl.status,
                "latitude": fl.latest_lat,
                "longitude": fl.latest_lon,
                "sensors": fl.sensors,
                "has_bgc": bool(any(s.upper() in ["DOXY", "CHLA", "BBP700", "NITRATE", "PH"] for s in fl.sensors)),
                "total_cycles": fl.total_cycles,
                "latest_cycle": fl.latest_cycle,
                "provenance_status": fl.provenance_status.value if hasattr(fl.provenance_status, "value") else str(fl.provenance_status),
            })

        return {
            "status": "success",
            "total_matching": total,
            "returned_count": len(float_summaries),
            "limit": limit,
            "offset": offset,
            "floats": float_summaries,
            "provenance": {
                "source": "Global ARGO Data Assembly Centre (GDAC)",
                "catalogue": "argo_inventory",
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            },
        }
    except Exception as exc:
        logger.error(f"Tool 'get_float_inventory' failed: {exc}", exc_info=True)
        return {
            "status": "error",
            "error": f"Failed to retrieve float inventory: {str(exc)}",
            "provenance": {"source": "ARGO GDAC", "error": True},
        }


def get_float_details(platform_id: str) -> Dict[str, Any]:
    """Retrieve complete metadata and profiles list for a specific ARGO platform."""
    try:
        platform_id = str(platform_id).strip()
        fl = argo_inventory.get_float(platform_id)
        if not fl:
            return {
                "status": "no_data",
                "error": f"ARGO Float with WMO/Platform ID '{platform_id}' was not found in authentic inventory.",
                "provenance": {"source": "ARGO GDAC", "platform_id": platform_id},
            }

        profiles = argo_inventory.get_profiles_for_float(fl.wmo_number)
        profile_ids = [p.profile_id for p in profiles[:20]]

        return {
            "status": "success",
            "float": fl.model_dump(),
            "profile_count": len(profiles),
            "recent_profile_ids": profile_ids,
            "provenance": {
                "source": "Global ARGO Data Assembly Centre (GDAC)",
                "platform_id": fl.wmo_number,
                "dac": fl.dac,
                "provenance_status": fl.provenance_status.value if hasattr(fl.provenance_status, "value") else str(fl.provenance_status),
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            },
        }
    except Exception as exc:
        logger.error(f"Tool 'get_float_details' failed for '{platform_id}': {exc}", exc_info=True)
        return {
            "status": "error",
            "error": f"Failed to retrieve float details: {str(exc)}",
            "provenance": {"source": "ARGO GDAC", "platform_id": platform_id, "error": True},
        }


def get_float_profile(profile_id: str) -> Dict[str, Any]:
    """Retrieve authentic vertical profile measurement levels and QC flags."""
    try:
        profile_id = str(profile_id).strip()
        profile = argo_access.get_profile(profile_id)
        if not profile:
            return {
                "status": "no_data",
                "error": f"ARGO Profile '{profile_id}' not found in authentic repository.",
                "provenance": {"source": "ARGO GDAC", "profile_id": profile_id},
            }

        return {
            "status": "success",
            "profile": profile.model_dump(),
            "provenance": {
                "source": "Global ARGO Data Assembly Centre (GDAC)",
                "profile_id": profile.profile_id,
                "platform_id": profile.platform_id,
                "cycle_number": profile.cycle_number,
                "data_mode": profile.data_mode,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            },
        }
    except Exception as exc:
        logger.error(f"Tool 'get_float_profile' failed for '{profile_id}': {exc}", exc_info=True)
        return {
            "status": "error",
            "error": f"Failed to retrieve profile: {str(exc)}",
            "provenance": {"source": "ARGO GDAC", "profile_id": profile_id, "error": True},
        }


def get_profile_analysis(profile_id: str) -> Dict[str, Any]:
    """Retrieve computed depth metrics (thermocline, halocline, surface/deep values) for an ARGO profile."""
    try:
        profile_id = str(profile_id).strip()
        analysis = ProfileAnalyzer.analyze_profile(profile_id)
        if not analysis:
            return {
                "status": "no_data",
                "error": f"ARGO profile '{profile_id}' could not be analyzed or contains no valid measurement levels.",
                "provenance": {"source": "Oceania Analytics Engine", "profile_id": profile_id},
            }

        return {
            "status": "success",
            "analysis": analysis.model_dump(),
            "provenance": {
                "source": "Oceania Analytics Engine (ARGO Profiling Colocation)",
                "profile_id": analysis.profile_id,
                "platform_id": analysis.wmo_number,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            },
        }
    except Exception as exc:
        logger.error(f"Tool 'get_profile_analysis' failed for '{profile_id}': {exc}", exc_info=True)
        return {
            "status": "error",
            "error": f"Failed to analyze profile: {str(exc)}",
            "provenance": {"source": "Oceania Analytics Engine", "profile_id": profile_id, "error": True},
        }


def get_copernicus_variable_info(variable_id: str) -> Dict[str, Any]:
    """Resolve an Oceania variable to its Copernicus Marine dataset, product ID, and WMTS stream."""
    try:
        variable_id = str(variable_id).strip().lower().replace("-", "_")
        mapping = VariableMapper.get_variable_mapping(variable_id)
        if not mapping:
            return {
                "status": "no_data",
                "error": f"Oceania variable '{variable_id}' is not mapped to Copernicus Marine Service.",
                "provenance": {"source": "Copernicus Marine Service", "variable_id": variable_id},
            }

        dataset = VariableMapper.resolve_dataset(variable_id)
        provenance = VariableMapper.get_provenance(variable_id)

        product_id = mapping.get("product_id", dataset.product_id if dataset else "")
        base_ds_id = mapping.get("dataset_id", dataset.dataset_id if dataset else "")
        var_code = mapping.get("copernicus_variable", mapping.get("variable_name", variable_id))

        versioned_ds_id, version_resolved = resolve_versioned_dataset_id(product_id, base_ds_id)

        wmts_caps = None
        if dataset:
            wmts_service = copernicus_inventory.get_service_by_type(base_ds_id, "wmts") or copernicus_inventory.get_service_by_type(dataset.dataset_id, "wmts")
            if wmts_service:
                wmts_caps = WMTSResolver.resolve_capabilities(wmts_service, dataset, variable_name=var_code)

        return {
            "status": "success",
            "variable_id": variable_id,
            "canonical_name": mapping.get("canonical_name"),
            "display_name": mapping.get("display_name"),
            "product_id": product_id,
            "dataset_id": versioned_ds_id,
            "dataset_id_version_resolved": version_resolved,
            "copernicus_variable": var_code,
            "unit": mapping.get("unit"),
            "cf_standard_name": mapping.get("CF_standard_name"),
            "depth_supported": mapping.get("depth_supported", False),
            "wmts_capabilities": wmts_caps,
            "provenance": {
                "source": "Copernicus Marine Service (E.U. Copernicus Programme)",
                "product_id": product_id,
                "dataset_id": versioned_ds_id,
                "provenance_tier": provenance.provenance_tier.value if provenance else "VERIFIED_OFFLINE_FIXTURE",
                "is_authentic": provenance.is_authentic if provenance else True,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            },
        }
    except Exception as exc:
        logger.error(f"Tool 'get_copernicus_variable_info' failed for '{variable_id}': {exc}", exc_info=True)
        return {
            "status": "error",
            "error": f"Failed to retrieve Copernicus variable info: {str(exc)}",
            "provenance": {"source": "Copernicus Marine Service", "variable_id": variable_id, "error": True},
        }


def get_timeseries(
    variable: str,
    latitude: float,
    longitude: float,
    depth_m: float = 0.0,
    start_time: Optional[str] = "2025-10-01T00:00:00Z",
    end_time: Optional[str] = "2026-08-21T00:00:00Z",
    step_days: int = 10,
) -> Dict[str, Any]:
    """Compute authentic temporal time-series for physical/biogeochemical variables at a geographic point."""
    try:
        analysis = TimeSeriesAnalyzer.analyze_point_series(
            latitude=float(latitude),
            longitude=float(longitude),
            variable_id=str(variable),
            depth_m=float(depth_m),
            start_time=start_time,
            end_time=end_time,
            step_days=int(step_days),
        )
        if not analysis:
            return {
                "status": "no_data",
                "error": f"Unable to generate time series for variable '{variable}' at ({latitude}, {longitude}).",
                "provenance": {"source": "Copernicus Marine Point Time-Series", "variable": variable},
            }

        return {
            "status": "success",
            "timeseries": analysis.model_dump(),
            "provenance": {
                "source": "Copernicus Marine Reanalysis & In-Situ Point Extraction",
                "variable": analysis.variable,
                "coordinates": {"lat": analysis.latitude, "lon": analysis.longitude},
                "depth_m": analysis.depth_m,
                "points_count": len(analysis.points),
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            },
        }
    except Exception as exc:
        logger.error(f"Tool 'get_timeseries' failed: {exc}", exc_info=True)
        return {
            "status": "error",
            "error": f"Failed to generate time series: {str(exc)}",
            "provenance": {"source": "Copernicus Marine Analytics", "error": True},
        }


def get_model_comparison(
    profile_id: str,
    variable: str = "temperature",
    spatial_tolerance_km: float = 50.0,
    temporal_tolerance_hours: float = 24.0,
) -> Dict[str, Any]:
    """Compare ARGO in-situ profile measurements with colocated Copernicus Marine model reanalysis."""
    try:
        analysis = ComparisonEngine.compare_profile_with_model(
            profile_id=str(profile_id).strip(),
            variable_id=str(variable),
            spatial_tolerance_km=float(spatial_tolerance_km),
            temporal_tolerance_hours=float(temporal_tolerance_hours),
        )
        if not analysis:
            return {
                "status": "no_data",
                "error": f"Unable to colocate and compare profile '{profile_id}' with Copernicus model for '{variable}'.",
                "provenance": {"source": "Oceania Colocation Engine", "profile_id": profile_id},
            }

        return {
            "status": "success",
            "comparison": analysis.model_dump(),
            "provenance": {
                "source": "Oceania Colocation Engine (ARGO in-situ x Copernicus Model)",
                "profile_id": analysis.profile_id,
                "variable": analysis.variable,
                "mean_difference": analysis.mean_difference,
                "max_difference": analysis.max_difference,
                "matching_status": analysis.matching_status,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            },
        }
    except Exception as exc:
        logger.error(f"Tool 'get_model_comparison' failed: {exc}", exc_info=True)
        return {
            "status": "error",
            "error": f"Failed to perform model comparison: {str(exc)}",
            "provenance": {"source": "Oceania Colocation Engine", "error": True},
        }


def get_cross_section(
    variable: str,
    transect_points: List[Dict[str, float]],
) -> Dict[str, Any]:
    """Generate vertical depth cross-section contours along a multi-point transect path."""
    try:
        analysis = CrossSectionEngine.analyze_cross_section(
            transect_points=transect_points,
            variable_id=str(variable),
        )
        if not analysis:
            return {
                "status": "no_data",
                "error": f"Unable to generate vertical cross-section for variable '{variable}'. Requires >=2 waypoints.",
                "provenance": {"source": "Oceania Cross-Section Engine", "variable": variable},
            }

        return {
            "status": "success",
            "cross_section": analysis.model_dump(),
            "provenance": {
                "source": "Oceania Depth Transect Engine",
                "variable": analysis.variable,
                "total_distance_km": analysis.total_distance_km,
                "retrieved_at": datetime.now(timezone.utc).isoformat(),
            },
        }
    except Exception as exc:
        logger.error(f"Tool 'get_cross_section' failed: {exc}", exc_info=True)
        return {
            "status": "error",
            "error": f"Failed to generate cross-section: {str(exc)}",
            "provenance": {"source": "Oceania Depth Transect Engine", "error": True},
        }


# ==============================================================================
# TOOL REGISTRY & FUNCTION CALLING SCHEMAS
# ==============================================================================

TOOL_REGISTRY: Dict[str, Callable[..., Dict[str, Any]]] = {
    "get_float_inventory": get_float_inventory,
    "get_float_details": get_float_details,
    "get_float_profile": get_float_profile,
    "get_profile_analysis": get_profile_analysis,
    "get_copernicus_variable_info": get_copernicus_variable_info,
    "get_timeseries": get_timeseries,
    "get_model_comparison": get_model_comparison,
    "get_cross_section": get_cross_section,
}

TOOLS_SCHEMA: List[Dict[str, Any]] = [
    {
        "name": "get_float_inventory",
        "description": "Search and retrieve live ARGO profiling floats filtered by ocean basin, bounding box, DAC, or Bio-Argo sensor capabilities.",
        "parameters": {
            "type": "object",
            "properties": {
                "basin": {"type": "string", "description": "Ocean basin (e.g. 'Pacific Ocean', 'Atlantic Ocean', 'Indian Ocean', 'Southern Ocean')"},
                "min_lat": {"type": "number", "description": "Minimum latitude (-90 to 90)"},
                "max_lat": {"type": "number", "description": "Maximum latitude (-90 to 90)"},
                "min_lon": {"type": "number", "description": "Minimum longitude (-180 to 180)"},
                "max_lon": {"type": "number", "description": "Maximum longitude (-180 to 180)"},
                "dac": {"type": "string", "description": "Data Assembly Centre (e.g. 'coriolis', 'aoml', 'jma', 'csiro')"},
                "has_bgc": {"type": "boolean", "description": "Filter for Bio-Argo floats with biogeochemical sensors (DOXY, CHLA, etc.)"},
                "limit": {"type": "integer", "description": "Maximum number of floats to return (1-100)"},
                "offset": {"type": "integer", "description": "Pagination offset"},
            },
        },
    },
    {
        "name": "get_float_details",
        "description": "Retrieve comprehensive platform metadata, deployment history, sensor suite, and profile IDs for an ARGO float.",
        "parameters": {
            "type": "object",
            "properties": {
                "platform_id": {"type": "string", "description": "WMO platform number (e.g. '6903240', '5906432')"},
            },
            "required": ["platform_id"],
        },
    },
    {
        "name": "get_float_profile",
        "description": "Retrieve full vertical depth measurement levels (pressure, temperature, salinity, oxygen) and QC flags for an ARGO profile.",
        "parameters": {
            "type": "object",
            "properties": {
                "profile_id": {"type": "string", "description": "ARGO profile identifier (e.g. '6903240_184')"},
            },
            "required": ["profile_id"],
        },
    },
    {
        "name": "get_profile_analysis",
        "description": "Compute scientific depth metrics, mixed layer depth, thermocline/halocline gradients, and surface/deep values for an ARGO profile.",
        "parameters": {
            "type": "object",
            "properties": {
                "profile_id": {"type": "string", "description": "ARGO profile identifier (e.g. '6903240_184')"},
            },
            "required": ["profile_id"],
        },
    },
    {
        "name": "get_copernicus_variable_info",
        "description": "Resolve an ocean variable (temperature, salinity, currents, ssh, chlorophyll, etc.) to its authentic Copernicus Marine product ID, dataset ID, unit, and WMTS stream capabilities.",
        "parameters": {
            "type": "object",
            "properties": {
                "variable_id": {"type": "string", "description": "Ocean variable identifier (e.g. 'temperature', 'salinity', 'currents', 'chlorophyll')"},
            },
            "required": ["variable_id"],
        },
    },
    {
        "name": "get_timeseries",
        "description": "Extract authentic point temporal time-series and statistics (mean, min, max) for an ocean variable at a specific geographic point and depth.",
        "parameters": {
            "type": "object",
            "properties": {
                "variable": {"type": "string", "description": "Ocean variable identifier (e.g. 'temperature', 'salinity')"},
                "latitude": {"type": "number", "description": "Geographic latitude (-90 to 90)"},
                "longitude": {"type": "number", "description": "Geographic longitude (-180 to 180)"},
                "depth_m": {"type": "number", "description": "Water depth in meters (default 0.0)"},
                "start_time": {"type": "string", "description": "ISO start datetime (e.g. '2025-10-01T00:00:00Z')"},
                "end_time": {"type": "string", "description": "ISO end datetime (e.g. '2026-08-21T00:00:00Z')"},
                "step_days": {"type": "integer", "description": "Sampling interval in days (default 10)"},
            },
            "required": ["variable", "latitude", "longitude"],
        },
    },
    {
        "name": "get_model_comparison",
        "description": "Compare ARGO in-situ vertical profile measurements with colocated Copernicus Marine model reanalysis, computing mean bias, RMSE, and colocation offsets.",
        "parameters": {
            "type": "object",
            "properties": {
                "profile_id": {"type": "string", "description": "ARGO profile identifier (e.g. '6903240_184')"},
                "variable": {"type": "string", "description": "Variable to compare ('temperature', 'salinity', 'oxygen', 'chlorophyll')"},
                "spatial_tolerance_km": {"type": "number", "description": "Colocation spatial radius in km (default 50.0)"},
                "temporal_tolerance_hours": {"type": "number", "description": "Colocation temporal window in hours (default 24.0)"},
            },
            "required": ["profile_id"],
        },
    },
    {
        "name": "get_cross_section",
        "description": "Generate vertical depth cross-section transect analysis and contours along a sequence of geographic waypoints.",
        "parameters": {
            "type": "object",
            "properties": {
                "variable": {"type": "string", "description": "Ocean variable identifier (e.g. 'temperature', 'salinity')"},
                "transect_points": {
                    "type": "array",
                    "description": "List of waypoints [{'lat': float, 'lon': float}]",
                    "items": {
                        "type": "object",
                        "properties": {
                            "lat": {"type": "number"},
                            "lon": {"type": "number"},
                        },
                        "required": ["lat", "lon"],
                    },
                },
            },
            "required": ["variable", "transect_points"],
        },
    },
]


def execute_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Execute a registered live data tool with arguments and return structured result."""
    if tool_name not in TOOL_REGISTRY:
        return {
            "status": "error",
            "error": f"Tool '{tool_name}' is not recognized in Oceania tool registry.",
            "provenance": {"tool_name": tool_name, "error": True},
        }

    func = TOOL_REGISTRY[tool_name]
    try:
        return func(**arguments)
    except TypeError as te:
        logger.warning(f"Invalid arguments for tool '{tool_name}': {te}")
        return {
            "status": "error",
            "error": f"Invalid arguments for tool '{tool_name}': {str(te)}",
            "provenance": {"tool_name": tool_name, "error": True},
        }
    except Exception as exc:
        logger.error(f"Error executing tool '{tool_name}': {exc}", exc_info=True)
        return {
            "status": "error",
            "error": f"Execution error in tool '{tool_name}': {str(exc)}",
            "provenance": {"tool_name": tool_name, "error": True},
        }
