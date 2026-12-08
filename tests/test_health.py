"""Tests for Oceania root and health endpoints."""

import unittest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    """Verify that GET /api/health returns 200 and healthy status."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "Oceania"
    assert "version" in data


def test_root_endpoint():
    """Verify that GET / serves the HTML application shell."""
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "Oceania" in response.text


class HealthEndpointTestCase(unittest.TestCase):
    """Unittest test case runner."""

    def test_health(self):
        test_health_endpoint()

    def test_root(self):
        test_root_endpoint()


if __name__ == "__main__":
    unittest.main()
