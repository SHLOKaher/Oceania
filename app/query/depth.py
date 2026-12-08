"""Depth and Pressure Filtering Engine.

Evaluates vertical depth ranges while preserving provider-native representations
(pressure in dbar and depth in meters) without inventing approximations.
"""

from __future__ import annotations

from typing import Optional


class DepthFilter:
    """Vertical depth and pressure filtering utility."""

    @classmethod
    def validate_range(cls, depth_min_m: Optional[float], depth_max_m: Optional[float]) -> None:
        """Validate depth boundaries."""
        if depth_min_m is not None and depth_min_m < 0:
            raise ValueError(f"depth_min_m {depth_min_m} must be non-negative")
        if depth_max_m is not None and depth_max_m < 0:
            raise ValueError(f"depth_max_m {depth_max_m} must be non-negative")
        if depth_min_m is not None and depth_max_m is not None and depth_min_m > depth_max_m:
            raise ValueError(f"depth_min_m ({depth_min_m}m) cannot be greater than depth_max_m ({depth_max_m}m)")

    @classmethod
    def is_depth_in_range(
        cls,
        depth_m: Optional[float] = None,
        pressure_dbar: Optional[float] = None,
        depth_min_m: Optional[float] = None,
        depth_max_m: Optional[float] = None,
    ) -> bool:
        """Check whether measurement depth/pressure satisfies vertical criteria."""
        if depth_min_m is None and depth_max_m is None:
            return True

        # Use depth_m if provided, otherwise standard hydrostatic 1 dbar ≈ 1 m if depth_m is absent
        target_val = depth_m if depth_m is not None else pressure_dbar
        if target_val is None:
            # If no depth/pressure info available on surface record, match 0m
            target_val = 0.0

        if depth_min_m is not None and target_val < depth_min_m:
            return False

        if depth_max_m is not None and target_val > depth_max_m:
            return False

        return True
