from datetime import timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth.schemas import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    UserOut,
    UserProfileOut,
    VerifyEmailRequest,
)
from app.config.settings import get_settings
from app.database.base import utcnow
from app.database.models import User, UserProfile, UserSession
from app.database.session import get_db
from app.security.dependencies import get_current_user
from app.security.password import hash_password, verify_password
from app.security.rate_limit import login_rate_limiter
from app.security.tokens import create_access_token, generate_opaque_token, hash_token
from app.services.audit import record_audit_log

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _serialize_user(user: User) -> UserOut:
    profile_out = None
    if user.profile:
        profile_out = UserProfileOut(
            display_name=user.profile.display_name,
            organization=user.profile.organization,
            avatar_url=user.profile.avatar_url,
            bio=user.profile.bio,
            preferred_language=user.profile.preferred_language,
        )
    return UserOut(
        id=str(user.id),
        email=user.email,
        role=user.role,
        status=user.status,
        email_verified=user.email_verified,
        profile=profile_out,
    )


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key="zrx_access_token",
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )
    response.set_cookie(
        key="zrx_refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/api/v1/auth",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_host(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    """Register a new Host account. Super Admin cannot be registered publicly."""
    email = payload.email.lower().strip()
    existing = db.scalar(select(User).where(User.email == email))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    raw_verify_token = generate_opaque_token(24)
    user = User(
        email=email,
        password_hash=hash_password(payload.password),
        role="host",  # Strictly host only
        status="active",
        email_verified=False,
        email_verification_token_hash=hash_token(raw_verify_token),
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        display_name=payload.display_name.strip(),
        organization=payload.organization.strip() if payload.organization else None,
    )
    db.add(profile)

    refresh_token = generate_opaque_token(32)
    settings = get_settings()
    session_row = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(refresh_token),
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent", "")[:500],
        expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(session_row)

    record_audit_log(
        db,
        action="auth.register_host",
        actor_user_id=user.id,
        actor_role="host",
        target_type="user",
        target_id=str(user.id),
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(user)

    access_token = create_access_token(str(user.id), user.role)
    _set_auth_cookies(response, access_token, refresh_token)
    return AuthResponse(
        access_token=access_token,
        user=_serialize_user(user),
        verification_token=raw_verify_token if settings.APP_ENV != "production" else None,
    )


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    client_ip = request.client.host if request.client else "unknown"
    login_rate_limiter.check(f"login:{client_ip}:{payload.email.lower()}")

    user = db.scalar(select(User).where(User.email == payload.email.lower().strip()))
    if not user or not verify_password(payload.password, user.password_hash):
        record_audit_log(
            db,
            action="auth.login_failed",
            actor_role="anonymous",
            ip_address=client_ip,
            metadata={"email": payload.email.lower()},
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if user.status == "suspended":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended. Contact MTRX TECH support.",
        )

    user.last_login_at = utcnow()
    refresh_token = generate_opaque_token(32)
    settings = get_settings()
    session_row = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(refresh_token),
        ip_address=client_ip,
        user_agent=request.headers.get("user-agent", "")[:500],
        expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(session_row)
    record_audit_log(
        db,
        action="auth.login_success",
        actor_user_id=user.id,
        actor_role=user.role,
        target_type="user",
        target_id=str(user.id),
        ip_address=client_ip,
    )
    db.commit()
    db.refresh(user)

    access_token = create_access_token(str(user.id), user.role)
    _set_auth_cookies(response, access_token, refresh_token)
    return AuthResponse(access_token=access_token, user=_serialize_user(user))


@router.post("/refresh", response_model=AuthResponse)
def refresh_session(
    request: Request,
    response: Response,
    refresh_cookie: Optional[str] = Cookie(default=None, alias="zrx_refresh_token"),
    db: Session = Depends(get_db),
) -> AuthResponse:
    if not refresh_cookie:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token missing")

    token_hash = hash_token(refresh_cookie)
    session_row = db.scalar(
        select(UserSession).where(
            UserSession.refresh_token_hash == token_hash,
            UserSession.revoked_at.is_(None),
        )
    )
    now = utcnow()
    if not session_row:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    expires_at = session_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired")

    user = db.scalar(select(User).where(User.id == session_row.user_id))
    if not user or user.status == "suspended":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account unavailable")

    session_row.revoked_at = now
    new_refresh = generate_opaque_token(32)
    settings = get_settings()
    db.add(
        UserSession(
            user_id=user.id,
            refresh_token_hash=hash_token(new_refresh),
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent", "")[:500],
            expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    db.commit()

    access_token = create_access_token(str(user.id), user.role)
    _set_auth_cookies(response, access_token, new_refresh)
    return AuthResponse(access_token=access_token, user=_serialize_user(user))


@router.post("/logout")
def logout(
    response: Response,
    refresh_cookie: Optional[str] = Cookie(default=None, alias="zrx_refresh_token"),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if refresh_cookie:
        session_row = db.scalar(
            select(UserSession).where(UserSession.refresh_token_hash == hash_token(refresh_cookie))
        )
        if session_row and not session_row.revoked_at:
            session_row.revoked_at = utcnow()
            db.commit()
    response.delete_cookie("zrx_access_token", path="/")
    response.delete_cookie("zrx_refresh_token", path="/api/v1/auth")
    return {"message": "Logged out"}


@router.post("/verify-email")
def verify_email(payload: VerifyEmailRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    user = db.scalar(
        select(User).where(User.email_verification_token_hash == hash_token(payload.token))
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification token")
    user.email_verified = True
    user.email_verification_token_hash = None
    record_audit_log(
        db,
        action="auth.email_verified",
        actor_user_id=user.id,
        actor_role=user.role,
        target_type="user",
        target_id=str(user.id),
    )
    db.commit()
    return {"message": "Email verified successfully"}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)) -> dict[str, Optional[str]]:
    settings = get_settings()
    user = db.scalar(select(User).where(User.email == payload.email.lower().strip()))
    reset_token: Optional[str] = None
    if user:
        raw_token = generate_opaque_token(24)
        user.password_reset_token_hash = hash_token(raw_token)
        user.password_reset_expires_at = utcnow() + timedelta(hours=1)
        record_audit_log(
            db,
            action="auth.password_reset_requested",
            actor_user_id=user.id,
            actor_role=user.role,
            target_type="user",
            target_id=str(user.id),
        )
        db.commit()
        if settings.APP_ENV != "production":
            reset_token = raw_token
    return {
        "message": "If an account exists for that email, a password reset link has been issued.",
        "reset_token": reset_token,
    }


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    user = db.scalar(
        select(User).where(User.password_reset_token_hash == hash_token(payload.token))
    )
    if not user or not user.password_reset_expires_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid reset token")

    exp = user.password_reset_expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp <= utcnow():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token expired")

    user.password_hash = hash_password(payload.new_password)
    user.password_reset_token_hash = None
    user.password_reset_expires_at = None
    record_audit_log(
        db,
        action="auth.password_reset_completed",
        actor_user_id=user.id,
        actor_role=user.role,
        target_type="user",
        target_id=str(user.id),
    )
    db.commit()
    return {"message": "Password updated successfully"}


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)) -> UserOut:
    return _serialize_user(user)
