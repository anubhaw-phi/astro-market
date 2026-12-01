"""FastAPI route: Ashtakavarga Analysis (S4).

Classical reference: BPHS Chapters 66-72.
"""

from fastapi import APIRouter, HTTPException, Depends
from dateutil import parser as dt_parser

from src.astro.core import AstroEngine
from src.astro.ashtakavarga import compute_ashtakavarga
from src.storage.app_db import AppDatabase, get_default_app_db_path

router = APIRouter(prefix="/api/v1", tags=["Ashtakavarga"])


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


@router.get("/kundalis/{kundali_id}/ashtakavarga")
def get_kundali_ashtakavarga(
    kundali_id: str,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Computes BAV, SAV, Prastara tables, Shodhana, and Shodhya Pindas for selected kundali."""
    kundali = db.get_kundali(kundali_id)
    if not kundali:
        raise HTTPException(status_code=404, detail="Kundali not found")

    dt_birth = dt_parser.parse(kundali["local_datetime"])
    state = engine.get_state(
        dt=dt_birth,
        lat=kundali["lat"],
        lon=kundali["lon"],
        tz=kundali["timezone"],
        ayanamsa_id=kundali.get("ayanamsa_id", "lahiri_chitra_paksha"),
        node_calc=kundali.get("node_calc", "mean_node"),
    )

    graha_rashis = {p: g.rashi for p, g in state.grahas.items()}
    av_state = compute_ashtakavarga(
        ascendant_rashi=state.ascendant_rashi,
        graha_rashis=graha_rashis,
    )

    return {
        "kundali_id": kundali_id,
        "name": kundali["name"],
        "ashtakavarga": av_state.model_dump(),
    }
