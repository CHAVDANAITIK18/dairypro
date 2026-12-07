import uuid
from collections import defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found_error
from app.core.i18n import SupportedLanguage
from app.models.animal import Animal
from app.models.auth import Farm
from app.models.finance import FeedExpense, OtherExpense
from app.models.milk import MilkProduction
from app.models.sales import MilkSale, Payment
from app.schemas.finance import (
    AnimalExpenseSummary,
    AnimalPerformanceOut,
    CategoryExpenseSummary,
    DashboardKpiOut,
    ExpenseSummaryOut,
    FeedExpenseCreate,
    FeedExpenseOut,
    FeedExpenseUpdate,
    MonthlyProfitLossPoint,
    OtherExpenseCreate,
    OtherExpenseOut,
    OtherExpenseUpdate,
    PeriodExpenseSummary,
)
from app.services.animal_service import get_animal_in_farm

ZERO = Decimal("0.00")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_net_profit(total_income: Decimal, total_expenses: Decimal) -> Decimal:
    """Compute Net Profit = Total Income - Total Expenses."""
    return _q2(total_income - total_expenses)


def list_feed_expenses(
    db: Session,
    farm: Farm,
    date_from: date | None = None,
    date_to: date | None = None,
    feed_category: str | None = None,
    animal_id: uuid.UUID | None = None,
) -> list[FeedExpenseOut]:
    stmt = (
        select(FeedExpense, Animal.name)
        .outerjoin(Animal, FeedExpense.animal_id == Animal.id)
        .where(FeedExpense.farm_id == farm.id)
    )
    if date_from:
        stmt = stmt.where(FeedExpense.expense_date >= date_from)
    if date_to:
        stmt = stmt.where(FeedExpense.expense_date <= date_to)
    if feed_category:
        stmt = stmt.where(FeedExpense.feed_category == feed_category)
    if animal_id:
        stmt = stmt.where(FeedExpense.animal_id == animal_id)

    rows = db.execute(stmt.order_by(FeedExpense.expense_date.desc(), FeedExpense.created_at.desc())).all()
    out: list[FeedExpenseOut] = []
    for exp, aname in rows:
        item = FeedExpenseOut.model_validate(exp)
        item.animal_name = aname
        out.append(item)
    return out


