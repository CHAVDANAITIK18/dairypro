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
from app.services.sales_service import compute_sale_total, resolve_payment_status


def test_milk_sale_math_and_payment_status_helpers() -> None:
    assert compute_sale_total(Decimal("12.50"), Decimal("62.50")) == Decimal("781.25")
    assert compute_sale_total(Decimal("3.33"), Decimal("55.55")) == Decimal("184.98")
    assert resolve_payment_status(Decimal("500.00"), Decimal("0.00")) == "pending"
    assert resolve_payment_status(Decimal("500.00"), Decimal("200.00")) == "partial"
    assert resolve_payment_status(Decimal("500.00"), Decimal("500.00")) == "paid"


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


def test_milk_production_sales_payments_and_isolation(pg_client: TestClient) -> None:
    reg_a = pg_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Patel Farm",
            "mobile_number": "9898011223",
            "password": "StrongPassword123",
            "farm_name": "Patel Dairy",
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
        json={"name": "Kaveri", "animal_type": "buffalo", "breed": "Murrah"},
    )
    assert animal.status_code == 201
    animal_id = animal.json()["id"]

    today = date.today().isoformat()
    morning = pg_client.post(
        "/api/v1/milk-production",
        headers=headers_a,
        json={
            "animal_id": animal_id,
            "recorded_date": today,
            "session": "morning",
            "quantity_litres": 8.5,
            "fat_percentage": 6.8,
        },
    )
    assert morning.status_code == 201
    morning_id = morning.json()["id"]

    # Duplicate morning session must return 409
    dup = pg_client.post(
        "/api/v1/milk-production",
        headers=headers_a,
        json={
            "animal_id": animal_id,
            "recorded_date": today,
            "session": "morning",
            "quantity_litres": 9.0,
        },
    )
    assert dup.status_code == 409

    # Edit incorrect entry with audit reason
    edited = pg_client.patch(
        f"/api/v1/milk-production/{morning_id}",
        headers=headers_a,
        json={"quantity_litres": 9.0, "edited_reason": "Scale calibration correction"},
    )
    assert edited.status_code == 200
    assert Decimal(edited.json()["quantity_litres"]) == Decimal("9.00")

    evening = pg_client.post(
        "/api/v1/milk-production",
        headers=headers_a,
        json={
            "animal_id": animal_id,
            "recorded_date": today,
            "session": "evening",
            "quantity_litres": 7.5,
        },
    )
    assert evening.status_code == 201

    milk_rep = pg_client.get("/api/v1/milk-production/reports", headers=headers_a)
    assert milk_rep.status_code == 200
    assert Decimal(milk_rep.json()["total_litres"]) == Decimal("16.50")

    # Customers, Sales & Payments
    cust = pg_client.post(
        "/api/v1/customers",
        headers=headers_a,
        json={"name": "Rameshbhai", "customer_type": "household", "default_rate_per_litre": 60},
    )
    assert cust.status_code == 201
    cust_id = cust.json()["id"]

    sale1 = pg_client.post(
        "/api/v1/milk-sales",
        headers=headers_a,
        json={
            "customer_id": cust_id,
            "sale_date": today,
            "session": "morning",
            "quantity_litres": 10.0,
            "rate_per_litre": 60.0,
        },
    )
    assert sale1.status_code == 201
    sale1_id = sale1.json()["id"]
    assert Decimal(sale1.json()["total_amount"]) == Decimal("600.00")
    assert sale1.json()["payment_status"] == "pending"

    # Partial payment
    pay1 = pg_client.post(
        "/api/v1/payments",
        headers=headers_a,
        json={
            "customer_id": cust_id,
            "milk_sale_id": sale1_id,
            "payment_date": today,
            "amount": 250.0,
            "payment_method": "upi",
        },
    )
    assert pay1.status_code == 201

    # Overpayment above remaining 350 must fail
    overpay = pg_client.post(
        "/api/v1/payments",
        headers=headers_a,
        json={
            "customer_id": cust_id,
            "milk_sale_id": sale1_id,
            "payment_date": today,
            "amount": 400.0,
        },
    )
    assert overpay.status_code == 400

    # Settle remaining 350
    pay2 = pg_client.post(
        "/api/v1/payments",
        headers=headers_a,
        json={
            "customer_id": cust_id,
            "milk_sale_id": sale1_id,
            "payment_date": today,
            "amount": 350.0,
        },
    )
    assert pay2.status_code == 201

    sales_list = pg_client.get("/api/v1/milk-sales", headers=headers_a)
    assert sales_list.json()[0]["payment_status"] == "paid"

    sales_rep = pg_client.get("/api/v1/milk-sales/reports", headers=headers_a)
    assert sales_rep.status_code == 200
    assert Decimal(sales_rep.json()["total_billed"]) == Decimal("600.00")
    assert Decimal(sales_rep.json()["total_collected"]) == Decimal("600.00")
    assert Decimal(sales_rep.json()["total_outstanding"]) == Decimal("0.00")

    # Cross-farm isolation check
    reg_b = pg_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Other Farmer",
            "email": "other@example.com",
            "password": "StrongPassword123",
        },
    )
    headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}
    cross_milk = pg_client.post(
        "/api/v1/milk-production",
        headers=headers_b,
        json={
            "animal_id": animal_id,
            "recorded_date": today,
            "session": "morning",
            "quantity_litres": 5.0,
        },
    )
    assert cross_milk.status_code == 404
