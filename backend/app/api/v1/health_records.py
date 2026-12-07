import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_active_farm, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import Farm
from app.schemas.health_breeding import (
    HealthRecordCreate,
    HealthRecordOut,
    HealthRecordUpdate,
    VaccinationCreate,
    VaccinationOut,
    VaccinationUpdate,
)
from app.services import health_breeding_service

router = APIRouter(tags=["Vaccinations & Animal Health"])


@router.get("/vaccinations", response_model=list[VaccinationOut])
def list_vaccinations(
    animal_id: uuid.UUID | None = Query(default=None),
    upcoming_within_days: int | None = Query(default=None, ge=0, le=365),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[VaccinationOut]:
    return health_breeding_service.list_vaccinations(
        db, farm, animal_id=animal_id, upcoming_within_days=upcoming_within_days
    )


@router.post("/vaccinations", response_model=VaccinationOut, status_code=status.HTTP_201_CREATED)
def create_vaccination(
    payload: VaccinationCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> VaccinationOut:
    return health_breeding_service.create_vaccination(db, farm, payload, lang)


@router.patch("/vaccinations/{vax_id}", response_model=VaccinationOut)
def update_vaccination(
    vax_id: uuid.UUID,
    payload: VaccinationUpdate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> VaccinationOut:
    return health_breeding_service.update_vaccination(db, farm, vax_id, payload, lang)


@router.get("/health-records", response_model=list[HealthRecordOut])
def list_health_records(
    animal_id: uuid.UUID | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[HealthRecordOut]:
    return health_breeding_service.list_health_records(db, farm, animal_id=animal_id)


@router.post("/health-records", response_model=HealthRecordOut, status_code=status.HTTP_201_CREATED)
def create_health_record(
    payload: HealthRecordCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> HealthRecordOut:
    return health_breeding_service.create_health_record(db, farm, payload, lang)


@router.patch("/health-records/{record_id}", response_model=HealthRecordOut)
def update_health_record(
    record_id: uuid.UUID,
    payload: HealthRecordUpdate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> HealthRecordOut:
    return health_breeding_service.update_health_record(db, farm, record_id, payload, lang)
