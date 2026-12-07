import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin


class MilkProduction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "milk_production"
    __table_args__ = (
        UniqueConstraint("animal_id", "recorded_date", "session", name="uq_milk_animal_date_session"),
        Index("ix_milk_prod_farm_date", "farm_id", "recorded_date"),
        CheckConstraint("session IN ('morning', 'evening')", name="valid_milk_session"),
        CheckConstraint("quantity_litres >= 0", name="non_negative_milk_qty"),
        CheckConstraint(
            "fat_percentage IS NULL OR (fat_percentage >= 0 AND fat_percentage <= 20)",
            name="valid_fat_percentage",
        ),
        CheckConstraint(
            "snf_percentage IS NULL OR (snf_percentage >= 0 AND snf_percentage <= 20)",
            name="valid_snf_percentage",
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
    recorded_date: Mapped[date] = mapped_column(Date, nullable=False)
    session: Mapped[str] = mapped_column(String(10), nullable=False)
    quantity_litres: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    fat_percentage: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    snf_percentage: Mapped[Decimal | None] = mapped_column(Numeric(4, 2), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    edited_reason: Mapped[str | None] = mapped_column(String(255), nullable=True)
