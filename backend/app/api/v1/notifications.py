import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import User
from app.services import notification_service
from app.services.notification_service import (
    DeviceTokenPayload,
    NotificationListResponse,
    NotificationOut,
    ReminderSweepResult,
)

router = APIRouter(prefix="/notifications", tags=["Notifications & Reminders"])


@router.get("", response_model=NotificationListResponse)
def list_notifications(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationListResponse:
    return notification_service.list_notifications(db, current_user)


@router.post("/run-reminders", response_model=ReminderSweepResult)
def run_due_reminders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReminderSweepResult:
    return notification_service.run_due_reminders_for_user(db, current_user)


@router.patch("/{notification_id}/read", response_model=NotificationOut)
def mark_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> NotificationOut:
    return notification_service.mark_notification_read(db, current_user, notification_id, lang)


@router.post("/read-all")
def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    return {"marked_read": notification_service.mark_all_notifications_read(db, current_user)}


@router.post("/device-token")
def register_device_token(
    payload: DeviceTokenPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    return notification_service.register_device_token(db, current_user, payload)