def create_feed_expense(
    db: Session,
    farm: Farm,
    payload: FeedExpenseCreate,
    lang: SupportedLanguage,
) -> FeedExpenseOut:
    animal_name = None
    if payload.animal_id:
        animal = get_animal_in_farm(db, farm, payload.animal_id, lang)
        animal_name = animal.name

    total_cost = payload.total_cost
    if total_cost is None:
        if payload.quantity_kg is not None and payload.unit_price is not None:
            total_cost = _q2(payload.quantity_kg * payload.unit_price)
        else:
            total_cost = ZERO

    exp = FeedExpense(
        farm_id=farm.id,
        animal_id=payload.animal_id,
        expense_date=payload.expense_date,
        feed_category=payload.feed_category,
        item_name=payload.item_name.strip(),
        quantity_kg=payload.quantity_kg,
        unit_price=payload.unit_price,
        total_cost=_q2(total_cost),
        supplier_name=payload.supplier_name.strip() if payload.supplier_name else None,
        notes=payload.notes,
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    out = FeedExpenseOut.model_validate(exp)
    out.animal_name = animal_name
    return out


def update_feed_expense(
    db: Session,
    farm: Farm,
    expense_id: uuid.UUID,
    payload: FeedExpenseUpdate,
    lang: SupportedLanguage,
) -> FeedExpenseOut:
    exp = db.scalars(
        select(FeedExpense).where(FeedExpense.id == expense_id, FeedExpense.farm_id == farm.id)
    ).first()
    if not exp:
        raise not_found_error(lang)

    data = payload.model_dump(exclude_unset=True)
    if data.get("animal_id"):
        get_animal_in_farm(db, farm, data["animal_id"], lang)
    for key, value in data.items():
        setattr(exp, key, value)
    exp.total_cost = _q2(exp.total_cost)
    db.commit()
    db.refresh(exp)
    animal = db.get(Animal, exp.animal_id) if exp.animal_id else None
    out = FeedExpenseOut.model_validate(exp)
    out.animal_name = animal.name if animal else None
    return out


def delete_feed_expense(
    db: Session,
    farm: Farm,
    expense_id: uuid.UUID,
    lang: SupportedLanguage,
) -> None:
    exp = db.scalars(
        select(FeedExpense).where(FeedExpense.id == expense_id, FeedExpense.farm_id == farm.id)
    ).first()
    if not exp:
        raise not_found_error(lang)
    db.delete(exp)
    db.commit()


def list_other_expenses(
    db: Session,
    farm: Farm,
    date_from: date | None = None,
    date_to: date | None = None,
    category: str | None = None,
    animal_id: uuid.UUID | None = None,
) -> list[OtherExpenseOut]:
    stmt = (
        select(OtherExpense, Animal.name)
        .outerjoin(Animal, OtherExpense.animal_id == Animal.id)
        .where(OtherExpense.farm_id == farm.id)
    )
    if date_from:
        stmt = stmt.where(OtherExpense.expense_date >= date_from)
    if date_to:
        stmt = stmt.where(OtherExpense.expense_date <= date_to)
    if category:
        stmt = stmt.where(OtherExpense.category == category)
    if animal_id:
        stmt = stmt.where(OtherExpense.animal_id == animal_id)

    rows = db.execute(stmt.order_by(OtherExpense.expense_date.desc(), OtherExpense.created_at.desc())).all()
    out: list[OtherExpenseOut] = []
    for exp, aname in rows:
        item = OtherExpenseOut.model_validate(exp)
        item.animal_name = aname
        out.append(item)
    return out


def create_other_expense(
    db: Session,
    farm: Farm,
    payload: OtherExpenseCreate,
    lang: SupportedLanguage,
) -> OtherExpenseOut:
    animal_name = None
    if payload.animal_id:
        animal = get_animal_in_farm(db, farm, payload.animal_id, lang)
        animal_name = animal.name

    exp = OtherExpense(
        farm_id=farm.id,
        animal_id=payload.animal_id,
        expense_date=payload.expense_date,
        category=payload.category,
        title=payload.title.strip(),
        amount=_q2(payload.amount),
        source_type="manual",
        notes=payload.notes,
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    out = OtherExpenseOut.model_validate(exp)
    out.animal_name = animal_name
    return out


def update_other_expense(
    db: Session,
    farm: Farm,
    expense_id: uuid.UUID,
    payload: OtherExpenseUpdate,
    lang: SupportedLanguage,
) -> OtherExpenseOut:
    exp = db.scalars(
        select(OtherExpense).where(OtherExpense.id == expense_id, OtherExpense.farm_id == farm.id)
    ).first()
    if not exp:
        raise not_found_error(lang)
    if exp.source_type != "manual":
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "LINKED_EXPENSE_PROTECTED",
            "forbidden",
            lang,
            detail_override="Linked medical/breeding expenses must be edited from their source record",
        )

    data = payload.model_dump(exclude_unset=True)
    if data.get("animal_id"):
        get_animal_in_farm(db, farm, data["animal_id"], lang)
    for key, value in data.items():
        setattr(exp, key, value)
    exp.amount = _q2(exp.amount)
    db.commit()
    db.refresh(exp)
    animal = db.get(Animal, exp.animal_id) if exp.animal_id else None
    out = OtherExpenseOut.model_validate(exp)
    out.animal_name = animal.name if animal else None
    return out


def delete_other_expense(
    db: Session,
    farm: Farm,
    expense_id: uuid.UUID,
    lang: SupportedLanguage,
) -> None:
    exp = db.scalars(
        select(OtherExpense).where(OtherExpense.id == expense_id, OtherExpense.farm_id == farm.id)
    ).first()
    if not exp:
        raise not_found_error(lang)
    if exp.source_type != "manual":
        raise AppError(
            status.HTTP_400_BAD_REQUEST,
            "LINKED_EXPENSE_PROTECTED",
            "forbidden",
            lang,
            detail_override="Linked medical/breeding expenses must be updated from their source record",
        )
    db.delete(exp)
    db.commit()


def build_expense_summary(
    db: Session,
    farm: Farm,
    date_from: date | None = None,
    date_to: date | None = None,
) -> ExpenseSummaryOut:
    feed_stmt = select(FeedExpense).where(FeedExpense.farm_id == farm.id)
    other_stmt = select(OtherExpense).where(OtherExpense.farm_id == farm.id)
    if date_from:
        feed_stmt = feed_stmt.where(FeedExpense.expense_date >= date_from)
        other_stmt = other_stmt.where(OtherExpense.expense_date >= date_from)
    if date_to:
        feed_stmt = feed_stmt.where(FeedExpense.expense_date <= date_to)
        other_stmt = other_stmt.where(OtherExpense.expense_date <= date_to)

    feeds = db.scalars(feed_stmt).all()
    others = db.scalars(other_stmt).all()

    daily_map: dict[str, dict[str, Decimal]] = defaultdict(lambda: {"feed": ZERO, "other": ZERO})
    weekly_map: dict[str, dict[str, Decimal]] = defaultdict(lambda: {"feed": ZERO, "other": ZERO})
    monthly_map: dict[str, dict[str, Decimal]] = defaultdict(lambda: {"feed": ZERO, "other": ZERO})
    cat_map: dict[tuple[str, str], Decimal] = defaultdict(lambda: ZERO)
    animal_totals: dict[uuid.UUID, Decimal] = defaultdict(lambda: ZERO)

    feed_total = ZERO
    for f in feeds:
        amt = _q2(f.total_cost)
        feed_total += amt
        d_key = f.expense_date.isoformat()
        iso = f.expense_date.isocalendar()
        w_key = f"{iso.year}-W{iso.week:02d}"
        m_key = f.expense_date.strftime("%Y-%m")
        daily_map[d_key]["feed"] += amt
        weekly_map[w_key]["feed"] += amt
        monthly_map[m_key]["feed"] += amt
        cat_map[(f.feed_category, "feed")] += amt
        if f.animal_id:
            animal_totals[f.animal_id] += amt

    other_total = ZERO
    for o in others:
        amt = _q2(o.amount)
        other_total += amt
        d_key = o.expense_date.isoformat()
        iso = o.expense_date.isocalendar()
        w_key = f"{iso.year}-W{iso.week:02d}"
        m_key = o.expense_date.strftime("%Y-%m")
        daily_map[d_key]["other"] += amt
        weekly_map[w_key]["other"] += amt
        monthly_map[m_key]["other"] += amt
        cat_map[(o.category, "other")] += amt
        if o.animal_id:
            animal_totals[o.animal_id] += amt

    def _to_period_list(src: dict[str, dict[str, Decimal]]) -> list[PeriodExpenseSummary]:
        return [
            PeriodExpenseSummary(
                period=p,
                feed_total=_q2(v["feed"]),
                other_total=_q2(v["other"]),
                total_amount=_q2(v["feed"] + v["other"]),
            )
            for p, v in sorted(src.items())
        ]

    animals_by_id = {a.id: a for a in db.scalars(select(Animal).where(Animal.farm_id == farm.id)).all()}
    by_animal = sorted(
        [
            AnimalExpenseSummary(
                animal_id=aid,
                animal_code=animals_by_id[aid].animal_code,
                animal_name=animals_by_id[aid].name,
                total_amount=_q2(amt),
            )
            for aid, amt in animal_totals.items()
            if aid in animals_by_id
        ],
        key=lambda x: x.total_amount,
        reverse=True,
    )

    by_category = sorted(
        [
            CategoryExpenseSummary(
                category=cat,
                group=grp,  # type: ignore[arg-type]
                total_amount=_q2(amt),
            )
            for (cat, grp), amt in cat_map.items()
        ],
        key=lambda x: x.total_amount,
        reverse=True,
    )

    feed_total = _q2(feed_total)
    other_total = _q2(other_total)
    return ExpenseSummaryOut(
        total_feed_expenses=feed_total,
        total_other_expenses=other_total,
        total_expenses=_q2(feed_total + other_total),
        daily=_to_period_list(daily_map),
        weekly=_to_period_list(weekly_map),
        monthly=_to_period_list(monthly_map),
        by_category=by_category,
        by_animal=by_animal,
    )


def build_dashboard_kpis(
    db: Session,
    farm: Farm,
    date_from: date | None = None,
    date_to: date | None = None,
) -> DashboardKpiOut:
    total_animals = (
        db.scalar(
            select(func.count(Animal.id)).where(Animal.farm_id == farm.id, Animal.is_archived.is_(False))
        )
        or 0
    )
    active_animals = (
        db.scalar(
            select(func.count(Animal.id)).where(
                Animal.farm_id == farm.id,
                Animal.is_archived.is_(False),
                Animal.status == "active",
            )
        )
        or 0
    )

    milk_stmt = select(func.coalesce(func.sum(MilkProduction.quantity_litres), 0)).where(
        MilkProduction.farm_id == farm.id
    )
    sales_stmt = select(
        func.coalesce(func.sum(MilkSale.quantity_litres), 0),
        func.coalesce(func.sum(MilkSale.total_amount), 0),
    ).where(MilkSale.farm_id == farm.id)
    pay_stmt = select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.farm_id == farm.id)
    feed_stmt = select(func.coalesce(func.sum(FeedExpense.total_cost), 0)).where(
        FeedExpense.farm_id == farm.id
    )
    other_stmt = select(func.coalesce(func.sum(OtherExpense.amount), 0)).where(
        OtherExpense.farm_id == farm.id
    )

    if date_from:
        milk_stmt = milk_stmt.where(MilkProduction.recorded_date >= date_from)
        sales_stmt = sales_stmt.where(MilkSale.sale_date >= date_from)
        pay_stmt = pay_stmt.where(Payment.payment_date >= date_from)
        feed_stmt = feed_stmt.where(FeedExpense.expense_date >= date_from)
        other_stmt = other_stmt.where(OtherExpense.expense_date >= date_from)
    if date_to:
        milk_stmt = milk_stmt.where(MilkProduction.recorded_date <= date_to)
        sales_stmt = sales_stmt.where(MilkSale.sale_date <= date_to)
        pay_stmt = pay_stmt.where(Payment.payment_date <= date_to)
        feed_stmt = feed_stmt.where(FeedExpense.expense_date <= date_to)
        other_stmt = other_stmt.where(OtherExpense.expense_date <= date_to)

    total_milk = _q2(Decimal(db.scalar(milk_stmt) or 0))
    today_milk = _q2(
        Decimal(
            db.scalar(
                select(func.coalesce(func.sum(MilkProduction.quantity_litres), 0)).where(
                    MilkProduction.farm_id == farm.id,
                    MilkProduction.recorded_date == date.today(),
                )
            )
            or 0
        )
    )

    sold_litres_raw, billed_raw = db.execute(sales_stmt).one()
    total_milk_sales_litres = _q2(Decimal(sold_litres_raw or 0))
    total_billed_income = _q2(Decimal(billed_raw or 0))
    total_cash_collected = _q2(Decimal(db.scalar(pay_stmt) or 0))
    outstanding_receivables = _q2(total_billed_income - total_cash_collected)

    total_feed = _q2(Decimal(db.scalar(feed_stmt) or 0))
    total_other = _q2(Decimal(db.scalar(other_stmt) or 0))
    total_expenses = _q2(total_feed + total_other)

    return DashboardKpiOut(
        total_animals=total_animals,
        active_animals=active_animals,
        total_milk_litres=total_milk,
        today_milk_litres=today_milk,
        total_milk_sales_litres=total_milk_sales_litres,
        total_billed_income=total_billed_income,
        total_cash_collected=total_cash_collected,
        outstanding_receivables=outstanding_receivables,
        total_feed_expenses=total_feed,
        total_other_expenses=total_other,
        total_expenses=total_expenses,
        net_profit=compute_net_profit(total_billed_income, total_expenses),
        net_cash_flow=compute_net_profit(total_cash_collected, total_expenses),
    )


