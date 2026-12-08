"""Unit and Forensic Tests for AI Command Dispatcher.

Verifies closed command vocabulary constraints, server-side validation,
rejection of arbitrary or malformed parameters, and rejection of invented float IDs.
"""

import unittest
from app.ai.dispatcher import CommandDispatcher
from app.ai.models import Command, SessionContext


class TestAICommandDispatcher(unittest.TestCase):
    """Test suite for server-side AI command validation."""

    def test_01_valid_commands_accepted(self):
        """Test that legitimate commands matching the closed vocabulary pass validation."""
        valid_commands = [
            Command(action="setVariable", params={"variable": "temperature"}),
            Command(action="setVariable", params={"variable": "salinity"}),
            Command(action="setDate", params={"date": "2026-08-21"}),
            Command(action="setDepth", params={"depth_m": 500.0}),
            Command(action="setSceneMode", params={"mode": "2D"}),
            Command(action="panTo", params={"lat": 35.5, "lon": -45.2}),
            Command(action="openAnalyticsWorkspace", params={"tab": "profile"}),
            Command(action="openAnalyticsWorkspace", params={"tab": "timeseries"}),
            Command(action="closeAnalyticsWorkspace", params={}),
            Command(action="setColorblindMode", params={"on": True}),
        ]

        for cmd in valid_commands:
            is_valid, reason = CommandDispatcher.validate_command(cmd)
            self.assertTrue(is_valid, f"Command {cmd.action} failed validation: {reason}")

    def test_02_unknown_command_rejected(self):
        """Test that arbitrary or unknown commands are strictly rejected."""
        unknown_cmds = [
            Command(action="executeJavaScript", params={"code": "alert('test')"}),
            Command(action="deleteDatabase", params={}),
            Command(action="arbitraryAction", params={"foo": "bar"}),
        ]
        for cmd in unknown_cmds:
            is_valid, reason = CommandDispatcher.validate_command(cmd)
            self.assertFalse(is_valid)
            self.assertIn("not in the closed command vocabulary", reason)

    def test_03_malformed_coordinates_rejected(self):
        """Test that panTo strictly rejects invalid latitudes and longitudes."""
        invalid_coords = [
            Command(action="panTo", params={"lat": 95.0, "lon": 0.0}),
            Command(action="panTo", params={"lat": -91.0, "lon": 0.0}),
            Command(action="panTo", params={"lat": 0.0, "lon": 190.0}),
            Command(action="panTo", params={"lat": "invalid", "lon": 0.0}),
            Command(action="panTo", params={}),
        ]
        for cmd in invalid_coords:
            is_valid, reason = CommandDispatcher.validate_command(cmd)
            self.assertFalse(is_valid)

    def test_04_invented_float_id_rejected(self):
        """Test that selectFloat strictly rejects invented or non-surfaced platform IDs."""
        fake_cmd = Command(action="selectFloat", params={"platform_id": "float_999999999_fake"})
        is_valid, reason = CommandDispatcher.validate_command(fake_cmd)
        self.assertFalse(is_valid)
        self.assertIn("not in authentic inventory", reason)

    def test_05_unsupported_analytics_tab_rejected(self):
        """Test that openAnalyticsWorkspace rejects non-existent tabs."""
        invalid_tab_cmd = Command(action="openAnalyticsWorkspace", params={"tab": "unsupported_dashboard"})
        is_valid, reason = CommandDispatcher.validate_command(invalid_tab_cmd)
        self.assertFalse(is_valid)

    def test_06_unsupported_variable_rejected(self):
        """Test that setVariable rejects non-existent variables."""
        invalid_var_cmd = Command(action="setVariable", params={"variable": "fabricated_metric"})
        is_valid, reason = CommandDispatcher.validate_command(invalid_var_cmd)
        self.assertFalse(is_valid)

    def test_07_filter_and_validate_list(self):
        """Test batch filtering of commands removes all invalid actions."""
        mixed = [
            Command(action="setVariable", params={"variable": "salinity"}),
            Command(action="unknownAction", params={}),
            Command(action="panTo", params={"lat": 10.0, "lon": 20.0}),
            Command(action="selectFloat", params={"platform_id": "invented_id"}),
        ]
        approved = CommandDispatcher.filter_and_validate_commands(mixed)
        self.assertEqual(len(approved), 2)
        self.assertEqual(approved[0].action, "setVariable")
        self.assertEqual(approved[1].action, "panTo")


if __name__ == "__main__":
    unittest.main()
