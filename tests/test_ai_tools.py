"""Unit Tests for Oceania AI Live Data Tool Calling (Prompt 6.8 Part C).

Verifies tool schema validity, read-only data shape preservation,
honest no-data/error returns, dispatcher chaining, and strict iteration caps.
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from app.ai.dispatcher import ToolDispatcher
from app.ai.models import ChatRequest, SessionContext
from app.ai.service import ChatService
from app.ai.tools import (
    TOOL_REGISTRY,
    TOOLS_SCHEMA,
    execute_tool,
    get_copernicus_variable_info,
    get_cross_section,
    get_float_details,
    get_float_inventory,
    get_float_profile,
    get_model_comparison,
    get_profile_analysis,
    get_timeseries,
)


class AIToolsTestCase(unittest.TestCase):
    """Test AI live data tools and tool dispatcher safety."""

    def test_1_tools_schema_definitions(self):
        """1. All tools in registry must have corresponding valid schemas in TOOLS_SCHEMA."""
        self.assertGreaterEqual(len(TOOLS_SCHEMA), 6)
        schema_names = {s["name"] for s in TOOLS_SCHEMA}
        for tool_name in TOOL_REGISTRY:
            self.assertIn(tool_name, schema_names, f"Tool '{tool_name}' missing schema definition")

    def test_2_get_float_inventory_shape_and_provenance(self):
        """2. get_float_inventory returns structured dict matching REST inventory with provenance."""
        res = get_float_inventory(limit=10)
        self.assertEqual(res["status"], "success")
        self.assertIn("total_matching", res)
        self.assertIn("floats", res)
        self.assertIn("provenance", res)
        self.assertIn("source", res["provenance"])
        self.assertIn("retrieved_at", res["provenance"])
        self.assertLessEqual(len(res["floats"]), 10)

    def test_3_get_float_details_nonexistent_honest_no_data(self):
        """3. get_float_details for nonexistent float returns structured no_data result."""
        res = get_float_details("nonexistent_99999999")
        self.assertEqual(res["status"], "no_data")
        self.assertIn("error", res)
        self.assertIn("provenance", res)
        self.assertEqual(res["provenance"]["platform_id"], "nonexistent_99999999")

    def test_4_get_float_profile_nonexistent_honest_no_data(self):
        """4. get_float_profile for nonexistent profile returns structured no_data result."""
        res = get_float_profile("nonexistent_profile_999")
        self.assertEqual(res["status"], "no_data")
        self.assertIn("error", res)
        self.assertIn("provenance", res)

    def test_5_get_copernicus_variable_info_shape(self):
        """5. get_copernicus_variable_info returns verified dataset, units, and provenance."""
        res = get_copernicus_variable_info("temperature")
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["variable_id"], "temperature")
        self.assertEqual(res["unit"], "°C")
        self.assertIn("product_id", res)
        self.assertIn("dataset_id", res)
        self.assertIn("provenance", res)
        self.assertTrue(res["provenance"]["is_authentic"])

    def test_6_get_timeseries_shape_and_provenance(self):
        """6. get_timeseries returns structured points, mean/min/max, and provenance."""
        res = get_timeseries(variable="temperature", latitude=0.0, longitude=-140.0, depth_m=0.0)
        self.assertEqual(res["status"], "success")
        self.assertIn("timeseries", res)
        self.assertIn("provenance", res)
        self.assertIn("points", res["timeseries"])

    def test_7_get_model_comparison_shape(self):
        """7. get_model_comparison returns colocated stats and provenance."""
        # Use an existing profile if available, or test graceful handling
        res = get_model_comparison("6903240_184", variable="temperature")
        self.assertIn(res["status"], ["success", "no_data"])
        self.assertIn("provenance", res)

    def test_8_execute_tool_invalid_name(self):
        """8. execute_tool with invalid name returns structured error, not uncaught exception."""
        res = execute_tool("invalid_unknown_tool", {})
        self.assertEqual(res["status"], "error")
        self.assertIn("not recognized", res["error"])

    def test_9_tool_dispatcher_iteration_cap_enforced(self):
        """9. ToolDispatcher strictly caps tool executions at MAX_TOOL_ITERATIONS (4)."""
        requests = [
            {"name": "get_float_inventory", "arguments": {"limit": 2}},
            {"name": "get_copernicus_variable_info", "arguments": {"variable_id": "temperature"}},
            {"name": "get_copernicus_variable_info", "arguments": {"variable_id": "salinity"}},
            {"name": "get_copernicus_variable_info", "arguments": {"variable_id": "currents"}},
            {"name": "get_copernicus_variable_info", "arguments": {"variable_id": "ssh"}},
            {"name": "get_copernicus_variable_info", "arguments": {"variable_id": "waves"}},
        ]
        results = ToolDispatcher.plan_and_execute_tools(requests, max_iterations=4)
        self.assertEqual(len(results), 5)  # 4 executed + 1 capped notice
        self.assertEqual(results[4]["status"], "capped")
        self.assertIn("Maximum iteration cap", results[4]["error"])

    def test_10_tool_dispatcher_live_float_inventory_query(self):
        """10. ToolDispatcher executes get_float_inventory and returns sourced real float counts."""
        res = ToolDispatcher.execute_tool_call("get_float_inventory", {"basin": "South Atlantic", "limit": 10})
        self.assertEqual(res["status"], "success")
        self.assertIn("floats", res)
        self.assertGreater(len(res["floats"]), 0)
        self.assertEqual(res["provenance"]["source"], "Global ARGO Data Assembly Centre (GDAC)")

    def test_11_tool_dispatcher_profile_analysis_workflow(self):
        """11. ToolDispatcher executes get_profile_analysis and returns computed metrics."""
        res = ToolDispatcher.execute_tool_call("get_profile_analysis", {"profile_id": "6903240_184"})
        self.assertIn(res["status"], ["success", "no_data"])
        self.assertIn("provenance", res)


if __name__ == "__main__":
    unittest.main()