def build_monthly_profit_loss(
    db: Session,
    farm: Farm,
    year: int | None = None,
) -> list[MonthlyProfitLossPoint]:
    buckets: dict[str, dict[str, Decimal]] = defaultdict(
        lambda: {"billed": ZERO, "cash": ZERO, "feed": ZERO, "other": ZERO}
    )

    for s in db.scalars(select(MilkSale).where(MilkSale.farm_id == farm.id)).all():
        if year and s.sale_date.year != year:
            continue
        buckets[s.sale_date.strftime("%Y-%m")]["billed"] += s.total_amount

    for p in db.scalars(select(Payment).where(Payment.farm_id == farm.id)).all():
        if year and p.payment_date.year != year:
            continue
        buckets[p.payment_date.strftime("%Y-%m")]["cash"] += p.amount

    for f in db.scalars(select(FeedExpense).where(FeedExpense.farm_id == farm.id)).all():
        if year and f.expense_date.year != year:
            continue
        buckets[f.expense_date.strftime("%Y-%m")]["feed"] += f.total_cost

    for o in db.scalars(select(OtherExpense).where(OtherExpense.farm_id == farm.id)).all():
        if year and o.expense_date.year != year:
            continue
        buckets[o.expense_date.strftime("%Y-%m")]["other"] += o.amount

    result: list[MonthlyProfitLossPoint] = []
    for month, vals in sorted(buckets.items()):
        billed = _q2(vals["billed"])
        cash = _q2(vals["cash"])
        feed = _q2(vals["feed"])
        other = _q2(vals["other"])
        tot_exp = _q2(feed + other)
        result.append(
            MonthlyProfitLossPoint(
                month=month,
                billed_income=billed,
                cash_collected=cash,
                feed_expenses=feed,
                other_expenses=other,
                total_expenses=tot_exp,
                net_profit=compute_net_profit(billed, tot_exp),
            )
        )
    return result


