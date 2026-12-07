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
from app.services.finance_service import compute_net_profit


def test_net_profit_calculation() -> None:
    assert compute_net_profit(Decimal("1200.00"), Decimal("650.00")) == Decimal("550.00")
    assert compute_net_profit(Decimal("500.00"), Decimal("800.00")) == Decimal("-300.00")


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


def test_expenses_profit_and_anti_double_counting(pg_client: TestClient) -> None:
    reg = pg_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bharwad Dairy",
            "mobile_number": "9909011122",
            "password": "StrongPassword123",
            "farm_name": "Saurashtra Dairy",
        },
    )
    assert reg.status_code == 201
    headers = {
        "Authorization": f"Bearer {reg.json()['access_token']}",
        "X-Farm-Id": reg.json()["farms"][0]["id"],
    }

    animal = pg_client.post(
        "/api/v1/animals",
        headers=headers,
        json={"name": "Radha", "animal_type": "cow", "breed": "Gir"},
    )
    animal_id = animal.json()["id"]
    today = date.today().isoformat()

    # 1. Milk production: 20L
    pg_client.post(
        "/api/v1/milk-production",
        headers=headers,
        json={
            "animal_id": animal_id,
            "recorded_date": today,
            "session": "morning",
            "quantity_litres": 20,
        },
    )

    # 2. Milk sale: 20L * 60 = 1200 INR, with 700 INR cash payment
    cust = pg_client.post("/api/v1/customers", headers=headers, json={"name": "Dairy Mandli"})
    cust_id = cust.json()["id"]
    sale = pg_client.post(
        "/api/v1/milk-sales",
        headers=headers,
        json={
            "customer_id": cust_id,
            "sale_date": today,
            "quantity_litres": 20,
            "rate_per_litre": 60,
        },
    )
    pg_client.post(
        "/api/v1/payments",
        headers=headers,
        json={
            "customer_id": cust_id,
            "milk_sale_id": sale.json()["id"],
            "payment_date": today,
            "amount": 700,
            "payment_method": "cash",
        },
    )

    # 3. Feed (300) + Manual Other (200) + Linked Health (150) = 650 total expenses
    feed = pg_client.post(
        "/api/v1/expenses/feed",
        headers=headers,
        json={
            "animal_id": animal_id,
            "expense_date": today,
            "feed_category": "cattle_feed",
            "item_name": "Dana Bag",
            "quantity_kg": 15,
            "unit_price": 20,
        },
    )
    assert feed.status_code == 201
    assert Decimal(feed.json()["total_cost"]) == Decimal("300.00")

    other = pg_client.post(
        "/api/v1/expenses/other",
        headers=headers,
        json={
            "expense_date": today,
            "category": "labour",
            "title": "Helper Wages",
            "amount": 200,
        },
    )
    assert other.status_code == 201

    health = pg_client.post(
        "/api/v1/health-records",
        headers=headers,
        json={
            "animal_id": animal_id,
            "record_date": today,
            "disease_or_condition": "Checkup",
            "medical_cost": 150,
        },
    )
    assert health.status_code == 201
    linked_expense_id = health.json()["expense_id"]

    # Linked expense cannot be deleted directly from /expenses/other
    blocked_del = pg_client.delete(f"/api/v1/expenses/other/{linked_expense_id}", headers=headers)
    assert blocked_del.status_code == 400

    # 4. Dashboard KPI verification (zero double-counting)
    dash = pg_client.get("/api/v1/analytics/dashboard", headers=headers)
    assert dash.status_code == 200
    k = dash.json()
    assert Decimal(k["total_milk_litres"]) == Decimal("20.00")
    assert Decimal(k["total_billed_income"]) == Decimal("1200.00")
    assert Decimal(k["total_cash_collected"]) == Decimal("700.00")
    assert Decimal(k["outstanding_receivables"]) == Decimal("500.00")
    assert Decimal(k["total_feed_expenses"]) == Decimal("300.00")
    assert Decimal(k["total_other_expenses"]) == Decimal("350.00")
    assert Decimal(k["total_expenses"]) == Decimal("650.00")
    assert Decimal(k["net_profit"]) == Decimal("550.00")
    assert Decimal(k["net_cash_flow"]) == Decimal("50.00")

    # 5. Expense Summary & Animal Performance
    summary = pg_client.get("/api/v1/expenses/summary", headers=headers)
    assert summary.status_code == 200
    assert Decimal(summary.json()["total_expenses"]) == Decimal("650.00")
    assert len(summary.json()["by_category"]) == 3

    perf = pg_client.get("/api/v1/analytics/animal-performance", headers=headers)
    assert perf.status_code == 200
    assert len(perf.json()) == 1
    assert Decimal(perf.json()[0]["allocated_expenses"]) == Decimal("450.00")
    assert Decimal(perf.json()[0]["cost_per_litre"]) == Decimal("22.50")

    pnl = pg_client.get("/api/v1/analytics/profit-loss", headers=headers)
    assert pnl.status_code == 200
    assert len(pnl.json()) == 1
    assert Decimal(pnl.json()[0]["net_profit"]) == Decimal("550.00")
