"""Machine-Readable Scientific Export Provenance Builder.

Generates structured provenance records for exported datasets and analyses,
maintaining distinct and un-collapsed provenance traces for ARGO and Copernicus Marine sources.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class ExportProvenanceBuilder:
    """Builds comprehensive machine-readable provenance blocks for scientific exports."""

    OCEANIA_VERSION = "0.1.0"
    ARGO_QC_STANDARD = "ARGO Quality Control Manual v3.4"
    COPERNICUS_POLICY = "CC-BY-4.0 / E.U. Copernicus Programme"

    @classmethod
    def build_export_provenance(
        cls,
        export_id: str,
        source: str,
        query_params: Dict[str, Any],
        provider_provenance: List[Dict[str, Any]],
        additional_meta: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Construct full provenance array preserving distinct provider traces."""
        timestamp = datetime.now(timezone.utc).isoformat()
        provenance_records: List[Dict[str, Any]] = []

        # Common export header entry
        provenance_records.append({
            "export_id": export_id,
            "export_generated_at": timestamp,
            "export_engine": f"Oceania Scientific Exporter v{cls.OCEANIA_VERSION}",
            "source_type": source,
            "query_specification": query_params,
        })

        # Include provider-specific records
        for p in provider_provenance:
            prov_entry = dict(p)
            prov_entry["verified_at"] = timestamp
            provenance_records.append(prov_entry)

        return provenance_records