def build_animal_performance(db: Session, farm: Farm) -> list[AnimalPerformanceOut]:
    animals = list(
        db.scalars(select(Animal).where(Animal.farm_id == farm.id, Animal.is_archived.is_(False))).all()
    )
    milk_by_animal = dict(
        db.execute(
            select(MilkProduction.animal_id, func.coalesce(func.sum(MilkProduction.quantity_litres), 0))
            .where(MilkProduction.farm_id == farm.id)
            .group_by(MilkProduction.animal_id)
        ).all()
    )
    feed_by_animal = dict(
        db.execute(
            select(FeedExpense.animal_id, func.coalesce(func.sum(FeedExpense.total_cost), 0))
            .where(FeedExpense.farm_id == farm.id, FeedExpense.animal_id.is_not(None))
            .group_by(FeedExpense.animal_id)
        ).all()
    )
    other_by_animal = dict(
        db.execute(
            select(OtherExpense.animal_id, func.coalesce(func.sum(OtherExpense.amount), 0))
            .where(OtherExpense.farm_id == farm.id, OtherExpense.animal_id.is_not(None))
            .group_by(OtherExpense.animal_id)
        ).all()
    )

    items: list[AnimalPerformanceOut] = []
    for a in animals:
        milk = _q2(Decimal(milk_by_animal.get(a.id, 0)))
        exp = _q2(Decimal(feed_by_animal.get(a.id, 0)) + Decimal(other_by_animal.get(a.id, 0)))
        cpl = _q2(exp / milk) if milk > ZERO else None
        items.append(
            AnimalPerformanceOut(
                animal_id=a.id,
                animal_code=a.animal_code,
                animal_name=a.name,
                animal_type=a.animal_type,
                total_milk_litres=milk,
                allocated_expenses=exp,
                cost_per_litre=cpl,
            )
        )
    return sorted(items, key=lambda x: x.total_milk_litres, reverse=True)
