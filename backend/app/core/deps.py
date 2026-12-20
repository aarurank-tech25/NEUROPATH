from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.cookies import (
    ACCESS_COOKIE_NAME,
    verify_csrf_double_submit,
    verify_origin_allowed,
)
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False)
_STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required. Please sign in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    using_cookie = False
    token: str | None = None

    if credentials is not None and credentials.scheme.lower() == "bearer" and credentials.credentials:
        token = credentials.credentials
    else:
        cookie_tok = request.cookies.get(ACCESS_COOKIE_NAME)
        if cookie_tok:
            token = cookie_tok
            using_cookie = True

    if not token:
        raise credentials_exception

    # Enforce CSRF double-submit & Origin check on state-changing cookie-authenticated requests.
    if using_cookie and request.method.upper() in _STATE_CHANGING_METHODS:
        if not verify_origin_allowed(request) or not verify_csrf_double_submit(request):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF verification failed. Please refresh and try again.",
            )

    try:
        payload = decode_access_token(token)
        if payload.get("type") != "access":
            raise credentials_exception
        user_id = UUID(str(payload["sub"]))
        token_version = int(payload["ver"])
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        raise credentials_exception

    stmt = (
        select(User)
        .options(selectinload(User.profile))
        .where(User.id == user_id)
    )
    user = db.execute(stmt).scalar_one_or_none()

    if user is None or not user.is_active:
        raise credentials_exception

    if user.token_version != token_version:
        raise credentials_exception

    return user
