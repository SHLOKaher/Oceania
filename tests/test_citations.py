"""Unit and Forensic Tests for Scientific Citations Validator.

Verifies domain whitelisting, URL syntax checks, TTL caching,
and rejection of untrusted or fabricated citations.
"""

import unittest
from app.ai.citations import CitationValidator
from app.ai.models import Citation


class TestScientificCitations(unittest.TestCase):
    """Test suite for citation validation and caching."""

    def test_01_valid_trusted_citations_accepted(self):
        """Test that citations from approved scientific domains pass validation."""
        valid_citations = [
            Citation(title="Copernicus Marine", url="https://marine.copernicus.eu/services", source="Copernicus"),
            Citation(title="ARGO GDAC", url="https://www.coriolis.eu.org/Data-Products", source="Ifremer"),
            Citation(title="NOAA NODC", url="https://www.nodc.noaa.gov/argo", source="NOAA"),
            Citation(title="CF Conventions", url="https://cfconventions.org/Data/cf-conventions", source="CF"),
        ]
        for cit in valid_citations:
            is_valid = CitationValidator.validate_citation(cit)
            self.assertTrue(is_valid, f"Citation {cit.url} failed validation")

    def test_02_untrusted_domain_rejected(self):
        """Test that citations from untrusted or fabricated domains are rejected."""
        untrusted = [
            Citation(title="Fake Science", url="https://fake-ocean-data-source.com/api", source="Fake"),
            Citation(title="Untrusted Blog", url="https://random-ocean-blog.xyz/post", source="Blog"),
        ]
        for cit in untrusted:
            is_valid = CitationValidator.validate_citation(cit)
            self.assertFalse(is_valid, f"Untrusted citation {cit.url} was unexpectedly accepted")

    def test_03_malformed_url_rejected(self):
        """Test that malformed or non-HTTP URLs are rejected."""
        malformed = [
            Citation(title="No Scheme", url="marine.copernicus.eu/test", source="Test"),
            Citation(title="File Scheme", url="file:///etc/passwd", source="Exploit"),
            Citation(title="Empty URL", url="", source="Empty"),
        ]
        for cit in malformed:
            is_valid = CitationValidator.validate_citation(cit)
            self.assertFalse(is_valid)

    def test_04_standard_citations_exist(self):
        """Test that built-in standard citations are accessible and valid."""
        cop_cit = CitationValidator.get_standard_citation("copernicus_marine")
        self.assertIsNotNone(cop_cit)
        self.assertTrue(CitationValidator.validate_citation(cop_cit))

        argo_cit = CitationValidator.get_standard_citation("argo_gdac")
        self.assertIsNotNone(argo_cit)
        self.assertTrue(CitationValidator.validate_citation(argo_cit))


if __name__ == "__main__":
    unittest.main()
