import secrets
import uuid
from datetime import UTC, datetime, timedelta

import httpx
from fastapi import status
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.adapters.sms_adapter import SmsDeliveryError, send_otp_sms
from app.core.config import settings
from app.core.exceptions import AppError, unauthorized_error
from app.core.i18n import SupportedLanguage
from app.core.security import (
    create_access_token,
    generate_otp_code,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.auth import Farm, OtpVerification, User, UserSession
from app.models.platform import Subscription
from app.schemas.auth import (
    AuthProvidersOut,
    AuthTokenResponse,
    FarmCreate,
    FarmOut,
    FarmUpdate,
    ForgotPasswordPayload,
    GoogleAuthPayload,
    LoginRequest,
    OtpLoginPayload,
    OtpRequestPayload,
    OtpRequestResponse,
    OtpVerifyPayload,
    RegisterRequest,
    UserOut,
    UserUpdate,
    normalize_mobile,
)


def _resolve_identifier(raw: str) -> tuple[str, str | None, str | None]:
    """Return (canonical_identifier, mobile_number, email)."""
    cleaned = raw.strip()
    if "@" in cleaned:
        email = cleaned.lower()
        return email, None, email
    mobile = normalize_mobile(cleaned)
    assert mobile is not None
    return mobile, mobile, None


def _issue_tokens(
    db: Session,
    user: User,
    device_name: str | None = None,
) -> AuthTokenResponse:
    raw_refresh = secrets.token_urlsafe(48)
    session = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(raw_refresh),
        device_name=device_name,
        expires_at=datetime.now(UTC) + timedelta(days=settings.refresh_token_expire_days),
    )
    db.add(session)
    db.flush()

    farms = list(
        db.scalars(
            select(Farm)
            .where(Farm.owner_id == user.id, Farm.is_archived.is_(False))
            .order_by(Farm.is_default.desc(), Farm.created_at.asc())
        ).all()
    )
    access_token = create_access_token(user.id, user.role)
    return AuthTokenResponse(
        access_token=access_token,
        refresh_token=raw_refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=UserOut.model_validate(user),
        farms=[FarmOut.model_validate(f) for f in farms],
    )


def register_user(db: Session, payload: RegisterRequest, lang: SupportedLanguage) -> AuthTokenResponse:
    conditions = []
    if payload.mobile_number:
        conditions.append(User.mobile_number == payload.mobile_number)
    if payload.email:
        conditions.append(User.email == payload.email)

    if conditions and db.scalars(select(User).where(or_(*conditions))).first():
        raise AppError(status.HTTP_409_CONFLICT, "ACCOUNT_EXISTS", "account_exists", lang)

    user = User(
        full_name=payload.full_name.strip(),
        mobile_number=payload.mobile_number,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="farmer",
        preferred_language=payload.preferred_language,
        last_login_at=datetime.now(UTC),
    )
    db.add(user)
    db.flush()

    farm = Farm(
        owner_id=user.id,
        name=payload.farm_name.strip(),
        village_city=payload.village_city.strip() if payload.village_city else None,
        district=payload.district.strip() if payload.district else None,
        state=payload.state.strip() if payload.state else "Gujarat",
        is_default=True,
    )
    subscription = Subscription(
        user_id=user.id,
        plan_code="free",
        status="active",
        max_animals=15,
        max_farms=1,
    )
    db.add(farm)
    db.add(subscription)
    tokens = _issue_tokens(db, user)
    db.commit()
    return tokens


