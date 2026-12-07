import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

FeedCategory = Literal["cattle_feed", "green_fodder", "dry_fodder", "mineral_mix", "other_feed"]
OtherExpenseCategory = Literal[
    "medicines",
    "veterinary_fees",
    "labour",
    "electricity",
    "equipment",
    "transportation",
    "other",
]


class FeedExpenseCreate(BaseModel):
    animal_id: uuid.UUID | None = None
    expense_date: date
    feed_category: FeedCategory
    item_name: str = Field(min_length=1, max_length=120)
    quantity_kg: Decimal | None = Field(default=None, ge=0)
    unit_price: Decimal | None = Field(default=None, ge=0)
    total_cost: Decimal | None = Field(default=None, ge=0)
    supplier_name: str | None = Field(default=None, max_length=120)
    notes: str | None = None


class FeedExpenseUpdate(BaseModel):
    animal_id: uuid.UUID | None = None
    expense_date: date | None = None
    feed_category: FeedCategory | None = None
    item_name: str | None = Field(default=None, min_length=1, max_length=120)
    quantity_kg: Decimal | None = Field(default=None, ge=0)
    unit_price: Decimal | None = Field(default=None, ge=0)
    total_cost: Decimal | None = Field(default=None, ge=0)
    supplier_name: str | None = Field(default=None, max_length=120)
    notes: str | None = None


class FeedExpenseOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    animal_id: uuid.UUID | None
    animal_name: str | None = None
    expense_date: date
    feed_category: str
    item_name: str
    quantity_kg: Decimal | None
    unit_price: Decimal | None
    total_cost: Decimal
    supplier_name: str | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class OtherExpenseCreate(BaseModel):
    animal_id: uuid.UUID | None = None
    expense_date: date
    category: OtherExpenseCategory
    title: str = Field(min_length=1, max_length=150)
    amount: Decimal = Field(ge=0)
    notes: str | None = None


class OtherExpenseUpdate(BaseModel):
    animal_id: uuid.UUID | None = None
    expense_date: date | None = None
    category: OtherExpenseCategory | None = None
    title: str | None = Field(default=None, min_length=1, max_length=150)
    amount: Decimal | None = Field(default=None, ge=0)
    notes: str | None = None


class OtherExpenseOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    animal_id: uuid.UUID | None
    animal_name: str | None = None
    expense_date: date
    category: str
    title: str
    amount: Decimal
    source_type: str
    source_id: uuid.UUID | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class CategoryExpenseSummary(BaseModel):
    category: str
    group: Literal["feed", "other"]
    total_amount: Decimal


class PeriodExpenseSummary(BaseModel):
    period: str
    feed_total: Decimal
    other_total: Decimal
    total_amount: Decimal


class AnimalExpenseSummary(BaseModel):
    animal_id: uuid.UUID
    animal_code: str
    animal_name: str
    total_amount: Decimal


class ExpenseSummaryOut(BaseModel):
    total_feed_expenses: Decimal
    total_other_expenses: Decimal
    total_expenses: Decimal
    daily: list[PeriodExpenseSummary]
    weekly: list[PeriodExpenseSummary]
    monthly: list[PeriodExpenseSummary]
    by_category: list[CategoryExpenseSummary]
    by_animal: list[AnimalExpenseSummary]


class DashboardKpiOut(BaseModel):
    total_animals: int
    active_animals: int
    total_milk_litres: Decimal
    today_milk_litres: Decimal
    total_milk_sales_litres: Decimal
    total_billed_income: Decimal
    total_cash_collected: Decimal
    outstanding_receivables: Decimal
    total_feed_expenses: Decimal
    total_other_expenses: Decimal
    total_expenses: Decimal
    net_profit: Decimal
    net_cash_flow: Decimal


class MonthlyProfitLossPoint(BaseModel):
    month: str
    billed_income: Decimal
    cash_collected: Decimal
    feed_expenses: Decimal
    other_expenses: Decimal
    total_expenses: Decimal
    net_profit: Decimal


class AnimalPerformanceOut(BaseModel):
    animal_id: uuid.UUID
    animal_code: str
    animal_name: str
    animal_type: str
    total_milk_litres: Decimal
    allocated_expenses: Decimal
    cost_per_litre: Decimal | None
