"""Tests for same-origin SPA and static asset serving in FastAPI."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_spa_routes_and_api_precedence(client: TestClient) -> None:
    # API routes must still match before SPA fallback
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    # Unknown /api/* routes must return 404 JSON, not index.html
    missing_api = client.get("/api/does-not-exist")
    assert missing_api.status_code == 404

    # Root and SPA client-side routes should serve index.html when frontend/dist exists
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    assert "text/html" in root_resp.headers.get("content-type", "")

    spa_resp = client.get("/dashboard")
    assert spa_resp.status_code == 200
    assert "text/html" in spa_resp.headers.get("content-type", "")


def test_csp_headers_for_frontend_and_api(client: TestClient) -> None:
    # API routes retain restrictive API_CSP
    api_resp = client.get("/api/health")
    assert api_resp.status_code == 200
    assert api_resp.headers.get("Content-Security-Policy") == (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'"
    )

    # Frontend SPA root receives FRONTEND_CSP
    root_resp = client.get("/")
    assert root_resp.status_code == 200
    root_csp = root_resp.headers.get("Content-Security-Policy", "")
    assert "script-src 'self'" in root_csp
    assert "https://fonts.googleapis.com" in root_csp
    assert "https://fonts.gstatic.com" in root_csp
    assert "'unsafe-eval'" not in root_csp
    assert root_resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert root_resp.headers.get("X-Frame-Options") == "DENY"

    # /assets/* receives FRONTEND_CSP
    assets_resp = client.get("/assets/nonexistent.js")
    assets_csp = assets_resp.headers.get("Content-Security-Policy", "")
    assert "script-src 'self'" in assets_csp
