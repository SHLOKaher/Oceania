"""Server-Side Closed Command Vocabulary Dispatcher & Validator.

Validates LLM action commands against the closed vocabulary, ensures no arbitrary
execution or fabricated IDs reach the client, and strips invalid actions.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Any, Dict, List, Optional, Set

from app.ai.models import Command, SessionContext
from app.argo.inventory import argo_inventory
from app.copernicus.mapping import VARIABLE_MAPPINGS

logger = logging.getLogger("oceania.ai.dispatcher")


class CommandDispatcher:
    """Validates and filters AI-generated action commands against strict platform constraints."""

    ALLOWED_ACTIONS: Set[str] = {
        "setVariable",
        "setDate",
        "setDepth",
        "setSceneMode",
        "panTo",
        "selectFloat",
        "toggleTrajectory",
        "openAnalyticsWorkspace",
        "closeAnalyticsWorkspace",
        "setColorblindMode",
    }

    ALLOWED_VARIABLES: Set[str] = set(VARIABLE_MAPPINGS.keys()) | {
        "temperature",
        "salinity",
        "temp_anomaly",
        "currents",
        "ssh",
        "waves",
        "chlorophyll",
        "oxygen",
        "acidity",
        "biomass",
        "wind",
        "sea_ice",
        "argo",
    }

    ALLOWED_ANALYTICS_TABS: Set[str] = {
        "profile",
        "timeseries",
        "comparison",
        "transect",
        "cross_section",
        "crosssection",
    }

    @classmethod
    def validate_command(cls, cmd: Command, context: Optional[SessionContext] = None) -> Tuple[bool, Optional[str]]:
        """Validate a single command against constraints and session state."""
        action = cmd.action
        params = cmd.params or {}

        if action not in cls.ALLOWED_ACTIONS:
            return False, f"Action '{action}' is not in the closed command vocabulary."

        if action == "setVariable":
            var_id = str(params.get("variable", "")).lower().replace("-", "_")
            if var_id not in cls.ALLOWED_VARIABLES:
                return False, f"Unsupported ocean variable '{var_id}'."
            cmd.params["variable"] = var_id
            return True, None

        elif action == "setDate":
            date_str = str(params.get("date", ""))
            try:
                date.fromisoformat(date_str)
                return True, None
            except Exception:
                return False, f"Invalid date format '{date_str}'. Expected YYYY-MM-DD."

        elif action == "setDepth":
            depth = params.get("depth_m")
            if depth is None or not isinstance(depth, (int, float)) or depth < 0 or depth > 12000:
                return False, f"Invalid depth value '{depth}'. Must be 0 <= depth <= 12000 m."
            return True, None

        elif action == "setSceneMode":
            mode = str(params.get("mode", "")).upper()
            if mode not in ["3D", "2D"]:
                return False, f"Invalid scene mode '{mode}'. Must be '3D' or '2D'."
            cmd.params["mode"] = mode
            return True, None

        elif action == "panTo":
            lat = params.get("lat")
            lon = params.get("lon")
            if lat is None or lon is None or not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
                return False, "panTo requires numeric 'lat' and 'lon'."
            if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
                return False, f"Coordinates ({lat}, {lon}) outside valid ranges."
            return True, None

        elif action == "selectFloat":
            platform_id = str(params.get("platform_id", "")).strip()
            if not platform_id:
                return False, "selectFloat requires 'platform_id'."

            # Strict Authenticity Check: Must exist in inventory or have been surfaced in session
            known_ids = set(argo_inventory.floats.keys())
            for fl in argo_inventory.floats.values():
                known_ids.add(fl.wmo_number)

            if context and context.surfaced_float_ids:
                known_ids.update(context.surfaced_float_ids)

            if platform_id not in known_ids:
                return False, f"ARGO Float ID '{platform_id}' is not in authentic inventory or active session."
            return True, None

        elif action == "toggleTrajectory":
            platform_id = str(params.get("platform_id", "")).strip()
            on_val = params.get("on")
            if not platform_id or not isinstance(on_val, bool):
                return False, "toggleTrajectory requires 'platform_id' and boolean 'on'."

            known_ids = set(argo_inventory.floats.keys())
            for fl in argo_inventory.floats.values():
                known_ids.add(fl.wmo_number)

            if context and context.surfaced_float_ids:
                known_ids.update(context.surfaced_float_ids)

            if platform_id not in known_ids:
                return False, f"ARGO Float ID '{platform_id}' not verified."
            return True, None

        elif action == "openAnalyticsWorkspace":
            tab = str(params.get("tab", "profile")).lower()
            if tab not in cls.ALLOWED_ANALYTICS_TABS:
                return False, f"Invalid analytics tab '{tab}'."
            cmd.params["tab"] = "transect" if tab == "cross_section" or tab == "crosssection" else tab
            return True, None

        elif action == "closeAnalyticsWorkspace":
            return True, None

        elif action == "setColorblindMode":
            on_val = params.get("on")
            if not isinstance(on_val, bool):
                return False, "setColorblindMode requires boolean 'on'."
            return True, None

        return False, "Unhandled command."

    @classmethod
    def filter_and_validate_commands(cls, commands: List[Command], context: Optional[SessionContext] = None) -> List[Command]:
        """Validate an array of commands and discard any that fail validation."""
        approved: List[Command] = []
        for cmd in commands:
            is_valid, reason = cls.validate_command(cmd, context)
            if is_valid:
                approved.append(cmd)
            else:
                logger.warning(f"Rejected invalid AI command '{cmd.action}': {reason}")
        return approved


class ToolDispatcher:
    """Dispatches and coordinates live data tool calling with iteration safety limits."""

    MAX_TOOL_ITERATIONS: int = 4

    @classmethod
    def execute_tool_call(cls, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single tool call through the safe tool registry."""
        from app.ai.tools import execute_tool
        return execute_tool(tool_name, arguments)

    @classmethod
    def plan_and_execute_tools(
        cls,
        tool_requests: List[Dict[str, Any]],
        max_iterations: int = 4,
    ) -> List[Dict[str, Any]]:
        """Execute a batch of tool requests subject to the strict per-turn iteration cap."""
        cap = min(max_iterations, cls.MAX_TOOL_ITERATIONS)
        results: List[Dict[str, Any]] = []

        for i, req in enumerate(tool_requests):
            if i >= cap:
                logger.warning(f"Tool execution capped at {cap} iterations per turn. Skipping remaining requests.")
                results.append({
                    "tool": req.get("name", "unknown"),
                    "status": "capped",
                    "error": f"Execution halted: Maximum iteration cap ({cap}) reached for this turn.",
                    "provenance": {"source": "ToolDispatcher", "iteration_cap": cap},
                })
                break

            name = req.get("name", "")
            args = req.get("arguments", {})
            res = cls.execute_tool_call(name, args)
            results.append({
                "tool": name,
                "arguments": args,
                "result": res,
            })

        return results

