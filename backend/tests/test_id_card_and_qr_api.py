from collections.abc import Generator
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app
from app.services.id_card_service import generate_qr_svg


def test_qr_svg_generation() -> None:
    svg = generate_qr_svg("https://dairypro.local/card/test-token")
    assert "<svg" in svg
    assert "<path" in svg


@pytest.fixture()
def pg_client() -> Generator[TestClient]:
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
        yield client
    app.dependency_overrides.clear()


def test_digital_id_card_qr_privacy_history_print_and_rotation(pg_client: TestClient) -> None:
    # 1. Register Farmer A & create animal with purchase price, milk, vax & health history
    reg_a = pg_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Kanjibhai",
            "mobile_number": "9876500001",
            "email": "kanji@example.com",
            "password": "StrongPassword123",
            "farm_name": "Gir Heritage Farm",
        },
    )
    assert reg_a.status_code == 201
    headers_a = {
        "Authorization": f"Bearer {reg_a.json()['access_token']}",
        "X-Farm-Id": reg_a.json()["farms"][0]["id"],
    }

    animal = pg_client.post(
        "/api/v1/animals",
        headers=headers_a,
        json={
            "name": "Lakshmi",
            "animal_type": "cow",
            "breed": "Gir",
            "ear_tag_number": "GJ-9001",
            "purchase_price": 85000,
        },
    )
    assert animal.status_code == 201
    animal_id = animal.json()["id"]
    qr_token = animal.json()["qr_token"]
    today = date.today().isoformat()

    pg_client.post(
        "/api/v1/milk-production",
        headers=headers_a,
        json={
            "animal_id": animal_id,
            "recorded_date": today,
            "session": "morning",
            "quantity_litres": 12.5,
        },
    )
    pg_client.post(
        "/api/v1/vaccinations",
        headers=headers_a,
        json={
            "animal_id": animal_id,
            "vaccine_name": "HS+BQ",
            "vaccination_date": today,
            "cost": 200,
        },
    )

    # 2. Unauthenticated QR scan MUST redact private PII & financials
    public_scan = pg_client.get(f"/api/v1/id-card/{qr_token}")
    assert public_scan.status_code == 200
    pub = public_scan.json()
    assert pub["access_level"] == "public"
    assert pub["name"] == "Lakshmi"
    assert pub["owner_mobile"] is None
    assert pub["owner_email"] is None
    assert pub["purchase_price"] is None
    assert pub["history"] == []
    assert Decimal(pub["milk_summary"]["total_litres"]) == Decimal("12.50")
    assert pub["health_summary"]["total_vaccinations"] == 1
    assert "<svg" in pub["qr_svg"]

    # 3. Different Farmer B scanning Farmer A's QR also gets ONLY redacted public view
    reg_b = pg_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Stranger Farmer",
            "mobile_number": "9876500002",
            "password": "StrongPassword123",
        },
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}
    stranger_scan = pg_client.get(f"/api/v1/id-card/{qr_token}", headers=headers_b)
    assert stranger_scan.status_code == 200
    assert stranger_scan.json()["access_level"] == "public"
    assert stranger_scan.json()["owner_mobile"] is None

    # 4. Authorized Owner scan gets full profile + complete history
    owner_scan = pg_client.get(f"/api/v1/id-card/{qr_token}", headers=headers_a)
    assert owner_scan.status_code == 200
    own = owner_scan.json()
    assert own["access_level"] == "owner"
    assert own["owner_mobile"] == "+919876500001"
    assert Decimal(own["purchase_price"]) == Decimal("85000.00")
    assert len(own["history"]) == 2  # 1 milk + 1 vaccination

    # 5. Printable HTML card renders cleanly in Gujarati
    printed = pg_client.get(
        f"/api/v1/animals/{animal_id}/id-card/print",
        headers={**headers_a, "Accept-Language": "gu"},
    )
    assert printed.status_code == 200
    assert "ડેરીપ્રો" in printed.text
    assert "Lakshmi" in printed.text

    # 6. Rotate QR token -> old token returns 404, new token works
    rotated = pg_client.post(f"/api/v1/animals/{animal_id}/id-card/rotate-qr", headers=headers_a)
    assert rotated.status_code == 200
    new_token = rotated.json()["qr_token"]
    assert new_token != qr_token
    assert pg_client.get(f"/api/v1/id-card/{qr_token}").status_code == 404
    assert pg_client.get(f"/api/v1/id-card/{new_token}").status_code == 200
