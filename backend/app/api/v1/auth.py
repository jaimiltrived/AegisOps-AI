from collections import defaultdict
from datetime import datetime, timedelta, timezone
import secrets
import time

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.notifications_auth import PasswordResetToken
from app.models.user import AuditLog, RefreshToken, User, UserRole
from app.schemas.auth import (
    LogoutRequest,
    MessageResponse,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RefreshTokenRequest,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])

_RESET_RATE_LIMIT: dict[str, list[float]] = defaultdict(list)


def _check_reset_rate_limit(key: str, max_requests: int = 5, window_seconds: int = 300) -> None:
    now = time.time()
    recent = [ts for ts in _RESET_RATE_LIMIT[key] if now - ts < window_seconds]
    if len(recent) >= max_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many password reset requests. Please try again later.",
        )
    recent.append(now)
    _RESET_RATE_LIMIT[key] = recent


def _record_audit(
    db: Session,
    action: str,
    resource_type: str,
    user_id: str | None = None,
    resource_id: str | None = None,
    details: str | None = None,
    ip_address: str | None = None,
) -> None:
    log = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        details=details,
        ip_address=ip_address,
    )
    db.add(log)


def _issue_token_pair(user: User, db: Session) -> TokenResponse:
    settings = get_settings()
    access_token = create_access_token(subject=user.id, role=user.role.value)
    refresh_token, expires_at = create_refresh_token(subject=user.id)

    db_refresh = RefreshToken(
        user_id=user.id,
        token_hash=hash_token(refresh_token),
        expires_at=expires_at,
    )
    db.add(db_refresh)
    db.commit()

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Register a new user account and return initial JWT tokens."""
    existing_email = db.query(User).filter(User.email == payload.email.lower()).first()
    if existing_email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    existing_username = db.query(User).filter(User.username == payload.username).first()
    if existing_username:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This username is already taken",
        )

    user = User(
        email=payload.email.lower(),
        username=payload.username,
        full_name=payload.full_name.strip(),
        hashed_password=hash_password(payload.password),
        role=UserRole.DEVELOPER,
    )
    db.add(user)
    db.flush()

    client_ip = request.client.host if request.client else None
    _record_audit(
        db=db,
        action="user.register",
        resource_type="user",
        user_id=user.id,
        resource_id=user.id,
        details=f"Registered user {user.username} with role {user.role.value}",
        ip_address=client_ip,
    )
    return _issue_token_pair(user, db)


@router.post("/login", response_model=TokenResponse)
def login(
    payload: UserLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Authenticate with email and password to receive JWT access and refresh tokens."""
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )

    client_ip = request.client.host if request.client else None
    _record_audit(
        db=db,
        action="user.login",
        resource_type="user",
        user_id=user.id,
        resource_id=user.id,
        details="Successful login",
        ip_address=client_ip,
    )
    return _issue_token_pair(user, db)


@router.post("/refresh", response_model=TokenResponse)
def refresh_tokens(
    payload: RefreshTokenRequest,
    db: Session = Depends(get_db),
):
    """Exchange a valid refresh token for a new access and refresh token pair."""
    invalid_exc = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired refresh token",
    )
    try:
        decoded = decode_token(payload.refresh_token)
        if decoded.get("type") != "refresh":
            raise invalid_exc
        user_id = decoded.get("sub")
        if not user_id:
            raise invalid_exc
    except jwt.PyJWTError:
        raise invalid_exc

    token_digest = hash_token(payload.refresh_token)
    stored_token = (
        db.query(RefreshToken)
        .filter(RefreshToken.token_hash == token_digest, RefreshToken.revoked.is_(False))
        .first()
    )
    if not stored_token:
        raise invalid_exc

    expires_at = stored_token.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        stored_token.revoked = True
        db.commit()
        raise invalid_exc

    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        raise invalid_exc

    # Rotate refresh token
    stored_token.revoked = True
    return _issue_token_pair(user, db)


@router.post("/logout", response_model=MessageResponse)
def logout(
    payload: LogoutRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke the provided refresh token and record logout."""
    token_digest = hash_token(payload.refresh_token)
    stored_token = (
        db.query(RefreshToken)
        .filter(
            RefreshToken.token_hash == token_digest,
            RefreshToken.user_id == current_user.id,
        )
        .first()
    )
    if stored_token and not stored_token.revoked:
        stored_token.revoked = True

    client_ip = request.client.host if request.client else None
    _record_audit(
        db=db,
        action="user.logout",
        resource_type="user",
        user_id=current_user.id,
        resource_id=current_user.id,
        details="User logged out",
        ip_address=client_ip,
    )
    db.commit()
    return MessageResponse(message="Successfully logged out")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Return the authenticated user's profile."""
    return UserResponse.model_validate(current_user)


@router.get("/admin-check", response_model=MessageResponse)
def admin_only_check(
    current_user: User = Depends(require_roles(UserRole.ADMINISTRATOR)),
):
    """Example RBAC-protected endpoint restricted to Administrators."""
    return MessageResponse(message=f"Administrator access verified for {current_user.username}")


@router.post("/password-reset/request", response_model=MessageResponse)
def request_password_reset(
    payload: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Issue a single-use, hashed password reset token without leaking account existence."""
    client_ip = request.client.host if request.client else "unknown"
    _check_reset_rate_limit(f"{client_ip}:{payload.email.lower()}")

    user = db.query(User).filter(User.email == payload.email.lower(), User.is_active.is_(True)).first()
    if user:
        raw_token = secrets.token_urlsafe(32)
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=15),
                used=False,
            )
        )
        _record_audit(
            db=db,
            action="user.password_reset.request",
            resource_type="user",
            user_id=user.id,
            resource_id=user.id,
            details="Password reset token generated (token not logged)",
            ip_address=client_ip,
        )
        db.commit()

    return MessageResponse(
        message="If an active account exists for that email, password reset instructions have been issued."
    )


@router.post("/password-reset/confirm", response_model=MessageResponse)
def confirm_password_reset(
    payload: PasswordResetConfirmRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Validate single-use reset token, update password, revoke refresh tokens, and audit."""
    token_digest = hash_token(payload.token)
    record = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.token_hash == token_digest,
            PasswordResetToken.used.is_(False),
        )
        .first()
    )
    if not record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token",
        )

    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        record.used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token",
        )

    user = db.query(User).filter(User.id == record.user_id, User.is_active.is_(True)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired password reset token")

    user.hashed_password = hash_password(payload.new_password)
    record.used = True

    # Revoke all active refresh tokens for this user
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id, RefreshToken.revoked.is_(False)
    ).update({"revoked": True})

    client_ip = request.client.host if request.client else None
    _record_audit(
        db=db,
        action="user.password_reset.confirm",
        resource_type="user",
        user_id=user.id,
        resource_id=user.id,
        details="Password updated and active sessions revoked",
        ip_address=client_ip,
    )
    db.commit()
    return MessageResponse(message="Password has been reset successfully")
