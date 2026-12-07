from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app


def _get_pg_test_session_factory() -> sessionmaker[Session] | None:
    engine = create_engine(settings.test_database_url, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError:
        engine.dispose()
        return None
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


@pytest.fixture()
def pg_client() -> Generator[TestClient]:
    factory = _get_pg_test_session_factory()
    if factory is None:
        pytest.skip("PostgreSQL test database (TEST_DATABASE_URL) is not configured/reachable yet")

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


def test_auth_multi_farm_animal_crud_and_isolation(pg_client: TestClient) -> None:
    # 1. Register Farmer A (Gujarati default)
    reg_a = pg_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Kishanbhai",
            "mobile_number": "9876543210",
            "password": "StrongPassword123",
            "farm_name": "Gir Gau Farm",
        },
    )
    assert reg_a.status_code == 201
    data_a = reg_a.json()
    token_a = data_a["access_token"]
    farm_a_id = data_a["farms"][0]["id"]
    headers_a = {"Authorization": f"Bearer {token_a}", "X-Farm-Id": farm_a_id}

    # 2. Create Animal in Farm A
    created = pg_client.post(
        "/api/v1/animals",
        headers=headers_a,
        json={
            "name": "Gauri",
            "animal_type": "cow",
            "breed": "Gir",
            "ear_tag_number": "IND-GJ-101",
            "gender": "female",
            "weight_kg": 420.5,
        },
    )
    assert created.status_code == 201
    animal_id = created.json()["id"]
    assert created.json()["animal_code"] == "DP-0001"

    # 3. Register Farmer B and verify strict cross-farm isolation
    reg_b = pg_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Maheshbhai",
            "email": "mahesh@example.com",
            "password": "StrongPassword123",
            "farm_name": "Mahesh Dairy",
        },
    )
    assert reg_b.status_code == 201
    token_b = reg_b.json()["access_token"]

    # Farmer B attempting to use Farmer A's X-Farm-Id gets 403 Forbidden
    forbidden = pg_client.get(
        f"/api/v1/animals/{animal_id}",
        headers={"Authorization": f"Bearer {token_b}", "X-Farm-Id": farm_a_id},
    )
    assert forbidden.status_code == 403

    # Farmer B querying own default farm cannot see Farmer A's animal (404)
    not_found = pg_client.get(
        f"/api/v1/animals/{animal_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert not_found.status_code == 404

    # 4. Archive animal (history protection)
    archived = pg_client.delete(f"/api/v1/animals/{animal_id}", headers=headers_a)
    assert archived.status_code == 200
    assert archived.json()["is_archived"] is True
