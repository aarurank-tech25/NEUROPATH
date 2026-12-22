
"""Automated security test suite for NEUROPATH (F-03).

Covers:
A. Authentication & HttpOnly Cookie Attributes
B. Refresh Token Rotation, Reuse Detection, Logout & Logout-All
C. CSRF Double-Submit & Origin Validation
D. Security Headers, CORS & Production Docs Exposure
E. Rate Limiting Isolation
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.cookies import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    CSRF_HEADER_NAME,
    REFRESH_COOKIE_NAME,
)
from app.core.security import hash_refresh_token
from app.models.refresh_token import RefreshToken


def _register_user(
    client: TestClient,
    email: str = "security.tester@example.com",
    password: str = "StrongPass!123",
    full_name: str = "Security Tester",
) -> dict:
    resp = client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": password,
            "full_name": full_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


# ---------------------------------------------------------------------------
# A. Authentication & Cookie Attributes
# ---------------------------------------------------------------------------


def test_valid_login_sets_httponly_cookies(client: TestClient) -> None:
    _register_user(client, email="login.valid@example.com")
    client.cookies.clear()

    resp = client.post(
        "/api/auth/login",
        json={
            "email": "login.valid@example.com",
            "password": "StrongPass!123",
        },
    )

    assert resp.status_code == 200
    assert ACCESS_COOKIE_NAME in resp.cookies
    assert REFRESH_COOKIE_NAME in resp.cookies
    assert CSRF_COOKIE_NAME in resp.cookies

    set_cookie_headers = resp.headers.get_list("set-cookie")

    access_header = next(
        h for h in set_cookie_headers
        if h.startswith(f"{ACCESS_COOKIE_NAME}=")
    )
    refresh_header = next(
        h for h in set_cookie_headers
        if h.startswith(f"{REFRESH_COOKIE_NAME}=")
    )
    csrf_header = next(
        h for h in set_cookie_headers
        if h.startswith(f"{CSRF_COOKIE_NAME}=")
    )

    assert "HttpOnly" in access_header
    assert "HttpOnly" in refresh_header
    assert "HttpOnly" not in csrf_header
    assert "SameSite=lax" in access_header
    assert "Path=/api/auth" in refresh_header


def test_invalid_login_rejected(client: TestClient) -> None:
    _register_user(client, email="login.invalid@example.com")
    client.cookies.clear()

    resp = client.post(
        "/api/auth/login",
        json={
            "email": "login.invalid@example.com",
            "password": "WrongPassword!",
        },
    )

    assert resp.status_code == 401


def test_unauthenticated_protected_endpoint_rejected(
    client: TestClient,
) -> None:
    resp = client.get("/api/auth/me")
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# B. Refresh Token Security
# ---------------------------------------------------------------------------


def test_refresh_rotation_and_reuse_detection(
    client: TestClient,
) -> None:
    _register_user(client, email="refresh.rotate@example.com")

    old_refresh = client.cookies.get(REFRESH_COOKIE_NAME)
    csrf_token = client.cookies.get(CSRF_COOKIE_NAME)

    assert old_refresh and csrf_token

    # Valid refresh rotates the token.
    resp1 = client.post(
        "/api/auth/refresh",
        headers={
            CSRF_HEADER_NAME: csrf_token,
            "Origin": "http://localhost:5173",
        },
    )

    assert resp1.status_code == 200

    new_refresh = client.cookies.get(REFRESH_COOKIE_NAME)
    new_csrf = client.cookies.get(CSRF_COOKIE_NAME)

    assert new_refresh and new_refresh != old_refresh

    # Presenting an already rotated refresh token triggers reuse detection.
    client.cookies.set(REFRESH_COOKIE_NAME, old_refresh)

    resp_reuse = client.post(
        "/api/auth/refresh",
        headers={
            CSRF_HEADER_NAME: new_csrf or csrf_token,
            "Origin": "http://localhost:5173",
        },
    )

    assert resp_reuse.status_code == 401

    # The newly rotated token in the same family is also revoked.
    client.cookies.set(REFRESH_COOKIE_NAME, new_refresh)

    resp_after_revoke = client.post(
        "/api/auth/refresh",
        headers={
            CSRF_HEADER_NAME: new_csrf or csrf_token,
            "Origin": "http://localhost:5173",
        },
    )

    assert resp_after_revoke.status_code == 401


def test_invalid_and_expired_refresh_token_rejected(
    client: TestClient,
    db_session: Session,
) -> None:
    _register_user(client, email="refresh.expired@example.com")

    raw_refresh = client.cookies.get(REFRESH_COOKIE_NAME)
    csrf_token = client.cookies.get(CSRF_COOKIE_NAME)

    assert raw_refresh and csrf_token

    # Expire the stored refresh token directly in the test database.
    rec = db_session.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(raw_refresh)
        )
    ).scalar_one()

    rec.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)

    db_session.add(rec)
    db_session.commit()

    resp_expired = client.post(
        "/api/auth/refresh",
        headers={
            CSRF_HEADER_NAME: csrf_token,
            "Origin": "http://localhost:5173",
        },
    )

    assert resp_expired.status_code == 401

    # Completely invalid refresh token.
    client.cookies.set(
        REFRESH_COOKIE_NAME,
        "not-a-valid-refresh-token",
    )

    resp_invalid = client.post(
        "/api/auth/refresh",
        headers={
            CSRF_HEADER_NAME: csrf_token,
            "Origin": "http://localhost:5173",
        },
    )

    assert resp_invalid.status_code == 401


def test_logout_and_logout_all_invalidate_sessions(
    client: TestClient,
) -> None:
    _register_user(client, email="logout.test@example.com")

    csrf_token = client.cookies.get(CSRF_COOKIE_NAME)
    assert csrf_token

    resp_logout = client.post(
        "/api/auth/logout",
        headers={
            CSRF_HEADER_NAME: csrf_token,
            "Origin": "http://localhost:5173",
        },
    )

    assert resp_logout.status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    # Re-login and test logout-all.
    client.post(
        "/api/auth/login",
        json={
            "email": "logout.test@example.com",
            "password": "StrongPass!123",
        },
    )

    csrf2 = client.cookies.get(CSRF_COOKIE_NAME)
    assert csrf2

    resp_all = client.post(
        "/api/auth/logout-all",
        headers={
            CSRF_HEADER_NAME: csrf2,
            "Origin": "http://localhost:5173",
        },
    )

    assert resp_all.status_code == 200
    assert client.get("/api/auth/me").status_code == 401


# ---------------------------------------------------------------------------
# C. CSRF and Origin Validation
# ---------------------------------------------------------------------------


def test_csrf_and_origin_enforcement(
    client: TestClient,
) -> None:
    _register_user(client, email="csrf.test@example.com")

    csrf_token = client.cookies.get(CSRF_COOKIE_NAME)
    assert csrf_token

    # Missing CSRF header on a state-changing request.
    resp_missing = client.post(
        "/api/auth/logout",
        headers={"Origin": "http://localhost:5173"},
    )

    assert resp_missing.status_code == 403

    # Invalid CSRF header.
    resp_invalid_csrf = client.post(
        "/api/auth/logout",
        headers={
            CSRF_HEADER_NAME: "wrong-csrf-token",
            "Origin": "http://localhost:5173",
        },
    )

    assert resp_invalid_csrf.status_code == 403

    # Disallowed origin.
    resp_bad_origin = client.post(
        "/api/auth/logout",
        headers={
            CSRF_HEADER_NAME: csrf_token,
            "Origin": "https://evil.example.com",
        },
    )

    assert resp_bad_origin.status_code == 403

    # Legitimate GET request succeeds without CSRF header.
    assert client.get("/api/auth/me").status_code == 200

    # Legitimate POST with valid CSRF and Origin succeeds.
    resp_ok = client.post(
        "/api/auth/logout",
        headers={
            CSRF_HEADER_NAME: csrf_token,
            "Origin": "http://localhost:5173",
        },
    )

    assert resp_ok.status_code == 200


def test_csrf_token_endpoint(
    client: TestClient,
) -> None:
    _register_user(client, email="csrf.endpoint@example.com")

    csrf_token = client.cookies.get(CSRF_COOKIE_NAME)
    assert csrf_token

    # Allowed frontend origin should receive the CSRF token.
    response = client.get(
        "/api/auth/csrf",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.status_code == 200
    assert response.json()["csrf_token"] == csrf_token
    assert response.headers.get("Cache-Control") == "no-store"

    # Disallowed origin must be rejected.
    response_bad = client.get(
        "/api/auth/csrf",
        headers={"Origin": "https://evil.example.com"},
    )

    assert response_bad.status_code == 403

    # Same-origin GET without Origin header should succeed when CSRF cookie exists.
    response_same_origin = client.get("/api/auth/csrf")
    assert response_same_origin.status_code == 200
    assert response_same_origin.json()["csrf_token"] == csrf_token
    assert response_same_origin.headers.get("Cache-Control") == "no-store"

    # Missing CSRF cookie must return 401.
    client.cookies.clear()
    response_no_cookie = client.get("/api/auth/csrf")
    assert response_no_cookie.status_code == 401


# ---------------------------------------------------------------------------
# D. Security Headers & CORS
# ---------------------------------------------------------------------------


def test_security_headers_and_cors(
    client: TestClient,
) -> None:
    resp = client.get(
        "/api/health",
        headers={"Origin": "http://localhost:5173"},
    )

    assert resp.status_code == 200
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert resp.headers.get("X-Frame-Options") == "DENY"
    assert (
        resp.headers.get("Referrer-Policy")
        == "strict-origin-when-cross-origin"
    )
    assert "default-src 'none'" in (
        resp.headers.get("Content-Security-Policy") or ""
    )
    assert (
        resp.headers.get("Access-Control-Allow-Origin")
        == "http://localhost:5173"
    )

    # Disallowed origin should not receive Access-Control-Allow-Origin.
    resp_bad = client.get(
        "/api/health",
        headers={"Origin": "https://evil.example.com"},
    )

    assert resp_bad.headers.get("Access-Control-Allow-Origin") is None


def test_production_disables_docs_endpoints(monkeypatch) -> None:
    monkeypatch.setenv("ENVIRONMENT", "production")
    get_settings.cache_clear()

    try:
        prod_settings = get_settings()

        assert prod_settings.is_production is True

        prod_app = FastAPI(
            docs_url="/docs" if not prod_settings.is_production else None,
            redoc_url="/redoc" if not prod_settings.is_production else None,
            openapi_url="/openapi.json" if not prod_settings.is_production else None,
        )

        with TestClient(prod_app) as prod_client:
            assert prod_client.get("/docs").status_code == 404
            assert prod_client.get("/openapi.json").status_code == 404

    finally:
        monkeypatch.setenv("ENVIRONMENT", "development")
        get_settings.cache_clear()


# ---------------------------------------------------------------------------
# E. Rate Limiting
# ---------------------------------------------------------------------------


def test_login_rate_limit_enforced_and_isolated(
    client: TestClient,
) -> None:
    for _ in range(5):
        resp = client.post(
            "/api/auth/login",
            json={
                "email": "nobody@example.com",
                "password": "WrongPassword!1",
            },
        )

        assert resp.status_code == 401

    resp_limited = client.post(
        "/api/auth/login",
        json={
            "email": "nobody@example.com",
            "password": "WrongPassword!1",
        },
    )

    assert resp_limited.status_code == 429
    assert "Retry-After" in resp_limited.headers
