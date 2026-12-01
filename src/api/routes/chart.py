"""FastAPI route: /api/v1/chart"""

from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Depends
from dateutil import parser as dt_parser

from src.api.schemas import ChartRequest
from src.astro.core import AstroEngine
from src.astro.dasha import get_running_dasha
from src.astro.reference import load_reference_charts
from src.astro.time_utils import to_utc

router = APIRouter(prefix="/api/v1", tags=["Chart"])

def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)

@router.post("/chart")
def compute_chart(
    req: ChartRequest,
    engine: AstroEngine = Depends(get_engine),
):
    """Calculates full astronomical and Vedic astrological state for a given datetime and coordinates."""
    try:
        # Parse datetime
        parsed_dt = dt_parser.parse(req.datetime_str)
        
        # Load reference charts natal coordinates
        ref_charts = load_reference_charts()
        ref_natal = {}
        ref_dashas = {}
        for rc in ref_charts:
            cid = rc.id
            rdt = rc.utc_datetime
            r_state = engine.get_state(rdt, lat=rc.latitude, lon=rc.longitude)
            ref_natal[cid] = {
                "lagna_rashi": r_state.ascendant_rashi,
                "moon_rashi": r_state.grahas["moon"].rashi,
            }
            ref_dashas[cid] = {
                "birth_dt": rdt,
                "moon_lon": r_state.grahas["moon"].sidereal_lon,
            }

        state = engine.get_state(
            dt=parsed_dt,
            lat=req.latitude,
            lon=req.longitude,
            tz=req.timezone,
            altitude=req.altitude,
            ayanamsa_id=req.ayanamsa_id,
            node_calc=req.node_calc,
            rahu_ketu_drishti=req.rahu_ketu_drishti,
            ref_charts_natal=ref_natal,
        )

        # Compute running dasha for this chart as of target datetime (defaulting to now)
        moon_lon = state.grahas["moon"].sidereal_lon
        if req.as_of_datetime:
            target_dt = dt_parser.parse(req.as_of_datetime)
            if target_dt.tzinfo is None:
                target_dt = target_dt.replace(tzinfo=timezone.utc)
        else:
            target_dt = datetime.now(timezone.utc)

        running_dasha = get_running_dasha(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=moon_lon,
            target_dt_utc=target_dt,
        )

        from src.astro.core_chart import build_core_chart_state
        core_state = build_core_chart_state(
            dt_utc=state.datetime_utc,
            lat=req.latitude,
            lon=req.longitude,
            state=state,
            karaka_scheme=req.karaka_scheme,
            gulika_mandi_mode=req.gulika_mandi_mode,
            hora_lagna_mode=req.hora_lagna_mode,
            rahu_ketu_exaltation=req.rahu_ketu_exaltation,
        )

        return {
            "state": state.model_dump(),
            "running_dasha": running_dasha.model_dump(),
            "core_chart": core_state.model_dump(),
        }

    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


