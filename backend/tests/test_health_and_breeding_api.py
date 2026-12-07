from collections.abc import Generator
from datetime import date, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app
from app.models.finance import OtherExpense
from app.services.health_breeding_service import calculate_estimated_calving_date


def test_species_gestation_date_calculation() -> None:
    d = date(2026, 1, 1)
    assert calculate_estimated_calving_date(d, "cow") == d + timedelta(days=283)
    assert calculate_estimated_calving_date(d, "buffalo") == d + timedelta(days=310)
    assert calculate_estimated_calving_date(d, "goat") == d + timedelta(days=150)


@pytest.fixture()
def pg_client() -> Generator[tuple[TestClient, sessionmaker[Session]]]:
    engine = create_engine(settings.test_database_url, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError:
        engine.dispose()
        pytest.skip("PostgreSQL test database is not reachable")

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    def override_get_db() -> Generator[Session]:
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client, factory
    app.dependency_overrides.clear()


def test_breeding_pregnancy_calving_and_health_expense_linkage(
    pg_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, factory = pg_client

    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Haribhai",
            "mobile_number": "9825012345",
            "password": "StrongPassword123",
            "farm_name": "Kamdhenu Farm",
        },
    )
    assert reg.status_code == 201
    headers = {
        "Authorization": f"Bearer {reg.json()['access_token']}",
        "X-Farm-Id": reg.json()["farms"][0]["id"],
    }

    cow = client.post(
        "/api/v1/animals",
        headers=headers,
        json={"name": "Nandi", "animal_type": "cow", "breed": "Gir"},
    )
    assert cow.status_code == 201
    cow_id = cow.json()["id"]

    # 1. Breeding auto-creates suspected pregnancy with estimated date
    breeding = client.post(
        "/api/v1/breeding-records",
        headers=headers,
        json={
            "animal_id": cow_id,
            "breeding_date": "2026-03-01",
            "method": "artificial_insemination",
            "sire_details": "Gir Bull #44",
            "cost": 500,
            "create_suspected_pregnancy": True,
        },
    )
    assert breeding.status_code == 201

    pregs = client.get("/api/v1/pregnancies", headers=headers)
    assert pregs.status_code == 200
    assert len(pregs.json()) == 1
    preg = pregs.json()[0]
    assert preg["is_vet_confirmed"] is False
    assert preg["date_source"] == "estimated"
    assert preg["estimated_calving_date"] == "2026-12-09"

    # 2. Vet confirms pregnancy with distinct confirmed date
    confirmed = client.patch(
        f"/api/v1/pregnancies/{preg['id']}/confirm",
        headers=headers,
        json={
            "confirmation_date": "2026-05-01",
            "confirmed_by_vet": "Dr. Mehta",
            "confirmed_calving_date": "2026-12-12",
        },
    )
    assert confirmed.status_code == 200
    assert confirmed.json()["is_vet_confirmed"] is True
    assert confirmed.json()["date_source"] == "vet_confirmed"
    assert confirmed.json()["effective_calving_date"] == "2026-12-12"

    # 3. Calving creates linked calf profile
    calved = client.patch(
        f"/api/v1/pregnancies/{preg['id']}/calving",
        headers=headers,
        json={
            "actual_calving_date": "2026-12-11",
            "calf_gender": "female",
            "create_calf_profile": True,
            "calf_name": "Nandi Junior",
        },
    )
    assert calved.status_code == 200
    assert calved.json()["status"] == "calved"
    assert calved.json()["calf_animal_id"] is not None

    # 4. Vaccination & Health cost sync 1:1 to OtherExpense without duplication
    vax = client.post(
        "/api/v1/vaccinations",
        headers=headers,
        json={
            "animal_id": cow_id,
            "vaccine_name": "FMD",
            "vaccination_date": "2026-12-01",
            "next_due_date": (date.today() + timedelta(days=5)).isoformat(),
            "cost": 350,
        },
    )
    assert vax.status_code == 201
    vax_id = vax.json()["id"]

    # Update vaccine cost and verify only 1 linked expense exists
    vax_upd = client.patch(
        f"/api/v1/vaccinations/{vax_id}",
        headers=headers,
        json={"cost": 400},
    )
    assert vax_upd.status_code == 200

    health = client.post(
        "/api/v1/health-records",
        headers=headers,
        json={
            "animal_id": cow_id,
            "record_date": "2026-12-05",
            "disease_or_condition": "Mild Fever",
            "symptoms": "Reduced appetite",
            "veterinarian_name": "Dr. Mehta",
            "medical_cost": 750,
        },
    )
    assert health.status_code == 201

    with factory() as db:
        expenses = db.scalars(select(OtherExpense)).all()
        assert len(expenses) == 3  # 1 breeding + 1 updated vaccination + 1 health
        total_linked = sum((e.amount for e in expenses), Decimal("0.00"))
        assert total_linked == Decimal("1650.00")
