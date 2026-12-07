import uuid
from collections import defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, not_found_error
from app.core.i18n import SupportedLanguage
from app.models.auth import Farm
from app.models.sales import Customer, MilkSale, Payment
from app.schemas.sales import (
    CustomerCreate,
    CustomerOut,
    CustomerSalesSummary,
    CustomerUpdate,
    DailySalesSummary,
    MilkSaleCreate,
    MilkSaleOut,
    MilkSaleUpdate,
    MonthlySalesSummary,
    PaymentCreate,
    PaymentOut,
    PaymentStatus,
    SalesReportsOut,
)

ZERO = Decimal("0.00")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_sale_total(quantity_litres: Decimal, rate_per_litre: Decimal) -> Decimal:
    """Compute Total Amount = Milk Quantity * Rate Per Litre rounded to paise."""
    return _q2(quantity_litres * rate_per_litre)


def resolve_payment_status(total_amount: Decimal, paid_amount: Decimal) -> PaymentStatus:
    """Derive payment status cleanly from total vs paid amount."""
    if paid_amount <= ZERO:
        return "pending"
    if paid_amount < total_amount:
        return "partial"
    return "paid"


def _get_customer_in_farm(
    db: Session,
    farm: Farm,
    customer_id: uuid.UUID,
    lang: SupportedLanguage,
) -> Customer:
    customer = db.scalars(
        select(Customer).where(Customer.id == customer_id, Customer.farm_id == farm.id)
    ).first()
    if not customer:
        raise not_found_error(lang)
    return customer


def list_customers(db: Session, farm: Farm, include_archived: bool = False) -> list[CustomerOut]:
    stmt = select(Customer).where(Customer.farm_id == farm.id)
    if not include_archived:
        stmt = stmt.where(Customer.is_archived.is_(False))
    customers = list(db.scalars(stmt.order_by(Customer.name.asc())).all())

    sales_totals = dict(
        db.execute(
            select(MilkSale.customer_id, func.coalesce(func.sum(MilkSale.total_amount), 0))
            .where(MilkSale.farm_id == farm.id)
            .group_by(MilkSale.customer_id)
        ).all()
    )
    payment_totals = dict(
        db.execute(
            select(Payment.customer_id, func.coalesce(func.sum(Payment.amount), 0))
            .where(Payment.farm_id == farm.id)
            .group_by(Payment.customer_id)
        ).all()
    )

    result: list[CustomerOut] = []
    for cust in customers:
        billed = _q2(Decimal(sales_totals.get(cust.id, 0)))
        paid = _q2(Decimal(payment_totals.get(cust.id, 0)))
        out = CustomerOut.model_validate(cust)
        out.total_billed = billed
        out.total_paid = paid
        out.outstanding_balance = _q2(billed - paid)
        result.append(out)
    return result


def create_customer(db: Session, farm: Farm, payload: CustomerCreate) -> CustomerOut:
    cust = Customer(
        farm_id=farm.id,
        name=payload.name.strip(),
        phone=payload.phone.strip() if payload.phone else None,
        address=payload.address.strip() if payload.address else None,
        customer_type=payload.customer_type,
        default_rate_per_litre=payload.default_rate_per_litre,
    )
    db.add(cust)
    db.commit()
    db.refresh(cust)
    return CustomerOut.model_validate(cust)


def update_customer(
    db: Session,
    farm: Farm,
    customer_id: uuid.UUID,
    payload: CustomerUpdate,
    lang: SupportedLanguage,
) -> CustomerOut:
    cust = _get_customer_in_farm(db, farm, customer_id, lang)
    for key, value in payload.model_dump(exclude_unset=True).items():
        if isinstance(value, str):
            value = value.strip()
        setattr(cust, key, value)
    db.commit()
    db.refresh(cust)
    return CustomerOut.model_validate(cust)


def archive_customer(
    db: Session,
    farm: Farm,
    customer_id: uuid.UUID,
    lang: SupportedLanguage,
) -> CustomerOut:
    cust = _get_customer_in_farm(db, farm, customer_id, lang)
    cust.is_archived = True
    db.commit()
    db.refresh(cust)
    return CustomerOut.model_validate(cust)


def _sale_to_out(sale: MilkSale, customer_name: str | None) -> MilkSaleOut:
    return MilkSaleOut(
        id=sale.id,
        farm_id=sale.farm_id,
        customer_id=sale.customer_id,
        customer_name=customer_name,
        sale_date=sale.sale_date,
        session=sale.session,
        quantity_litres=sale.quantity_litres,
        rate_per_litre=sale.rate_per_litre,
        total_amount=sale.total_amount,
        paid_amount=sale.paid_amount,
        payment_status=sale.payment_status,  # type: ignore[arg-type]
        notes=sale.notes,
        created_at=sale.created_at,
        updated_at=sale.updated_at,
    )


