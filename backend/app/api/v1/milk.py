import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_active_farm, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import Farm
from app.schemas.milk import (
    MilkProductionCreate,
    MilkProductionOut,
    MilkProductionUpdate,
    MilkReportsOut,
    MilkSession,
)
from app.services import milk_service

router = APIRouter(prefix="/milk-production", tags=["Milk Production"])


@router.get("", response_model=list[MilkProductionOut])
def list_milk_production(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    animal_id: uuid.UUID | None = Query(default=None),
    session: MilkSession | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[MilkProductionOut]:
    return milk_service.list_milk_production(
        db=db,
        farm=farm,
        date_from=date_from,
        date_to=date_to,
        animal_id=animal_id,
        session=session,
    )


@router.post("", response_model=MilkProductionOut, status_code=status.HTTP_201_CREATED)
def create_milk_production(
    payload: MilkProductionCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> MilkProductionOut:
    return milk_service.create_milk_production(db, farm, payload, lang)


@router.patch("/{record_id}", response_model=MilkProductionOut)
def update_milk_production(
    record_id: uuid.UUID,
    payload: MilkProductionUpdate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> MilkProductionOut:
    return milk_service.update_milk_production(db, farm, record_id, payload, lang)


@router.delete("/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_milk_production(
    record_id: uuid.UUID,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> None:
    milk_service.delete_milk_production(db, farm, record_id, lang)


@router.get("/reports", response_model=MilkReportsOut)
def get_milk_reports(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> MilkReportsOut:
    return milk_service.build_milk_reports(db, farm, date_from=date_from, date_to=date_to)
