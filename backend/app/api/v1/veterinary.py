from fastapi import APIRouter, Depends, Query

from app.adapters.maps_adapter import NearbyVetResponse, search_nearby_veterinary
from app.core.deps import get_active_farm, get_lang
from app.core.i18n import SupportedLanguage
from app.models.auth import Farm

router = APIRouter(prefix="/veterinary", tags=["Nearby Veterinary Services"])


@router.get("/nearby", response_model=NearbyVetResponse)
def get_nearby_veterinary(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    radius_km: float = Query(default=15.0, ge=1, le=50),
    farm: Farm = Depends(get_active_farm),
    lang: SupportedLanguage = Depends(get_lang),
) -> NearbyVetResponse:
    target_lat = lat if lat is not None else float(farm.latitude or 21.5222)
    target_lng = lng if lng is not None else float(farm.longitude or 70.4579)
    return search_nearby_veterinary(
        latitude=target_lat,
        longitude=target_lng,
        radius_km=radius_km,
        lang=lang,
    )
