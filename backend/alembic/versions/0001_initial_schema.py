"""Initial DairyPro PostgreSQL schema (all 17 core tables + auth support).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-07
"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("mobile_number", sa.String(length=20), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="farmer"),
        sa.Column("preferred_language", sa.String(length=5), nullable=False, server_default="gu"),
        sa.Column("profile_photo_url", sa.Text(), nullable=True),
        sa.Column("is_mobile_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_email_verified", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "mobile_number IS NOT NULL OR email IS NOT NULL", name="ck_users_mobile_or_email_required"
        ),
        sa.CheckConstraint("role IN ('farmer', 'admin', 'veterinarian')", name="ck_users_valid_user_role"),
        sa.CheckConstraint("preferred_language IN ('gu', 'hi', 'en')", name="ck_users_valid_language"),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("email", name="uq_users_email"),
        sa.UniqueConstraint("mobile_number", name="uq_users_mobile_number"),
    )

    op.create_table(
        "farms",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("registration_number", sa.String(length=80), nullable=True),
        sa.Column("address_line", sa.Text(), nullable=True),
        sa.Column("village_city", sa.String(length=100), nullable=True),
        sa.Column("district", sa.String(length=100), nullable=True),
        sa.Column("state", sa.String(length=100), nullable=True, server_default="Gujarat"),
        sa.Column("pincode", sa.String(length=10), nullable=True),
        sa.Column("latitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("longitude", sa.Numeric(precision=9, scale=6), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["users.id"], name="fk_farms_owner_id_users", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_farms"),
    )
    op.create_index("ix_farms_owner_id", "farms", ["owner_id"])

    op.create_table(
        "user_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("refresh_token_hash", sa.Text(), nullable=False),
        sa.Column("device_name", sa.String(length=120), nullable=True),
        sa.Column("fcm_token", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_user_sessions_user_id_users", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_user_sessions"),
        sa.UniqueConstraint("refresh_token_hash", name="uq_user_sessions_refresh_token_hash"),
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"])

    op.create_table(
        "otp_verifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("identifier", sa.String(length=255), nullable=False),
        sa.Column("purpose", sa.String(length=20), nullable=False),
        sa.Column("otp_hash", sa.Text(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "purpose IN ('register', 'login', 'password_reset')",
            name="ck_otp_verifications_valid_otp_purpose",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_otp_verifications_user_id_users", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_otp_verifications"),
    )
    op.create_index("ix_otp_identifier_purpose", "otp_verifications", ["identifier", "purpose"])

    op.create_table(
        "animals",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("animal_code", sa.String(length=30), nullable=False),
        sa.Column("ear_tag_number", sa.String(length=60), nullable=True),
        sa.Column("qr_token", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("animal_type", sa.String(length=30), nullable=False),
        sa.Column("breed", sa.String(length=80), nullable=True),
        sa.Column("date_of_birth", sa.Date(), nullable=True),
        sa.Column("gender", sa.String(length=15), nullable=False, server_default="female"),
        sa.Column("weight_kg", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("purchase_date", sa.Date(), nullable=True),
        sa.Column("purchase_price", sa.Numeric(precision=12, scale=2), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("status_changed_at", sa.Date(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "animal_type IN ('cow', 'buffalo', 'goat', 'sheep', 'other')", name="ck_animals_valid_animal_type"
        ),
        sa.CheckConstraint("gender IN ('female', 'male')", name="ck_animals_valid_animal_gender"),
        sa.CheckConstraint("status IN ('active', 'sold', 'deceased')", name="ck_animals_valid_animal_status"),
        sa.CheckConstraint("weight_kg IS NULL OR weight_kg > 0", name="ck_animals_positive_weight"),
        sa.CheckConstraint(
            "purchase_price IS NULL OR purchase_price >= 0", name="ck_animals_non_negative_purchase_price"
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_animals_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_animals"),
        sa.UniqueConstraint("farm_id", "animal_code", name="uq_animals_farm_code"),
        sa.UniqueConstraint("qr_token", name="uq_animals_qr_token"),
    )
    op.create_index(
        "ix_animals_farm_type_status", "animals", ["farm_id", "animal_type", "status", "is_archived"]
    )
    op.create_index(
        "uq_animals_farm_ear_tag",
        "animals",
        ["farm_id", "ear_tag_number"],
        unique=True,
        postgresql_where=sa.text("ear_tag_number IS NOT NULL"),
    )

    op.create_table(
        "animal_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("animal_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("image_url", sa.Text(), nullable=False),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(
            ["animal_id"], ["animals.id"], name="fk_animal_images_animal_id_animals", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_animal_images_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_animal_images"),
    )
    op.create_index("ix_animal_images_animal_id", "animal_images", ["animal_id"])

    op.create_table(
        "milk_production",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("animal_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("recorded_date", sa.Date(), nullable=False),
        sa.Column("session", sa.String(length=10), nullable=False),
        sa.Column("quantity_litres", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("fat_percentage", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("snf_percentage", sa.Numeric(precision=4, scale=2), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("edited_reason", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("session IN ('morning', 'evening')", name="ck_milk_production_valid_milk_session"),
        sa.CheckConstraint("quantity_litres >= 0", name="ck_milk_production_non_negative_milk_qty"),
        sa.CheckConstraint(
            "fat_percentage IS NULL OR (fat_percentage >= 0 AND fat_percentage <= 20)",
            name="ck_milk_production_valid_fat_percentage",
        ),
        sa.CheckConstraint(
            "snf_percentage IS NULL OR (snf_percentage >= 0 AND snf_percentage <= 20)",
            name="ck_milk_production_valid_snf_percentage",
        ),
        sa.ForeignKeyConstraint(
            ["animal_id"], ["animals.id"], name="fk_milk_production_animal_id_animals", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_milk_production_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_milk_production"),
        sa.UniqueConstraint("animal_id", "recorded_date", "session", name="uq_milk_animal_date_session"),
    )
    op.create_index("ix_milk_prod_farm_date", "milk_production", ["farm_id", "recorded_date"])

    op.create_table(
        "customers",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=True),
        sa.Column("address", sa.Text(), nullable=True),
        sa.Column("customer_type", sa.String(length=30), nullable=False, server_default="household"),
        sa.Column("default_rate_per_litre", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "customer_type IN ('household', 'dairy_society', 'shop', 'hotel', 'other')",
            name="ck_customers_valid_customer_type",
        ),
        sa.CheckConstraint(
            "default_rate_per_litre IS NULL OR default_rate_per_litre >= 0",
            name="ck_customers_non_negative_default_rate",
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_customers_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_customers"),
    )
    op.create_index("ix_customers_farm_name", "customers", ["farm_id", "name"])

    op.create_table(
        "milk_sales",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sale_date", sa.Date(), nullable=False),
        sa.Column("session", sa.String(length=15), nullable=False, server_default="morning"),
        sa.Column("quantity_litres", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("rate_per_litre", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("total_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("paid_amount", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0.00"),
        sa.Column("payment_status", sa.String(length=15), nullable=False, server_default="pending"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "session IN ('morning', 'evening', 'daily')", name="ck_milk_sales_valid_sale_session"
        ),
        sa.CheckConstraint("quantity_litres > 0", name="ck_milk_sales_positive_sale_qty"),
        sa.CheckConstraint("rate_per_litre >= 0", name="ck_milk_sales_non_negative_sale_rate"),
        sa.CheckConstraint("total_amount >= 0", name="ck_milk_sales_non_negative_sale_total"),
        sa.CheckConstraint("paid_amount >= 0", name="ck_milk_sales_non_negative_paid_amount"),
        sa.CheckConstraint(
            "payment_status IN ('pending', 'partial', 'paid')", name="ck_milk_sales_valid_payment_status"
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"], ["customers.id"], name="fk_milk_sales_customer_id_customers", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_milk_sales_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_milk_sales"),
    )
    op.create_index("ix_milk_sales_farm_date", "milk_sales", ["farm_id", "sale_date"])
    op.create_index(
        "ix_milk_sales_customer_status", "milk_sales", ["farm_id", "customer_id", "payment_status"]
    )

    op.create_table(
        "payments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("milk_sale_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("payment_date", sa.Date(), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("payment_method", sa.String(length=20), nullable=False, server_default="cash"),
        sa.Column("reference_number", sa.String(length=80), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_payments_positive_payment_amount"),
        sa.CheckConstraint(
            "payment_method IN ('cash', 'upi', 'bank_transfer', 'other')",
            name="ck_payments_valid_payment_method",
        ),
        sa.ForeignKeyConstraint(
            ["customer_id"], ["customers.id"], name="fk_payments_customer_id_customers", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_payments_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["milk_sale_id"],
            ["milk_sales.id"],
            name="fk_payments_milk_sale_id_milk_sales",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_payments"),
    )
    op.create_index("ix_payments_farm_date", "payments", ["farm_id", "payment_date"])
    op.create_index("ix_payments_milk_sale_id", "payments", ["milk_sale_id"])

    op.create_table(
        "feed_expenses",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("animal_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column("feed_category", sa.String(length=30), nullable=False),
        sa.Column("item_name", sa.String(length=120), nullable=False),
        sa.Column("quantity_kg", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("unit_price", sa.Numeric(precision=10, scale=2), nullable=True),
        sa.Column("total_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("supplier_name", sa.String(length=120), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "feed_category IN ('cattle_feed', 'green_fodder', 'dry_fodder', 'mineral_mix', 'other_feed')",
            name="ck_feed_expenses_valid_feed_category",
        ),
        sa.CheckConstraint(
            "quantity_kg IS NULL OR quantity_kg >= 0", name="ck_feed_expenses_non_negative_feed_qty"
        ),
        sa.CheckConstraint(
            "unit_price IS NULL OR unit_price >= 0", name="ck_feed_expenses_non_negative_feed_unit_price"
        ),
        sa.CheckConstraint("total_cost >= 0", name="ck_feed_expenses_non_negative_feed_total"),
        sa.ForeignKeyConstraint(
            ["animal_id"], ["animals.id"], name="fk_feed_expenses_animal_id_animals", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_feed_expenses_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_feed_expenses"),
    )
    op.create_index("ix_feed_exp_farm_date", "feed_expenses", ["farm_id", "expense_date"])
    op.create_index("ix_feed_exp_category", "feed_expenses", ["farm_id", "feed_category"])

    op.create_table(
        "other_expenses",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("animal_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("expense_date", sa.Date(), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("source_type", sa.String(length=30), nullable=False, server_default="manual"),
        sa.Column("source_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "category IN ('medicines', 'veterinary_fees', 'labour', 'electricity', 'equipment', 'transportation', 'other')",
            name="ck_other_expenses_valid_other_expense_category",
        ),
        sa.CheckConstraint(
            "source_type IN ('manual', 'health_record', 'vaccination', 'breeding')",
            name="ck_other_expenses_valid_expense_source_type",
        ),
        sa.CheckConstraint("amount >= 0", name="ck_other_expenses_non_negative_other_expense_amount"),
        sa.ForeignKeyConstraint(
            ["animal_id"], ["animals.id"], name="fk_other_expenses_animal_id_animals", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_other_expenses_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_other_expenses"),
    )
    op.create_index("ix_other_exp_farm_date", "other_expenses", ["farm_id", "expense_date"])
    op.create_index(
        "uq_other_exp_source",
        "other_expenses",
        ["source_type", "source_id"],
        unique=True,
        postgresql_where=sa.text("source_id IS NOT NULL"),
    )

    op.create_table(
        "vaccinations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("animal_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("vaccine_name", sa.String(length=120), nullable=False),
        sa.Column("vaccination_date", sa.Date(), nullable=False),
        sa.Column("next_due_date", sa.Date(), nullable=True),
        sa.Column("dose_number", sa.Integer(), nullable=True),
        sa.Column("administered_by", sa.String(length=120), nullable=True),
        sa.Column("cost", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0.00"),
        sa.Column("expense_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "dose_number IS NULL OR dose_number > 0", name="ck_vaccinations_positive_dose_number"
        ),
        sa.CheckConstraint("cost >= 0", name="ck_vaccinations_non_negative_vax_cost"),
        sa.ForeignKeyConstraint(
            ["animal_id"], ["animals.id"], name="fk_vaccinations_animal_id_animals", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["expense_id"],
            ["other_expenses.id"],
            name="fk_vaccinations_expense_id_other_expenses",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_vaccinations_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_vaccinations"),
    )
    op.create_index("ix_vaccinations_due", "vaccinations", ["farm_id", "next_due_date"])
    op.create_index("ix_vaccinations_animal", "vaccinations", ["animal_id", "vaccination_date"])

    op.create_table(
        "health_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("animal_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("record_date", sa.Date(), nullable=False),
        sa.Column("disease_or_condition", sa.String(length=150), nullable=False),
        sa.Column("symptoms", sa.Text(), nullable=True),
        sa.Column("veterinarian_name", sa.String(length=120), nullable=True),
        sa.Column("consultation_notes", sa.Text(), nullable=True),
        sa.Column("treatment_details", sa.Text(), nullable=True),
        sa.Column("medicine_details", sa.Text(), nullable=True),
        sa.Column("follow_up_date", sa.Date(), nullable=True),
        sa.Column("medical_cost", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0.00"),
        sa.Column("expense_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("recovery_status", sa.String(length=20), nullable=False, server_default="ongoing"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("medical_cost >= 0", name="ck_health_records_non_negative_medical_cost"),
        sa.CheckConstraint(
            "recovery_status IN ('ongoing', 'recovered', 'chronic')",
            name="ck_health_records_valid_recovery_status",
        ),
        sa.ForeignKeyConstraint(
            ["animal_id"], ["animals.id"], name="fk_health_records_animal_id_animals", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["expense_id"],
            ["other_expenses.id"],
            name="fk_health_records_expense_id_other_expenses",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_health_records_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_health_records"),
    )
    op.create_index("ix_health_animal_date", "health_records", ["animal_id", "record_date"])
    op.create_index("ix_health_followup", "health_records", ["farm_id", "follow_up_date"])

    op.create_table(
        "breeding_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("animal_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("breeding_date", sa.Date(), nullable=False),
        sa.Column("method", sa.String(length=30), nullable=False),
        sa.Column("sire_details", sa.String(length=150), nullable=True),
        sa.Column("technician_or_vet", sa.String(length=120), nullable=True),
        sa.Column("cost", sa.Numeric(precision=12, scale=2), nullable=False, server_default="0.00"),
        sa.Column("outcome", sa.String(length=25), nullable=False, server_default="pending"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "method IN ('artificial_insemination', 'natural')",
            name="ck_breeding_records_valid_breeding_method",
        ),
        sa.CheckConstraint(
            "outcome IN ('pending', 'conceived', 'failed')", name="ck_breeding_records_valid_breeding_outcome"
        ),
        sa.CheckConstraint("cost >= 0", name="ck_breeding_records_non_negative_breeding_cost"),
        sa.ForeignKeyConstraint(
            ["animal_id"], ["animals.id"], name="fk_breeding_records_animal_id_animals", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_breeding_records_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_breeding_records"),
    )
    op.create_index("ix_breeding_animal_date", "breeding_records", ["animal_id", "breeding_date"])

    op.create_table(
        "pregnancies",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("animal_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("breeding_record_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("estimated_calving_date", sa.Date(), nullable=True),
        sa.Column("is_vet_confirmed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("confirmation_date", sa.Date(), nullable=True),
        sa.Column("confirmed_by_vet", sa.String(length=120), nullable=True),
        sa.Column("confirmed_calving_date", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=25), nullable=False, server_default="suspected"),
        sa.Column("actual_calving_date", sa.Date(), nullable=True),
        sa.Column("calf_gender", sa.String(length=15), nullable=True),
        sa.Column("calf_animal_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("calf_notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('suspected', 'confirmed', 'calved', 'aborted', 'false_alarm')",
            name="ck_pregnancies_valid_pregnancy_status",
        ),
        sa.CheckConstraint(
            "calf_gender IS NULL OR calf_gender IN ('female', 'male', 'twins', 'unknown')",
            name="ck_pregnancies_valid_calf_gender",
        ),
        sa.ForeignKeyConstraint(
            ["animal_id"], ["animals.id"], name="fk_pregnancies_animal_id_animals", ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["breeding_record_id"],
            ["breeding_records.id"],
            name="fk_pregnancies_breeding_record_id_breeding_records",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["calf_animal_id"],
            ["animals.id"],
            name="fk_pregnancies_calf_animal_id_animals",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_pregnancies_farm_id_farms", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_pregnancies"),
    )
    op.create_index("ix_pregnancies_farm_status", "pregnancies", ["farm_id", "status"])
    op.create_index(
        "ix_pregnancies_calving",
        "pregnancies",
        ["farm_id", "estimated_calving_date", "confirmed_calving_date"],
    )

    op.create_table(
        "notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("farm_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("animal_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("category", sa.String(length=30), nullable=False),
        sa.Column("notification_key", sa.String(length=150), nullable=True),
        sa.Column("template_key", sa.String(length=100), nullable=False),
        sa.Column(
            "template_params",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("channel", sa.String(length=20), nullable=False, server_default="in_app"),
        sa.Column("is_read", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "category IN ('vaccination', 'pregnancy', 'calving', 'health_followup', 'payment_due', 'system')",
            name="ck_notifications_valid_notification_category",
        ),
        sa.CheckConstraint(
            "channel IN ('in_app', 'push', 'both')", name="ck_notifications_valid_notification_channel"
        ),
        sa.ForeignKeyConstraint(
            ["animal_id"], ["animals.id"], name="fk_notifications_animal_id_animals", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["farm_id"], ["farms.id"], name="fk_notifications_farm_id_farms", ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_notifications_user_id_users", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_notifications"),
    )
    op.create_index("ix_notifications_user_unread", "notifications", ["user_id", "is_read", "created_at"])
    op.create_index(
        "uq_notifications_user_key",
        "notifications",
        ["user_id", "notification_key"],
        unique=True,
        postgresql_where=sa.text("notification_key IS NOT NULL"),
    )

    op.create_table(
        "subscriptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("plan_code", sa.String(length=20), nullable=False, server_default="free"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("max_animals", sa.Integer(), nullable=False, server_default="15"),
        sa.Column("max_farms", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("starts_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("gateway_provider", sa.String(length=30), nullable=True),
        sa.Column("gateway_subscription_id", sa.String(length=120), nullable=True),
        sa.Column("amount_paid", sa.Numeric(precision=10, scale=2), nullable=False, server_default="0.00"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "plan_code IN ('free', 'premium_monthly', 'premium_yearly')",
            name="ck_subscriptions_valid_plan_code",
        ),
        sa.CheckConstraint(
            "status IN ('active', 'expired', 'cancelled', 'pending')",
            name="ck_subscriptions_valid_subscription_status",
        ),
        sa.CheckConstraint("max_animals > 0", name="ck_subscriptions_positive_max_animals"),
        sa.CheckConstraint("max_farms > 0", name="ck_subscriptions_positive_max_farms"),
        sa.CheckConstraint("amount_paid >= 0", name="ck_subscriptions_non_negative_subscription_amount"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name="fk_subscriptions_user_id_users", ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_subscriptions"),
    )
    op.create_index("ix_subscriptions_user_status", "subscriptions", ["user_id", "status"])

    op.create_table(
        "advertisements",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("advertiser_name", sa.String(length=150), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("title_gu", sa.String(length=160), nullable=False),
        sa.Column("title_hi", sa.String(length=160), nullable=False),
        sa.Column("title_en", sa.String(length=160), nullable=False),
        sa.Column("body_gu", sa.Text(), nullable=True),
        sa.Column("body_hi", sa.Text(), nullable=True),
        sa.Column("body_en", sa.Text(), nullable=True),
        sa.Column("image_url", sa.Text(), nullable=True),
        sa.Column("target_url", sa.Text(), nullable=True),
        sa.Column("placement", sa.String(length=30), nullable=False, server_default="dashboard_banner"),
        sa.Column(
            "target_states",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("impressions_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("clicks_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "category IN ('cattle_feed', 'veterinary_products', 'dairy_equipment', 'animal_care')",
            name="ck_advertisements_valid_ad_category",
        ),
        sa.CheckConstraint("impressions_count >= 0", name="ck_advertisements_non_negative_impressions"),
        sa.CheckConstraint("clicks_count >= 0", name="ck_advertisements_non_negative_clicks"),
        sa.PrimaryKeyConstraint("id", name="pk_advertisements"),
    )
    op.create_index(
        "ix_ads_active_window", "advertisements", ["is_active", "placement", "starts_at", "ends_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_ads_active_window", table_name="advertisements")
    op.drop_table("advertisements")
    op.drop_index("ix_subscriptions_user_status", table_name="subscriptions")
    op.drop_table("subscriptions")
    op.drop_index("uq_notifications_user_key", table_name="notifications")
    op.drop_index("ix_notifications_user_unread", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("ix_pregnancies_calving", table_name="pregnancies")
    op.drop_index("ix_pregnancies_farm_status", table_name="pregnancies")
    op.drop_table("pregnancies")
    op.drop_index("ix_breeding_animal_date", table_name="breeding_records")
    op.drop_table("breeding_records")
    op.drop_index("ix_health_followup", table_name="health_records")
    op.drop_index("ix_health_animal_date", table_name="health_records")
    op.drop_table("health_records")
    op.drop_index("ix_vaccinations_animal", table_name="vaccinations")
    op.drop_index("ix_vaccinations_due", table_name="vaccinations")
    op.drop_table("vaccinations")
    op.drop_index("uq_other_exp_source", table_name="other_expenses")
    op.drop_index("ix_other_exp_farm_date", table_name="other_expenses")
    op.drop_table("other_expenses")
    op.drop_index("ix_feed_exp_category", table_name="feed_expenses")
    op.drop_index("ix_feed_exp_farm_date", table_name="feed_expenses")
    op.drop_table("feed_expenses")
    op.drop_index("ix_payments_milk_sale_id", table_name="payments")
    op.drop_index("ix_payments_farm_date", table_name="payments")
    op.drop_table("payments")
    op.drop_index("ix_milk_sales_customer_status", table_name="milk_sales")
    op.drop_index("ix_milk_sales_farm_date", table_name="milk_sales")
    op.drop_table("milk_sales")
    op.drop_index("ix_customers_farm_name", table_name="customers")
    op.drop_table("customers")
    op.drop_index("ix_milk_prod_farm_date", table_name="milk_production")
    op.drop_table("milk_production")
    op.drop_index("ix_animal_images_animal_id", table_name="animal_images")
    op.drop_table("animal_images")
    op.drop_index("uq_animals_farm_ear_tag", table_name="animals")
    op.drop_index("ix_animals_farm_type_status", table_name="animals")
    op.drop_table("animals")
    op.drop_index("ix_otp_identifier_purpose", table_name="otp_verifications")
    op.drop_table("otp_verifications")
    op.drop_index("ix_user_sessions_user_id", table_name="user_sessions")
    op.drop_table("user_sessions")
    op.drop_index("ix_farms_owner_id", table_name="farms")
    op.drop_table("farms")
    op.drop_table("users")
