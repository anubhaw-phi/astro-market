"""FastAPI routes for S7 Planetary & Bhava Strength (Shadbala, Bhava Bala, Ishta/Kashta)."""

from typing import Optional, Dict, Any, Literal
from datetime import datetime, timezone
from dateutil import parser as dt_parser
from fastapi import APIRouter, HTTPException, Depends, Query

from src.astro.core import AstroEngine
from src.astro.shadbala import calculate_shadbala, ShadbalaReport
from src.storage.app_db import AppDatabase, get_default_app_db_path

router = APIRouter(prefix="/api/v1", tags=["strength"])


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


@router.get("/kundalis/{kundali_id}/shadbala", response_model=ShadbalaReport)
def get_kundali_shadbala(
    kundali_id: str,
    shadbala_standard: Literal["bphs", "raman"] = Query(
        "bphs",
        description="Minimum requirement standard: 'bphs' (Sun=6.5 Rupas) or 'raman' (Sun=5.0 Rupas)",
    ),
    lang: str = Query("en", description="Language code: 'en' or 'hi'"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Computes comprehensive 6-fold Shadbala for 7 planets, Bhava Bala for 12 houses, and Ishta/Kashta Phala."""
    k = db.get_kundali(kundali_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kundali not found")

    try:
        dt_utc = dt_parser.parse(k["datetime_utc"])
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=timezone.utc)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid birth datetime: {e}")

    ayanamsa_id = k.get("ayanamsa_id") or "lahiri_chitra_paksha"
    node_calc = k.get("node_calc") or "mean_node"

    chart_state = engine.get_state(
        dt_utc,
        lat=k["lat"],
        lon=k["lon"],
        ayanamsa_id=ayanamsa_id,
        node_calc=node_calc,
    )

    report = calculate_shadbala(
        chart_state=chart_state,
        dt_utc=dt_utc,
        lat=k["lat"],
        lon=k["lon"],
        ayanamsa_id=ayanamsa_id,
        shadbala_standard=shadbala_standard,
        lang=lang,
    )

    return report
