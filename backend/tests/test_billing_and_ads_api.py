from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app
from app.models.auth import User
from app.models.platform import Subscription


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


def test_freemium_limits_csv_export_checkout_stub_and_ads_rbac(
    pg_client: tuple[TestClient, sessionmaker[Session]],
) -> None:
    client, factory = pg_client

    # 1. Public plan catalog
    plans = client.get("/api/v1/subscriptions/plans")
    assert plans.status_code == 200
    assert len(plans.json()) == 3

    # 2. Register farmer -> starts on Free plan (max_farms=1, max_animals=15)
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Kishan Farmer",
            "mobile_number": "9876599999",
            "password": "StrongPassword123",
            "preferred_language": "gu",
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["user"]["id"]
    headers = {
        "Authorization": f"Bearer {reg.json()['access_token']}",
        "X-Farm-Id": reg.json()["farms"][0]["id"],
    }

    me = client.get("/api/v1/subscriptions/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["plan_code"] == "free"
    assert me.json()["max_farms"] == 1
    assert me.json()["can_export_data"] is False

    # Free user blocked from creating 2nd farm (max_farms=1)
    second_farm = client.post("/api/v1/farms", headers=headers, json={"name": "Second Farm"})
    assert second_farm.status_code == 403

    # Free user blocked from CSV export
    blocked_export = client.get("/api/v1/analytics/export", headers=headers)
    assert blocked_export.status_code == 403

    # Checkout returns honest 501 without payment credentials
    checkout = client.post(
        "/api/v1/subscriptions/checkout",
        headers=headers,
        json={"plan_code": "premium_monthly"},
    )
    assert checkout.status_code == 501

    # Regular farmer blocked from creating ads (admin only)
    now = datetime.now(UTC)
    ad_payload = {
        "advertiser_name": "Amul Cattle Feed",
        "category": "cattle_feed",
        "title_gu": "પૌષ્ટિક પશુ દાણ",
        "title_hi": "पौष्टिक पशु आहार",
        "title_en": "Nutritious Cattle Feed",
        "starts_at": (now - timedelta(days=1)).isoformat(),
        "ends_at": (now + timedelta(days=30)).isoformat(),
    }
    farmer_ad = client.post("/api/v1/ads", headers=headers, json=ad_payload)
    assert farmer_ad.status_code == 403

    # 3. Promote user to admin & upgrade subscription in DB for premium CSV & ad verification
    with factory() as db:
        u = db.get(User, user_id)
        assert u is not None
        u.role = "admin"
        sub = db.scalars(select(Subscription).where(Subscription.user_id == u.id)).first()
        assert sub is not None
        sub.plan_code = "premium_monthly"
        sub.max_animals = 500
        sub.max_farms = 10
        db.commit()

    csv_resp = client.get("/api/v1/analytics/export", headers=headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "Section,Date,Code/Ref" in csv_resp.text

    created_ad = client.post("/api/v1/ads", headers=headers, json=ad_payload)
    assert created_ad.status_code == 201
    ad_id = created_ad.json()["id"]

    # Fetch localized Gujarati vs Hindi ads
    ads_gu = client.get("/api/v1/ads", headers={**headers, "Accept-Language": "gu"})
    assert ads_gu.status_code == 200
    assert ads_gu.json()[0]["title"] == "પૌષ્ટિક પશુ દાણ"

    ads_hi = client.get("/api/v1/ads", headers={**headers, "Accept-Language": "hi"})
    assert ads_hi.json()[0]["title"] == "पौष्टिक पशु आहार"

    ev = client.post(
        f"/api/v1/ads/{ad_id}/event",
        headers=headers,
        json={"event_type": "click"},
    )
    assert ev.status_code == 200
    assert ev.json()["clicks_count"] == 1
