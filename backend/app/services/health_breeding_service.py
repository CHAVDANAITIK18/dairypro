import uuid
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import not_found_error
from app.core.i18n import SupportedLanguage
from app.models.animal import Animal
from app.models.auth import Farm
from app.models.finance import OtherExpense
from app.models.health_breeding import BreedingRecord, HealthRecord, Pregnancy, Vaccination
from app.schemas.animal import AnimalCreate
from app.schemas.health_breeding import (
    BreedingRecordCreate,
    BreedingRecordOut,
    BreedingRecordUpdate,
    HealthRecordCreate,
    HealthRecordOut,
    HealthRecordUpdate,
    PregnancyCalvingPayload,
    PregnancyConfirmPayload,
    PregnancyCreate,
    PregnancyOut,
    VaccinationCreate,
    VaccinationOut,
    VaccinationUpdate,
)
from app.services.animal_service import create_animal, get_animal_in_farm

GESTATION_DAYS_BY_TYPE: dict[str, int] = {
    "cow": 283,
    "buffalo": 310,
    "goat": 150,
    "sheep": 150,
    "other": 283,
}

ZERO = Decimal("0.00")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_estimated_calving_date(breeding_date: date, animal_type: str) -> date:
    """Compute estimated calving date from species gestation period."""
    days = GESTATION_DAYS_BY_TYPE.get(animal_type, 283)
    return breeding_date + timedelta(days=days)


def _sync_linked_expense(
    db: Session,
    farm_id: uuid.UUID,
    animal_id: uuid.UUID,
    source_type: str,
    source_id: uuid.UUID,
    expense_date: date,
    category: str,
    title: str,
    amount: Decimal,
) -> uuid.UUID | None:
    """Maintain a 1:1 OtherExpense row for linked module costs without double-counting."""
    existing = db.scalars(
        select(OtherExpense).where(
            OtherExpense.source_type == source_type,
            OtherExpense.source_id == source_id,
        )
    ).first()
    clean_amount = _q2(amount)

    if clean_amount <= ZERO:
        if existing:
            db.delete(existing)
        return None

    if existing:
        existing.expense_date = expense_date
        existing.category = category
        existing.title = title
        existing.amount = clean_amount
        existing.animal_id = animal_id
        return existing.id

    expense = OtherExpense(
        farm_id=farm_id,
        animal_id=animal_id,
        expense_date=expense_date,
        category=category,
        title=title,
        amount=clean_amount,
        source_type=source_type,
        source_id=source_id,
    )
    db.add(expense)
    db.flush()
    return expense.id


def _pregnancy_to_out(preg: Pregnancy, animal: Animal | None) -> PregnancyOut:
    date_source: Literal["vet_confirmed", "estimated", "unset"] = "unset"
    effective_date: date | None = None
    if preg.is_vet_confirmed and preg.confirmed_calving_date:
        date_source = "vet_confirmed"
        effective_date = preg.confirmed_calving_date
    elif preg.estimated_calving_date:
        date_source = "estimated"
        effective_date = preg.estimated_calving_date

    return PregnancyOut(
        id=preg.id,
        farm_id=preg.farm_id,
        animal_id=preg.animal_id,
        animal_name=animal.name if animal else None,
        animal_code=animal.animal_code if animal else None,
        breeding_record_id=preg.breeding_record_id,
        estimated_calving_date=preg.estimated_calving_date,
        is_vet_confirmed=preg.is_vet_confirmed,
        confirmation_date=preg.confirmation_date,
        confirmed_by_vet=preg.confirmed_by_vet,
        confirmed_calving_date=preg.confirmed_calving_date,
        effective_calving_date=effective_date,
        date_source=date_source,
        status=preg.status,
        actual_calving_date=preg.actual_calving_date,
        calf_gender=preg.calf_gender,
        calf_animal_id=preg.calf_animal_id,
        calf_notes=preg.calf_notes,
        created_at=preg.created_at,
    )


def list_breeding_records(
    db: Session,
    farm: Farm,
    animal_id: uuid.UUID | None = None,
) -> list[BreedingRecordOut]:
    stmt = (
        select(BreedingRecord, Animal)
        .join(Animal, BreedingRecord.animal_id == Animal.id)
        .where(BreedingRecord.farm_id == farm.id)
    )
    if animal_id:
        stmt = stmt.where(BreedingRecord.animal_id == animal_id)
    rows = db.execute(stmt.order_by(BreedingRecord.breeding_date.desc())).all()
    result: list[BreedingRecordOut] = []
    for rec, animal in rows:
        out = BreedingRecordOut.model_validate(rec)
        out.animal_name = animal.name
        out.animal_code = animal.animal_code
        result.append(out)
    return result


