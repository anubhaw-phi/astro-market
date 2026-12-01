"""FastAPI routes for Sarvatobhadra Chakra and Kota Chakra engines."""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query, Depends, Body
from dateutil import parser as dt_parser
from pydantic import BaseModel, Field

from src.astro.chakra.sarvatobhadra import (
    compute_sarvatobhadra_state,
    resolve_name_to_nakshatra,
    SARVATOBHADRA_GRID_TEMPLATE,
    NAKSHATRAS_28,
)
from src.astro.chakra.kota import compute_kota_chakra_state
from src.storage.app_db import AppDatabase, get_default_app_db_path
from src.astro.core import AstroEngine

router = APIRouter(prefix="/api/v1/chakra", tags=["Chakra Engines (S6)"])


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


class BulkSarvatobhadraRequest(BaseModel):
    dates: List[str] = Field(..., description="List of ISO datetime strings")
    calculation_mode: str = Field("classical_unequal", description="'classical_unequal' or 'equal_28'")
    ray_system: str = Field("classical_three_ray", description="'classical_three_ray'")
    ayanamsa_id: str = Field("lahiri_chitra_paksha", description="Ayanamsa identifier")


@router.get("/sarvatobhadra/template")
def get_sarvatobhadra_template():
    """Returns static 81-cell (9x9) Sarvatobhadra grid template with 28 nakshatras, vowels, consonants, rashis, and tithis."""
    return {
        "grid": SARVATOBHADRA_GRID_TEMPLATE,
        "nakshatras_28": NAKSHATRAS_28,
        "source": "Narapati Jayacharya & Mansagari Ch. 5",
    }


@router.get("/sarvatobhadra/name-to-nakshatra")
def get_name_nakshatra_syllable(
    name: str = Query(..., description="Person or asset name (e.g. 'Ramesh', 'Gold')")
):
    """Resolves name to first Sanskrit syllable (Nama-Akshara), nakshatra in 28-system, and cell coordinate."""
    res = resolve_name_to_nakshatra(name)
    if not res:
        raise HTTPException(status_code=400, detail="Unable to resolve name to syllable")
    return res


@router.get("/sarvatobhadra")
def get_sarvatobhadra(
    datetime_str: Optional[str] = Query(None, description="Target datetime (ISO). Defaults to now UTC."),
    kundali_id: Optional[str] = Query(None, description="Optional Kundali ID to overlay natal sensitive points"),
    calculation_mode: str = Query("classical_unequal", description="'classical_unequal' or 'equal_28'"),
    ray_system: str = Query("classical_three_ray", description="'classical_three_ray'"),
    ayanamsa_id: str = Query("lahiri_chitra_paksha", description="Ayanamsa identifier"),
    sensitive_stars_system: str = Query("28_star", description="'28_star' (default, with Abhijit) or '27_star' (Mansagari)"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Calculates complete Sarvatobhadra Chakra with 28-nakshatra planet positions and 3-ray vedhas."""
    if datetime_str:
        dt = dt_parser.parse(datetime_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = datetime.now(timezone.utc)

    natal_positions = None
    if kundali_id:
        kundali = db.get_kundali(kundali_id)
        if kundali:
            # Get natal state
            dt_str = kundali.get("datetime_utc") or kundali.get("local_datetime")
            natal_dt = dt_parser.parse(dt_str)
            if natal_dt.tzinfo is None:
                natal_dt = natal_dt.replace(tzinfo=timezone.utc)
            natal_state = engine.get_state(
                natal_dt,
                lat=kundali["lat"],
                lon=kundali["lon"],
                tz=kundali.get("timezone", "UTC"),
                ayanamsa_id=kundali.get("ayanamsa_id", ayanamsa_id),
                node_calc=kundali.get("node_calc", "mean_node"),
            )
            natal_positions = {
                p: g.sidereal_lon for p, g in natal_state.grahas.items()
            }
            natal_positions["lagna"] = natal_state.ascendant_sidereal

    state = compute_sarvatobhadra_state(
        dt_utc=dt,
        natal_positions=natal_positions,
        calculation_mode=calculation_mode,
        ray_system=ray_system,
        ayanamsa_id=ayanamsa_id,
        sensitive_stars_system=sensitive_stars_system,
    )
    return state


@router.post("/sarvatobhadra/bulk")
def get_sarvatobhadra_bulk(
    req: BulkSarvatobhadraRequest = Body(...),
):
    """Calculates Sarvatobhadra planet placements and vedha counts across a list of dates."""
    results = []
    for d_str in req.dates:
        try:
            dt = dt_parser.parse(d_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            state = compute_sarvatobhadra_state(
                dt_utc=dt,
                calculation_mode=req.calculation_mode,
                ray_system=req.ray_system,
                ayanamsa_id=req.ayanamsa_id,
            )
            afflicted = [
                cell["label_en"]
                for row in state["grid"]
                for cell in row
                if cell["type"] == "nakshatra" and cell["has_malefic_vedha"]
            ]
            results.append({
                "datetime_utc": dt.isoformat(),
                "placed_planets": state["placed_planets"],
                "total_vedha_rays": state["total_vedha_rays"],
                "afflicted_nakshatras": afflicted,
            })
        except Exception as e:
            results.append({"datetime_utc": d_str, "error": str(e)})

    return {"count": len(results), "items": results}


@router.get("/kota")
def get_kota_chakra(
    datetime_str: Optional[str] = Query(None, description="Transit datetime (ISO). Defaults to now UTC."),
    kundali_id: Optional[str] = Query(None, description="Optional Kundali ID to obtain Janma Moon longitude & rashi"),
    birth_moon_lon: Optional[float] = Query(None, description="Birth Moon sidereal longitude (0-360)"),
    birth_moon_rashi: Optional[int] = Query(None, description="Birth Moon rashi (1-12)"),
    calculation_mode: str = Query("classical_unequal", description="'classical_unequal' or 'equal_28'"),
    ayanamsa_id: str = Query("lahiri_chitra_paksha", description="Ayanamsa identifier"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Calculates Kota Chakra (fortress) with 4 concentric quadrangles, Kota Lord, Kota Paala, and siege status."""
    if datetime_str:
        dt = dt_parser.parse(datetime_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = datetime.now(timezone.utc)

    eff_moon_lon = birth_moon_lon
    eff_moon_rashi = birth_moon_rashi

    if kundali_id:
        kundali = db.get_kundali(kundali_id)
        if kundali:
            dt_str = kundali.get("datetime_utc") or kundali.get("local_datetime")
            natal_dt = dt_parser.parse(dt_str)
            if natal_dt.tzinfo is None:
                natal_dt = natal_dt.replace(tzinfo=timezone.utc)
            natal_state = engine.get_state(
                natal_dt,
                lat=kundali["lat"],
                lon=kundali["lon"],
                tz=kundali.get("timezone", "UTC"),
                ayanamsa_id=kundali.get("ayanamsa_id", ayanamsa_id),
                node_calc=kundali.get("node_calc", "mean_node"),
            )
            moon_g = natal_state.grahas["moon"]
            eff_moon_lon = moon_g.sidereal_lon
            eff_moon_rashi = moon_g.rashi

    if eff_moon_lon is None or eff_moon_rashi is None:
        # Default to Pushya (Cancer, 94.02°) if not specified
        eff_moon_lon = 94.02
        eff_moon_rashi = 4

    state = compute_kota_chakra_state(
        transit_dt_utc=dt,
        birth_moon_lon=eff_moon_lon,
        birth_moon_rashi=eff_moon_rashi,
        calculation_mode=calculation_mode,
        ayanamsa_id=ayanamsa_id,
    )
    return state
