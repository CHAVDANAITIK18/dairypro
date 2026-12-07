import uuid

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_active_farm, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import Farm
from app.schemas.animal import (
    AnimalCreate,
    AnimalImageOut,
    AnimalOut,
    AnimalStatus,
    AnimalType,
    AnimalUpdate,
    PaginatedAnimals,
)
from app.services import animal_service

router = APIRouter(prefix="/animals", tags=["Animals"])


@router.get("", response_model=PaginatedAnimals)
def list_animals(
    q: str | None = Query(default=None, max_length=100),
    animal_type: AnimalType | None = Query(default=None),
    breed: str | None = Query(default=None, max_length=80),
    animal_status: AnimalStatus | None = Query(default=None, alias="status"),
    include_archived: bool = Query(default=False),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> PaginatedAnimals:
    return animal_service.list_animals(
        db=db,
        farm=farm,
        q=q,
        animal_type=animal_type,
        breed=breed,
        animal_status=animal_status,
        include_archived=include_archived,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=AnimalOut, status_code=status.HTTP_201_CREATED)
def create_animal(
    payload: AnimalCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> AnimalOut:
    animal = animal_service.create_animal(db, farm, payload, lang)
    return AnimalOut.model_validate(animal)


@router.get("/{animal_id}", response_model=AnimalOut)
def get_animal(
    animal_id: uuid.UUID,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> AnimalOut:
    animal = animal_service.get_animal_in_farm(db, farm, animal_id, lang)
    return AnimalOut.model_validate(animal)


@router.patch("/{animal_id}", response_model=AnimalOut)
def update_animal(
    animal_id: uuid.UUID,
    payload: AnimalUpdate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> AnimalOut:
    animal = animal_service.update_animal(db, farm, animal_id, payload, lang)
    return AnimalOut.model_validate(animal)


@router.delete("/{animal_id}", response_model=AnimalOut)
def archive_animal(
    animal_id: uuid.UUID,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> AnimalOut:
    animal = animal_service.archive_animal(db, farm, animal_id, lang)
    return AnimalOut.model_validate(animal)


@router.post("/{animal_id}/images", response_model=AnimalImageOut, status_code=status.HTTP_201_CREATED)
async def upload_animal_image(
    animal_id: uuid.UUID,
    file: UploadFile = File(...),
    is_primary: bool = Query(default=False),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> AnimalImageOut:
    img = await animal_service.upload_animal_image(db, farm, animal_id, file, is_primary, lang)
    return AnimalImageOut.model_validate(img)


@router.delete("/{animal_id}/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_animal_image(
    animal_id: uuid.UUID,
    image_id: uuid.UUID,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> None:
    animal_service.delete_animal_image(db, farm, animal_id, image_id, lang)
