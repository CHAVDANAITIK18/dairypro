from collections.abc import Generator
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.adapters.maps_adapter import haversine_km, search_nearby_veterinary
from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app


def test_haversine_and_unconfigured_maps_returns_no_fake_vets() -> None:
    dist = haversine_km(21.5222, 70.4579, 21.5322, 70.4679)
    assert 1.0 < dist < 2.0

    orig = settings.google_maps_api_key
    settings.google_maps_api_key = ""
    try:
        res = search_nearby_veterinary(21.5222, 70.4579, lang="gu")
        assert res.status == "not_configured"
        assert res.results == []
    finally:
        settings.google_maps_api_key = orig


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


def test_veterinary_placeholder_and_deduplicated_reminders(pg_client: TestClient) -> None:
    reg = pg_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Devbhai",
            "mobile_number": "9825100001",
            "password": "StrongPassword123",
            "preferred_language": "gu",
        },
    )
    assert reg.status_code == 201
    headers = {
        "Authorization": f"Bearer {reg.json()['access_token']}",
        "X-Farm-Id": reg.json()["farms"][0]["id"],
    }

    # 1. Vet lookup without API key must return honest not_configured (zero fake data)
    orig = settings.google_maps_api_key
    settings.google_maps_api_key = ""
    try:
        vet_resp = pg_client.get("/api/v1/veterinary/nearby", headers=headers)
        assert vet_resp.status_code == 200
        assert vet_resp.json()["status"] == "not_configured"
        assert vet_resp.json()["results"] == []
    finally:
        settings.google_maps_api_key = orig

    # 2. Seed upcoming vaccination, calving, and health follow-up
    cow = pg_client.post(
        "/api/v1/animals",
        headers=headers,
        json={"name": "Sita", "animal_type": "cow", "breed": "Gir"},
    )
    cow_id = cow.json()["id"]
    today = date.today()

    pg_client.post(
        "/api/v1/vaccinations",
        headers=headers,
        json={
            "animal_id": cow_id,
            "vaccine_name": "FMD Booster",
            "vaccination_date": (today - timedelta(days=30)).isoformat(),
            "next_due_date": (today + timedelta(days=2)).isoformat(),
        },
    )
    pg_client.post(
        "/api/v1/pregnancies",
        headers=headers,
        json={
            "animal_id": cow_id,
            "estimated_calving_date": (today + timedelta(days=5)).isoformat(),
            "is_vet_confirmed": True,
            "confirmed_calving_date": (today + timedelta(days=5)).isoformat(),
        },
    )
    pg_client.post(
        "/api/v1/health-records",
        headers=headers,
        json={
            "animal_id": cow_id,
            "record_date": today.isoformat(),
            "disease_or_condition": "Udder check",
            "follow_up_date": (today + timedelta(days=1)).isoformat(),
            "recovery_status": "ongoing",
        },
    )

    # 3. First reminder sweep creates 3 localized Gujarati notifications
    sweep1 = pg_client.post("/api/v1/notifications/run-reminders", headers=headers)
    assert sweep1.status_code == 200
    assert sweep1.json()["created_count"] == 3

    # Second sweep deduplicates via notification_key -> 0 duplicates
    sweep2 = pg_client.post("/api/v1/notifications/run-reminders", headers=headers)
    assert sweep2.status_code == 200
    assert sweep2.json()["created_count"] == 0

    notifs = pg_client.get("/api/v1/notifications", headers=headers)
    assert notifs.status_code == 200
    assert notifs.json()["unread_count"] == 3
    assert len(notifs.json()["items"]) == 3

    first_id = notifs.json()["items"][0]["id"]
    mark_one = pg_client.patch(f"/api/v1/notifications/{first_id}/read", headers=headers)
    assert mark_one.status_code == 200
    assert mark_one.json()["is_read"] is True

    mark_all = pg_client.post("/api/v1/notifications/read-all", headers=headers)
    assert mark_all.status_code == 200
    assert mark_all.json()["marked_read"] == 2