def login_user(db: Session, payload: LoginRequest, lang: SupportedLanguage) -> AuthTokenResponse:
    try:
        _, mobile, email = _resolve_identifier(payload.identifier)
    except ValueError as exc:
        raise AppError(
            status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS", "invalid_credentials", lang
        ) from exc

    stmt = select(User).where(User.email == email if email else User.mobile_number == mobile)
    user = db.scalars(stmt).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise AppError(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS", "invalid_credentials", lang)

    user.last_login_at = datetime.now(UTC)
    tokens = _issue_tokens(db, user, device_name=payload.device_name)
    db.commit()
    return tokens


def refresh_session(db: Session, refresh_token: str, lang: SupportedLanguage) -> AuthTokenResponse:
    token_hash = hash_token(refresh_token)
    session = db.scalars(select(UserSession).where(UserSession.refresh_token_hash == token_hash)).first()
    now = datetime.now(UTC)
    if not session or session.revoked_at is not None or session.expires_at <= now:
        raise unauthorized_error(lang)

    user = db.get(User, session.user_id)
    if not user or not user.is_active:
        raise unauthorized_error(lang)

    session.revoked_at = now
    tokens = _issue_tokens(db, user, device_name=session.device_name)
    db.commit()
    return tokens


def logout_session(db: Session, refresh_token: str, user_id: uuid.UUID) -> None:
    token_hash = hash_token(refresh_token)
    session = db.scalars(
        select(UserSession).where(
            UserSession.refresh_token_hash == token_hash,
            UserSession.user_id == user_id,
        )
    ).first()
    if session and session.revoked_at is None:
        session.revoked_at = datetime.now(UTC)
        db.commit()


def request_otp(db: Session, payload: OtpRequestPayload, lang: SupportedLanguage) -> OtpRequestResponse:
    try:
        canonical, mobile, email = _resolve_identifier(payload.identifier)
    except ValueError as exc:
        raise AppError(
            status.HTTP_400_BAD_REQUEST, "INVALID_IDENTIFIER", "invalid_credentials", lang
        ) from exc

    user = db.scalars(
        select(User).where(User.email == email if email else User.mobile_number == mobile)
    ).first()

    code = generate_otp_code()
    provider_name = settings.sms_provider.strip().lower()
    is_dev_adapter = settings.environment in ("development", "test") and not provider_name

    if provider_name:
        if not mobile:
            raise AppError(
                status.HTTP_400_BAD_REQUEST,
                "SMS_REQUIRES_MOBILE",
                "invalid_credentials",
                lang,
                detail_override="Enter a valid mobile number to receive an SMS OTP.",
            )
        try:
            send_otp_sms(mobile, code)
        except SmsDeliveryError as exc:
            raise AppError(
                status.HTTP_502_BAD_GATEWAY,
                "SMS_DELIVERY_FAILED",
                "sms_delivery_failed",
                lang,
                detail_override=str(exc),
            ) from exc
    elif not is_dev_adapter:
        raise AppError(
            status.HTTP_501_NOT_IMPLEMENTED,
            "SMS_NOT_CONFIGURED",
            "sms_not_configured",
            lang,
        )

    record = OtpVerification(
        user_id=user.id if user else None,
        identifier=canonical,
        purpose=payload.purpose,
        otp_hash=hash_token(code),
        expires_at=datetime.now(UTC) + timedelta(minutes=10),
    )
    db.add(record)
    db.commit()

    return OtpRequestResponse(
        sent=True,
        expires_in_seconds=600,
        delivery_mode="dev_console" if is_dev_adapter else "gateway",
        dev_otp=code if is_dev_adapter else None,
    )


def _consume_otp_record(
    db: Session,
    identifier: str,
    purpose: str,
    otp_code: str,
    lang: SupportedLanguage,
    consume: bool,
) -> OtpVerification:
    try:
        canonical, _, _ = _resolve_identifier(identifier)
    except ValueError as exc:
        raise AppError(status.HTTP_400_BAD_REQUEST, "INVALID_OTP", "invalid_otp", lang) from exc

    record = db.scalars(
        select(OtpVerification)
        .where(
            OtpVerification.identifier == canonical,
            OtpVerification.purpose == purpose,
            OtpVerification.consumed_at.is_(None),
        )
        .order_by(OtpVerification.created_at.desc())
        .limit(1)
    ).first()

    now = datetime.now(UTC)
    if not record or record.expires_at <= now or record.attempts >= 5:
        raise AppError(status.HTTP_400_BAD_REQUEST, "INVALID_OTP", "invalid_otp", lang)

    if record.otp_hash != hash_token(otp_code):
        record.attempts += 1
        db.commit()
        raise AppError(status.HTTP_400_BAD_REQUEST, "INVALID_OTP", "invalid_otp", lang)

    if consume:
        record.consumed_at = now
    return record


def verify_otp(db: Session, payload: OtpVerifyPayload, lang: SupportedLanguage) -> bool:
    _consume_otp_record(db, payload.identifier, payload.purpose, payload.otp_code, lang, consume=False)
    return True


def get_auth_providers() -> AuthProvidersOut:
    provider_name = settings.sms_provider.strip().lower()
    is_dev_adapter = settings.environment in ("development", "test") and not provider_name
    client_id = settings.google_oauth_client_id.strip() or None
    return AuthProvidersOut(
        google_enabled=bool(client_id),
        google_client_id=client_id,
        otp_delivery_mode="dev_console" if is_dev_adapter else "gateway",
        sms_enabled=bool(provider_name or is_dev_adapter),
        sms_provider=provider_name or None,
    )


def login_or_register_with_otp(
    db: Session,
    payload: OtpLoginPayload,
    lang: SupportedLanguage,
) -> AuthTokenResponse:
    record = _consume_otp_record(
        db,
        payload.identifier,
        "login",
        payload.otp_code,
        lang,
        consume=True,
    )
    _, mobile, email = _resolve_identifier(payload.identifier)
    user = db.scalars(
        select(User).where(User.email == email if email else User.mobile_number == mobile)
    ).first()

    if not user:
        display_name = (
            payload.full_name.strip()
            if payload.full_name
            else (mobile or (email.split("@")[0] if email else "Dairy Farmer"))
        )
        default_farm = payload.farm_name.strip() if payload.farm_name else "મારું ડેરી ફાર્મ"
        user = User(
            full_name=display_name,
            mobile_number=mobile,
            email=email,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            role="farmer",
            preferred_language=payload.preferred_language,
            is_mobile_verified=bool(mobile),
            is_email_verified=bool(email),
            last_login_at=datetime.now(UTC),
        )
        db.add(user)
        db.flush()
        db.add(
            Farm(
                owner_id=user.id,
                name=default_farm,
                village_city=payload.village_city.strip() if payload.village_city else None,
                district=payload.district.strip() if payload.district else None,
                state=payload.state.strip() if payload.state else "Gujarat",
                is_default=True,
            )
        )
        db.add(
            Subscription(
                user_id=user.id,
                plan_code="free",
                status="active",
                max_animals=15,
                max_farms=1,
            )
        )
    else:
        if not user.is_active:
            raise unauthorized_error(lang)
        if mobile:
            user.is_mobile_verified = True
        if email:
            user.is_email_verified = True
        user.last_login_at = datetime.now(UTC)

    record.user_id = user.id
    tokens = _issue_tokens(db, user, device_name="otp_login")
    db.commit()
    return tokens


def login_or_register_with_google(
    db: Session,
    payload: GoogleAuthPayload,
    lang: SupportedLanguage,
) -> AuthTokenResponse:
    expected_aud = settings.google_oauth_client_id.strip()
    if not expected_aud:
        raise AppError(
            status.HTTP_501_NOT_IMPLEMENTED,
            "GOOGLE_OAUTH_NOT_CONFIGURED",
            "integration_not_configured",
            lang,
            detail_override=(
                "Google Sign-In requires GOOGLE_OAUTH_CLIENT_ID and VITE_GOOGLE_CLIENT_ID "
                "to be configured in environment variables."
            ),
        )

    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"id_token": payload.id_token},
            )
            if resp.status_code != 200:
                raise unauthorized_error(lang)
            info = resp.json()
    except httpx.HTTPError as exc:
        raise AppError(
            status.HTTP_502_BAD_GATEWAY,
            "GOOGLE_AUTH_UPSTREAM_ERROR",
            "integration_not_configured",
            lang,
        ) from exc

    if info.get("aud") != expected_aud or info.get("email_verified") not in (True, "true"):
        raise unauthorized_error(lang)

    email = str(info.get("email", "")).strip().lower()
    if not email:
        raise unauthorized_error(lang)

    user = db.scalars(select(User).where(User.email == email)).first()
    if not user:
        full_name = str(info.get("name") or email.split("@")[0]).strip()
        user = User(
            full_name=full_name,
            email=email,
            password_hash=hash_password(secrets.token_urlsafe(32)),
            role="farmer",
            preferred_language=payload.preferred_language,
            profile_photo_url=info.get("picture"),
            is_email_verified=True,
            last_login_at=datetime.now(UTC),
        )
        db.add(user)
        db.flush()
        db.add(
            Farm(
                owner_id=user.id,
                name=(payload.farm_name or f"{full_name}'s Farm").strip(),
                village_city=payload.village_city.strip() if payload.village_city else None,
                district=payload.district.strip() if payload.district else None,
                state="Gujarat",
                is_default=True,
            )
        )
        db.add(
            Subscription(
                user_id=user.id,
                plan_code="free",
                status="active",
                max_animals=15,
                max_farms=1,
            )
        )
    else:
        if not user.is_active:
            raise unauthorized_error(lang)
        user.is_email_verified = True
        user.last_login_at = datetime.now(UTC)

    tokens = _issue_tokens(db, user, device_name="google_oauth")
    db.commit()
    return tokens


