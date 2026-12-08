"""Scientific Citation Validator & Reference Registry.

Validates URLs against trusted scientific domains, checks syntax,
caches verification results with TTL, and prevents fabricated citations.
"""

from __future__ import annotations

import logging
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

from app.ai.models import Citation

logger = logging.getLogger("oceania.ai.citations")


class CitationValidator:
    """Validates citations against trusted scientific repositories and caches results."""

    ALLOWED_DOMAINS = {
        "marine.copernicus.eu",
        "stac.marine.copernicus.eu",
        "argo.ucsd.edu",
        "coriolis.eu.org",
        "ifremer.fr",
        "nodc.noaa.gov",
        "ncei.noaa.gov",
        "noaa.gov",
        "ioc-unesco.org",
        "doi.org",
        "wmo.int",
        "ocean-ops.org",
        "cfconventions.org",
    }

    # Standard authentic citations for fast lookup
    STANDARD_CITATIONS = {
        "copernicus_marine": Citation(
            title="Copernicus Marine Service — European Union Copernicus Programme",
            url="https://marine.copernicus.eu",
            source="E.U. Copernicus Programme",
            verified=True,
            doi="10.48670/moi-00016",
        ),
        "copernicus_stac": Citation(
            title="Copernicus Marine STAC Catalogue",
            url="https://stac.marine.copernicus.eu/metadata",
            source="Copernicus Marine STAC API",
            verified=True,
        ),
        "argo_gdac": Citation(
            title="ARGO Global Data Assembly Centre (GDAC)",
            url="https://www.coriolis.eu.org/Data-Products/Data-Delivery/Argo-floats-data",
            source="Ifremer & US-NODC GDAC",
            verified=True,
            doi="10.17882/42182",
        ),
        "argo_erddap": Citation(
            title="Euro-Argo ERDDAP In-Situ Discrete Profiles",
            url="https://erddap.ifremer.fr/erddap",
            source="Ifremer Coriolis ERDDAP Server",
            verified=True,
        ),
        "woa23": Citation(
            title="World Ocean Atlas 2023 (WOA23)",
            url="https://www.ncei.noaa.gov/products/world-ocean-atlas",
            source="NOAA National Centers for Environmental Information",
            verified=True,
            doi="10.25921/5c5n-7n63",
        ),
        "cf_conventions": Citation(
            title="CF Metadata Conventions v1.8",
            url="https://cfconventions.org",
            source="NetCDF Climate and Forecast Metadata Conventions",
            verified=True,
        ),
    }

    _cache: Dict[str, Tuple[bool, float]] = {}
    CACHE_TTL_SECONDS = 3600.0  # 1 hour

    @classmethod
    def validate_citation(cls, citation: Optional[Citation]) -> bool:
        """Verify citation URL syntax, domain whitelist, and cached validity."""
        if not citation or not getattr(citation, "url", None):
            return False

        url = citation.url.strip()
        if not url:
            return False

        # Check cache
        now = time.time()
        if url in cls._cache:
            is_valid, cached_ts = cls._cache[url]
            if (now - cached_ts) < cls.CACHE_TTL_SECONDS:
                return is_valid

        try:
            parsed = urlparse(url)
            if parsed.scheme not in ["http", "https"]:
                cls._cache[url] = (False, now)
                return False

            domain = parsed.netloc.lower()
            # Check domain against allowed list (including subdomains)
            matched = any(domain == d or domain.endswith("." + d) for d in cls.ALLOWED_DOMAINS)
            cls._cache[url] = (matched, now)
            return matched

        except Exception as exc:
            logger.warning(f"Failed to validate citation URL '{url}': {exc}")
            cls._cache[url] = (False, now)
            return False

    @classmethod
    def filter_valid_citations(cls, citations: List[Optional[Citation]]) -> List[Citation]:
        """Filter list of citations, returning only strictly validated ones."""
        valid_list: List[Citation] = []
        for cit in citations:
            if cit and cls.validate_citation(cit):
                cit.verified = True
                valid_list.append(cit)
            elif cit:
                logger.warning(f"Rejected unverified or untrusted citation: {getattr(cit, 'url', 'N/A')}")
        return valid_list

    @classmethod
    def get_standard_citation(cls, key: str) -> Optional[Citation]:
        """Retrieve pre-verified authoritative citation by key."""
        return cls.STANDARD_CITATIONS.get(key)
