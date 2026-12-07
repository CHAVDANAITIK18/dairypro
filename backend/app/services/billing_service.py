import csv
import io
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

from fastapi import status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.adapters.payment_adapter import create_subscription_checkout
from app.core.exceptions import AppError, forbidden_error, not_found_error
from app.core.i18n import SupportedLanguage
from app.models.animal import Animal
from app.models.auth import Farm, User
from app.models.finance import FeedExpense, OtherExpense
from app.models.milk import MilkProduction
from app.models.platform import Advertisement
from app.models.sales import MilkSale
from app.services.auth_service import get_active_subscription

AdCategory = Literal["cattle_feed", "veterinary_products", "dairy_equipment", "animal_care"]

PLAN_CATALOG = [
    {
        "plan_code": "free",
        "name_gu": "મફત પ્લાન",
        "name_hi": "मुफ़्त प्लान",
        "name_en": "Free Plan",
        "price_inr": Decimal("0.00"),
        "max_animals": 15,
        "max_farms": 1,
        "advanced_analytics": False,
        "data_export": False,
    },
    {
        "plan_code": "premium_monthly",
        "name_gu": "પ્રીમિયમ માસિક",
        "name_hi": "प्रीमियम मासिक",
        "name_en": "Premium Monthly",
        "price_inr": Decimal("299.00"),
        "max_animals": 500,
        "max_farms": 10,
        "advanced_analytics": True,
        "data_export": True,
    },
    {
        "plan_code": "premium_yearly",
        "name_gu": "પ્રીમિયમ વાર્ષિક",
        "name_hi": "प्रीमियम वार्षिक",
        "name_en": "Premium Yearly",
        "price_inr": Decimal("2999.00"),
        "max_animals": 500,
        "max_farms": 10,
        "advanced_analytics": True,
        "data_export": True,
    },
]


def get_subscription_status(db: Session, user: User) -> dict[str, object]:
    sub = get_active_subscription(db, user.id)
    plan_code = sub.plan_code if sub else "free"
    max_animals = sub.max_animals if sub else 15
    max_farms = sub.max_farms if sub else 1
    is_premium = plan_code in ("premium_monthly", "premium_yearly")

    farm_ids = list(
        db.scalars(select(Farm.id).where(Farm.owner_id == user.id, Farm.is_archived.is_(False))).all()
    )
    animals_used = 0
    if farm_ids:
        animals_used = (
            db.scalar(
                select(func.count(Animal.id)).where(
                    Animal.farm_id.in_(farm_ids),
                    Animal.is_archived.is_(False),
                )
            )
            or 0
        )

    return {
        "plan_code": plan_code,
        "status": sub.status if sub else "active",
        "is_premium": is_premium,
        "max_animals": max_animals,
        "animals_used": animals_used,
        "max_farms": max_farms,
        "farms_used": len(farm_ids),
        "can_export_data": is_premium,
        "ends_at": sub.ends_at if sub else None,
    }


def require_premium_plan(db: Session, user: User, lang: SupportedLanguage) -> None:
    sub = get_active_subscription(db, user.id)
    if not sub or sub.plan_code == "free":
        raise AppError(
            status.HTTP_403_FORBIDDEN,
            "PLAN_UPGRADE_REQUIRED",
            "plan_limit_reached",
            lang,
            detail_override="Premium subscription is required for CSV/analytics export",
        )


def initiate_checkout(plan_code: str, lang: SupportedLanguage) -> None:
    gw_res = create_subscription_checkout(plan_code)
    if not gw_res.configured:
        raise AppError(
            status.HTTP_501_NOT_IMPLEMENTED,
            "PAYMENT_GATEWAY_NOT_CONFIGURED",
            "integration_not_configured",
            lang,
            detail_override=gw_res.message,
        )


def export_farm_csv(db: Session, farm: Farm) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Section", "Date", "Code/Ref", "Description", "Quantity/Litres", "Amount_INR"])

    for m, an in db.execute(
        select(MilkProduction, Animal)
        .join(Animal, MilkProduction.animal_id == Animal.id)
        .where(MilkProduction.farm_id == farm.id)
        .order_by(MilkProduction.recorded_date.desc())
    ).all():
        writer.writerow(
            [
                "MilkProduction",
                m.recorded_date.isoformat(),
                an.animal_code,
                f"{an.name} ({m.session})",
                str(m.quantity_litres),
                "",
            ]
        )

    for s in db.scalars(
        select(MilkSale).where(MilkSale.farm_id == farm.id).order_by(MilkSale.sale_date.desc())
    ).all():
        writer.writerow(
            [
                "MilkSale",
                s.sale_date.isoformat(),
                str(s.id)[:8],
                s.payment_status,
                str(s.quantity_litres),
                str(s.total_amount),
            ]
        )

    for f in db.scalars(
        select(FeedExpense).where(FeedExpense.farm_id == farm.id).order_by(FeedExpense.expense_date.desc())
    ).all():
        writer.writerow(
            [
                "FeedExpense",
                f.expense_date.isoformat(),
                f.feed_category,
                f.item_name,
                str(f.quantity_kg or ""),
                str(f.total_cost),
            ]
        )

    for o in db.scalars(
        select(OtherExpense).where(OtherExpense.farm_id == farm.id).order_by(OtherExpense.expense_date.desc())
    ).all():
        writer.writerow(["OtherExpense", o.expense_date.isoformat(), o.category, o.title, "", str(o.amount)])

    return buf.getvalue()


def list_active_ads(
    db: Session,
    placement: str = "dashboard_banner",
    lang: SupportedLanguage = "gu",
    state: str | None = None,
) -> list[dict[str, object]]:
    now = datetime.now(UTC)
    ads = list(
        db.scalars(
            select(Advertisement)
            .where(
                Advertisement.is_active.is_(True),
                Advertisement.placement == placement,
                Advertisement.starts_at <= now,
                Advertisement.ends_at >= now,
            )
            .order_by(Advertisement.created_at.desc())
        ).all()
    )

    result: list[dict[str, object]] = []
    for ad in ads:
        if state and ad.target_states and state not in ad.target_states:
            continue
        title = getattr(ad, f"title_{lang}", ad.title_gu) or ad.title_en
        body = getattr(ad, f"body_{lang}", ad.body_gu) or ad.body_en
        result.append(
            {
                "id": ad.id,
                "advertiser_name": ad.advertiser_name,
                "category": ad.category,
                "title": title,
                "body": body,
                "image_url": ad.image_url,
                "target_url": ad.target_url,
                "placement": ad.placement,
            }
        )
    return result


def create_advertisement(
    db: Session,
    user: User,
    payload: dict[str, object],
    lang: SupportedLanguage,
) -> Advertisement:
    if user.role != "admin":
        raise forbidden_error(lang)
    ad = Advertisement(**payload)
    db.add(ad)
    db.commit()
    db.refresh(ad)
    return ad


def track_ad_event(
    db: Session,
    ad_id: uuid.UUID,
    event_type: Literal["impression", "click"],
    lang: SupportedLanguage,
) -> dict[str, int]:
    ad = db.get(Advertisement, ad_id)
    if not ad:
        raise not_found_error(lang)
    if event_type == "impression":
        ad.impressions_count += 1
    else:
        ad.clicks_count += 1
    db.commit()
    return {"impressions_count": ad.impressions_count, "clicks_count": ad.clicks_count}
