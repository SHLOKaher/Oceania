"""Temporal Filtering and Validation Engine.

Parses, validates, and evaluates ISO-8601 timestamps and temporal ranges
with strict timezone awareness and range validation.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Union


class TemporalFilter:
    """Temporal validation and range filtering utility."""

    @classmethod
    def parse_datetime(cls, time_str: str) -> datetime:
        """Parse ISO-8601 string to timezone-aware UTC datetime."""
        if not time_str:
            raise ValueError("Timestamp string cannot be empty")

        clean_str = time_str.strip()
        # Handle trailing Z
        if clean_str.endswith("Z"):
            clean_str = clean_str[:-1] + "+00:00"

        try:
            dt = datetime.fromisoformat(clean_str)
        except Exception as exc:
            raise ValueError(f"Invalid ISO-8601 timestamp '{time_str}': {exc}")

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)

        return dt

    @classmethod
    def validate_range(cls, start_time: Optional[str], end_time: Optional[str]) -> None:
        """Ensure start_time <= end_time if both are provided."""
        if start_time and end_time:
            dt_start = cls.parse_datetime(start_time)
            dt_end = cls.parse_datetime(end_time)
            if dt_start > dt_end:
                raise ValueError(f"Temporal start_time '{start_time}' is after end_time '{end_time}'")

    @classmethod
    def is_time_in_range(
        cls,
        time_val: Union[str, datetime],
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
    ) -> bool:
        """Check whether time_val is within [start_time, end_time]."""
        if not start_time and not end_time:
            return True

        if isinstance(time_val, str):
            dt = cls.parse_datetime(time_val)
        else:
            dt = time_val if time_val.tzinfo else time_val.replace(tzinfo=timezone.utc)

        if start_time:
            dt_start = cls.parse_datetime(start_time)
            if dt < dt_start:
                return False

        if end_time:
            dt_end = cls.parse_datetime(end_time)
            if dt > dt_end:
                return False

        return True
