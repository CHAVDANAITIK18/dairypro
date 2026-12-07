import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Customer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "customers"
    __table_args__ = (
        Index("ix_customers_farm_name", "farm_id", "name"),
        CheckConstraint(
            "customer_type IN ('household', 'dairy_society', 'shop', 'hotel', 'other')",
            name="valid_customer_type",
        ),
        CheckConstraint(
            "default_rate_per_litre IS NULL OR default_rate_per_litre >= 0",
            name="non_negative_default_rate",
        ),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    customer_type: Mapped[str] = mapped_column(String(30), nullable=False, default="household")
    default_rate_per_litre: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class MilkSale(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "milk_sales"
    __table_args__ = (
        Index("ix_milk_sales_farm_date", "farm_id", "sale_date"),
        Index("ix_milk_sales_customer_status", "farm_id", "customer_id", "payment_status"),
        CheckConstraint("session IN ('morning', 'evening', 'daily')", name="valid_sale_session"),
        CheckConstraint("quantity_litres > 0", name="positive_sale_qty"),
        CheckConstraint("rate_per_litre >= 0", name="non_negative_sale_rate"),
        CheckConstraint("total_amount >= 0", name="non_negative_sale_total"),
        CheckConstraint("paid_amount >= 0", name="non_negative_paid_amount"),
        CheckConstraint(
            "payment_status IN ('pending', 'partial', 'paid')",
            name="valid_payment_status",
        ),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    sale_date: Mapped[date] = mapped_column(Date, nullable=False)
    session: Mapped[str] = mapped_column(String(15), nullable=False, default="morning")
    quantity_litres: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    rate_per_litre: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    paid_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    payment_status: Mapped[str] = mapped_column(String(15), nullable=False, default="pending")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class Payment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "payments"
    __table_args__ = (
        Index("ix_payments_farm_date", "farm_id", "payment_date"),
        Index("ix_payments_milk_sale_id", "milk_sale_id"),
        CheckConstraint("amount > 0", name="positive_payment_amount"),
        CheckConstraint(
            "payment_method IN ('cash', 'upi', 'bank_transfer', 'other')",
            name="valid_payment_method",
        ),
    )

    farm_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="RESTRICT"),
        nullable=False,
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    milk_sale_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("milk_sales.id", ondelete="RESTRICT"),
        nullable=True,
    )
    payment_date: Mapped[date] = mapped_column(Date, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(String(20), nullable=False, default="cash")
    reference_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
