"""FastAPI routes for BPHS Classical + Modern Knowledge Base and Active Dasha Insights."""

from datetime import datetime, timezone
from typing import Literal, Optional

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
from src.api.dependencies import get_engine
from src.astro.core import AstroEngine
from src.astro.dasha import get_running_dasha
from src.astro.rule_engine import match_rules
from src.astro.shadbala import calculate_shadbala
from src.astro.time_utils import datetime_to_jd
from src.storage.app_db import AppDatabase, get_default_app_db_path

router = APIRouter(tags=["BPHS Reference"])


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


def _compute_kundali_dasha_insights(
    kundali_id: str,
    target_dt_str: Optional[str],
    system: str,
    max_level: int,
    lineage_csv: Optional[str],
    db: AppDatabase,
    engine: AstroEngine,
    lang: str = "en",
):
    k = db.get_kundali(kundali_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kundali not found")

    try:
        dt_utc = dt_parser.parse(k["datetime_utc"])
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=timezone.utc)
        target_dt = dt_parser.parse(target_dt_str) if target_dt_str else datetime.now(timezone.utc)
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

    lineage_override = (
        [part.strip() for part in lineage_csv.split(",") if part.strip()]
        if lineage_csv
        else None
    )

    result = evaluate_active_dasha_insights(
        chart_data=chart_payload,
        bhavas_json=load_bhavas_bphs(),
        grahas_json=load_grahas_bphs(),
        system=system,
        max_level=max_level,
        target_dt_utc=target_dt,
        lineage_override=lineage_override,
        lang=lang,
    )
    result["target_datetime"] = target_dt.isoformat()
    return result


def _match_kundali_classical_rules(
    kundali_id: str,
    question: str,
    is_prashna: bool,
    lang: str,
    limit: int,
    db: AppDatabase,
    engine: AstroEngine,
) -> dict:
    """Compute chart state for a Kundali and run deterministic classical rule matching."""
    k = db.get_kundali(kundali_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kundali not found")

    try:
        dt_utc = dt_parser.parse(k["datetime_utc"])
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=timezone.utc)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid Kundali datetime_utc: {exc}")

    state = engine.get_state(
        dt_utc,
        lat=k["lat"],
        lon=k["lon"],
        ayanamsa_id=k.get("ayanamsa_id") or "lahiri_chitra_paksha",
        node_calc=k.get("node_calc") or "mean_node",
    )
    state_dump = state.model_dump()
    try:
        from src.astro.charakarakas import compute_charakarakas

        ck_input = {
            p: (g.rashi, g.degree_in_rashi)
            for p, g in state.grahas.items()
            if p not in ("rahu", "ketu")
        }
        ck_res = compute_charakarakas(ck_input)
        state_dump["chara_karakas"] = {
            a.karaka_name.replace(" ", ""): a.planet for a in ck_res.assignments
        }
        if ck_res.assignments:
            state_dump["atma_karaka"] = ck_res.assignments[0].planet
    except Exception:
        pass

    res = match_rules(
        chart_data={"state": state_dump},
        question=question,
        is_prashna=is_prashna,
        lang=lang,
        limit=limit,
    )
    res["kundali_id"] = kundali_id
    res["kundali_name"] = k.get("name")
    return res


@router.get("/api/v1/bphs-reference")
@router.get("/api/bphs-reference")
def get_bphs_reference(lang: str = Query("en", description="Language code: 'en' or 'hi'")):
    """Returns the structured BPHS 12 Bhavas and 9 Grahas reference datasets."""
    try:
        return load_bphs_reference(lang=lang)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load BPHS reference: {exc}")


@router.get("/api/v1/bphs-reference/dasha-insights")
@router.get("/api/bphs-reference/dasha-insights")
def get_bphs_dasha_insights(
    kundali_id: str = Query(..., description="Kundali profile UUID"),
    target_datetime: Optional[str] = Query(None, description="ISO target datetime (defaults to now UTC)"),
    as_of: Optional[str] = Query(None, description="Alias for target_datetime"),
    system: Literal["vimshottari", "yogini", "chara", "all"] = Query("vimshottari"),
    max_level: int = Query(3, ge=1, le=4, description="Dasha depth level (1=MD .. 4=SD)"),
    lineage: Optional[str] = Query(None, description="Optional comma-separated lineage override (e.g., Mercury,Saturn,Venus)"),
    lang: str = Query("en", description="Language code: 'en' or 'hi'"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Evaluates active/selected Dasha Fruits & Caution Warnings for Vimshottari, Yogini, or Chara."""
    return _compute_kundali_dasha_insights(
        kundali_id=kundali_id,
        target_dt_str=target_datetime or as_of,
        system=system,
        max_level=max_level,
        lineage_csv=lineage,
        db=db,
        engine=engine,
        lang=lang,
    )


@router.get("/api/v1/kundalis/{kundali_id}/rules")
@router.get("/api/kundalis/{kundali_id}/rules")
def get_kundali_classical_rules(
    kundali_id: str,
    question: str = Query("", description="Optional user question in English, Hindi, or Hinglish"),
    is_prashna: bool = Query(False, description="Whether this is a Prashna (horary) query"),
    lang: Literal["en", "hi"] = Query("en", description="Language code: 'en' or 'hi'"),
    limit: int = Query(25, ge=1, le=100, description="Maximum number of matched rules"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Deterministically matches classical BPHS/Prashna rules for a saved Kundali."""
    return _match_kundali_classical_rules(
        kundali_id=kundali_id,
        question=question,
        is_prashna=is_prashna,
        lang=lang,
        limit=limit,
        db=db,
        engine=engine,
    )


@router.get("/api/v1/kundalis/{kundali_id}/dasha-insights")
@router.get("/api/kundalis/{kundali_id}/dasha-insights")
def get_kundali_dasha_insights(
    kundali_id: str,
    target_datetime: Optional[str] = Query(None, description="ISO target datetime (defaults to now UTC)"),
    as_of: Optional[str] = Query(None, description="Alias for target_datetime"),
    system: Literal["vimshottari", "yogini", "chara", "all"] = Query("vimshottari"),
    max_level: int = Query(3, ge=1, le=4, description="Dasha depth level (1=MD .. 4=SD)"),
    lineage: Optional[str] = Query(None, description="Optional comma-separated lineage override"),
    lang: str = Query("en", description="Language code: 'en' or 'hi'"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Evaluates Vimshottari / Yogini / Chara Dasha Fruits & Caution Warnings for a Kundali."""
    return _compute_kundali_dasha_insights(
        kundali_id=kundali_id,
        target_dt_str=target_datetime or as_of,
        system=system,
        max_level=max_level,
        lineage_csv=lineage,
        db=db,
        engine=engine,
        lang=lang,
    )


@router.get("/api/v1/kundalis/{kundali_id}/rules")
@router.get("/api/kundalis/{kundali_id}/rules")
def get_kundali_classical_rules(
    kundali_id: str,
    question: str = Query("", description="Optional user question in English, Hindi, or Hinglish"),
    is_prashna: bool = Query(False, description="Whether this is a Prashna (horary) query"),
    lang: Literal["en", "hi"] = Query("en", description="Language code: 'en' or 'hi'"),
    limit: int = Query(25, ge=1, le=100, description="Maximum number of matched rules"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Deterministically matches classical BPHS/Prashna rules for a saved Kundali."""
    return _match_kundali_classical_rules(
        kundali_id=kundali_id,
        question=question,
        is_prashna=is_prashna,
        lang=lang,
        limit=limit,
        db=db,
        engine=engine,
    )
