
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.cookies import (
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
    clear_auth_cookies,
    set_auth_cookies,
    verify_csrf_double_submit,
    verify_origin_allowed,
)
from app.core.deps import get_current_user
from app.core.rate_limit import get_client_ip, limiter
from app.core.security import (
    create_access_token,
    generate_csrf_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.db.session import get_db
from app.models.profile import Profile
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])
_settings = get_settings()


def _ensure_utc(dt: datetime) -> datetime:
    """Normalize naive datetimes (e.g. from SQLite) to UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _issue_session_cookies(
    response: Response,
    user: User,
    db: Session,
) -> tuple[str, int]:
    access_token, expires_in = create_access_token(
        subject=str(user.id),
        token_version=user.token_version,
    )

    raw_refresh, refresh_hash, refresh_expires = generate_refresh_token()
    csrf_token = generate_csrf_token()

    db.add(
        RefreshToken(
            user_id=user.id,
            family_id=uuid4(),
            token_hash=refresh_hash,
            expires_at=refresh_expires,
        )
    )
    db.commit()

    set_auth_cookies(
        response,
        access_token=access_token,
        access_max_age=expires_in,
        refresh_token=raw_refresh,
        csrf_token=csrf_token,
    )

    return access_token, expires_in


# --------------------------------------------------
# CSRF TOKEN ENDPOINT
# --------------------------------------------------

@router.get("/csrf")
def get_csrf_token(
    request: Request,
    response: Response,
) -> dict[str, str]:
    """
    Provide the CSRF token to the explicitly allowed frontend origin.

    The CSRF cookie remains host-only and is not directly readable
    by JavaScript running on the frontend domain.
    """

    origin = request.headers.get("Origin", "").strip()

    if not origin or origin not in _settings.cors_origin_list:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Origin not allowed.",
        )

    csrf_token = request.cookies.get(CSRF_COOKIE_NAME)

    if not csrf_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="CSRF token missing. Please sign in again.",
        )

    response.headers["Cache-Control"] = "no-store"

    return {"csrf_token": csrf_token}


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
@limiter.limit(_settings.rate_limit_register, key_func=get_client_ip)
def register(
    request: Request,
    response: Response,
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    _ = request

    existing = db.execute(
        select(User).where(User.email == payload.email)
    ).scalar_one_or_none()

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    now = datetime.now(timezone.utc)

    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        last_login_at=now,
    )

    user.profile = Profile(onboarding_completed=False)

    db.add(user)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    stmt = (
        select(User)
        .options(selectinload(User.profile))
        .where(User.id == user.id)
    )

    created_user = db.execute(stmt).scalar_one()

    access_token, expires_in = _issue_session_cookies(
        response,
        created_user,
        db,
    )

    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(created_user),
    )


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@router.post("/login", response_model=TokenResponse)
@limiter.limit(_settings.rate_limit_login, key_func=get_client_ip)
def login(
    request: Request,
    response: Response,
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    _ = request

    stmt = (
        select(User)
        .options(selectinload(User.profile))
        .where(User.email == payload.email)
    )

    user = db.execute(stmt).scalar_one_or_none()

    if user is None or not verify_password(
        payload.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email address or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is currently disabled.",
        )

    user.last_login_at = datetime.now(timezone.utc)

    db.add(user)
    db.commit()
    db.refresh(user)

    access_token, expires_in = _issue_session_cookies(
        response,
        user,
        db,
    )

    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


# --------------------------------------------------
# REFRESH SESSION
# --------------------------------------------------

@router.post("/refresh", response_model=TokenResponse)
def refresh_session(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:

    if (
        not verify_origin_allowed(request)
        or not verify_csrf_double_submit(request)
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF verification failed.",
        )

    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)

    if not raw_refresh:
        clear_auth_cookies(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token missing. Please sign in again.",
        )

    token_hash = hash_refresh_token(raw_refresh)

    record = db.execute(
        select(RefreshToken).where(
            RefreshToken.token_hash == token_hash
        )
    ).scalar_one_or_none()

    if record is None:
        clear_auth_cookies(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token.",
        )

    now = datetime.now(timezone.utc)

    # Refresh token reuse detection.
    if record.revoked_at is not None:
        family_tokens = (
            db.execute(
                select(RefreshToken).where(
                    RefreshToken.family_id == record.family_id,
                    RefreshToken.revoked_at.is_(None),
                )
            )
            .scalars()
            .all()
        )

        for ft in family_tokens:
            ft.revoked_at = now
            db.add(ft)

        db.commit()
        clear_auth_cookies(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token reuse detected. Session revoked for security.",
        )

    if _ensure_utc(record.expires_at) <= now:
        record.revoked_at = now
        db.add(record)
        db.commit()
        clear_auth_cookies(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
        )

    user = db.execute(
        select(User)
        .options(selectinload(User.profile))
        .where(User.id == record.user_id)
    ).scalar_one_or_none()

    if user is None or not user.is_active:
        record.revoked_at = now
        db.add(record)
        db.commit()
        clear_auth_cookies(response)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is no longer active.",
        )

    # Rotate refresh token inside the same family.
    new_raw, new_hash, new_expires = generate_refresh_token()

    new_record = RefreshToken(
        user_id=user.id,
        family_id=record.family_id,
        token_hash=new_hash,
        expires_at=new_expires,
    )

    db.add(new_record)
    db.flush()

    record.revoked_at = now
    record.replaced_by_id = new_record.id

    db.add(record)
    db.commit()

    access_token, expires_in = create_access_token(
        subject=str(user.id),
        token_version=user.token_version,
    )

    csrf_token = generate_csrf_token()

    set_auth_cookies(
        response,
        access_token=access_token,
        access_max_age=expires_in,
        refresh_token=new_raw,
        csrf_token=csrf_token,
    )

    return TokenResponse(
        access_token=access_token,
        expires_in=expires_in,
        user=UserResponse.model_validate(user),
    )


# --------------------------------------------------
# CURRENT USER
# --------------------------------------------------

@router.get("/me", response_model=UserResponse)
def read_current_user(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    return UserResponse.model_validate(current_user)


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:

    now = datetime.now(timezone.utc)

    raw_refresh = request.cookies.get(REFRESH_COOKIE_NAME)

    if raw_refresh:
        token_hash = hash_refresh_token(raw_refresh)

        rec = db.execute(
            select(RefreshToken).where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.user_id == current_user.id,
            )
        ).scalar_one_or_none()

        if rec is not None:
            family_rows = (
                db.execute(
                    select(RefreshToken).where(
                        RefreshToken.family_id == rec.family_id,
                        RefreshToken.revoked_at.is_(None),
                    )
                )
                .scalars()
                .all()
            )

            for ft in family_rows:
                ft.revoked_at = now
                db.add(ft)

    # Invalidate previously issued access JWTs.
    current_user.token_version += 1

    db.add(current_user)
    db.commit()

    clear_auth_cookies(response)

    return MessageResponse(
        message="Signed out successfully."
    )


# --------------------------------------------------
# LOGOUT ALL SESSIONS
# --------------------------------------------------

@router.post("/logout-all", response_model=MessageResponse)
def logout_all_sessions(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:

    now = datetime.now(timezone.utc)

    active_rows = (
        db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == current_user.id,
                RefreshToken.revoked_at.is_(None),
            )
        )
        .scalars()
        .all()
    )

    for row in active_rows:
        row.revoked_at = now
        db.add(row)

    current_user.token_version += 1

    db.add(current_user)
    db.commit()

    clear_auth_cookies(response)

    return MessageResponse(
        message="Signed out from all devices successfully."
    )
