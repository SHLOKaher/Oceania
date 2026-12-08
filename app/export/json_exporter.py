"""Scientific JSON Exporter.

Serializes query records and analytical payloads to structured, validated JSON format
preserving complete provenance blocks, QC flags, and execution metadata.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional


class JSONExporter:
    """Serializes query records and analytical results to JSON."""

    @classmethod
    def export_records(
        cls,
        records: List[Dict[str, Any]],
        query: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        provenance: Optional[List[Dict[str, Any]]] = None,
        include_provenance: bool = True,
        include_qc: bool = True,
    ) -> str:
        """Export structured scientific data to JSON string."""
        filtered_records = []
        for r in records:
            rec = dict(r)
            if not include_qc:
                rec = {k: v for k, v in rec.items() if not k.endswith("_qc")}
            filtered_records.append(rec)

        payload: Dict[str, Any] = {
            "query": query or {},
            "record_count": len(filtered_records),
            "metadata": metadata or {},
            "records": filtered_records,
        }

        if include_provenance and provenance:
            payload["provenance"] = provenance

        return json.dumps(payload, indent=2, ensure_ascii=False)

    @classmethod
    def export_analysis(
        cls,
        analysis_type: str,
        data: Dict[str, Any],
        include_provenance: bool = True,
        include_qc: bool = True,
    ) -> str:
        """Export direct analytical result payload to JSON."""
        analysis_copy = dict(data)
        if not include_provenance and "provenance" in analysis_copy:
            del analysis_copy["provenance"]

        payload = {
            "analysis_type": analysis_type,
            "data": analysis_copy,
        }

        return json.dumps(payload, indent=2, ensure_ascii=False)
