"""Tests for the FastAPI health check and CORS configuration."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_health_endpoint_returns_ok() -> None:
    """GET /health returns 200 and matches the HealthResponse contract."""
    client = TestClient(create_app())
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "BizMate AI API"
    assert "environment" in data
    assert "timestamp" in data
    assert isinstance(data["supabase_configured"], bool)


def test_health_cors_allows_configured_frontend_origin() -> None:
    """CORS headers permit requests from the configured local frontend origin."""
    client = TestClient(create_app())
    response = client.get("/health", headers={"Origin": "http://localhost:3000"})

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
