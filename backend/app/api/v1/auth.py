from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import User
from app.schemas.auth import (
    AuthProvidersOut,
    AuthTokenResponse,
    ForgotPasswordPayload,
    GoogleAuthPayload,
    LoginRequest,
    LogoutRequest,
    OtpLoginPayload,
    OtpRequestPayload,
    OtpRequestResponse,
    OtpVerifyPayload,
    RefreshRequest,
    RegisterRequest,
    UserOut,
    UserUpdate,
)
from app.services import auth_service

router = APIRouter(tags=["Authentication & Profile"])


@router.post("/auth/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> AuthTokenResponse:
    return auth_service.register_user(db, payload, lang)


@router.post("/auth/login", response_model=AuthTokenResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> AuthTokenResponse:
    return auth_service.login_user(db, payload, lang)


@router.post("/auth/refresh", response_model=AuthTokenResponse)
def refresh_token(
    payload: RefreshRequest,
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> AuthTokenResponse:
    return auth_service.refresh_session(db, payload.refresh_token, lang)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    payload: LogoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    auth_service.logout_session(db, payload.refresh_token, current_user.id)


@router.post("/auth/otp/request", response_model=OtpRequestResponse)
def request_otp(
    payload: OtpRequestPayload,
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> OtpRequestResponse:
    return auth_service.request_otp(db, payload, lang)


@router.post("/auth/otp/verify")
def verify_otp(
    payload: OtpVerifyPayload,
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> dict[str, bool]:
    return {"verified": auth_service.verify_otp(db, payload, lang)}


@router.get("/auth/providers", response_model=AuthProvidersOut)
def get_auth_providers() -> AuthProvidersOut:
    return auth_service.get_auth_providers()


@router.post("/auth/otp/login", response_model=AuthTokenResponse)
def otp_login(
    payload: OtpLoginPayload,
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> AuthTokenResponse:
    return auth_service.login_or_register_with_otp(db, payload, lang)


@router.post("/auth/google", response_model=AuthTokenResponse)
def google_login(
    payload: GoogleAuthPayload,
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> AuthTokenResponse:
    return auth_service.login_or_register_with_google(db, payload, lang)


@router.post("/auth/forgot-password")
def forgot_password(
    payload: ForgotPasswordPayload,
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> dict[str, bool]:
    auth_service.reset_password_with_otp(db, payload, lang)
    return {"reset": True}


@router.get("/users/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


@router.patch("/users/me", response_model=UserOut)
def update_me(
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> UserOut:
    updated = auth_service.update_user_profile(db, current_user, payload, lang)
    return UserOut.model_validate(updated)
