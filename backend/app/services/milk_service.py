import uuid
from collections import defaultdict
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found_error
from app.core.i18n import SupportedLanguage
from app.models.animal import Animal
from app.models.auth import Farm
from app.models.milk import MilkProduction
from app.schemas.milk import (
    AnimalMilkSummary,
    DailyMilkSummary,
    MilkComparison,
    MilkProductionCreate,
    MilkProductionOut,
    MilkProductionUpdate,
    MilkReportsOut,
    MonthlyMilkSummary,
    YearlyMilkSummary,
)
from app.services.animal_service import get_animal_in_farm

ZERO = Decimal("0.00")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _to_out(record: MilkProduction, animal: Animal | None) -> MilkProductionOut:
    return MilkProductionOut(
        id=record.id,
        farm_id=record.farm_id,
        animal_id=record.animal_id,
        animal_name=animal.name if animal else None,
        animal_code=animal.animal_code if animal else None,
        recorded_date=record.recorded_date,
        session=record.session,
        quantity_litres=record.quantity_litres,
        fat_percentage=record.fat_percentage,
        snf_percentage=record.snf_percentage,
        notes=record.notes,
        edited_reason=record.edited_reason,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def list_milk_production(
    db: Session,
    farm: Farm,
    date_from: date | None = None,
    date_to: date | None = None,
    animal_id: uuid.UUID | None = None,
    session: str | None = None,
) -> list[MilkProductionOut]:
    stmt = (
        select(MilkProduction, Animal)
        .join(Animal, MilkProduction.animal_id == Animal.id)
        .where(MilkProduction.farm_id == farm.id)
    )
    if date_from:
        stmt = stmt.where(MilkProduction.recorded_date >= date_from)
    if date_to:
        stmt = stmt.where(MilkProduction.recorded_date <= date_to)
    if animal_id:
        stmt = stmt.where(MilkProduction.animal_id == animal_id)
    if session:
        stmt = stmt.where(MilkProduction.session == session)

    stmt = stmt.order_by(MilkProduction.recorded_date.desc(), MilkProduction.session.asc())
    rows = db.execute(stmt).all()
    return [_to_out(rec, animal) for rec, animal in rows]


def create_milk_production(
    db: Session,
    farm: Farm,
    payload: MilkProductionCreate,
    lang: SupportedLanguage,
) -> MilkProductionOut:
    animal = get_animal_in_farm(db, farm, payload.animal_id, lang)

    existing = db.scalars(
        select(MilkProduction).where(
            MilkProduction.animal_id == animal.id,
            MilkProduction.recorded_date == payload.recorded_date,
            MilkProduction.session == payload.session,
        )
    ).first()
    if existing:
        raise AppError(
            status.HTTP_409_CONFLICT,
            "DUPLICATE_MILK_SESSION",
            "duplicate_milk_session",
            lang,
        )

    record = MilkProduction(
        farm_id=farm.id,
        animal_id=animal.id,
        recorded_date=payload.recorded_date,
        session=payload.session,
        quantity_litres=_q2(payload.quantity_litres),
        fat_percentage=payload.fat_percentage,
        snf_percentage=payload.snf_percentage,
        notes=payload.notes,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return _to_out(record, animal)


def update_milk_production(
    db: Session,
    farm: Farm,
    record_id: uuid.UUID,
    payload: MilkProductionUpdate,
    lang: SupportedLanguage,
) -> MilkProductionOut:
    record = db.scalars(
        select(MilkProduction).where(
            MilkProduction.id == record_id,
            MilkProduction.farm_id == farm.id,
        )
    ).first()
    if not record:
        raise not_found_error(lang)

    data = payload.model_dump(exclude_unset=True)
    if "quantity_litres" in data and data["quantity_litres"] is not None:
        data["quantity_litres"] = _q2(data["quantity_litres"])

    for key, value in data.items():
        setattr(record, key, value)

    db.commit()
    db.refresh(record)
    animal = db.get(Animal, record.animal_id)
    return _to_out(record, animal)


def delete_milk_production(
    db: Session,
    farm: Farm,
    record_id: uuid.UUID,
    lang: SupportedLanguage,
) -> None:
    record = db.scalars(
        select(MilkProduction).where(
            MilkProduction.id == record_id,
            MilkProduction.farm_id == farm.id,
        )
    ).first()
    if not record:
        raise not_found_error(lang)
    db.delete(record)
    db.commit()


def build_milk_reports(
    db: Session,
    farm: Farm,
    date_from: date | None = None,
    date_to: date | None = None,
) -> MilkReportsOut:
    stmt = (
        select(MilkProduction, Animal)
        .join(Animal, MilkProduction.animal_id == Animal.id)
        .where(MilkProduction.farm_id == farm.id)
    )
    if date_from:
        stmt = stmt.where(MilkProduction.recorded_date >= date_from)
    if date_to:
        stmt = stmt.where(MilkProduction.recorded_date <= date_to)

    rows = db.execute(stmt).all()

    total_litres = ZERO
    daily_map: dict[date, dict[str, Decimal]] = defaultdict(lambda: {"morning": ZERO, "evening": ZERO})
    monthly_map: dict[str, dict[str, Decimal]] = defaultdict(lambda: {"morning": ZERO, "evening": ZERO})
    yearly_map: dict[int, Decimal] = defaultdict(lambda: ZERO)
    animal_map: dict[uuid.UUID, dict[str, object]] = {}

    for rec, animal in rows:
        qty = _q2(rec.quantity_litres)
        total_litres += qty
        sess = rec.session

        daily_map[rec.recorded_date][sess] += qty
        month_key = rec.recorded_date.strftime("%Y-%m")
        monthly_map[month_key][sess] += qty
        yearly_map[rec.recorded_date.year] += qty

        if animal.id not in animal_map:
            animal_map[animal.id] = {
                "animal_code": animal.animal_code,
                "animal_name": animal.name,
                "morning": ZERO,
                "evening": ZERO,
            }
        animal_map[animal.id][sess] = animal_map[animal.id][sess] + qty  # type: ignore[operator]

    daily = [
        DailyMilkSummary(
            date=d,
            morning_litres=_q2(vals["morning"]),
            evening_litres=_q2(vals["evening"]),
            total_litres=_q2(vals["morning"] + vals["evening"]),
        )
        for d, vals in sorted(daily_map.items())
    ]

    monthly = [
        MonthlyMilkSummary(
            month=m,
            morning_litres=_q2(vals["morning"]),
            evening_litres=_q2(vals["evening"]),
            total_litres=_q2(vals["morning"] + vals["evening"]),
        )
        for m, vals in sorted(monthly_map.items())
    ]

    yearly = [YearlyMilkSummary(year=y, total_litres=_q2(total)) for y, total in sorted(yearly_map.items())]

    by_animal = sorted(
        [
            AnimalMilkSummary(
                animal_id=aid,
                animal_code=str(info["animal_code"]),
                animal_name=str(info["animal_name"]),
                morning_litres=_q2(info["morning"]),  # type: ignore[arg-type]
                evening_litres=_q2(info["evening"]),  # type: ignore[arg-type]
                total_litres=_q2(info["morning"] + info["evening"]),  # type: ignore[operator]
            )
            for aid, info in animal_map.items()
        ],
        key=lambda item: item.total_litres,
        reverse=True,
    )

    today = date.today()
    cur_month_start = today.replace(day=1)
    prev_month_end = cur_month_start - timedelta(days=1)
    prev_month_start = prev_month_end.replace(day=1)

    all_farm_rows = db.scalars(
        select(MilkProduction).where(
            MilkProduction.farm_id == farm.id,
            MilkProduction.recorded_date >= prev_month_start,
        )
    ).all()
    cur_litres = ZERO
    prev_litres = ZERO
    for rec in all_farm_rows:
        if rec.recorded_date >= cur_month_start:
            cur_litres += rec.quantity_litres
        elif prev_month_start <= rec.recorded_date <= prev_month_end:
            prev_litres += rec.quantity_litres

    cur_litres = _q2(cur_litres)
    prev_litres = _q2(prev_litres)
    delta = _q2(cur_litres - prev_litres)
    delta_pct = _q2((delta / prev_litres) * Decimal("100")) if prev_litres > ZERO else None

    return MilkReportsOut(
        total_litres=_q2(total_litres),
        daily=daily,
        monthly=monthly,
        yearly=yearly,
        by_animal=by_animal,
        month_comparison=MilkComparison(
            current_period_litres=cur_litres,
            previous_period_litres=prev_litres,
            delta_litres=delta,
            delta_percent=delta_pct,
        ),
    )
