"""FastAPI routes for Mundane astrology: Sun Ingresses, Eclipses, and Lunations."""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field

from src.astro.mundane import find_sun_ingresses, find_eclipses, find_lunations

router = APIRouter(prefix="/api/v1/mundane", tags=["Mundane Astrology (S6)"])


@router.get("/ingresses")
def get_sun_ingresses(
    year: int = Query(..., description="Target Gregorian year (e.g. 2026)"),
    lat: float = Query(28.6139, description="Observer latitude (default New Delhi)"),
    lon: float = Query(77.2090, description="Observer longitude (default New Delhi)"),
    tz_str: str = Query("Asia/Kolkata", description="Observer timezone"),
    ayanamsa_id: str = Query("lahiri_chitra_paksha", description="Ayanamsa identifier"),
):
    """Calculates all 12 Sun sign ingresses (Surya Sankrantis) for the given year with charts."""
    return find_sun_ingresses(
        year=year,
        lat=lat,
        lon=lon,
        tz_str=tz_str,
        ayanamsa_id=ayanamsa_id,
    )


@router.get("/eclipses")
def get_eclipses(
    start_year: int = Query(..., description="Start year"),
    end_year: int = Query(..., description="End year"),
    lat: float = Query(28.6139, description="Observer latitude"),
    lon: float = Query(77.2090, description="Observer longitude"),
    tz_str: str = Query("Asia/Kolkata", description="Observer timezone"),
    ayanamsa_id: str = Query("lahiri_chitra_paksha", description="Ayanamsa identifier"),
):
    """Calculates all solar and lunar eclipses between start_year and end_year with chart cast at greatest eclipse."""
    return find_eclipses(
        start_year=start_year,
        end_year=end_year,
        lat=lat,
        lon=lon,
        tz_str=tz_str,
        ayanamsa_id=ayanamsa_id,
    )


@router.get("/lunations")
def get_lunations(
    start_year: int = Query(..., description="Start year"),
    end_year: int = Query(..., description="End year"),
    lat: float = Query(28.6139, description="Observer latitude"),
    lon: float = Query(77.2090, description="Observer longitude"),
    tz_str: str = Query("Asia/Kolkata", description="Observer timezone"),
    ayanamsa_id: str = Query("lahiri_chitra_paksha", description="Ayanamsa identifier"),
):
    """Calculates all New Moons (Amavasya) and Full Moons (Purnima) between start_year and end_year."""
    return find_lunations(
        start_year=start_year,
        end_year=end_year,
        lat=lat,
        lon=lon,
        tz_str=tz_str,
        ayanamsa_id=ayanamsa_id,
    )
