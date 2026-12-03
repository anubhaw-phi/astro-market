"""FastAPI routes for BPHS Classical + Modern Knowledge Base and Active Dasha Insights."""

from datetime import datetime, timezone
from typing import Optional

from dateutil import parser as dt_parser
from fastapi import APIRouter, Depends, HTTPException, Query

from src.astro.ashtakavarga import compute_ashtakavarga
from src.astro.bhava_chalit import compute_bhava_chalit
from src.astro.bphs_reference import (
    evaluate_active_dasha_insights,
    load_bhavas_bphs,
    load_bphs_reference,
    load_grahas_bphs,
)
from src.astro.core import AstroEngine
from src.astro.dasha import get_running_dasha
from src.astro.shadbala import calculate_shadbala
from src.astro.time_utils import datetime_to_jd
from src.storage.app_db import AppDatabase, get_default_app_db_path

router = APIRouter(tags=["BPHS Reference"])


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


@router.get("/api/v1/bphs-reference")
@router.get("/api/bphs-reference")
def get_bphs_reference():
    """Returns the structured BPHS 12 Bhavas and 9 Grahas reference datasets."""
    try:
        return load_bphs_reference()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load BPHS reference: {exc}")


@router.get("/api/v1/kundalis/{kundali_id}/dasha-insights")
@router.get("/api/kundalis/{kundali_id}/dasha-insights")
def get_kundali_dasha_insights(
    kundali_id: str,
    as_of: Optional[str] = Query(None, description="Optional ISO UTC datetime for active Dasha evaluation"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Evaluates active Vimshottari Mahadasha + Antardasha Fruits & Caution Warnings for a Kundali."""
    k = db.get_kundali(kundali_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kundali not found")

    try:
        dt_utc = dt_parser.parse(k["datetime_utc"])
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=timezone.utc)
        target_dt = dt_parser.parse(as_of) if as_of else datetime.now(timezone.utc)
        if target_dt.tzinfo is None:
            target_dt = target_dt.replace(tzinfo=timezone.utc)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid datetime parameter: {exc}")

    ayanamsa_id = k.get("ayanamsa_id") or "lahiri_chitra_paksha"
    node_calc = k.get("node_calc") or "mean_node"

    state = engine.get_state(
        dt_utc,
        lat=k["lat"],
        lon=k["lon"],
        ayanamsa_id=ayanamsa_id,
        node_calc=node_calc,
    )
    running_dasha = get_running_dasha(
        birth_dt_utc=state.datetime_utc,
        moon_sidereal_lon=state.grahas["moon"].sidereal_lon,
        target_dt_utc=target_dt,
    )
    shadbala_report = calculate_shadbala(
        chart_state=state,
        dt_utc=dt_utc,
        lat=k["lat"],
        lon=k["lon"],
        ayanamsa_id=ayanamsa_id,
    )
    av_state = compute_ashtakavarga(
        ascendant_rashi=state.ascendant_rashi,
        graha_rashis={p: g.rashi for p, g in state.grahas.items()},
    )
    chalit_state = compute_bhava_chalit(
        jd_ut=datetime_to_jd(dt_utc),
        lat=k["lat"],
        lon=k["lon"],
        ayanamsa_val=state.ayanamsa_value,
        graha_longitudes={p: g.sidereal_lon for p, g in state.grahas.items()},
        graha_whole_sign_houses={p: g.house for p, g in state.grahas.items()},
    )

    chart_payload = {
        "state": state.model_dump(),
        "running_dasha": running_dasha.model_dump(),
        "shadbala": shadbala_report.model_dump(),
        "ashtakavarga": av_state.model_dump(),
        "bhava_chalit": chalit_state.model_dump(),
    }
    return evaluate_active_dasha_insights(
        chart_data=chart_payload,
        bhavas_json=load_bhavas_bphs(),
        grahas_json=load_grahas_bphs(),
    )