def reset_password_with_otp(
    db: Session,
    payload: ForgotPasswordPayload,
    lang: SupportedLanguage,
) -> None:
    record = _consume_otp_record(
        db,
        payload.identifier,
        "password_reset",
        payload.otp_code,
        lang,
        consume=True,
    )
    _, mobile, email = _resolve_identifier(payload.identifier)
    user = db.scalars(
        select(User).where(User.email == email if email else User.mobile_number == mobile)
    ).first()
    if not user:
        raise AppError(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "not_found", lang)

    user.password_hash = hash_password(payload.new_password)
    record.user_id = user.id
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )
    db.commit()


def update_user_profile(
    db: Session,
    user: User,
    payload: UserUpdate,
    lang: SupportedLanguage,
) -> User:
    if payload.mobile_number is not None and payload.mobile_number != user.mobile_number:
        exists = db.scalars(
            select(User).where(User.mobile_number == payload.mobile_number, User.id != user.id)
        ).first()
        if exists:
            raise AppError(status.HTTP_409_CONFLICT, "ACCOUNT_EXISTS", "account_exists", lang)
        user.mobile_number = payload.mobile_number
        user.is_mobile_verified = False

    if payload.email is not None and payload.email != user.email:
        exists = db.scalars(select(User).where(User.email == payload.email, User.id != user.id)).first()
        if exists:
            raise AppError(status.HTTP_409_CONFLICT, "ACCOUNT_EXISTS", "account_exists", lang)
        user.email = payload.email
        user.is_email_verified = False

    if payload.full_name is not None:
        user.full_name = payload.full_name.strip()
    if payload.preferred_language is not None:
        user.preferred_language = payload.preferred_language

    db.commit()
    db.refresh(user)
    return user


