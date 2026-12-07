from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    animals,
    auth,
    billing,
    breeding,
    expenses,
    farms,
    health,
    health_records,
    id_card,
    milk,
    notifications,
    sales,
    veterinary,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(farms.router)
api_router.include_router(animals.router)
api_router.include_router(id_card.router)
api_router.include_router(milk.router)
api_router.include_router(sales.router)
api_router.include_router(breeding.router)
api_router.include_router(health_records.router)
api_router.include_router(expenses.router)
api_router.include_router(analytics.router)
api_router.include_router(veterinary.router)
api_router.include_router(notifications.router)
api_router.include_router(billing.router)