def create_breeding_record(
    db: Session,
    farm: Farm,
    payload: BreedingRecordCreate,
    lang: SupportedLanguage,
) -> BreedingRecordOut:
    animal = get_animal_in_farm(db, farm, payload.animal_id, lang)
    record = BreedingRecord(
        farm_id=farm.id,
        animal_id=animal.id,
        breeding_date=payload.breeding_date,
        method=payload.method,
        sire_details=payload.sire_details,
        technician_or_vet=payload.technician_or_vet,
        cost=_q2(payload.cost),
        outcome=payload.outcome,
        notes=payload.notes,
    )
    db.add(record)
    db.flush()

    if payload.cost > ZERO:
        _sync_linked_expense(
            db,
            farm.id,
            animal.id,
            "breeding",
            record.id,
            payload.breeding_date,
            "veterinary_fees",
            f"Breeding ({payload.method}) - {animal.name}",
            payload.cost,
        )

    if payload.create_suspected_pregnancy and payload.outcome != "failed":
        pregnancy = Pregnancy(
            farm_id=farm.id,
            animal_id=animal.id,
            breeding_record_id=record.id,
            estimated_calving_date=calculate_estimated_calving_date(
                payload.breeding_date, animal.animal_type
            ),
            is_vet_confirmed=False,
            status="suspected",
        )
        db.add(pregnancy)

    db.commit()
    db.refresh(record)
    out = BreedingRecordOut.model_validate(record)
    out.animal_name = animal.name
    out.animal_code = animal.animal_code
    return out


def update_breeding_record(
    db: Session,
    farm: Farm,
    record_id: uuid.UUID,
    payload: BreedingRecordUpdate,
    lang: SupportedLanguage,
) -> BreedingRecordOut:
    record = db.scalars(
        select(BreedingRecord).where(BreedingRecord.id == record_id, BreedingRecord.farm_id == farm.id)
    ).first()
    if not record:
        raise not_found_error(lang)
    animal = db.get(Animal, record.animal_id)

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(record, key, value)

    if payload.cost is not None:
        record.cost = _q2(record.cost)
        _sync_linked_expense(
            db,
            farm.id,
            record.animal_id,
            "breeding",
            record.id,
            record.breeding_date,
            "veterinary_fees",
            f"Breeding ({record.method}) - {animal.name if animal else ''}",
            record.cost,
        )

    db.commit()
    db.refresh(record)
    out = BreedingRecordOut.model_validate(record)
    out.animal_name = animal.name if animal else None
    out.animal_code = animal.animal_code if animal else None
    return out


def list_pregnancies(
    db: Session,
    farm: Farm,
    animal_id: uuid.UUID | None = None,
    status_filter: str | None = None,
) -> list[PregnancyOut]:
    stmt = (
        select(Pregnancy, Animal)
        .join(Animal, Pregnancy.animal_id == Animal.id)
        .where(Pregnancy.farm_id == farm.id)
    )
    if animal_id:
        stmt = stmt.where(Pregnancy.animal_id == animal_id)
    if status_filter:
        stmt = stmt.where(Pregnancy.status == status_filter)
    rows = db.execute(stmt.order_by(Pregnancy.created_at.desc())).all()
    return [_pregnancy_to_out(preg, animal) for preg, animal in rows]


def create_pregnancy(
    db: Session,
    farm: Farm,
    payload: PregnancyCreate,
    lang: SupportedLanguage,
) -> PregnancyOut:
    animal = get_animal_in_farm(db, farm, payload.animal_id, lang)
    preg = Pregnancy(
        farm_id=farm.id,
        animal_id=animal.id,
        breeding_record_id=payload.breeding_record_id,
        estimated_calving_date=payload.estimated_calving_date,
        is_vet_confirmed=payload.is_vet_confirmed,
        confirmation_date=payload.confirmation_date,
        confirmed_by_vet=payload.confirmed_by_vet,
        confirmed_calving_date=payload.confirmed_calving_date,
        status="confirmed" if payload.is_vet_confirmed else "suspected",
    )
    db.add(preg)
    db.commit()
    db.refresh(preg)
    return _pregnancy_to_out(preg, animal)


