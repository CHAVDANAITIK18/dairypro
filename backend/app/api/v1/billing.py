import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_active_farm, get_current_user, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import Farm, User
from app.services import billing_service

router = APIRouter(tags=["Subscriptions & Advertisements"])


class PlanOut(BaseModel):
    plan_code: str
    name_gu: str
    name_hi: str
    name_en: str
    price_inr: Decimal
    max_animals: int
    max_farms: int
    advanced_analytics: bool
    data_export: bool


class SubscriptionMeOut(BaseModel):
    plan_code: str
    status: str
    is_premium: bool
    max_animals: int
    animals_used: int
    max_farms: int
    farms_used: int
    can_export_data: bool
    ends_at: datetime | None


class CheckoutPayload(BaseModel):
    plan_code: Literal["premium_monthly", "premium_yearly"]


class AdCreatePayload(BaseModel):
    advertiser_name: str = Field(min_length=1, max_length=150)
    category: billing_service.AdCategory
    title_gu: str = Field(min_length=1, max_length=160)
    title_hi: str = Field(min_length=1, max_length=160)
    title_en: str = Field(min_length=1, max_length=160)
    body_gu: str | None = None
    body_hi: str | None = None
    body_en: str | None = None
    image_url: str | None = None
    target_url: str | None = None
    placement: str = Field(default="dashboard_banner", max_length=30)
    target_states: list[str] = Field(default_factory=list)
    starts_at: datetime
    ends_at: datetime


class AdEventPayload(BaseModel):
    event_type: Literal["impression", "click"]


@router.get("/subscriptions/plans", response_model=list[PlanOut])
def list_plans() -> list[PlanOut]:
    return [PlanOut(**p) for p in billing_service.PLAN_CATALOG]


@router.get("/subscriptions/me", response_model=SubscriptionMeOut)
def get_my_subscription(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SubscriptionMeOut:
    data = billing_service.get_subscription_status(db, current_user)
    return SubscriptionMeOut(**data)


@router.post("/subscriptions/checkout")
def checkout_subscription(
    payload: CheckoutPayload,
    current_user: User = Depends(get_current_user),
    lang: SupportedLanguage = Depends(get_lang),
) -> None:
    _ = current_user
    billing_service.initiate_checkout(payload.plan_code, lang)


@router.get("/analytics/export")
def export_analytics_csv(
    farm: Farm = Depends(get_active_farm),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> Response:
    billing_service.require_premium_plan(db, current_user, lang)
    csv_text = billing_service.export_farm_csv(db, farm)
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="dairypro_{farm.id}.csv"'},
    )


@router.get("/ads")
def list_ads(
    placement: str = Query(default="dashboard_banner"),
    state: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> list[dict[str, object]]:
    _ = current_user
    return billing_service.list_active_ads(db, placement=placement, lang=lang, state=state)


@router.post("/ads", status_code=status.HTTP_201_CREATED)
def create_ad(
    payload: AdCreatePayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> dict[str, object]:
    ad = billing_service.create_advertisement(db, current_user, payload.model_dump(), lang)
    return {"id": ad.id, "advertiser_name": ad.advertiser_name, "category": ad.category}


@router.post("/ads/{ad_id}/event")
def track_ad_event(
    ad_id: uuid.UUID,
    payload: AdEventPayload,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    lang: SupportedLanguage = Depends(get_lang),
) -> dict[str, int]:
    _ = current_user
    return billing_service.track_ad_event(db, ad_id, payload.event_type, lang)
