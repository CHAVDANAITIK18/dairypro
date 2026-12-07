import uuid

import jwt
from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import bearer_scheme, get_active_farm, get_current_user, get_lang
from app.core.i18n import SupportedLanguage
from app.core.security import decode_access_token
from app.models.auth import Farm, User
from app.schemas.id_card import DigitalIdCardOut
from app.services import id_card_service

router = APIRouter(tags=["Digital Animal Identity Card & QR"])


def _optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    if not credentials or not credentials.credentials:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, ValueError):
        return None
    user = db.get(User, user_id)
    return user if user and user.is_active else None


@router.get("/id-card/{qr_token}", response_model=DigitalIdCardOut)
def scan_qr_id_card(
    qr_token: uuid.UUID,
    request: Request,
    optional_user: User | None = Depends(_optional_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> DigitalIdCardOut:
    base_url = str(request.base_url).rstrip("/")
    return id_card_service.get_id_card_by_qr_token(
        db=db,
        qr_token=qr_token,
        current_user=optional_user,
        base_url=base_url,
        lang=lang,
    )


@router.get("/animals/{animal_id}/id-card", response_model=DigitalIdCardOut)
def get_animal_id_card(
    animal_id: uuid.UUID,
    request: Request,
    farm: Farm = Depends(get_active_farm),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> DigitalIdCardOut:
    base_url = str(request.base_url).rstrip("/")
    return id_card_service.get_id_card_by_animal(
        db=db,
        farm=farm,
        owner=current_user,
        animal_id=animal_id,
        base_url=base_url,
        lang=lang,
    )


@router.get("/animals/{animal_id}/id-card/print", response_class=HTMLResponse)
def print_animal_id_card(
    animal_id: uuid.UUID,
    request: Request,
    farm: Farm = Depends(get_active_farm),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> HTMLResponse:
    base_url = str(request.base_url).rstrip("/")
    card = id_card_service.get_id_card_by_animal(
        db=db,
        farm=farm,
        owner=current_user,
        animal_id=animal_id,
        base_url=base_url,
        lang=lang,
    )
    return HTMLResponse(content=id_card_service.render_printable_id_card_html(card, lang))


@router.post("/animals/{animal_id}/id-card/rotate-qr", response_model=DigitalIdCardOut)
def rotate_animal_qr_token(
    animal_id: uuid.UUID,
    request: Request,
    farm: Farm = Depends(get_active_farm),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> DigitalIdCardOut:
    base_url = str(request.base_url).rstrip("/")
    return id_card_service.rotate_qr_token(
        db=db,
        farm=farm,
        owner=current_user,
        animal_id=animal_id,
        base_url=base_url,
        lang=lang,
    )
