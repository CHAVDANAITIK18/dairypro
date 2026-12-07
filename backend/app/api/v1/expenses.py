import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_active_farm, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import Farm
from app.schemas.finance import (
    ExpenseSummaryOut,
    FeedCategory,
    FeedExpenseCreate,
    FeedExpenseOut,
    FeedExpenseUpdate,
    OtherExpenseCategory,
    OtherExpenseCreate,
    OtherExpenseOut,
    OtherExpenseUpdate,
)
from app.services import finance_service

router = APIRouter(prefix="/expenses", tags=["Feed & Other Expenses"])


@router.get("/feed", response_model=list[FeedExpenseOut])
def list_feed_expenses(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    feed_category: FeedCategory | None = Query(default=None),
    animal_id: uuid.UUID | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[FeedExpenseOut]:
    return finance_service.list_feed_expenses(
        db,
        farm,
        date_from=date_from,
        date_to=date_to,
        feed_category=feed_category,
        animal_id=animal_id,
    )


@router.post("/feed", response_model=FeedExpenseOut, status_code=status.HTTP_201_CREATED)
def create_feed_expense(
    payload: FeedExpenseCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> FeedExpenseOut:
    return finance_service.create_feed_expense(db, farm, payload, lang)


@router.patch("/feed/{expense_id}", response_model=FeedExpenseOut)
def update_feed_expense(
    expense_id: uuid.UUID,
    payload: FeedExpenseUpdate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> FeedExpenseOut:
    return finance_service.update_feed_expense(db, farm, expense_id, payload, lang)


@router.delete("/feed/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_feed_expense(
    expense_id: uuid.UUID,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> None:
    finance_service.delete_feed_expense(db, farm, expense_id, lang)


@router.get("/other", response_model=list[OtherExpenseOut])
def list_other_expenses(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    category: OtherExpenseCategory | None = Query(default=None),
    animal_id: uuid.UUID | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[OtherExpenseOut]:
    return finance_service.list_other_expenses(
        db,
        farm,
        date_from=date_from,
        date_to=date_to,
        category=category,
        animal_id=animal_id,
    )


@router.post("/other", response_model=OtherExpenseOut, status_code=status.HTTP_201_CREATED)
def create_other_expense(
    payload: OtherExpenseCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> OtherExpenseOut:
    return finance_service.create_other_expense(db, farm, payload, lang)


@router.patch("/other/{expense_id}", response_model=OtherExpenseOut)
def update_other_expense(
    expense_id: uuid.UUID,
    payload: OtherExpenseUpdate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> OtherExpenseOut:
    return finance_service.update_other_expense(db, farm, expense_id, payload, lang)


@router.delete("/other/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_other_expense(
    expense_id: uuid.UUID,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> None:
    finance_service.delete_other_expense(db, farm, expense_id, lang)


@router.get("/summary", response_model=ExpenseSummaryOut)
def get_expense_summary(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> ExpenseSummaryOut:
    return finance_service.build_expense_summary(db, farm, date_from=date_from, date_to=date_to)
