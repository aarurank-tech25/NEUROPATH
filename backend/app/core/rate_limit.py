"""Production-oriented SlowAPI rate limiting with safe proxy & user-key handling."""

from __future__ import annotations

import jwt
from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded

from app.core.config import get_settings
from app.core.cookies import ACCESS_COOKIE_NAME
from app.core.security import decode_access_token


def get_client_ip(request: Request) -> str:
    """Return client IP safely. Only trust X-Forwarded-For from explicitly trusted proxies.

    Note: Start Uvicorn with `--no-proxy-headers` unless explicitly running behind a
    known reverse proxy with `--forwarded-allow-ips=<proxy-ip>`, because Uvicorn's
    default ProxyHeadersMiddleware trusts X-Forwarded-For from 127.0.0.1.
    """
    settings = get_settings()
    peer_host = request.client.host if request.client else "127.0.0.1"

    if peer_host in settings.trusted_proxy_set:
        forwarded_for = request.headers.get("X-Forwarded-For", "").strip()
        if forwarded_for:
            # First IP in X-Forwarded-For is the originating client when set by a trusted proxy.
            candidate = forwarded_for.split(",")[0].strip()
            if candidate:
                return candidate

    return peer_host


def get_user_or_ip_key(request: Request) -> str:
    """Scope authenticated limits per verified user ID (`sub`), falling back to safe client IP."""
    token = ""
    auth_header = request.headers.get("Authorization", "")
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
    if not token:
        token = request.cookies.get(ACCESS_COOKIE_NAME, "").strip()
    if token:
        try:
            payload = decode_access_token(token)
            subject = payload.get("sub")
            if subject:
                return f"user:{subject}"
        except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
            pass
    return f"ip:{get_client_ip(request)}"


def _build_limiter() -> Limiter:
    settings = get_settings()
    return Limiter(
        key_func=get_client_ip,
        storage_uri=settings.rate_limit_storage_uri,
        enabled=settings.rate_limit_enabled,
        headers_enabled=False,
    )


limiter = _build_limiter()


def rate_limit_exceeded_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """Consistent JSON 429 response with Retry-After header and no sensitive details."""
    _ = request
    retry_after = 60
    limit_detail = str(getattr(exc, "detail", "") or "").lower()
    if "second" in limit_detail:
        retry_after = 1
    elif "hour" in limit_detail:
        retry_after = 3600
    elif "day" in limit_detail:
        retry_after = 86400

    return JSONResponse(
        status_code=429,
        headers={"Retry-After": str(retry_after)},
        content={
            "error": "rate_limit_exceeded",
            "detail": "Too many requests. Please slow down and try again shortly.",
            "retry_after_seconds": retry_after,
        },
    )
