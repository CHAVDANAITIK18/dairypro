import uuid

import jwt
from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.exceptions import AppError, forbidden_error, unauthorized_error
from app.core.i18n import SupportedLanguage, resolve_language
from app.core.security import decode_access_token
from app.models.auth import Farm, User

bearer_scheme = HTTPBearer(auto_error=False)


def get_lang(accept_language: str | None = Header(default=None)) -> SupportedLanguage:
    return resolve_language(accept_language, default=settings.default_language)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> User:
    """Authenticate Bearer JWT and return the active user."""
    if not credentials or not credentials.credentials:
        raise unauthorized_error(lang)
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, ValueError) as exc:
        raise unauthorized_error(lang) from exc

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise unauthorized_error(lang)
    return user


def get_active_farm(
    x_farm_id: str | None = Header(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> Farm:
    """Resolve and authorize the active farm owned by current_user."""
    if x_farm_id:
        try:
            farm_uuid = uuid.UUID(x_farm_id)
        except ValueError as exc:
            raise AppError(400, "INVALID_FARM_ID", "farm_not_found", lang) from exc
        farm = db.get(Farm, farm_uuid)
        if not farm or farm.is_archived:
            raise AppError(404, "FARM_NOT_FOUND", "farm_not_found", lang)
        if farm.owner_id != current_user.id:
            raise forbidden_error(lang)
        return farm

    stmt = (
        select(Farm)
        .where(Farm.owner_id == current_user.id, Farm.is_archived.is_(False))
        .order_by(Farm.is_default.desc(), Farm.created_at.asc())
        .limit(1)
    )
    farm = db.scalars(stmt).first()
    if not farm:
        raise AppError(404, "FARM_NOT_FOUND", "farm_not_found", lang)
    return farm
