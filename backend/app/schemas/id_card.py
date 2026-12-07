import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel


class HealthSummaryDto(BaseModel):
    total_vaccinations: int
    latest_vaccine_name: str | None = None
    next_vaccination_due: date | None = None
    total_health_records: int
    ongoing_conditions: int


class MilkSummaryDto(BaseModel):
    total_litres: Decimal
    last_30_days_litres: Decimal
    total_records: int
    last_recorded_date: date | None = None


class AnimalHistoryItemDto(BaseModel):
    category: Literal[
        "milk",
        "vaccination",
        "health",
        "breeding",
        "pregnancy",
        "calving",
        "feed_expense",
        "other_expense",
    ]
    event_date: date
    title: str
    details: str | None = None
    amount: Decimal | None = None


class DigitalIdCardOut(BaseModel):
    access_level: Literal["public", "owner"]
    animal_id: uuid.UUID
    animal_code: str
    ear_tag_number: str | None
    qr_token: uuid.UUID
    qr_url: str
    qr_svg: str
    name: str
    animal_type: str
    breed: str | None
    date_of_birth: date | None
    gender: str
    weight_kg: Decimal | None
    status: str
    photo_url: str | None
    farm_name: str
    farm_location: str | None
    owner_name: str
    # Redacted in public view:
    owner_mobile: str | None = None
    owner_email: str | None = None
    purchase_date: date | None = None
    purchase_price: Decimal | None = None
    health_summary: HealthSummaryDto
    milk_summary: MilkSummaryDto
    history: list[AnimalHistoryItemDto] = []
    generated_at: datetime
