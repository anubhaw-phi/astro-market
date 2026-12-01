"""Varshaphal API Routes (Human Extras Step 3).

Provides endpoints for calculating Annual Solar Return charts, Muntha, Panchadhikaris,
Varsheshwara, Mudda Dasha, and Tajika Yogas according to classical Tajika texts.
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from dateutil import parser as dt_parser

from src.astro.core import AstroEngine
from src.astro.varshaphal import (
    calculate_varshaphal,
    VarshaphalReport,
)
from src.storage.app_db import AppDatabase, get_default_app_db_path


router = APIRouter(prefix="/api/v1", tags=["varshaphal"])


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


class VarshaphalCalculateRequest(BaseModel):
    natal_datetime: str = Field(..., description="ISO 8601 string of natal birth time (local or UTC)")
    target_year: int = Field(..., description="Year for which annual return is computed, e.g. 2026")
    lat: float = Field(..., description="Latitude of birth/return place")
    lon: float = Field(..., description="Longitude of birth/return place")
    timezone: str = Field("Asia/Kolkata", description="IANA timezone name, e.g. Asia/Kolkata")
    method: str = Field("tropical_return", description="'tropical_return' (AstroSage 14:51) or 'sidereal_return' (15:11)")


@router.get("/kundalis/{kundali_id}/varshaphal", response_model=VarshaphalReport)
def get_kundali_varshaphal(
    kundali_id: str,
    year: int = Query(2026, description="Target year for solar return"),
    method: str = Query("tropical_return", description="Solar return calculation method ('tropical_return' or 'sidereal_return')"),
    mudda_start_rule: str = Query("sun_fixed", description="Mudda start rule: 'sun_fixed' (AstroSage) or 'varsha_moon_nakshatra' (BPHS Ch 82)"),
    tz: Optional[str] = Query(None, description="Timezone override; defaults to Kundali's timezone"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Calculates Varshaphal (Annual Solar Return) for a saved Kundali."""
    record = db.get_kundali(kundali_id)
    if not record:
        raise HTTPException(status_code=404, detail="Kundali not found")

    active_tz = tz or record.get("timezone") or "Asia/Kolkata"
    natal_dt = dt_parser.parse(record["datetime_utc"])
    if natal_dt.tzinfo is None:
        natal_dt = natal_dt.replace(tzinfo=timezone.utc)

    try:
        report = calculate_varshaphal(
            natal_dt_utc=natal_dt,
            target_year=year,
            lat=record["lat"],
            lon=record["lon"],
            active_tz=active_tz,
            engine=engine,
            method=method,
            mudda_start_rule=mudda_start_rule,
        )
        return report
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Varshaphal calculation error: {str(e)}")


@router.post("/varshaphal/calculate", response_model=VarshaphalReport)
def calculate_custom_varshaphal(
    payload: VarshaphalCalculateRequest,
    engine: AstroEngine = Depends(get_engine),
):
    """Calculates Varshaphal from arbitrary coordinates and natal datetime."""
    natal_dt = dt_parser.parse(payload.natal_datetime)
    if natal_dt.tzinfo is None:
        natal_dt = natal_dt.replace(tzinfo=timezone.utc)

    try:
        report = calculate_varshaphal(
            natal_dt_utc=natal_dt,
            target_year=payload.target_year,
            lat=payload.lat,
            lon=payload.lon,
            active_tz=payload.timezone,
            engine=engine,
            method=payload.method,
        )
        return report
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Varshaphal calculation error: {str(e)}")


@router.get("/varshaphal/methods")
def list_varshaphal_methods():
    """Lists available solar return epoch calculation methods and their sources."""
    return [
        {
            "id": "tropical_return",
            "name": "Tropical Sun Return Convention (Matches AstroSage 14:51)",
            "source": "AstroSage Engine convention / B.V. Raman Varshaphal",
            "description": "Calculates epoch matching Sun return to natal tropical position; matches AstroSage PDF 2026 return at 14:51:10 IST within 7.3 seconds.",
            "is_default": True,
        },
        {
            "id": "sidereal_return",
            "name": "Sidereal Sun Longitude Return (15:11)",
            "source": "Tajika Neelakanthi & Swiss Ephemeris exact sidereal root-finding",
            "description": "Locates the exact second when sidereal Sun returns to its exact natal sidereal longitude. Differs by ~20.8 min due to annual precession.",
            "is_default": False,
        },
    ]
