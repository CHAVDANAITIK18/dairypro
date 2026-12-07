import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Notification(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_unread", "user_id", "is_read", "created_at"),
        Index(
            "uq_notifications_user_key",
            "user_id",
            "notification_key",
            unique=True,
            postgresql_where=text("notification_key IS NOT NULL"),
        ),
        CheckConstraint(
            "category IN ('vaccination', 'pregnancy', 'calving', 'health_followup', 'payment_due', 'system')",
            name="valid_notification_category",
        ),
        CheckConstraint("channel IN ('in_app', 'push', 'both')", name="valid_notification_channel"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    farm_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("farms.id", ondelete="CASCADE"),
        nullable=True,
    )
    animal_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("animals.id", ondelete="SET NULL"),
        nullable=True,
    )
    category: Mapped[str] = mapped_column(String(30), nullable=False)
    notification_key: Mapped[str | None] = mapped_column(String(150), nullable=True)
    template_key: Mapped[str] = mapped_column(String(100), nullable=False)
    template_params: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    channel: Mapped[str] = mapped_column(String(20), nullable=False, default="in_app")
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Subscription(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "subscriptions"
    __table_args__ = (
        Index("ix_subscriptions_user_status", "user_id", "status"),
        CheckConstraint(
            "plan_code IN ('free', 'premium_monthly', 'premium_yearly')",
            name="valid_plan_code",
        ),
        CheckConstraint(
            "status IN ('active', 'expired', 'cancelled', 'pending')",
            name="valid_subscription_status",
        ),
        CheckConstraint("max_animals > 0", name="positive_max_animals"),
        CheckConstraint("max_farms > 0", name="positive_max_farms"),
        CheckConstraint("amount_paid >= 0", name="non_negative_subscription_amount"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )
    plan_code: Mapped[str] = mapped_column(String(20), nullable=False, default="free")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    max_animals: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    max_farms: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    gateway_provider: Mapped[str | None] = mapped_column(String(30), nullable=True)
    gateway_subscription_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    amount_paid: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))


class Advertisement(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "advertisements"
    __table_args__ = (
        Index("ix_ads_active_window", "is_active", "placement", "starts_at", "ends_at"),
        CheckConstraint(
            "category IN ('cattle_feed', 'veterinary_products', 'dairy_equipment', 'animal_care')",
            name="valid_ad_category",
        ),
        CheckConstraint("impressions_count >= 0", name="non_negative_impressions"),
        CheckConstraint("clicks_count >= 0", name="non_negative_clicks"),
    )

    advertiser_name: Mapped[str] = mapped_column(String(150), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False)
    title_gu: Mapped[str] = mapped_column(String(160), nullable=False)
    title_hi: Mapped[str] = mapped_column(String(160), nullable=False)
    title_en: Mapped[str] = mapped_column(String(160), nullable=False)
    body_gu: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_hi: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_en: Mapped[str | None] = mapped_column(Text, nullable=True)
    image_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    placement: Mapped[str] = mapped_column(String(30), nullable=False, default="dashboard_banner")
    target_states: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    impressions_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    clicks_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
