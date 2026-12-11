"""FastAPI routes for offline place search and timezone lookup."""

from typing import List, Literal, Optional
from fastapi import APIRouter, Query, HTTPException, Depends

from src.storage.places_db import PlacesDatabase, get_default_places_db_path
from src.api.schemas import PlaceResponse, TimezoneLookupResponse

router = APIRouter(prefix="/api/v1/places", tags=["places"])


def get_places_db() -> PlacesDatabase:
    return PlacesDatabase(get_default_places_db_path())


@router.get("", response_model=List[PlaceResponse])
def search_places(
    q: str = Query(..., min_length=2, description="Place search query (e.g. 'Kolkata', 'New York')"),
    limit: int = Query(20, ge=1, le=100, description="Max results"),
    mode: Literal["auto", "local", "online"] = Query("auto", description="Search mode: auto (hybrid), local (offline DB), or online (Photon)"),
    db: PlacesDatabase = Depends(get_places_db),
):
    """Searches places using offline GeoNames database, online Photon geocoder, or hybrid auto mode."""
    try:
        return db.search_places(query=q, limit=limit, mode=mode)
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=str(e))


@router.get("/timezone", response_model=TimezoneLookupResponse)
def lookup_timezone(
    lat: float = Query(..., ge=-90.0, le=90.0),
    lon: float = Query(..., ge=-180.0, le=180.0),
    db: PlacesDatabase = Depends(get_places_db),
):
    """Resolves IANA timezone identifier for arbitrary latitude and longitude using timezonefinder."""
    tz = db.get_timezone_for_coordinates(lat=lat, lon=lon)
    return {"latitude": lat, "longitude": lon, "timezone": tz}
