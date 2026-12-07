import json

import httpx
import pytest
from fastapi import status

from app.adapters.sms_adapter import SmsDeliveryError, send_otp_sms
from app.core.config import settings
from app.core.exceptions import AppError
from app.schemas.auth import OtpRequestPayload
from app.services import auth_service


def test_sms_adapter_twilio_fast2sms_2factor_msg91(monkeypatch: pytest.MonkeyPatch) -> None:
    captured: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append((request.method, str(request.url)))
        if "api.twilio.com" in str(request.url):
            assert b"OTP+is+482910" in request.content
            return httpx.Response(201, json={"sid": "SM123"})
        if "fast2sms.com" in str(request.url):
            body = json.loads(request.content.decode())
            assert body["route"] == "otp"
            assert body["variables_values"] == "482910"
            assert body["numbers"] == "9876543210"
            return httpx.Response(200, json={"return": True})
        if "2factor.in" in str(request.url):
            assert "/919876543210/482910" in str(request.url)
            return httpx.Response(200, json={"Status": "Success"})
        if "msg91.com" in str(request.url):
            body = json.loads(request.content.decode())
            assert body["otp"] == "482910"
            assert body["mobile"] == "919876543210"
            return httpx.Response(200, json={"type": "success"})
        return httpx.Response(200, json={"ok": True})

    client = httpx.Client(transport=httpx.MockTransport(handler))

    # Twilio
    monkeypatch.setattr(settings, "sms_provider", "twilio")
    monkeypatch.setattr(settings, "sms_account_sid", "AC123")
    monkeypatch.setattr(settings, "sms_api_key", "tok123")
    monkeypatch.setattr(settings, "sms_sender_id", "+15005550006")
    send_otp_sms("+919876543210", "482910", client=client)

    # Fast2SMS
    monkeypatch.setattr(settings, "sms_provider", "fast2sms")
    monkeypatch.setattr(settings, "sms_api_key", "fast-key")
    monkeypatch.setattr(settings, "sms_sender_id", "")
    monkeypatch.setattr(settings, "sms_template_id", "")
    send_otp_sms("+919876543210", "482910", client=client)

    # 2Factor
    monkeypatch.setattr(settings, "sms_provider", "2factor")
    monkeypatch.setattr(settings, "sms_api_key", "twofactor-key")
    send_otp_sms("+919876543210", "482910", client=client)

    # MSG91
    monkeypatch.setattr(settings, "sms_provider", "msg91")
    monkeypatch.setattr(settings, "sms_api_key", "msg-key")
    monkeypatch.setattr(settings, "sms_template_id", "tmpl-1")
    send_otp_sms("+919876543210", "482910", client=client)

    assert len(captured) == 4


def test_sms_adapter_rejects_missing_twilio_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "sms_provider", "twilio")
    monkeypatch.setattr(settings, "sms_account_sid", "")
    monkeypatch.setattr(settings, "sms_api_key", "missing-colon")
    monkeypatch.setattr(settings, "sms_sender_id", "")

    with pytest.raises(SmsDeliveryError, match="Twilio requires"):
        send_otp_sms("+919876543210", "123456")


def test_request_otp_requires_gateway_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    class _DummySession:
        def scalars(self, *_args: object, **_kwargs: object) -> object:
            class _Q:
                def first(self) -> None:
                    return None

            return _Q()

    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "sms_provider", "")

    with pytest.raises(AppError) as exc_info:
        auth_service.request_otp(
            _DummySession(),  # type: ignore[arg-type]
            OtpRequestPayload(identifier="9876543210", purpose="login"),
            "gu",
        )
    assert exc_info.value.status_code == status.HTTP_501_NOT_IMPLEMENTED
    assert isinstance(exc_info.value.detail, dict)
    assert exc_info.value.detail["code"] == "SMS_NOT_CONFIGURED"
