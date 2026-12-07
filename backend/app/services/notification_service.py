import uuid
from datetime import UTC, date, datetime, timedelta
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.adapters.fcm_adapter import send_fcm_push
from app.core.exceptions import not_found_error
from app.core.i18n import SupportedLanguage
from app.models.animal import Animal
from app.models.auth import Farm, User, UserSession
from app.models.health_breeding import HealthRecord, Pregnancy, Vaccination
from app.models.platform import Notification


class NotificationOut(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    farm_id: uuid.UUID | None
    animal_id: uuid.UUID | None
    category: str
    template_key: str
    template_params: dict[str, Any]
    title: str
    body: str
    channel: str
    is_read: bool
    read_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationListResponse(BaseModel):
    unread_count: int
    items: list[NotificationOut]


class DeviceTokenPayload(BaseModel):
    fcm_token: str = Field(min_length=10, max_length=1024)
    refresh_token: str | None = None


class ReminderSweepResult(BaseModel):
    created_count: int
    push_status: str


def _render_reminder_text(
    template_key: str,
    animal_name: str,
    detail: str,
    due_date: date,
    lang: SupportedLanguage,
) -> tuple[str, str]:
    due_str = due_date.isoformat()
    if template_key == "vaccination_due":
        if lang == "gu":
            return (
                f"રસીકરણ રિમાઇન્ડર: {animal_name}",
                f"{animal_name} માટે {detail} રસી {due_str} ના રોજ લેવાની છે.",
            )
        if lang == "hi":
            return (
                f"टीकाकरण रिमाइंडर: {animal_name}",
                f"{animal_name} के लिए {detail} टीका {due_str} को देय है।",
            )
        return (
            f"Vaccination Due: {animal_name}",
            f"{detail} vaccine for {animal_name} is due on {due_str}.",
        )
    if template_key == "calving_due":
        if lang == "gu":
            return (
                f"વિયાણ રિમાઇન્ડર: {animal_name}",
                f"{animal_name} ની {detail} વિયાણ તારીખ {due_str} નજીક છે.",
            )
        if lang == "hi":
            return (
                f"ब्यांत रिमाइंडर: {animal_name}",
                f"{animal_name} की {detail} ब्यांत तिथि {due_str} निकट है।",
            )
        return (
            f"Calving Reminder: {animal_name}",
            f"Expected calving ({detail}) for {animal_name} on {due_str}.",
        )
    # health_followup
    if lang == "gu":
        return (
            f"આરોગ્ય ફોલો-અપ: {animal_name}",
            f"{animal_name} ({detail}) માટે {due_str} ના રોજ તપાસ બાકી છે.",
        )
    if lang == "hi":
        return (
            f"स्वास्थ्य फ़ॉलो-अप: {animal_name}",
            f"{animal_name} ({detail}) की जांच {due_str} को निर्धारित है।",
        )
    return (
        f"Health Follow-up: {animal_name}",
        f"Follow-up for {animal_name} ({detail}) is scheduled on {due_str}.",
    )


def _create_if_missing(
    db: Session,
    user_id: uuid.UUID,
    farm_id: uuid.UUID,
    animal_id: uuid.UUID,
    category: str,
    notification_key: str,
    template_key: str,
    template_params: dict[str, Any],
    title: str,
    body: str,
) -> bool:
    exists = db.scalars(
        select(Notification.id).where(
            Notification.user_id == user_id,
            Notification.notification_key == notification_key,
        )
    ).first()
    if exists:
        return False

    db.add(
        Notification(
            user_id=user_id,
            farm_id=farm_id,
            animal_id=animal_id,
            category=category,
            notification_key=notification_key,
            template_key=template_key,
            template_params=template_params,
            title=title,
            body=body,
            channel="both",
            sent_at=datetime.now(UTC),
        )
    )
    return True


def run_due_reminders_for_user(db: Session, user: User) -> ReminderSweepResult:
    lang: SupportedLanguage = user.preferred_language  # type: ignore[assignment]
    farms = list(db.scalars(select(Farm).where(Farm.owner_id == user.id, Farm.is_archived.is_(False))).all())
    farm_ids = [f.id for f in farms]
    if not farm_ids:
        return ReminderSweepResult(created_count=0, push_status="no_farms")

    today = date.today()
    created = 0

    # 1. Upcoming vaccinations within 7 days
    vax_cutoff = today + timedelta(days=7)
    vax_rows = db.execute(
        select(Vaccination, Animal)
        .join(Animal, Vaccination.animal_id == Animal.id)
        .where(
            Vaccination.farm_id.in_(farm_ids),
            Vaccination.next_due_date.is_not(None),
            Vaccination.next_due_date <= vax_cutoff,
        )
    ).all()
    for vax, animal in vax_rows:
        assert vax.next_due_date is not None
        title, body = _render_reminder_text(
            "vaccination_due", animal.name, vax.vaccine_name, vax.next_due_date, lang
        )
        if _create_if_missing(
            db,
            user.id,
            vax.farm_id,
            animal.id,
            "vaccination",
            f"vax:{vax.id}:{vax.next_due_date.isoformat()}",
            "vaccination_due",
            {
                "animal_name": animal.name,
                "vaccine_name": vax.vaccine_name,
                "due_date": vax.next_due_date.isoformat(),
            },
            title,
            body,
        ):
            created += 1

    # 2. Expected calving within 14 days
    calv_cutoff = today + timedelta(days=14)
    preg_rows = db.execute(
        select(Pregnancy, Animal)
        .join(Animal, Pregnancy.animal_id == Animal.id)
        .where(
            Pregnancy.farm_id.in_(farm_ids),
            Pregnancy.status.in_(["suspected", "confirmed"]),
        )
    ).all()
    for preg, animal in preg_rows:
        due = preg.confirmed_calving_date or preg.estimated_calving_date
        if not due or due > calv_cutoff:
            continue
        source_label = "vet confirmed" if preg.is_vet_confirmed else "estimated"
        title, body = _render_reminder_text("calving_due", animal.name, source_label, due, lang)
        if _create_if_missing(
            db,
            user.id,
            preg.farm_id,
            animal.id,
            "calving",
            f"calving:{preg.id}:{due.isoformat()}",
            "calving_due",
            {
                "animal_name": animal.name,
                "due_date": due.isoformat(),
                "is_vet_confirmed": preg.is_vet_confirmed,
            },
            title,
            body,
        ):
            created += 1

    # 3. Health follow-ups within 3 days
    health_cutoff = today + timedelta(days=3)
    health_rows = db.execute(
        select(HealthRecord, Animal)
        .join(Animal, HealthRecord.animal_id == Animal.id)
        .where(
            HealthRecord.farm_id.in_(farm_ids),
            HealthRecord.recovery_status == "ongoing",
            HealthRecord.follow_up_date.is_not(None),
            HealthRecord.follow_up_date <= health_cutoff,
        )
    ).all()
    for rec, animal in health_rows:
        assert rec.follow_up_date is not None
        title, body = _render_reminder_text(
            "health_followup", animal.name, rec.disease_or_condition, rec.follow_up_date, lang
        )
        if _create_if_missing(
            db,
            user.id,
            rec.farm_id,
            animal.id,
            "health_followup",
            f"health:{rec.id}:{rec.follow_up_date.isoformat()}",
            "health_followup",
            {
                "animal_name": animal.name,
                "condition": rec.disease_or_condition,
                "due_date": rec.follow_up_date.isoformat(),
            },
            title,
            body,
        ):
            created += 1

    db.commit()

    fcm_tokens = [
        t
        for t in db.scalars(
            select(UserSession.fcm_token).where(
                UserSession.user_id == user.id,
                UserSession.revoked_at.is_(None),
                UserSession.fcm_token.is_not(None),
            )
        ).all()
        if t
    ]
    push_res = send_fcm_push(fcm_tokens, "DairyPro", f"{created} new reminders")
    return ReminderSweepResult(created_count=created, push_status=push_res.status)


def list_notifications(db: Session, user: User) -> NotificationListResponse:
    items = list(
        db.scalars(
            select(Notification)
            .where(Notification.user_id == user.id)
            .order_by(Notification.created_at.desc())
            .limit(100)
        ).all()
    )
    unread_count = sum(1 for n in items if not n.is_read)
    return NotificationListResponse(
        unread_count=unread_count,
        items=[NotificationOut.model_validate(n) for n in items],
    )


def mark_notification_read(
    db: Session,
    user: User,
    notification_id: uuid.UUID,
    lang: SupportedLanguage,
) -> NotificationOut:
    notif = db.scalars(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user.id,
        )
    ).first()
    if not notif:
        raise not_found_error(lang)
    if not notif.is_read:
        notif.is_read = True
        notif.read_at = datetime.now(UTC)
        db.commit()
        db.refresh(notif)
    return NotificationOut.model_validate(notif)


def mark_all_notifications_read(db: Session, user: User) -> int:
    now = datetime.now(UTC)
    res = db.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.is_read.is_(False))
        .values(is_read=True, read_at=now)
    )
    db.commit()
    return res.rowcount or 0


def register_device_token(db: Session, user: User, payload: DeviceTokenPayload) -> dict[str, bool]:
    stmt = (
        select(UserSession)
        .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .order_by(UserSession.created_at.desc())
        .limit(1)
    )
    session = db.scalars(stmt).first()
    if session:
        session.fcm_token = payload.fcm_token
        db.commit()
    return {"registered": bool(session)}