def list_milk_sales(
    db: Session,
    farm: Farm,
    date_from: date | None = None,
    date_to: date | None = None,
    customer_id: uuid.UUID | None = None,
    payment_status: str | None = None,
) -> list[MilkSaleOut]:
    stmt = (
        select(MilkSale, Customer.name)
        .join(Customer, MilkSale.customer_id == Customer.id)
        .where(MilkSale.farm_id == farm.id)
    )
    if date_from:
        stmt = stmt.where(MilkSale.sale_date >= date_from)
    if date_to:
        stmt = stmt.where(MilkSale.sale_date <= date_to)
    if customer_id:
        stmt = stmt.where(MilkSale.customer_id == customer_id)
    if payment_status:
        stmt = stmt.where(MilkSale.payment_status == payment_status)

    stmt = stmt.order_by(MilkSale.sale_date.desc(), MilkSale.created_at.desc())
    return [_sale_to_out(sale, cname) for sale, cname in db.execute(stmt).all()]


def create_milk_sale(
    db: Session,
    farm: Farm,
    payload: MilkSaleCreate,
    lang: SupportedLanguage,
) -> MilkSaleOut:
    customer = _get_customer_in_farm(db, farm, payload.customer_id, lang)
    qty = _q2(payload.quantity_litres)
    rate = _q2(payload.rate_per_litre)
    total = compute_sale_total(qty, rate)

    sale = MilkSale(
        farm_id=farm.id,
        customer_id=customer.id,
        sale_date=payload.sale_date,
        session=payload.session,
        quantity_litres=qty,
        rate_per_litre=rate,
        total_amount=total,
        paid_amount=ZERO,
        payment_status="pending",
        notes=payload.notes,
    )
    db.add(sale)
    db.commit()
    db.refresh(sale)
    return _sale_to_out(sale, customer.name)


def update_milk_sale(
    db: Session,
    farm: Farm,
    sale_id: uuid.UUID,
    payload: MilkSaleUpdate,
    lang: SupportedLanguage,
) -> MilkSaleOut:
    sale = db.scalars(select(MilkSale).where(MilkSale.id == sale_id, MilkSale.farm_id == farm.id)).first()
    if not sale:
        raise not_found_error(lang)

    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(sale, key, value)

    sale.quantity_litres = _q2(sale.quantity_litres)
    sale.rate_per_litre = _q2(sale.rate_per_litre)
    sale.total_amount = compute_sale_total(sale.quantity_litres, sale.rate_per_litre)
    sale.payment_status = resolve_payment_status(sale.total_amount, sale.paid_amount)

    db.commit()
    db.refresh(sale)
    cust = db.get(Customer, sale.customer_id)
    return _sale_to_out(sale, cust.name if cust else None)


