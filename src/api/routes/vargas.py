"""FastAPI routes for Shodashavarga (16 divisional charts) & Vimshopaka Bala."""

from typing import List, Dict, Optional, Any
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field

from src.astro.core import AstroEngine
from src.storage.app_db import AppDatabase, get_default_app_db_path
from src.astro.vargas import (
    build_shodashavarga_state,
    calculate_varga_sign,
    SHODASHAVARGA_FACTORS,
    VARGA_NAMES,
    ShodashavargaState,
)

router = APIRouter(prefix="/api/v1", tags=["vargas"])


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


class BulkVargasRequest(BaseModel):
    dates: List[str] = Field(..., description="List of ISO 8601 UTC date/datetime strings")
    lat: float = Field(23.8, description="Latitude for Ascendant calculation")
    lon: float = Field(86.45, description="Longitude for Ascendant calculation")
    ayanamsa_id: str = Field("lahiri", description="Ayanamsa identifier")
    methods: Optional[Dict[str, str]] = Field(default_factory=dict, description="Named method variants (d2, d3, d4, d30, d60)")


# -----------------------------------------------------------------------------
# 1. Kundali Shodashavarga Endpoint
# -----------------------------------------------------------------------------

@router.get("/kundalis/{kundali_id}/vargas")
def get_kundali_vargas(
    kundali_id: str,
    d2_method: str = Query("parashari", description="'parashari' | 'parivritti'"),
    d3_method: str = Query("parashari", description="'parashari' | 'somnath'"),
    d4_method: str = Query("parashari", description="'parashari' | 'cyclic'"),
    d4_school: str = Query("parashari_kendra", description="'parashari_kendra' | 'parivritti_cyclic' | 'astrosage'"),
    d7_school: str = Query("parashari_standard", description="'parashari_standard' | 'astrosage'"),
    d30_method: str = Query("parashari", description="'parashari' | 'cyclic'"),
    d60_method: str = Query("parashari", description="'parashari' | 'cyclic'"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Computes all 16 divisional charts (Shodashavarga) and Vimshopaka Bala."""
    kundali = db.get_kundali(kundali_id)
    if not kundali:
        raise HTTPException(status_code=404, detail="Kundali not found")

    dt_birth = datetime.fromisoformat(kundali["datetime_utc"])
    state = engine.get_state(
        dt_birth,
        lat=kundali["lat"],
        lon=kundali["lon"],
        ayanamsa_id=kundali.get("ayanamsa_id", "lahiri"),
        node_calc=kundali.get("node_calc", "mean_node"),
    )

    methods = {
        "d2": d2_method,
        "d3": d3_method,
        "d4": d4_method,
        "d4_school": d4_school,
        "d7_school": d7_school,
        "d30": d30_method,
        "d60": d60_method,
    }

    graha_lons = {p: g.sidereal_lon for p, g in state.grahas.items()}
    shodasha = build_shodashavarga_state(
        ascendant_sidereal=state.ascendant_sidereal,
        graha_longitudes=graha_lons,
        methods=methods,
    )

    return shodasha.model_dump()


# -----------------------------------------------------------------------------
# 2. Bulk Vargas Endpoint for Research DB
# -----------------------------------------------------------------------------

@router.post("/vargas/bulk")
def get_vargas_bulk(
    req: BulkVargasRequest,
    engine: AstroEngine = Depends(get_engine),
):
    """Calculates divisional signs for every planet across all 16 vargas for a list of dates.
    
    Returns:
    {
      "results": [
        {
          "datetime_utc": "2000-01-01T12:00:00Z",
          "vargas": {
            "D1": { "sun": 11, "moon": 4, ..., "ascendant": 4 },
            "D9": { "sun": 7, "moon": 5, ..., "ascendant": 7 },
            ...
          }
        }
      ]
    }
    """
    varga_codes = [VARGA_NAMES[f][0] for f in SHODASHAVARGA_FACTORS]
    results = []

    for d_str in req.dates:
        try:
            dt = datetime.fromisoformat(d_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except Exception as e:
            continue

        state = engine.get_state(
            dt,
            lat=req.lat,
            lon=req.lon,
            ayanamsa_id=req.ayanamsa_id,
        )

        all_points = {"ascendant": state.ascendant_sidereal}
        for p, g in state.grahas.items():
            all_points[p] = g.sidereal_lon

        vargas_out: Dict[str, Dict[str, int]] = {}
        for factor in SHODASHAVARGA_FACTORS:
            code = VARGA_NAMES[factor][0]
            vargas_out[code] = {}
            for name, lon in all_points.items():
                v_sign, _ = calculate_varga_sign(lon, factor, req.methods)
                vargas_out[code][name] = v_sign

        results.append({
            "datetime_utc": dt.isoformat(),
            "vargas": vargas_out,
        })

    return {
        "total_dates_processed": len(results),
        "vargas_computed": varga_codes,
        "results": results,
    }
