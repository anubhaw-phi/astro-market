"""FastAPI routes for S5 Transits and Comprehensive Panchanga."""

from datetime import datetime, timezone
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query, Depends, Body
from dateutil import parser as dt_parser
from pydantic import BaseModel, Field

from src.astro.core import AstroEngine
from src.storage.app_db import AppDatabase, get_default_app_db_path
from src.astro.ashtakavarga import compute_ashtakavarga
from src.astro.transits import (
    compute_transit_state,
    generate_sade_sati_timeline,
    compute_bulk_transits,
    TransitChartState,
    SadeSatiPeriod,
    BulkTransitSummary,
)
from src.astro.panchanga_s5 import (
    calculate_comprehensive_panchanga,
    ComprehensivePanchangaState,
)

router = APIRouter(prefix="/api/v1", tags=["S5 Transits & Panchanga"])


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


class BulkTransitRequest(BaseModel):
    dates: List[str] = Field(..., description="List of ISO datetime strings")


@router.get("/kundalis/{kundali_id}/transits", response_model=TransitChartState)
def get_kundali_transits(
    kundali_id: str,
    datetime_str: Optional[str] = Query(None, description="Transit evaluation datetime (ISO). Defaults to now."),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Calculates Gochar transits from natal Lagna & Moon with Ashtakavarga bindus and double transits."""
    kundali = db.get_kundali(kundali_id)
    if not kundali:
        raise HTTPException(status_code=404, detail=f"Kundali '{kundali_id}' not found")

    # Evaluate target datetime
    if datetime_str:
        dt = dt_parser.parse(datetime_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = datetime.now(timezone.utc)

    # 1. Natal State
    natal_dt = dt_parser.parse(kundali["datetime_utc"])
    if natal_dt.tzinfo is None:
        natal_dt = natal_dt.replace(tzinfo=timezone.utc)
    natal_state = engine.get_state(
        natal_dt,
        lat=kundali["lat"],
        lon=kundali["lon"],
        ayanamsa_id=kundali.get("ayanamsa_id", "lahiri_chitra_paksha"),
        node_calc=kundali.get("node_calc", "mean_node"),
    )

    natal_lagna = natal_state.ascendant_rashi
    natal_moon = natal_state.grahas["moon"].rashi

    # 2. Natal Ashtakavarga
    graha_rashis = {p: g.rashi for p, g in natal_state.grahas.items()}
    av_state = compute_ashtakavarga(natal_lagna, graha_rashis)

    # 3. Compute Transit State
    transit_state = compute_transit_state(
        transit_dt_utc=dt,
        natal_lagna_rashi=natal_lagna,
        natal_moon_rashi=natal_moon,
        natal_ashtakavarga=av_state,
        lat=kundali["lat"],
        lon=kundali["lon"],
        node_calc=kundali.get("node_calc", "mean_node"),
    )

    return transit_state


@router.get("/kundalis/{kundali_id}/sade-sati", response_model=List[SadeSatiPeriod])
def get_kundali_sade_sati_timeline(
    kundali_id: str,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Returns lifetime Shani Sade Sati and Dhaiya (Small Panoti) periods checked against AstroSage."""
    kundali = db.get_kundali(kundali_id)
    if not kundali:
        raise HTTPException(status_code=404, detail=f"Kundali '{kundali_id}' not found")

    natal_dt = dt_parser.parse(kundali["datetime_utc"])
    if natal_dt.tzinfo is None:
        natal_dt = natal_dt.replace(tzinfo=timezone.utc)

    natal_state = engine.get_state(
        natal_dt,
        lat=kundali["lat"],
        lon=kundali["lon"],
        ayanamsa_id=kundali.get("ayanamsa_id", "lahiri_chitra_paksha"),
        node_calc=kundali.get("node_calc", "mean_node"),
    )

    natal_moon = natal_state.grahas["moon"].rashi
    timeline = generate_sade_sati_timeline(
        natal_moon_rashi=natal_moon,
        birth_dt_utc=natal_dt,
        years_forward=90,
        node_calc=kundali.get("node_calc", "mean_node"),
    )

    return timeline


@router.post("/kundalis/{kundali_id}/transits/bulk", response_model=List[BulkTransitSummary])
def get_bulk_transits(
    kundali_id: str,
    req: BulkTransitRequest = Body(...),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Evaluates rapid transit summaries across a list of dates."""
    kundali = db.get_kundali(kundali_id)
    if not kundali:
        raise HTTPException(status_code=404, detail=f"Kundali '{kundali_id}' not found")

    natal_dt = dt_parser.parse(kundali["datetime_utc"])
    natal_state = engine.get_state(natal_dt, lat=kundali["lat"], lon=kundali["lon"])

    return compute_bulk_transits(
        natal_lagna_rashi=natal_state.ascendant_rashi,
        natal_moon_rashi=natal_state.grahas["moon"].rashi,
        dates=req.dates,
        node_calc=kundali.get("node_calc", "mean_node"),
    )


@router.get("/kundalis/{kundali_id}/panchanga", response_model=ComprehensivePanchangaState)
def get_kundali_panchanga(
    kundali_id: str,
    datetime_str: Optional[str] = Query(None, description="Evaluation datetime (ISO). Defaults to now."),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Computes full Vedic Panchanga: Sunrise/Sunset, Tithi, Nakshatra, Yoga, Karana, Hora, Choghadiya, Rahu Kala, Abhijit, Tarabala, Chandrabala."""
    kundali = db.get_kundali(kundali_id)
    if not kundali:
        raise HTTPException(status_code=404, detail=f"Kundali '{kundali_id}' not found")

    if datetime_str:
        dt = dt_parser.parse(datetime_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = datetime.now(timezone.utc)

    # Natal state for Tarabala & Chandrabala
    natal_dt = dt_parser.parse(kundali["datetime_utc"])
    natal_state = engine.get_state(natal_dt, lat=kundali["lat"], lon=kundali["lon"])

    panchang_state = calculate_comprehensive_panchanga(
        dt_utc=dt,
        lat=kundali["lat"],
        lon=kundali["lon"],
        tz_str=kundali.get("timezone", "Asia/Kolkata"),
        natal_moon_nakshatra=natal_state.grahas["moon"].nakshatra,
        natal_moon_rashi=natal_state.grahas["moon"].rashi,
    )

    return panchang_state
