import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_active_farm, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import Farm
from app.schemas.health_breeding import (
    BreedingRecordCreate,
    BreedingRecordOut,
    BreedingRecordUpdate,
    PregnancyCalvingPayload,
    PregnancyConfirmPayload,
    PregnancyCreate,
    PregnancyOut,
    PregnancyStatus,
)
from app.services import health_breeding_service

router = APIRouter(tags=["Breeding & Pregnancy"])


@router.get("/breeding-records", response_model=list[BreedingRecordOut])
def list_breeding_records(
    animal_id: uuid.UUID | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[BreedingRecordOut]:
    return health_breeding_service.list_breeding_records(db, farm, animal_id=animal_id)


@router.post("/breeding-records", response_model=BreedingRecordOut, status_code=status.HTTP_201_CREATED)
def create_breeding_record(
    payload: BreedingRecordCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> BreedingRecordOut:
    return health_breeding_service.create_breeding_record(db, farm, payload, lang)


@router.patch("/breeding-records/{record_id}", response_model=BreedingRecordOut)
def update_breeding_record(
    record_id: uuid.UUID,
    payload: BreedingRecordUpdate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> BreedingRecordOut:
    return health_breeding_service.update_breeding_record(db, farm, record_id, payload, lang)


@router.get("/pregnancies", response_model=list[PregnancyOut])
def list_pregnancies(
    animal_id: uuid.UUID | None = Query(default=None),
    pregnancy_status: PregnancyStatus | None = Query(default=None, alias="status"),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[PregnancyOut]:
    return health_breeding_service.list_pregnancies(
        db, farm, animal_id=animal_id, status_filter=pregnancy_status
    )


@router.post("/pregnancies", response_model=PregnancyOut, status_code=status.HTTP_201_CREATED)
def create_pregnancy(
    payload: PregnancyCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> PregnancyOut:
    return health_breeding_service.create_pregnancy(db, farm, payload, lang)


@router.patch("/pregnancies/{pregnancy_id}/confirm", response_model=PregnancyOut)
def confirm_pregnancy(
    pregnancy_id: uuid.UUID,
    payload: PregnancyConfirmPayload,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> PregnancyOut:
    return health_breeding_service.confirm_pregnancy(db, farm, pregnancy_id, payload, lang)


@router.patch("/pregnancies/{pregnancy_id}/calving", response_model=PregnancyOut)
def record_calving(
    pregnancy_id: uuid.UUID,
    payload: PregnancyCalvingPayload,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> PregnancyOut:
    return health_breeding_service.record_calving(db, farm, pregnancy_id, payload, lang)
