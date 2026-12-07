import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import User
from app.schemas.auth import FarmCreate, FarmOut, FarmUpdate
from app.services import auth_service

router = APIRouter(prefix="/farms", tags=["Farms"])


@router.get("", response_model=list[FarmOut])
def list_farms(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FarmOut]:
    farms = auth_service.list_user_farms(db, current_user.id)
    return [FarmOut.model_validate(f) for f in farms]


@router.post("", response_model=FarmOut, status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> FarmOut:
    farm = auth_service.create_farm(db, current_user, payload, lang)
    return FarmOut.model_validate(farm)


@router.patch("/{farm_id}", response_model=FarmOut)
def update_farm(
    farm_id: uuid.UUID,
    payload: FarmUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> FarmOut:
    farm = auth_service.update_farm(db, current_user, farm_id, payload, lang)
    return FarmOut.model_validate(farm)


@router.delete("/{farm_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_or_archive_farm(
    farm_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> None:
    auth_service.archive_farm(db, current_user, farm_id, lang)
