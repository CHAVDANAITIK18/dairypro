from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import api_router
from app.core.config import settings


def create_app() -> FastAPI:
    """Create and configure the DairyPro FastAPI application."""
    application = FastAPI(
        title=f"{settings.app_name} API",
        description=f"{settings.app_tagline} — Complete Dairy Management System REST API",
        version="0.4.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    settings.upload_path.mkdir(parents=True, exist_ok=True)
    application.mount("/uploads", StaticFiles(directory=str(settings.upload_path)), name="uploads")

    application.include_router(api_router, prefix="/api/v1")
    return application


app = create_app()
