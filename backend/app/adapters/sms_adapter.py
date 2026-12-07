from collections.abc import Callable

import httpx

from app.core.config import settings


class SmsDeliveryError(RuntimeError):
    """Raised when SMS OTP configuration is incomplete or upstream delivery fails."""


def _indian_10_digits(mobile: str) -> str:
    digits = "".join(ch for ch in mobile if ch.isdigit())
    if len(digits) == 12 and digits.startswith("91"):
        return digits[2:]
    if len(digits) >= 10:
        return digits[-10:]
    return digits


def _send_via_twilio(mobile: str, code: str, client: httpx.Client) -> None:
    sid = settings.sms_account_sid.strip()
    token = settings.sms_api_key.strip()
    if not sid and ":" in token:
        sid, token = (part.strip() for part in token.split(":", 1))
    from_number = settings.sms_sender_id.strip()

    if not sid or not token or not from_number:
        raise SmsDeliveryError(
            "Twilio requires SMS_ACCOUNT_SID, SMS_API_KEY (Auth Token), and SMS_SENDER_ID (From number)."
        )

    resp = client.post(
        f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
        auth=(sid, token),
        data={
            "To": mobile,
            "From": from_number,
            "Body": f"Your DairyPro verification OTP is {code}. Valid for 10 minutes.",
        },
    )
    if resp.status_code >= 400:
        detail = ""
        try:
            detail = str(resp.json().get("message") or "")
        except ValueError:
            detail = resp.text[:200]
        raise SmsDeliveryError(f"Twilio error ({resp.status_code}): {detail or 'request rejected'}")


def _send_via_fast2sms(mobile: str, code: str, client: httpx.Client) -> None:
    api_key = settings.sms_api_key.strip()
    if not api_key:
        raise SmsDeliveryError("Fast2SMS requires SMS_API_KEY.")

    numbers = _indian_10_digits(mobile)
    payload: dict[str, str] = {
        "route": "otp",
        "variables_values": code,
        "numbers": numbers,
    }
    if settings.sms_template_id.strip() and settings.sms_sender_id.strip():
        payload = {
            "route": "dlt",
            "sender_id": settings.sms_sender_id.strip(),
            "message": settings.sms_template_id.strip(),
            "variables_values": code,
            "numbers": numbers,
        }

    resp = client.post(
        "https://www.fast2sms.com/dev/bulkV2",
        headers={"authorization": api_key, "Content-Type": "application/json"},
        json=payload,
    )
    if resp.status_code >= 400:
        raise SmsDeliveryError(f"Fast2SMS error ({resp.status_code}): {resp.text[:200]}")
    try:
        data = resp.json()
    except ValueError:
        data = {}
    if data and data.get("return") is False:
        raise SmsDeliveryError(f"Fast2SMS rejected: {data.get('message') or 'unknown error'}")


def _send_via_2factor(mobile: str, code: str, client: httpx.Client) -> None:
    api_key = settings.sms_api_key.strip()
    if not api_key:
        raise SmsDeliveryError("2Factor requires SMS_API_KEY.")

    target = mobile.lstrip("+")
    template = settings.sms_template_id.strip()
    url = f"https://2factor.in/API/V1/{api_key}/SMS/{target}/{code}"
    if template:
        url = f"{url}/{template}"

    resp = client.get(url)
    if resp.status_code >= 400:
        raise SmsDeliveryError(f"2Factor error ({resp.status_code}): {resp.text[:200]}")
    try:
        data = resp.json()
    except ValueError:
        data = {}
    if data and str(data.get("Status", "")).lower() != "success":
        raise SmsDeliveryError(f"2Factor rejected: {data.get('Details') or 'unknown error'}")


def _send_via_msg91(mobile: str, code: str, client: httpx.Client) -> None:
    api_key = settings.sms_api_key.strip()
    template_id = settings.sms_template_id.strip()
    if not api_key or not template_id:
        raise SmsDeliveryError("MSG91 requires SMS_API_KEY and SMS_TEMPLATE_ID.")

    resp = client.post(
        "https://control.msg91.com/api/v5/otp",
        headers={"authkey": api_key, "Content-Type": "application/json"},
        json={
            "template_id": template_id,
            "mobile": mobile.lstrip("+"),
            "otp": code,
        },
    )
    if resp.status_code >= 400:
        raise SmsDeliveryError(f"MSG91 error ({resp.status_code}): {resp.text[:200]}")
    try:
        data = resp.json()
    except ValueError:
        data = {}
    if data and str(data.get("type", "")).lower() == "error":
        raise SmsDeliveryError(f"MSG91 rejected: {data.get('message') or 'unknown error'}")


def _send_via_webhook(mobile: str, code: str, client: httpx.Client) -> None:
    webhook_url = settings.sms_webhook_url.strip()
    if not webhook_url:
        raise SmsDeliveryError("Webhook SMS provider requires SMS_WEBHOOK_URL.")

    headers: dict[str, str] = {"Content-Type": "application/json"}
    if settings.sms_api_key.strip():
        headers["Authorization"] = f"Bearer {settings.sms_api_key.strip()}"

    resp = client.post(
        webhook_url,
        headers=headers,
        json={
            "to": mobile,
            "otp": code,
            "message": f"Your DairyPro verification OTP is {code}. Valid for 10 minutes.",
        },
    )
    if resp.status_code >= 400:
        raise SmsDeliveryError(f"Webhook SMS error ({resp.status_code}): {resp.text[:200]}")


_SMS_DISPATCH: dict[str, Callable[[str, str, httpx.Client], None]] = {
    "twilio": _send_via_twilio,
    "fast2sms": _send_via_fast2sms,
    "2factor": _send_via_2factor,
    "msg91": _send_via_msg91,
    "webhook": _send_via_webhook,
}


def send_otp_sms(mobile: str, code: str, *, client: httpx.Client | None = None) -> None:
    """Dispatch an OTP SMS via the configured provider (twilio, fast2sms, 2factor, msg91, webhook)."""
    provider = settings.sms_provider.strip().lower()
    handler = _SMS_DISPATCH.get(provider)
    if handler is None:
        supported = ", ".join(sorted(_SMS_DISPATCH))
        raise SmsDeliveryError(f"Unsupported SMS_PROVIDER '{provider}'. Choose one of: {supported}.")

    try:
        if client is not None:
            handler(mobile, code, client)
        else:
            with httpx.Client(timeout=10.0) as owned_client:
                handler(mobile, code, owned_client)
    except httpx.HTTPError as exc:
        raise SmsDeliveryError(f"Network error contacting SMS provider '{provider}': {exc}") from exc
