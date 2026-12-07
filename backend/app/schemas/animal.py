import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

AnimalType = Literal["cow", "buffalo", "goat", "sheep", "other"]
AnimalGender = Literal["female", "male"]
AnimalStatus = Literal["active", "sold", "deceased"]


class AnimalImageOut(BaseModel):
    id: uuid.UUID
    image_url: str
    is_primary: bool
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class AnimalCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    animal_type: AnimalType
    breed: str | None = Field(default=None, max_length=80)
    animal_code: str | None = Field(default=None, max_length=30)
    ear_tag_number: str | None = Field(default=None, max_length=60)
    date_of_birth: date | None = None
    gender: AnimalGender = "female"
    weight_kg: Decimal | None = Field(default=None, gt=0)
    purchase_date: date | None = None
    purchase_price: Decimal | None = Field(default=None, ge=0)
    status: AnimalStatus = "active"
    notes: str | None = None


class AnimalUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    animal_type: AnimalType | None = None
    breed: str | None = Field(default=None, max_length=80)
    ear_tag_number: str | None = Field(default=None, max_length=60)
    date_of_birth: date | None = None
    gender: AnimalGender | None = None
    weight_kg: Decimal | None = Field(default=None, gt=0)
    purchase_date: date | None = None
    purchase_price: Decimal | None = Field(default=None, ge=0)
    status: AnimalStatus | None = None
    status_changed_at: date | None = None
    notes: str | None = None


class AnimalOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    animal_code: str
    ear_tag_number: str | None
    qr_token: uuid.UUID
    name: str
    animal_type: str
    breed: str | None
    date_of_birth: date | None
    gender: str
    weight_kg: Decimal | None
    purchase_date: date | None
    purchase_price: Decimal | None
    status: str
    status_changed_at: date | None
    notes: str | None
    is_archived: bool
    created_at: datetime
    updated_at: datetime
    images: list[AnimalImageOut] = []

    model_config = {"from_attributes": True}


class PaginatedAnimals(BaseModel):
    items: list[AnimalOut]
    total: int
    limit: int
    offset: int