def confirm_pregnancy(
    db: Session,
    farm: Farm,
    pregnancy_id: uuid.UUID,
    payload: PregnancyConfirmPayload,
    lang: SupportedLanguage,
) -> PregnancyOut:
    preg = db.scalars(
        select(Pregnancy).where(Pregnancy.id == pregnancy_id, Pregnancy.farm_id == farm.id)
    ).first()
    if not preg:
        raise not_found_error(lang)

    preg.is_vet_confirmed = True
    preg.confirmation_date = payload.confirmation_date
    preg.confirmed_by_vet = payload.confirmed_by_vet.strip()
    preg.confirmed_calving_date = payload.confirmed_calving_date or preg.estimated_calving_date
    preg.status = "confirmed"

    if preg.breeding_record_id:
        br = db.get(BreedingRecord, preg.breeding_record_id)
        if br:
            br.outcome = "conceived"

    db.commit()
    db.refresh(preg)
    animal = db.get(Animal, preg.animal_id)
    return _pregnancy_to_out(preg, animal)


def record_calving(
    db: Session,
    farm: Farm,
    pregnancy_id: uuid.UUID,
    payload: PregnancyCalvingPayload,
    lang: SupportedLanguage,
) -> PregnancyOut:
    preg = db.scalars(
        select(Pregnancy).where(Pregnancy.id == pregnancy_id, Pregnancy.farm_id == farm.id)
    ).first()
    if not preg:
        raise not_found_error(lang)

    dam = db.get(Animal, preg.animal_id)
    preg.actual_calving_date = payload.actual_calving_date
    preg.calf_gender = payload.calf_gender
    preg.calf_notes = payload.calf_notes
    preg.status = "calved"

    if payload.create_calf_profile and dam:
        calf_gender = "male" if payload.calf_gender == "male" else "female"
        calf_name = (payload.calf_name or f"{dam.name} Calf").strip()
        calf = create_animal(
            db,
            farm,
            AnimalCreate(
                name=calf_name,
                animal_type=dam.animal_type,  # type: ignore[arg-type]
                breed=dam.breed,
                date_of_birth=payload.actual_calving_date,
                gender=calf_gender,
            ),
            lang,
        )
        preg.calf_animal_id = calf.id

    db.commit()
    db.refresh(preg)
    return _pregnancy_to_out(preg, dam)


def list_vaccinations(
    db: Session,
    farm: Farm,
    animal_id: uuid.UUID | None = None,
    upcoming_within_days: int | None = None,
) -> list[VaccinationOut]:
    stmt = (
        select(Vaccination, Animal)
        .join(Animal, Vaccination.animal_id == Animal.id)
        .where(Vaccination.farm_id == farm.id)
    )
    if animal_id:
        stmt = stmt.where(Vaccination.animal_id == animal_id)
    if upcoming_within_days is not None:
        cutoff = date.today() + timedelta(days=upcoming_within_days)
        stmt = stmt.where(
            Vaccination.next_due_date.is_not(None),
            Vaccination.next_due_date <= cutoff,
        )
    rows = db.execute(stmt.order_by(Vaccination.vaccination_date.desc())).all()
    result: list[VaccinationOut] = []
    for vax, animal in rows:
        out = VaccinationOut.model_validate(vax)
        out.animal_name = animal.name
        out.animal_code = animal.animal_code
        result.append(out)
    return result


def create_vaccination(
    db: Session,
    farm: Farm,
    payload: VaccinationCreate,
    lang: SupportedLanguage,
) -> VaccinationOut:
    animal = get_animal_in_farm(db, farm, payload.animal_id, lang)
    vax = Vaccination(
        farm_id=farm.id,
        animal_id=animal.id,
        vaccine_name=payload.vaccine_name.strip(),
        vaccination_date=payload.vaccination_date,
        next_due_date=payload.next_due_date,
        dose_number=payload.dose_number,
        administered_by=payload.administered_by,
        cost=_q2(payload.cost),
        notes=payload.notes,
    )
    db.add(vax)
    db.flush()

    vax.expense_id = _sync_linked_expense(
        db,
        farm.id,
        animal.id,
        "vaccination",
        vax.id,
        payload.vaccination_date,
        "medicines",
        f"Vaccine: {vax.vaccine_name} ({animal.name})",
        payload.cost,
    )
    db.commit()
    db.refresh(vax)
    out = VaccinationOut.model_validate(vax)
    out.animal_name = animal.name
    out.animal_code = animal.animal_code
    return out


