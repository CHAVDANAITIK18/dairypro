from dataclasses import dataclass

from app.core.config import settings


@dataclass
class PushDeliveryResult:
    sent: bool
    status: str


def send_fcm_push(fcm_tokens: list[str], title: str, body: str) -> PushDeliveryResult:
    """Placeholder/Adapter for Firebase Cloud Messaging push delivery."""
    if not settings.fcm_project_id.strip() or not settings.firebase_credentials_json.strip():
        return PushDeliveryResult(sent=False, status="push_skipped_unconfigured")
    if not fcm_tokens:
        return PushDeliveryResult(sent=False, status="no_registered_device_tokens")
    # Ready for firebase-admin messaging.send_each_for_multicast in production
    return PushDeliveryResult(sent=False, status="fcm_adapter_ready")
