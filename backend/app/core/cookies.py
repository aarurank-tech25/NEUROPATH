"""HttpOnly auth cookie & double-submit CSRF helpers."""

from __future__ import annotations

import secrets
from fastapi import Request, Response

from app.core.config import get_settings

ACCESS_COOKIE_NAME = "neuropath_access_token"
REFRESH_COOKIE_NAME = "neuropath_refresh_token"
CSRF_COOKIE_NAME = "neuropath_csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"


def _cookie_secure() -> bool:
    settings = get_settings()
    if settings.cookie_secure_override is not None:
        return settings.cookie_secure_override
    return settings.is_production


def set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    access_max_age: int,
    refresh_token: str,
    csrf_token: str,
) -> None:
    settings = get_settings()
    secure = _cookie_secure()
    samesite = settings.cookie_samesite.lower()
    domain = settings.cookie_domain or None

    response.set_cookie(
        key=ACCESS_COOKIE_NAME,
        value=access_token,
        max_age=access_max_age,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/",
        domain=domain,
    )
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=settings.jwt_refresh_token_expire_days * 86400,
        httponly=True,
        secure=secure,
        samesite=samesite,
        path="/api/auth",
        domain=domain,
    )
    # Readable by frontend JS strictly for double-submit CSRF header validation.
    response.set_cookie(
        key=CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=settings.jwt_refresh_token_expire_days * 86400,
        httponly=False,
        secure=secure,
        samesite=samesite,
        path="/",
        domain=domain,
    )


def clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    domain = settings.cookie_domain or None
    response.delete_cookie(key=ACCESS_COOKIE_NAME, path="/", domain=domain)
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/auth", domain=domain)
    response.delete_cookie(key=CSRF_COOKIE_NAME, path="/", domain=domain)


def verify_csrf_double_submit(request: Request) -> bool:
    cookie_token = request.cookies.get(CSRF_COOKIE_NAME, "")
    header_token = request.headers.get(CSRF_HEADER_NAME, "")
    if not cookie_token or not header_token:
        return False
    return secrets.compare_digest(cookie_token, header_token)


def verify_origin_allowed(request: Request) -> bool:
    settings = get_settings()
    origin = request.headers.get("Origin", "").strip()
    if not origin:
        return True
    return origin in settings.cors_origin_list
