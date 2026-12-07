import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Numeric, String, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin


class FeedExpense(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "feed_expenses"
    __table_args__ = (
        Index("ix_feed_exp_farm_date", "farm_id", "expense_date"),
        Index("ix_feed_exp_category", "farm_id", "feed_category"),
        CheckConstraint(
            "feed_category IN ('cattle_feed', 'green_fodder', 'dry_fodder', 'mineral_mix', 'other_feed')",
            name="valid_feed_category",
        ),
        CheckConstraint("quantity_kg IS NULL OR quantity_kg >= 0", name="non_negative_feed_qty"),
        CheckConstraint("unit_price IS NULL OR unit_price >= 0", name="non_negative_feed_unit_price"),
        CheckConstraint("total_cost >= 0", name="non_negative_feed_total"),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    animal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="SET NULL"),
        nullable=True,
    )
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    feed_category: Mapped[str] = mapped_column(String(30), nullable=False)
    item_name: Mapped[str] = mapped_column(String(120), nullable=False)
    quantity_kg: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    total_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    supplier_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class OtherExpense(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "other_expenses"
    __table_args__ = (
        Index("ix_other_exp_farm_date", "farm_id", "expense_date"),
        Index(
            "uq_other_exp_source",
            "source_type",
            "source_id",
            unique=True,
            postgresql_where=text("source_id IS NOT NULL"),
        ),
        CheckConstraint(
            "category IN ('medicines', 'veterinary_fees', 'labour', "
            "'electricity', 'equipment', 'transportation', 'other')",
            name="valid_other_expense_category",
        ),
        CheckConstraint(
            "source_type IN ('manual', 'health_record', 'vaccination', 'breeding')",
            name="valid_expense_source_type",
        ),
        CheckConstraint("amount >= 0", name="non_negative_other_expense_amount"),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    animal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="SET NULL"),
        nullable=True,
    )
    expense_date: Mapped[date] = mapped_column(Date, nullable=False)
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    source_type: Mapped[str] = mapped_column(String(30), nullable=False, default="manual")
    source_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
