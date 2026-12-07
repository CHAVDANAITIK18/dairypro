import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

CustomerType = Literal["household", "dairy_society", "shop", "hotel", "other"]
SaleSession = Literal["morning", "evening", "daily"]
PaymentMethod = Literal["cash", "upi", "bank_transfer", "other"]
PaymentStatus = Literal["pending", "partial", "paid"]


class CustomerCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    phone: str | None = Field(default=None, max_length=20)
    address: str | None = None
    customer_type: CustomerType = "household"
    default_rate_per_litre: Decimal | None = Field(default=None, ge=0)


class CustomerUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    phone: str | None = Field(default=None, max_length=20)
    address: str | None = None
    customer_type: CustomerType | None = None
    default_rate_per_litre: Decimal | None = Field(default=None, ge=0)


class CustomerOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    name: str
    phone: str | None
    address: str | None
    customer_type: str
    default_rate_per_litre: Decimal | None
    is_archived: bool
    total_billed: Decimal = Decimal("0.00")
    total_paid: Decimal = Decimal("0.00")
    outstanding_balance: Decimal = Decimal("0.00")
    created_at: datetime

    model_config = {"from_attributes": True}


class MilkSaleCreate(BaseModel):
    customer_id: uuid.UUID
    sale_date: date
    session: SaleSession = "morning"
    quantity_litres: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    rate_per_litre: Decimal = Field(ge=0, max_digits=8, decimal_places=2)
    notes: str | None = None


class MilkSaleUpdate(BaseModel):
    sale_date: date | None = None
    session: SaleSession | None = None
    quantity_litres: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    rate_per_litre: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)
    notes: str | None = None


class MilkSaleOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    customer_id: uuid.UUID
    customer_name: str | None = None
    sale_date: date
    session: str
    quantity_litres: Decimal
    rate_per_litre: Decimal
    total_amount: Decimal
    paid_amount: Decimal
    payment_status: PaymentStatus
    notes: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PaymentCreate(BaseModel):
    customer_id: uuid.UUID
    milk_sale_id: uuid.UUID | None = None
    payment_date: date
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    payment_method: PaymentMethod = "cash"
    reference_number: str | None = Field(default=None, max_length=80)
    notes: str | None = None


class PaymentOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    customer_id: uuid.UUID
    customer_name: str | None = None
    milk_sale_id: uuid.UUID | None
    payment_date: date
    amount: Decimal
    payment_method: str
    reference_number: str | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DailySalesSummary(BaseModel):
    date: date
    quantity_litres: Decimal
    total_amount: Decimal


class MonthlySalesSummary(BaseModel):
    month: str
    quantity_litres: Decimal
    total_amount: Decimal


class CustomerSalesSummary(BaseModel):
    customer_id: uuid.UUID
    customer_name: str
    total_litres: Decimal
    total_billed: Decimal
    total_paid: Decimal
    outstanding_balance: Decimal


class SalesReportsOut(BaseModel):
    total_litres: Decimal
    total_billed: Decimal
    total_collected: Decimal
    total_outstanding: Decimal
    daily: list[DailySalesSummary]
    monthly: list[MonthlySalesSummary]
    by_customer: list[CustomerSalesSummary]
