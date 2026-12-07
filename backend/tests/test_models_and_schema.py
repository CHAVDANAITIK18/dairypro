from pathlib import Path

from alembic.config import Config

import app.models  # noqa: F401
from alembic import command
from app.core.database import Base

EXPECTED_CORE_TABLES = {
    "users",
    "farms",
    "animals",
    "animal_images",
    "milk_production",
    "customers",
    "milk_sales",
    "payments",
    "vaccinations",
    "health_records",
    "pregnancies",
    "breeding_records",
    "feed_expenses",
    "other_expenses",
    "notifications",
    "subscriptions",
    "advertisements",
}

FARM_SCOPED_TABLES = {
    "animals",
    "animal_images",
    "milk_production",
    "customers",
    "milk_sales",
    "payments",
    "vaccinations",
    "health_records",
    "pregnancies",
    "breeding_records",
    "feed_expenses",
    "other_expenses",
}


def test_all_expected_tables_are_registered() -> None:
    registered = set(Base.metadata.tables.keys())
    assert EXPECTED_CORE_TABLES.issubset(registered)
    assert {"user_sessions", "otp_verifications"}.issubset(registered)
    assert len(registered) == 19


def test_all_farm_scoped_tables_have_farm_id_fk() -> None:
    for table_name in FARM_SCOPED_TABLES:
        table = Base.metadata.tables[table_name]
        assert "farm_id" in table.c, f"{table_name} missing farm_id column"
        fk_targets = {fk.column.table.name for fk in table.c["farm_id"].foreign_keys}
        assert "farms" in fk_targets, f"{table_name}.farm_id must reference farms"


def test_critical_constraints_and_indexes_exist() -> None:
    animals = Base.metadata.tables["animals"]
    assert "qr_token" in animals.c
    animal_indexes = {idx.name for idx in animals.indexes}
    assert "uq_animals_farm_ear_tag" in animal_indexes

    milk = Base.metadata.tables["milk_production"]
    milk_uniques = {c.name for c in milk.constraints if hasattr(c, "columns")}
    assert "uq_milk_animal_date_session" in milk_uniques

    other_exp = Base.metadata.tables["other_expenses"]
    other_exp_indexes = {idx.name for idx in other_exp.indexes}
    assert "uq_other_exp_source" in other_exp_indexes


def test_alembic_offline_upgrade_sql_generates_cleanly() -> None:
    backend_dir = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    # Offline mode verifies migration DDL generation against PostgreSQL dialect
    command.upgrade(cfg, "head", sql=True)
