from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_defaults_to_gujarati() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["app_name"] == "DairyPro"
    assert payload["tagline"] == "Smart Dairy. Better Farming."
    assert payload["language"] == "gu"
    assert payload["message"] == "ડેરીપ્રો સિસ્ટમ સક્રિય છે"


def test_health_supports_hindi_and_english_headers() -> None:
    hi_resp = client.get("/api/v1/health", headers={"Accept-Language": "hi-IN,hi;q=0.9"})
    assert hi_resp.status_code == 200
    assert hi_resp.json()["language"] == "hi"
    assert hi_resp.json()["message"] == "डेयरीप्रो सिस्टम सक्रिय है"

    en_resp = client.get("/api/v1/health", headers={"Accept-Language": "en-US"})
    assert en_resp.status_code == 200
    assert en_resp.json()["language"] == "en"
    assert en_resp.json()["message"] == "DairyPro system is healthy"


def test_health_unknown_language_falls_back_to_gujarati() -> None:
    resp = client.get("/api/v1/health", headers={"Accept-Language": "fr-FR"})
    assert resp.status_code == 200
    assert resp.json()["language"] == "gu"
