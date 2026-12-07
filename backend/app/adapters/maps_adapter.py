import math
from typing import Literal

import httpx
from pydantic import BaseModel

from app.core.config import settings
from app.core.i18n import SupportedLanguage, translate


class VetClinicOut(BaseModel):
    name: str
    address: str | None = None
    phone_number: str | None = None
    distance_km: float | None = None
    latitude: float
    longitude: float
    maps_url: str
    rating: float | None = None


class NearbyVetResponse(BaseModel):
    status: Literal["ok", "not_configured", "upstream_error"]
    provider: str = "google_maps_places"
    message: str
    setup_instructions: str | None = None
    results: list[VetClinicOut] = []


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in kilometers between two coordinates."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return round(2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 2)


def search_nearby_veterinary(
    latitude: float,
    longitude: float,
    radius_km: float = 15.0,
    lang: SupportedLanguage = "gu",
) -> NearbyVetResponse:
    """Query Google Maps Places API for real veterinary clinics, or return honest unconfigured state."""
    api_key = settings.google_maps_api_key.strip()
    if not api_key:
        return NearbyVetResponse(
            status="not_configured",
            message=translate("integration_not_configured", lang),
            setup_instructions=(
                "Configure GOOGLE_MAPS_API_KEY in .env with Google Maps Places API enabled "
                "to load real nearby veterinary doctors and animal hospitals."
            ),
            results=[],
        )

    radius_meters = min(max(int(radius_km * 1000), 500), 50000)
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(
                "https://maps.googleapis.com/maps/api/place/nearbysearch/json",
                params={
                    "location": f"{latitude},{longitude}",
                    "radius": radius_meters,
                    "type": "veterinary_care",
                    "key": api_key,
                },
            )
            resp.raise_for_status()
            payload = resp.json()
    except httpx.HTTPError as exc:
        return NearbyVetResponse(
            status="upstream_error",
            message=f"Unable to reach Google Maps Places API: {exc}",
            results=[],
        )

    places = payload.get("results", [])
    clinics: list[VetClinicOut] = []
    for place in places[:20]:
        loc = place.get("geometry", {}).get("location", {})
        plat = loc.get("lat")
        plng = loc.get("lng")
        if plat is None or plng is None:
            continue
        place_id = place.get("place_id", "")
        maps_url = (
            f"https://www.google.com/maps/place/?q=place_id:{place_id}"
            if place_id
            else f"https://www.google.com/maps/search/?api=1&query={plat},{plng}"
        )
        clinics.append(
            VetClinicOut(
                name=place.get("name", "Veterinary Clinic"),
                address=place.get("vicinity") or place.get("formatted_address"),
                phone_number=place.get("formatted_phone_number"),
                distance_km=haversine_km(latitude, longitude, float(plat), float(plng)),
                latitude=float(plat),
                longitude=float(plng),
                maps_url=maps_url,
                rating=place.get("rating"),
            )
        )

    clinics.sort(key=lambda c: c.distance_km if c.distance_km is not None else 9999.0)
    return NearbyVetResponse(
        status="ok",
        message="OK",
        results=clinics,
    )
