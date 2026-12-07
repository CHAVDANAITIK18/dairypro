import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Vaccination(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "vaccinations"
    __table_args__ = (
        Index("ix_vaccinations_due", "farm_id", "next_due_date"),
        Index("ix_vaccinations_animal", "animal_id", "vaccination_date"),
        CheckConstraint("dose_number IS NULL OR dose_number > 0", name="positive_dose_number"),
        CheckConstraint("cost >= 0", name="non_negative_vax_cost"),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    animal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="RESTRICT"),
        nullable=False,
    )
    vaccine_name: Mapped[str] = mapped_column(String(120), nullable=False)
    vaccination_date: Mapped[date] = mapped_column(Date, nullable=False)
    next_due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    dose_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    administered_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    expense_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("other_expenses.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class HealthRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "health_records"
    __table_args__ = (
        Index("ix_health_animal_date", "animal_id", "record_date"),
        Index("ix_health_followup", "farm_id", "follow_up_date"),
        CheckConstraint("medical_cost >= 0", name="non_negative_medical_cost"),
        CheckConstraint(
            "recovery_status IN ('ongoing', 'recovered', 'chronic')",
            name="valid_recovery_status",
        ),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    animal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="RESTRICT"),
        nullable=False,
    )
    record_date: Mapped[date] = mapped_column(Date, nullable=False)
    disease_or_condition: Mapped[str] = mapped_column(String(150), nullable=False)
    symptoms: Mapped[str | None] = mapped_column(Text, nullable=True)
    veterinarian_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    consultation_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    treatment_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    medicine_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    follow_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    medical_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    expense_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("other_expenses.id", ondelete="SET NULL"),
        nullable=True,
    )
    recovery_status: Mapped[str] = mapped_column(String(20), nullable=False, default="ongoing")


class BreedingRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "breeding_records"
    __table_args__ = (
        Index("ix_breeding_animal_date", "animal_id", "breeding_date"),
        CheckConstraint("method IN ('artificial_insemination', 'natural')", name="valid_breeding_method"),
        CheckConstraint("outcome IN ('pending', 'conceived', 'failed')", name="valid_breeding_outcome"),
        CheckConstraint("cost >= 0", name="non_negative_breeding_cost"),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    animal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="RESTRICT"),
        nullable=False,
    )
    breeding_date: Mapped[date] = mapped_column(Date, nullable=False)
    method: Mapped[str] = mapped_column(String(30), nullable=False)
    sire_details: Mapped[str | None] = mapped_column(String(150), nullable=True)
    technician_or_vet: Mapped[str | None] = mapped_column(String(120), nullable=True)
    cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    outcome: Mapped[str] = mapped_column(String(25), nullable=False, default="pending")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class Pregnancy(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "pregnancies"
    __table_args__ = (
        Index("ix_pregnancies_farm_status", "farm_id", "status"),
        Index("ix_pregnancies_calving", "farm_id", "estimated_calving_date", "confirmed_calving_date"),
        CheckConstraint(
            "status IN ('suspected', 'confirmed', 'calved', 'aborted', 'false_alarm')",
            name="valid_pregnancy_status",
        ),
        CheckConstraint(
            "calf_gender IS NULL OR calf_gender IN ('female', 'male', 'twins', 'unknown')",
            name="valid_calf_gender",
        ),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    animal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="RESTRICT"),
        nullable=False,
    )
    breeding_record_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("breeding_records.id", ondelete="SET NULL"),
        nullable=True,
    )
    estimated_calving_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_vet_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    confirmation_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    confirmed_by_vet: Mapped[str | None] = mapped_column(String(120), nullable=True)
    confirmed_calving_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(25), nullable=False, default="suspected")
    actual_calving_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    calf_gender: Mapped[str | None] = mapped_column(String(15), nullable=True)
    calf_animal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="SET NULL"),
        nullable=True,
    )
    calf_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
