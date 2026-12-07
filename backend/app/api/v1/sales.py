import uuid
from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_active_farm, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import Farm
from app.schemas.sales import (
    CustomerCreate,
    CustomerOut,
    CustomerUpdate,
    MilkSaleCreate,
    MilkSaleOut,
    MilkSaleUpdate,
    PaymentCreate,
    PaymentOut,
    PaymentStatus,
    SalesReportsOut,
)
from app.services import sales_service

router = APIRouter(tags=["Customers, Milk Sales & Payments"])


@router.get("/customers", response_model=list[CustomerOut])
def list_customers(
    include_archived: bool = Query(default=False),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[CustomerOut]:
    return sales_service.list_customers(db, farm, include_archived=include_archived)


@router.post("/customers", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> CustomerOut:
    return sales_service.create_customer(db, farm, payload)


@router.patch("/customers/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: uuid.UUID,
    payload: CustomerUpdate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> CustomerOut:
    return sales_service.update_customer(db, farm, customer_id, payload, lang)


@router.delete("/customers/{customer_id}", response_model=CustomerOut)
def archive_customer(
    customer_id: uuid.UUID,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> CustomerOut:
    return sales_service.archive_customer(db, farm, customer_id, lang)


@router.get("/milk-sales", response_model=list[MilkSaleOut])
def list_milk_sales(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    customer_id: uuid.UUID | None = Query(default=None),
    payment_status: PaymentStatus | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[MilkSaleOut]:
    return sales_service.list_milk_sales(
        db=db,
        farm=farm,
        date_from=date_from,
        date_to=date_to,
        customer_id=customer_id,
        payment_status=payment_status,
    )


@router.post("/milk-sales", response_model=MilkSaleOut, status_code=status.HTTP_201_CREATED)
def create_milk_sale(
    payload: MilkSaleCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> MilkSaleOut:
    return sales_service.create_milk_sale(db, farm, payload, lang)


@router.patch("/milk-sales/{sale_id}", response_model=MilkSaleOut)
def update_milk_sale(
    sale_id: uuid.UUID,
    payload: MilkSaleUpdate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> MilkSaleOut:
    return sales_service.update_milk_sale(db, farm, sale_id, payload, lang)


@router.get("/milk-sales/reports", response_model=SalesReportsOut)
def get_sales_reports(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> SalesReportsOut:
    return sales_service.build_sales_reports(db, farm, date_from=date_from, date_to=date_to)


@router.get("/payments", response_model=list[PaymentOut])
def list_payments(
    customer_id: uuid.UUID | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[PaymentOut]:
    return sales_service.list_payments(
        db=db,
        farm=farm,
        customer_id=customer_id,
        date_from=date_from,
        date_to=date_to,
    )


@router.post("/payments", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def create_payment(
    payload: PaymentCreate,
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> PaymentOut:
    return sales_service.record_payment(db, farm, payload, lang)
