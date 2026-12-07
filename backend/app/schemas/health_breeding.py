import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

BreedingMethod = Literal["artificial_insemination", "natural"]
BreedingOutcome = Literal["pending", "conceived", "failed"]
PregnancyStatus = Literal["suspected", "confirmed", "calved", "aborted", "false_alarm"]
CalfGender = Literal["female", "male", "twins", "unknown"]
RecoveryStatus = Literal["ongoing", "recovered", "chronic"]


class BreedingRecordCreate(BaseModel):
    animal_id: uuid.UUID
    breeding_date: date
    method: BreedingMethod
    sire_details: str | None = Field(default=None, max_length=150)
    technician_or_vet: str | None = Field(default=None, max_length=120)
    cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    outcome: BreedingOutcome = "pending"
    notes: str | None = None
    create_suspected_pregnancy: bool = True


class BreedingRecordUpdate(BaseModel):
    outcome: BreedingOutcome | None = None
    sire_details: str | None = Field(default=None, max_length=150)
    technician_or_vet: str | None = Field(default=None, max_length=120)
    cost: Decimal | None = Field(default=None, ge=0)
    notes: str | None = None


class BreedingRecordOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    animal_id: uuid.UUID
    animal_name: str | None = None
    animal_code: str | None = None
    breeding_date: date
    method: str
    sire_details: str | None
    technician_or_vet: str | None
    cost: Decimal
    outcome: str
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class PregnancyCreate(BaseModel):
    animal_id: uuid.UUID
    breeding_record_id: uuid.UUID | None = None
    estimated_calving_date: date | None = None
    is_vet_confirmed: bool = False
    confirmation_date: date | None = None
    confirmed_by_vet: str | None = Field(default=None, max_length=120)
    confirmed_calving_date: date | None = None


class PregnancyConfirmPayload(BaseModel):
    confirmation_date: date
    confirmed_by_vet: str = Field(min_length=1, max_length=120)
    confirmed_calving_date: date | None = None


class PregnancyCalvingPayload(BaseModel):
    actual_calving_date: date
    calf_gender: CalfGender = "unknown"
    calf_notes: str | None = None
    create_calf_profile: bool = False
    calf_name: str | None = Field(default=None, max_length=100)


class PregnancyOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    animal_id: uuid.UUID
    animal_name: str | None = None
    animal_code: str | None = None
    breeding_record_id: uuid.UUID | None
    estimated_calving_date: date | None
    is_vet_confirmed: bool
    confirmation_date: date | None
    confirmed_by_vet: str | None
    confirmed_calving_date: date | None
    effective_calving_date: date | None = None
    date_source: Literal["vet_confirmed", "estimated", "unset"] = "unset"
    status: str
    actual_calving_date: date | None
    calf_gender: str | None
    calf_animal_id: uuid.UUID | None
    calf_notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class VaccinationCreate(BaseModel):
    animal_id: uuid.UUID
    vaccine_name: str = Field(min_length=1, max_length=120)
    vaccination_date: date
    next_due_date: date | None = None
    dose_number: int | None = Field(default=None, gt=0)
    administered_by: str | None = Field(default=None, max_length=120)
    cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    notes: str | None = None


class VaccinationUpdate(BaseModel):
    vaccine_name: str | None = Field(default=None, min_length=1, max_length=120)
    vaccination_date: date | None = None
    next_due_date: date | None = None
    dose_number: int | None = Field(default=None, gt=0)
    administered_by: str | None = Field(default=None, max_length=120)
    cost: Decimal | None = Field(default=None, ge=0)
    notes: str | None = None


class VaccinationOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    animal_id: uuid.UUID
    animal_name: str | None = None
    animal_code: str | None = None
    vaccine_name: str
    vaccination_date: date
    next_due_date: date | None
    dose_number: int | None
    administered_by: str | None
    cost: Decimal
    expense_id: uuid.UUID | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class HealthRecordCreate(BaseModel):
    animal_id: uuid.UUID
    record_date: date
    disease_or_condition: str = Field(min_length=1, max_length=150)
    symptoms: str | None = None
    veterinarian_name: str | None = Field(default=None, max_length=120)
    consultation_notes: str | None = None
    treatment_details: str | None = None
    medicine_details: str | None = None
    follow_up_date: date | None = None
    medical_cost: Decimal = Field(default=Decimal("0.00"), ge=0)
    recovery_status: RecoveryStatus = "ongoing"


class HealthRecordUpdate(BaseModel):
    disease_or_condition: str | None = Field(default=None, min_length=1, max_length=150)
    symptoms: str | None = None
    veterinarian_name: str | None = Field(default=None, max_length=120)
    consultation_notes: str | None = None
    treatment_details: str | None = None
    medicine_details: str | None = None
    follow_up_date: date | None = None
    medical_cost: Decimal | None = Field(default=None, ge=0)
    recovery_status: RecoveryStatus | None = None


class HealthRecordOut(BaseModel):
    id: uuid.UUID
    farm_id: uuid.UUID
    animal_id: uuid.UUID
    animal_name: str | None = None
    animal_code: str | None = None
    record_date: date
    disease_or_condition: str
    symptoms: str | None
    veterinarian_name: str | None
    consultation_notes: str | None
    treatment_details: str | None
    medicine_details: str | None
    follow_up_date: date | None
    medical_cost: Decimal
    expense_id: uuid.UUID | None
    recovery_status: str
    created_at: datetime

    model_config = {"from_attributes": True}
