from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_reset_token,
    hash_password,
    hash_reset_token,
    verify_password,
)
from app.db.session import get_db
from app.models.audit_log import AuditLog
from app.models.user import PasswordResetToken, User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    PasswordResetRequestResponse,
    SignupRequest,
)
from app.schemas.user import UserOut
from app.services.email import send_password_reset_email, smtp_configured

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_auth_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        settings.auth_cookie_name,
        token,
        httponly=True,
        secure=settings.environment == "production",
        samesite="lax",
        max_age=settings.access_token_expire_minutes * 60,
    )


def _auth_response(user: User, response: Response) -> AuthResponse:
    token = create_access_token(user.id, {"email": user.email})
    _set_auth_cookie(response, token)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


def _aware(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value


@router.post("/signup", response_model=AuthResponse)
def signup(payload: SignupRequest, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    user = User(
        name=payload.name.strip(),
        email=str(payload.email).lower(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.") from exc
    db.refresh(user)
    db.add(AuditLog(user_id=user.id, action="signup", detail="User created a Regret OS account."))
    db.commit()
    return _auth_response(user, response)


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    user = db.query(User).filter(User.email == str(payload.email).lower()).one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    db.add(AuditLog(user_id=user.id, action="login", detail="User signed in."))
    db.commit()
    return _auth_response(user, response)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.post("/logout")
def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie(settings.auth_cookie_name)
    return {"ok": True}


@router.post("/password-reset/request", response_model=PasswordResetRequestResponse)
def request_password_reset(
    payload: PasswordResetRequest,
    db: Session = Depends(get_db),
) -> PasswordResetRequestResponse:
    user = db.query(User).filter(User.email == str(payload.email).lower()).one_or_none()
    if user is None:
        return PasswordResetRequestResponse(
            ok=True,
            message="If an account exists, password reset instructions have been sent.",
        )

    raw_token = create_reset_token()
    reset = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_reset_token(raw_token),
        expires_at=datetime.now(UTC) + timedelta(minutes=30),
    )
    db.add(reset)
    db.add(AuditLog(user_id=user.id, action="password_reset_requested", detail="Password reset token created."))
    db.commit()

    reset_url = f"{settings.frontend_url.rstrip('/')}/auth/reset-password?token={raw_token}"
    sent = send_password_reset_email(user.email, reset_url)
    return PasswordResetRequestResponse(
        ok=True,
        message="Password reset instructions sent." if sent else "Password reset token created for development.",
        reset_token=None if smtp_configured() else raw_token,
    )


@router.post("/password-reset/confirm")
def confirm_password_reset(
    payload: PasswordResetConfirm,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    token_hash = hash_reset_token(payload.token)
    reset = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == token_hash, PasswordResetToken.used_at.is_(None))
        .one_or_none()
    )
    if reset is None or _aware(reset.expires_at) < datetime.now(UTC):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token is invalid or expired.")

    user = db.get(User, reset.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token is invalid.")

    user.password_hash = hash_password(payload.new_password)
    reset.used_at = datetime.now(UTC)
    db.add(AuditLog(user_id=user.id, action="password_reset_confirmed", detail="User reset password."))
    db.commit()
    db.refresh(user)
    return _auth_response(user, response)
