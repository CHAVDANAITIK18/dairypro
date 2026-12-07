from fastapi import APIRouter, Header
from pydantic import BaseModel

from app.core.config import settings
from app.core.i18n import SupportedLanguage, resolve_language, translate

router = APIRouter(tags=["System"])


class HealthResponse(BaseModel):
    status: str
    app_name: str
    tagline: str
    environment: str
    language: SupportedLanguage
    message: str


@router.get("/health", response_model=HealthResponse)
def health_check(accept_language: str | None = Header(default=None)) -> HealthResponse:
    """Liveness probe returning localized system status."""
    lang = resolve_language(accept_language, default=settings.default_language)
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        tagline=settings.app_tagline,
        environment=settings.environment,
        language=lang,
        message=translate("health_ok", lang),
    )