def list_payments(
    db: Session,
    farm: Farm,
    customer_id: uuid.UUID | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[PaymentOut]:
    stmt = (
        select(Payment, Customer.name)
        .join(Customer, Payment.customer_id == Customer.id)
        .where(Payment.farm_id == farm.id)
    )
    if customer_id:
        stmt = stmt.where(Payment.customer_id == customer_id)
    if date_from:
        stmt = stmt.where(Payment.payment_date >= date_from)
    if date_to:
        stmt = stmt.where(Payment.payment_date <= date_to)

    stmt = stmt.order_by(Payment.payment_date.desc(), Payment.created_at.desc())
    result: list[PaymentOut] = []
    for pay, cname in db.execute(stmt).all():
        out = PaymentOut.model_validate(pay)
        out.customer_name = cname
        result.append(out)
    return result


def record_payment(
    db: Session,
    farm: Farm,
    payload: PaymentCreate,
    lang: SupportedLanguage,
) -> PaymentOut:
    customer = _get_customer_in_farm(db, farm, payload.customer_id, lang)
    amount = _q2(payload.amount)

    if payload.milk_sale_id is not None:
        sale = db.scalars(
            select(MilkSale).where(
                MilkSale.id == payload.milk_sale_id,
                MilkSale.farm_id == farm.id,
            )
        ).first()
        if not sale:
            raise not_found_error(lang)
        if sale.customer_id != customer.id:
            raise AppError(
                status.HTTP_400_BAD_REQUEST,
                "CUSTOMER_MISMATCH",
                "customer_mismatch",
                lang,
            )
        remaining = _q2(sale.total_amount - sale.paid_amount)
        if amount > remaining:
            raise AppError(
                status.HTTP_400_BAD_REQUEST,
                "INVALID_PAYMENT_ALLOCATION",
                "invalid_payment_allocation",
                lang,
            )
        sale.paid_amount = _q2(sale.paid_amount + amount)
        sale.payment_status = resolve_payment_status(sale.total_amount, sale.paid_amount)
    else:
        # Allocate FIFO across open sales of this customer so sale statuses stay accurate
        open_sales = list(
            db.scalars(
                select(MilkSale)
                .where(
                    MilkSale.farm_id == farm.id,
                    MilkSale.customer_id == customer.id,
                    MilkSale.payment_status.in_(["pending", "partial"]),
                )
                .order_by(MilkSale.sale_date.asc(), MilkSale.created_at.asc())
            ).all()
        )
        leftover = amount
        for sale in open_sales:
            if leftover <= ZERO:
                break
            due = _q2(sale.total_amount - sale.paid_amount)
            if due <= ZERO:
                continue
            applied = min(leftover, due)
            sale.paid_amount = _q2(sale.paid_amount + applied)
            sale.payment_status = resolve_payment_status(sale.total_amount, sale.paid_amount)
            leftover = _q2(leftover - applied)

    payment = Payment(
        farm_id=farm.id,
        customer_id=customer.id,
        milk_sale_id=payload.milk_sale_id,
        payment_date=payload.payment_date,
        amount=amount,
        payment_method=payload.payment_method,
        reference_number=payload.reference_number.strip() if payload.reference_number else None,
        notes=payload.notes,
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)

    out = PaymentOut.model_validate(payment)
    out.customer_name = customer.name
    return out


def build_sales_reports(
    db: Session,
    farm: Farm,
    date_from: date | None = None,
    date_to: date | None = None,
) -> SalesReportsOut:
    sales_stmt = (
        select(MilkSale, Customer.name)
        .join(Customer, MilkSale.customer_id == Customer.id)
        .where(MilkSale.farm_id == farm.id)
    )
    payments_stmt = select(Payment).where(Payment.farm_id == farm.id)

    if date_from:
        sales_stmt = sales_stmt.where(MilkSale.sale_date >= date_from)
        payments_stmt = payments_stmt.where(Payment.payment_date >= date_from)
    if date_to:
        sales_stmt = sales_stmt.where(MilkSale.sale_date <= date_to)
        payments_stmt = payments_stmt.where(Payment.payment_date <= date_to)

    sales_rows = db.execute(sales_stmt).all()
    payments_rows = db.scalars(payments_stmt).all()

    total_litres = ZERO
    total_billed = ZERO
    daily_map: dict[date, dict[str, Decimal]] = defaultdict(lambda: {"qty": ZERO, "amount": ZERO})
    monthly_map: dict[str, dict[str, Decimal]] = defaultdict(lambda: {"qty": ZERO, "amount": ZERO})
    cust_map: dict[uuid.UUID, dict[str, object]] = {}

    for sale, cname in sales_rows:
        total_litres += sale.quantity_litres
        total_billed += sale.total_amount

        daily_map[sale.sale_date]["qty"] += sale.quantity_litres
        daily_map[sale.sale_date]["amount"] += sale.total_amount

        m_key = sale.sale_date.strftime("%Y-%m")
        monthly_map[m_key]["qty"] += sale.quantity_litres
        monthly_map[m_key]["amount"] += sale.total_amount

        if sale.customer_id not in cust_map:
            cust_map[sale.customer_id] = {
                "name": cname,
                "litres": ZERO,
                "billed": ZERO,
                "paid": ZERO,
            }
        cust_map[sale.customer_id]["litres"] = (
            cust_map[sale.customer_id]["litres"] + sale.quantity_litres  # type: ignore[operator]
        )
        cust_map[sale.customer_id]["billed"] = (
            cust_map[sale.customer_id]["billed"] + sale.total_amount  # type: ignore[operator]
        )

    total_collected = ZERO
    for pay in payments_rows:
        total_collected += pay.amount
        if pay.customer_id in cust_map:
            cust_map[pay.customer_id]["paid"] = (
                cust_map[pay.customer_id]["paid"] + pay.amount  # type: ignore[operator]
            )

    total_billed = _q2(total_billed)
    total_collected = _q2(total_collected)
    total_outstanding = _q2(total_billed - total_collected)

    daily = [
        DailySalesSummary(
            date=d,
            quantity_litres=_q2(vals["qty"]),
            total_amount=_q2(vals["amount"]),
        )
        for d, vals in sorted(daily_map.items())
    ]
    monthly = [
        MonthlySalesSummary(
            month=m,
            quantity_litres=_q2(vals["qty"]),
            total_amount=_q2(vals["amount"]),
        )
        for m, vals in sorted(monthly_map.items())
    ]
    by_customer = sorted(
        [
            CustomerSalesSummary(
                customer_id=cid,
                customer_name=str(info["name"]),
                total_litres=_q2(info["litres"]),  # type: ignore[arg-type]
                total_billed=_q2(info["billed"]),  # type: ignore[arg-type]
                total_paid=_q2(info["paid"]),  # type: ignore[arg-type]
                outstanding_balance=_q2(info["billed"] - info["paid"]),  # type: ignore[operator]
            )
            for cid, info in cust_map.items()
        ],
        key=lambda item: item.total_billed,
        reverse=True,
    )

    return SalesReportsOut(
        total_litres=_q2(total_litres),
        total_billed=total_billed,
        total_collected=total_collected,
        total_outstanding=total_outstanding,
        daily=daily,
        monthly=monthly,
        by_customer=by_customer,
    )