def update_vaccination(
    db: Session,
    farm: Farm,
    vax_id: uuid.UUID,
    payload: VaccinationUpdate,
    lang: SupportedLanguage,
) -> VaccinationOut:
    vax = db.scalars(
        select(Vaccination).where(Vaccination.id == vax_id, Vaccination.farm_id == farm.id)
    ).first()
    if not vax:
        raise not_found_error(lang)
    animal = db.get(Animal, vax.animal_id)

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(vax, key, value)
    vax.cost = _q2(vax.cost)
    vax.expense_id = _sync_linked_expense(
        db,
        farm.id,
        vax.animal_id,
        "vaccination",
        vax.id,
        vax.vaccination_date,
        "medicines",
        f"Vaccine: {vax.vaccine_name} ({animal.name if animal else ''})",
        vax.cost,
    )
    db.commit()
    db.refresh(vax)
    out = VaccinationOut.model_validate(vax)
    out.animal_name = animal.name if animal else None
    out.animal_code = animal.animal_code if animal else None
    return out


def list_health_records(
    db: Session,
    farm: Farm,
    animal_id: uuid.UUID | None = None,
) -> list[HealthRecordOut]:
    stmt = (
        select(HealthRecord, Animal)
        .join(Animal, HealthRecord.animal_id == Animal.id)
        .where(HealthRecord.farm_id == farm.id)
    )
    if animal_id:
        stmt = stmt.where(HealthRecord.animal_id == animal_id)
    rows = db.execute(stmt.order_by(HealthRecord.record_date.desc())).all()
    result: list[HealthRecordOut] = []
    for rec, animal in rows:
        out = HealthRecordOut.model_validate(rec)
        out.animal_name = animal.name
        out.animal_code = animal.animal_code
        result.append(out)
    return result


def create_health_record(
    db: Session,
    farm: Farm,
    payload: HealthRecordCreate,
    lang: SupportedLanguage,
) -> HealthRecordOut:
    animal = get_animal_in_farm(db, farm, payload.animal_id, lang)
    rec = HealthRecord(
        farm_id=farm.id,
        animal_id=animal.id,
        record_date=payload.record_date,
        disease_or_condition=payload.disease_or_condition.strip(),
        symptoms=payload.symptoms,
        veterinarian_name=payload.veterinarian_name,
        consultation_notes=payload.consultation_notes,
        treatment_details=payload.treatment_details,
        medicine_details=payload.medicine_details,
        follow_up_date=payload.follow_up_date,
        medical_cost=_q2(payload.medical_cost),
        recovery_status=payload.recovery_status,
    )
    db.add(rec)
    db.flush()

    rec.expense_id = _sync_linked_expense(
        db,
        farm.id,
        animal.id,
        "health_record",
        rec.id,
        payload.record_date,
        "veterinary_fees",
        f"Health: {rec.disease_or_condition} ({animal.name})",
        payload.medical_cost,
    )
    db.commit()
    db.refresh(rec)
    out = HealthRecordOut.model_validate(rec)
    out.animal_name = animal.name
    out.animal_code = animal.animal_code
    return out


def update_health_record(
    db: Session,
    farm: Farm,
    record_id: uuid.UUID,
    payload: HealthRecordUpdate,
    lang: SupportedLanguage,
) -> HealthRecordOut:
    rec = db.scalars(
        select(HealthRecord).where(HealthRecord.id == record_id, HealthRecord.farm_id == farm.id)
    ).first()
    if not rec:
        raise not_found_error(lang)
    animal = db.get(Animal, rec.animal_id)

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(rec, key, value)
    rec.medical_cost = _q2(rec.medical_cost)
    rec.expense_id = _sync_linked_expense(
        db,
        farm.id,
        rec.animal_id,
        "health_record",
        rec.id,
        rec.record_date,
        "veterinary_fees",
        f"Health: {rec.disease_or_condition} ({animal.name if animal else ''})",
        rec.medical_cost,
    )
    db.commit()
    db.refresh(rec)
    out = HealthRecordOut.model_validate(rec)
    out.animal_name = animal.name if animal else None
    out.animal_code = animal.animal_code if animal else None
    return out
