import io
from collections.abc import Generator
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app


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


def test_otp_reset_refresh_rotation_logout_image_upload_and_fifo_payments(
    pg_client: TestClient,
) -> None:
    # 1. Register with mobile & login
    reg = pg_client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Bhaveshbhai",
            "mobile_number": "9825222333",
            "email": "bhavesh@example.com",
            "password": "OldPassword123",
            "farm_name": "Bhavesh Dairy",
        },
    )
    assert reg.status_code == 201
    refresh_1 = reg.json()["refresh_token"]
    access_1 = reg.json()["access_token"]
    farm_id = reg.json()["farms"][0]["id"]

    # 2. Refresh token rotation invalidates old refresh token
    ref = pg_client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert ref.status_code == 200
    refresh_2 = ref.json()["refresh_token"]
    assert refresh_2 != refresh_1
    assert pg_client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1}).status_code == 401

    # 3. OTP request -> verify -> forgot password reset -> revokes sessions
    otp_req = pg_client.post(
        "/api/v1/auth/otp/request",
        json={"identifier": "9825222333", "purpose": "password_reset"},
    )
    assert otp_req.status_code == 200
    dev_otp = otp_req.json()["dev_otp"]
    assert dev_otp is not None

    otp_ver = pg_client.post(
        "/api/v1/auth/otp/verify",
        json={"identifier": "9825222333", "purpose": "password_reset", "otp_code": dev_otp},
    )
    assert otp_ver.status_code == 200
    assert otp_ver.json()["verified"] is True

    reset = pg_client.post(
        "/api/v1/auth/forgot-password",
        json={"identifier": "9825222333", "otp_code": dev_otp, "new_password": "NewPassword456"},
    )
    assert reset.status_code == 200

    # Old refresh_2 must now be revoked
    assert pg_client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_2}).status_code == 401

    # Login with email + new password
    login = pg_client.post(
        "/api/v1/auth/login",
        json={"identifier": "bhavesh@example.com", "password": "NewPassword456"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}", "X-Farm-Id": farm_id}

    # Logout revokes active session
    logout_resp = pg_client.post(
        "/api/v1/auth/logout",
        headers=headers,
        json={"refresh_token": login.json()["refresh_token"]},
    )
    assert logout_resp.status_code == 204
    assert (
        pg_client.post(
            "/api/v1/auth/refresh", json={"refresh_token": login.json()["refresh_token"]}
        ).status_code
        == 401
    )

    # Re-login for animal photo upload + search/filter + FIFO payment tests
    login2 = pg_client.post(
        "/api/v1/auth/login",
        json={"identifier": "9825222333", "password": "NewPassword456"},
    )
    headers = {"Authorization": f"Bearer {login2.json()['access_token']}", "X-Farm-Id": farm_id}

    cow = pg_client.post(
        "/api/v1/animals",
        headers=headers,
        json={"name": "Kesar", "animal_type": "cow", "breed": "Gir", "ear_tag_number": "GJ-777"},
    )
    buffalo = pg_client.post(
        "/api/v1/animals",
        headers=headers,
        json={"name": "Banni", "animal_type": "buffalo", "breed": "Murrah"},
    )
    cow_id = cow.json()["id"]
    assert buffalo.status_code == 201

    # Search & filter verification
    filtered = pg_client.get("/api/v1/animals?animal_type=cow&q=Kesar", headers=headers)
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["id"] == cow_id

    # Valid PNG upload + invalid text file rejection
    buf = io.BytesIO()
    Image.new("RGB", (24, 24), color="green").save(buf, format="PNG")
    up_ok = pg_client.post(
        f"/api/v1/animals/{cow_id}/images?is_primary=true",
        headers=headers,
        files={"file": ("cow.png", buf.getvalue(), "image/png")},
    )
    assert up_ok.status_code == 201
    img_id = up_ok.json()["id"]

    up_bad = pg_client.post(
        f"/api/v1/animals/{cow_id}/images",
        headers=headers,
        files={"file": ("bad.png", b"not-an-image", "image/png")},
    )
    assert up_bad.status_code == 400

    del_img = pg_client.delete(f"/api/v1/animals/{cow_id}/images/{img_id}", headers=headers)
    assert del_img.status_code == 204

    # FIFO payment across 2 sales (300 + 300) with a 450 general payment -> sale1 paid, sale2 partial(150)
    cust = pg_client.post("/api/v1/customers", headers=headers, json={"name": "Mandli"})
    cust_id = cust.json()["id"]
    today = date.today().isoformat()
    pg_client.post(
        "/api/v1/milk-sales",
        headers=headers,
        json={"customer_id": cust_id, "sale_date": today, "quantity_litres": 5, "rate_per_litre": 60},
    )
    pg_client.post(
        "/api/v1/milk-sales",
        headers=headers,
        json={"customer_id": cust_id, "sale_date": today, "quantity_litres": 5, "rate_per_litre": 60},
    )
    pg_client.post(
        "/api/v1/payments",
        headers=headers,
        json={"customer_id": cust_id, "payment_date": today, "amount": 450},
    )
    sales = pg_client.get("/api/v1/milk-sales", headers=headers).json()
    statuses = sorted([s["payment_status"] for s in sales])
    assert statuses == ["paid", "partial"]
    paid_sum = sum((Decimal(s["paid_amount"]) for s in sales), Decimal("0.00"))
    assert paid_sum == Decimal("450.00")
    _ = access_1


def test_mobile_otp_passwordless_login_onboarding_and_google_stub(
    pg_client: TestClient,
) -> None:
    providers = pg_client.get("/api/v1/auth/providers")
    assert providers.status_code == 200
    assert providers.json()["google_enabled"] is False
    assert providers.json()["otp_delivery_mode"] == "dev_console"

    # 1. Request login OTP for brand new farmer mobile number
    otp_req = pg_client.post(
        "/api/v1/auth/otp/request",
        json={"identifier": "9825555111", "purpose": "login"},
    )
    assert otp_req.status_code == 200
    dev_otp = otp_req.json()["dev_otp"]
    assert dev_otp is not None

    # 2. Verify OTP + onboard new farmer & farm details in one step
    otp_login = pg_client.post(
        "/api/v1/auth/otp/login",
        json={
            "identifier": "9825555111",
            "otp_code": dev_otp,
            "full_name": "Naitik Farmer",
            "farm_name": "Somnath Dairy",
            "village_city": "Veraval",
            "district": "Gir Somnath",
            "preferred_language": "gu",
        },
    )
    assert otp_login.status_code == 200
    body = otp_login.json()
    assert body["user"]["full_name"] == "Naitik Farmer"
    assert body["user"]["is_mobile_verified"] is True
    assert body["farms"][0]["name"] == "Somnath Dairy"
    assert body["farms"][0]["district"] == "Gir Somnath"

    # 3. Google OAuth returns 501 when GOOGLE_OAUTH_CLIENT_ID is unconfigured
    g_resp = pg_client.post("/api/v1/auth/google", json={"id_token": "dummy-google-token-123"})
    assert g_resp.status_code == 501
