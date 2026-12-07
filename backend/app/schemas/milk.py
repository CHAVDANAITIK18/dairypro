import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

MilkSession = Literal["morning", "evening"]


class MilkProductionCreate(BaseModel):
    animal_id: uuid.UUID
    recorded_date: date
    session: MilkSession
    quantity_litres: Decimal = Field(ge=0, max_digits=8, decimal_places=2)
    fat_percentage: Decimal | None = Field(default=None, ge=0, le=20)
    snf_percentage: Decimal | None = Field(default=None, ge=0, le=20)
    notes: str | None = None


class MilkProductionUpdate(BaseModel):
    quantity_litres: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)
    fat_percentage: Decimal | None = Field(default=None, ge=0, le=20)
    snf_percentage: Decimal | None = Field(default=None, ge=0, le=20)
    notes: str | None = None
    edited_reason: str | None = Field(default=None, max_length=255)


class MilkProductionOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    animal_id: uuid.UUID
    animal_name: str | None = None
    animal_code: str | None = None
    recorded_date: date
    session: str
    quantity_litres: Decimal
    fat_percentage: Decimal | None
    snf_percentage: Decimal | None
    notes: str | None
    edited_reason: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DailyMilkSummary(BaseModel):
    date: date
    morning_litres: Decimal
    evening_litres: Decimal
    total_litres: Decimal


class MonthlyMilkSummary(BaseModel):
    month: str  # YYYY-MM
    total_litres: Decimal
    morning_litres: Decimal
    evening_litres: Decimal


class YearlyMilkSummary(BaseModel):
    year: int
    total_litres: Decimal


class AnimalMilkSummary(BaseModel):
    animal_id: uuid.UUID
    animal_code: str
    animal_name: str
    total_litres: Decimal
    morning_litres: Decimal
    evening_litres: Decimal


class MilkComparison(BaseModel):
    current_period_litres: Decimal
    previous_period_litres: Decimal
    delta_litres: Decimal
    delta_percent: Decimal | None


class MilkReportsOut(BaseModel):
    total_litres: Decimal
    daily: list[DailyMilkSummary]
    monthly: list[MonthlyMilkSummary]
    yearly: list[YearlyMilkSummary]
    by_animal: list[AnimalMilkSummary]
    month_comparison: MilkComparison
