import html
import io
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

import qrcode
import qrcode.image.svg
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import not_found_error
from app.core.i18n import SupportedLanguage
from app.models.animal import Animal
from app.models.auth import Farm, User
from app.models.finance import FeedExpense, OtherExpense
from app.models.health_breeding import BreedingRecord, HealthRecord, Pregnancy, Vaccination
from app.models.milk import MilkProduction
from app.schemas.id_card import (
    AnimalHistoryItemDto,
    DigitalIdCardOut,
    HealthSummaryDto,
    MilkSummaryDto,
)
from app.services.animal_service import get_animal_in_farm

ZERO = Decimal("0.00")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def generate_qr_svg(data: str) -> str:
    """Generate a compact inline SVG QR code string."""
    factory = qrcode.image.svg.SvgPathImage
    img = qrcode.make(data, image_factory=factory, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")


def _build_card_payload(
    db: Session,
    animal: Animal,
    farm: Farm,
    owner: User,
    is_authorized_owner: bool,
    base_url: str,
) -> DigitalIdCardOut:
    primary_img = next((img for img in animal.images if img.is_primary), None)
    if not primary_img and animal.images:
        primary_img = animal.images[0]

    vaccinations = list(
        db.scalars(
            select(Vaccination)
            .where(Vaccination.animal_id == animal.id)
            .order_by(Vaccination.vaccination_date.desc())
        ).all()
    )
    health_records = list(
        db.scalars(
            select(HealthRecord)
            .where(HealthRecord.animal_id == animal.id)
            .order_by(HealthRecord.record_date.desc())
        ).all()
    )
    milk_records = list(
        db.scalars(
            select(MilkProduction)
            .where(MilkProduction.animal_id == animal.id)
            .order_by(MilkProduction.recorded_date.desc())
        ).all()
    )

    upcoming_due = next(
        (v.next_due_date for v in vaccinations if v.next_due_date and v.next_due_date >= date.today()),
        None,
    )
    health_summary = HealthSummaryDto(
        total_vaccinations=len(vaccinations),
        latest_vaccine_name=vaccinations[0].vaccine_name if vaccinations else None,
        next_vaccination_due=upcoming_due,
        total_health_records=len(health_records),
        ongoing_conditions=sum(1 for h in health_records if h.recovery_status == "ongoing"),
    )

    cutoff_30 = date.today() - timedelta(days=30)
    total_milk = _q2(sum((m.quantity_litres for m in milk_records), ZERO))
    last_30_milk = _q2(sum((m.quantity_litres for m in milk_records if m.recorded_date >= cutoff_30), ZERO))
    milk_summary = MilkSummaryDto(
        total_litres=total_milk,
        last_30_days_litres=last_30_milk,
        total_records=len(milk_records),
        last_recorded_date=milk_records[0].recorded_date if milk_records else None,
    )

    qr_url = f"{base_url.rstrip('/')}/card/{animal.qr_token}"
    qr_svg = generate_qr_svg(qr_url)
    location_parts = [p for p in [farm.district, farm.state] if p]

    history: list[AnimalHistoryItemDto] = []
    if is_authorized_owner:
        for m in milk_records:
            history.append(
                AnimalHistoryItemDto(
                    category="milk",
                    event_date=m.recorded_date,
                    title=f"{m.session.title()} Milk: {m.quantity_litres} L",
                    details=m.notes,
                )
            )
        for v in vaccinations:
            history.append(
                AnimalHistoryItemDto(
                    category="vaccination",
                    event_date=v.vaccination_date,
                    title=f"Vaccine: {v.vaccine_name}",
                    details=f"Next due: {v.next_due_date}" if v.next_due_date else v.notes,
                    amount=v.cost,
                )
            )
        for h in health_records:
            history.append(
                AnimalHistoryItemDto(
                    category="health",
                    event_date=h.record_date,
                    title=h.disease_or_condition,
                    details=h.treatment_details or h.symptoms,
                    amount=h.medical_cost,
                )
            )
        for b in db.scalars(select(BreedingRecord).where(BreedingRecord.animal_id == animal.id)).all():
            history.append(
                AnimalHistoryItemDto(
                    category="breeding",
                    event_date=b.breeding_date,
                    title=f"Breeding ({b.method})",
                    details=b.sire_details,
                    amount=b.cost,
                )
            )
        for p in db.scalars(select(Pregnancy).where(Pregnancy.animal_id == animal.id)).all():
            if p.actual_calving_date:
                history.append(
                    AnimalHistoryItemDto(
                        category="calving",
                        event_date=p.actual_calving_date,
                        title=f"Calving ({p.calf_gender or 'unknown'})",
                        details=p.calf_notes,
                    )
                )
            else:
                due = p.confirmed_calving_date or p.estimated_calving_date or date.today()
                history.append(
                    AnimalHistoryItemDto(
                        category="pregnancy",
                        event_date=due,
                        title=f"Pregnancy ({p.status})",
                        details=f"Vet confirmed: {p.is_vet_confirmed}",
                    )
                )
        for f in db.scalars(select(FeedExpense).where(FeedExpense.animal_id == animal.id)).all():
            history.append(
                AnimalHistoryItemDto(
                    category="feed_expense",
                    event_date=f.expense_date,
                    title=f"Feed: {f.item_name}",
                    details=f.feed_category,
                    amount=f.total_cost,
                )
            )
        for o in db.scalars(
            select(OtherExpense).where(
                OtherExpense.animal_id == animal.id,
                OtherExpense.source_type == "manual",
            )
        ).all():
            history.append(
                AnimalHistoryItemDto(
                    category="other_expense",
                    event_date=o.expense_date,
                    title=o.title,
                    details=o.category,
                    amount=o.amount,
                )
            )
        history.sort(key=lambda item: item.event_date, reverse=True)

    return DigitalIdCardOut(
        access_level="owner" if is_authorized_owner else "public",
        animal_id=animal.id,
        animal_code=animal.animal_code,
        ear_tag_number=animal.ear_tag_number,
        qr_token=animal.qr_token,
        qr_url=qr_url,
        qr_svg=qr_svg,
        name=animal.name,
        animal_type=animal.animal_type,
        breed=animal.breed,
        date_of_birth=animal.date_of_birth,
        gender=animal.gender,
        weight_kg=animal.weight_kg,
        status=animal.status,
        photo_url=primary_img.image_url if primary_img else None,
        farm_name=farm.name,
        farm_location=", ".join(location_parts) if location_parts else None,
        owner_name=owner.full_name,
        owner_mobile=owner.mobile_number if is_authorized_owner else None,
        owner_email=owner.email if is_authorized_owner else None,
        purchase_date=animal.purchase_date if is_authorized_owner else None,
        purchase_price=animal.purchase_price if is_authorized_owner else None,
        health_summary=health_summary,
        milk_summary=milk_summary,
        history=history,
        generated_at=datetime.now(UTC),
    )


def get_id_card_by_animal(
    db: Session,
    farm: Farm,
    owner: User,
    animal_id: uuid.UUID,
    base_url: str,
    lang: SupportedLanguage,
) -> DigitalIdCardOut:
    animal = get_animal_in_farm(db, farm, animal_id, lang)
    return _build_card_payload(db, animal, farm, owner, True, base_url)


def get_id_card_by_qr_token(
    db: Session,
    qr_token: uuid.UUID,
    current_user: User | None,
    base_url: str,
    lang: SupportedLanguage,
) -> DigitalIdCardOut:
    animal = db.scalars(
        select(Animal).options(selectinload(Animal.images)).where(Animal.qr_token == qr_token)
    ).first()
    if not animal:
        raise not_found_error(lang)

    farm = db.get(Farm, animal.farm_id)
    if not farm:
        raise not_found_error(lang)
    owner = db.get(User, farm.owner_id)
    if not owner:
        raise not_found_error(lang)

    is_authorized_owner = current_user is not None and farm.owner_id == current_user.id
    return _build_card_payload(db, animal, farm, owner, is_authorized_owner, base_url)


def rotate_qr_token(
    db: Session,
    farm: Farm,
    owner: User,
    animal_id: uuid.UUID,
    base_url: str,
    lang: SupportedLanguage,
) -> DigitalIdCardOut:
    animal = get_animal_in_farm(db, farm, animal_id, lang)
    animal.qr_token = uuid.uuid4()
    db.commit()
    db.refresh(animal)
    return _build_card_payload(db, animal, farm, owner, True, base_url)


def render_printable_id_card_html(card: DigitalIdCardOut, lang: SupportedLanguage) -> str:
    titles = {
        "gu": ("ડેરીપ્રો – ડિજિટલ પશુ ઓળખ કાર્ડ", "માલિક", "દૂધ સારાંશ", "આરોગ્ય સારાંશ"),
        "hi": ("डेयरीप्रो – डिजिटल पशु पहचान कार्ड", "मालिक", "दूध सारांश", "स्वास्थ्य सारांश"),
        "en": ("DairyPro – Digital Animal Identity Card", "Owner", "Milk Summary", "Health Summary"),
    }
    title, owner_lbl, milk_lbl, health_lbl = titles.get(lang, titles["gu"])
    font_url = (
        "https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700"
        "&family=Noto+Sans+Devanagari:wght@400;600;700"
        "&family=Noto+Sans+Gujarati:wght@400;600;700&display=swap"
    )
    return f"""<!doctype html>
<html lang="{html.escape(lang)}">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(title)} - {html.escape(card.animal_code)}</title>
  <link href="{font_url}" rel="stylesheet" />
  <style>
    body {{
      font-family: 'Noto Sans Gujarati', 'Noto Sans Devanagari', 'Inter', sans-serif;
      background:#f4faf6; margin:24px; color:#0f172a;
    }}
    .card {{
      max-width:680px; margin:0 auto; background:#fff; border:2px solid #15803d;
      border-radius:20px; overflow:hidden; box-shadow:0 10px 25px rgba(0,0,0,0.06);
    }}
    .hdr {{
      background:#15803d; color:#fff; padding:18px 24px;
      display:flex; justify-content:space-between; align-items:center;
    }}
    .body {{ padding:24px; display:grid; grid-template-columns:1fr 180px; gap:20px; }}
    .qr svg {{ width:160px; height:160px; }}
    .pill {{
      display:inline-block; background:#dcfce7; color:#166534;
      padding:4px 10px; border-radius:999px; font-size:12px; font-weight:700;
    }}
    .grid {{
      display:grid; grid-template-columns:1fr 1fr; gap:10px;
      margin-top:14px; font-size:13px;
    }}
    .box {{
      background:#f8fafc; border:1px solid #e2e8f0; border-radius:12px;
      padding:12px; margin-top:14px; font-size:13px;
    }}
  </style>
</head>
<body>
  <div class="card">
    <div class="hdr">
      <div>
        <strong>{html.escape(title)}</strong>
        <div style="font-size:12px;opacity:.9">Smart Dairy. Better Farming.</div>
      </div>
      <span class="pill" style="background:#fff;color:#15803d">
        {html.escape(card.animal_code)}
      </span>
    </div>
    <div class="body">
      <div>
        <h2 style="margin:0 0 6px 0">{html.escape(card.name)}</h2>
        <span class="pill">
          {html.escape(card.animal_type.upper())} · {html.escape(card.breed or "—")}
        </span>
        <div class="grid">
          <div>
            <strong>ID / Tag:</strong> {html.escape(card.ear_tag_number or card.animal_code)}
          </div>
          <div><strong>DOB:</strong> {html.escape(str(card.date_of_birth or "—"))}</div>
          <div><strong>{html.escape(owner_lbl)}:</strong> {html.escape(card.owner_name)}</div>
          <div><strong>Farm:</strong> {html.escape(card.farm_name)}</div>
        </div>
        <div class="box">
          <strong>{html.escape(milk_lbl)}:</strong>
          {card.milk_summary.total_litres} L ({card.milk_summary.last_30_days_litres} L / 30d)
        </div>
        <div class="box">
          <strong>{html.escape(health_lbl)}:</strong>
          {card.health_summary.total_vaccinations} vaccines ·
          {card.health_summary.total_health_records} medical logs
        </div>
      </div>
      <div class="qr" style="text-align:center">
        {card.qr_svg}
        <div style="font-size:11px;color:#475569;margin-top:6px">Scan QR</div>
      </div>
    </div>
  </div>
</body>
</html>"""
