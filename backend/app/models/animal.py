import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Animal(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "animals"
    __table_args__ = (
        UniqueConstraint("farm_id", "animal_code", name="uq_animals_farm_code"),
        Index(
            "uq_animals_farm_ear_tag",
            "farm_id",
            "ear_tag_number",
            unique=True,
            postgresql_where=text("ear_tag_number IS NOT NULL"),
        ),
        Index("ix_animals_farm_type_status", "farm_id", "animal_type", "status", "is_archived"),
        CheckConstraint(
            "animal_type IN ('cow', 'buffalo', 'goat', 'sheep', 'other')",
            name="valid_animal_type",
        ),
        CheckConstraint("gender IN ('female', 'male')", name="valid_animal_gender"),
        CheckConstraint("status IN ('active', 'sold', 'deceased')", name="valid_animal_status"),
        CheckConstraint("weight_kg IS NULL OR weight_kg > 0", name="positive_weight"),
        CheckConstraint(
            "purchase_price IS NULL OR purchase_price >= 0",
            name="non_negative_purchase_price",
        ),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    animal_code: Mapped[str] = mapped_column(String(30), nullable=False)
    ear_tag_number: Mapped[str | None] = mapped_column(String(60), nullable=True)
    qr_token: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
        unique=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    animal_type: Mapped[str] = mapped_column(String(30), nullable=False)
    breed: Mapped[str | None] = mapped_column(String(80), nullable=True)
    date_of_birth: Mapped[date | None] = mapped_column(Date, nullable=True)
    gender: Mapped[str] = mapped_column(String(15), nullable=False, default="female")
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(7, 2), nullable=True)
    purchase_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    purchase_price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    status_changed_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    images: Mapped[list["AnimalImage"]] = relationship(
        back_populates="animal",
        cascade="all, delete-orphan",
    )


class AnimalImage(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "animal_images"
    __table_args__ = (Index("ix_animal_images_animal_id", "animal_id"),)

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    animal_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="CASCADE"),
        nullable=False,
    )
    image_url: Mapped[str] = mapped_column(Text, nullable=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )

    animal: Mapped["Animal"] = relationship(back_populates="images")