def get_active_subscription(db: Session, user_id: uuid.UUID) -> Subscription | None:
    return db.scalars(
        select(Subscription)
        .where(Subscription.user_id == user_id, Subscription.status == "active")
        .order_by(Subscription.created_at.desc())
        .limit(1)
    ).first()


def list_user_farms(db: Session, user_id: uuid.UUID) -> list[Farm]:
    return list(
        db.scalars(
            select(Farm)
            .where(Farm.owner_id == user_id, Farm.is_archived.is_(False))
            .order_by(Farm.is_default.desc(), Farm.created_at.asc())
        ).all()
    )


def create_farm(
    db: Session,
    user: User,
    payload: FarmCreate,
    lang: SupportedLanguage,
) -> Farm:
    sub = get_active_subscription(db, user.id)
    max_farms = sub.max_farms if sub else 1
    current_count = (
        db.scalar(select(func.count(Farm.id)).where(Farm.owner_id == user.id, Farm.is_archived.is_(False)))
        or 0
    )
    if current_count >= max_farms:
        raise AppError(status.HTTP_403_FORBIDDEN, "PLAN_LIMIT_REACHED", "plan_limit_reached", lang)

    if payload.is_default:
        db.execute(update(Farm).where(Farm.owner_id == user.id).values(is_default=False))

    farm = Farm(owner_id=user.id, **payload.model_dump())
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return farm


def update_farm(
    db: Session,
    user: User,
    farm_id: uuid.UUID,
    payload: FarmUpdate,
    lang: SupportedLanguage,
) -> Farm:
    farm = db.get(Farm, farm_id)
    if not farm or farm.is_archived:
        raise AppError(status.HTTP_404_NOT_FOUND, "FARM_NOT_FOUND", "farm_not_found", lang)
    if farm.owner_id != user.id:
        raise AppError(status.HTTP_403_FORBIDDEN, "FORBIDDEN", "forbidden", lang)

    data = payload.model_dump(exclude_unset=True)
    if data.get("is_default") is True:
        db.execute(update(Farm).where(Farm.owner_id == user.id).values(is_default=False))

    for key, value in data.items():
        setattr(farm, key, value)
    db.commit()
    db.refresh(farm)
    return farm


def archive_farm(
    db: Session,
    user: User,
    farm_id: uuid.UUID,
    lang: SupportedLanguage,
) -> None:
    farm = db.get(Farm, farm_id)
    if not farm or farm.is_archived:
        raise AppError(status.HTTP_404_NOT_FOUND, "FARM_NOT_FOUND", "farm_not_found", lang)
    if farm.owner_id != user.id:
        raise AppError(status.HTTP_403_FORBIDDEN, "FORBIDDEN", "forbidden", lang)

    active_farms = list_user_farms(db, user.id)
    if len(active_farms) <= 1:
        raise AppError(status.HTTP_400_BAD_REQUEST, "LAST_FARM_PROTECTED", "last_farm_protected", lang)

    was_default = farm.is_default
    farm.is_archived = True
    farm.is_default = False
    if was_default:
        replacement = next((f for f in active_farms if f.id != farm.id), None)
        if replacement:
            replacement.is_default = True
    db.commit()
