from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_active_farm
from app.models.auth import Farm
from app.schemas.finance import AnimalPerformanceOut, DashboardKpiOut, MonthlyProfitLossPoint
from app.services import finance_service

router = APIRouter(prefix="/analytics", tags=["Income & Profit Analytics"])


@router.get("/dashboard", response_model=DashboardKpiOut)
def get_dashboard_kpis(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> DashboardKpiOut:
    return finance_service.build_dashboard_kpis(db, farm, date_from=date_from, date_to=date_to)


@router.get("/profit-loss", response_model=list[MonthlyProfitLossPoint])
def get_profit_loss(
    year: int | None = Query(default=None, ge=2000, le=2100),
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[MonthlyProfitLossPoint]:
    return finance_service.build_monthly_profit_loss(db, farm, year=year)


@router.get("/animal-performance", response_model=list[AnimalPerformanceOut])
def get_animal_performance(
    farm: Farm = Depends(get_active_farm),
    db: Session = Depends(get_db),
) -> list[AnimalPerformanceOut]:
    return finance_service.build_animal_performance(db, farm)
