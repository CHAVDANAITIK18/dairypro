from fastapi import HTTPException, status

from app.core.i18n import SupportedLanguage, translate


class AppError(HTTPException):
    """HTTPException carrying a machine-readable code and localized message."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message_key: str,
        lang: SupportedLanguage = "gu",
        detail_override: str | None = None,
    ) -> None:
        message = detail_override or translate(message_key, lang)
        super().__init__(
            status_code=status_code,
            detail={"code": code, "message": message},
        )


def unauthorized_error(lang: SupportedLanguage = "gu", key: str = "unauthorized") -> AppError:
    return AppError(status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED", key, lang)


def forbidden_error(lang: SupportedLanguage = "gu", key: str = "forbidden") -> AppError:
    return AppError(status.HTTP_403_FORBIDDEN, "FORBIDDEN", key, lang)


def not_found_error(lang: SupportedLanguage = "gu", key: str = "not_found") -> AppError:
    return AppError(status.HTTP_404_NOT_FOUND, "NOT_FOUND", key, lang)
