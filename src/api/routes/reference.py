"""FastAPI route: /api/v1/reference-charts"""

from fastapi import APIRouter, HTTPException, Depends
from src.astro.reference import load_reference_charts
from src.astro.core import AstroEngine

router = APIRouter(prefix="/api/v1", tags=["Reference Charts"])

def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)

@router.get("/reference-charts")
def get_reference_charts(engine: AstroEngine = Depends(get_engine)):
    """Returns all pre-configured reference charts and their astronomical states."""
    try:
        charts = load_reference_charts()
        results = []
        for c in charts:
            state = engine.get_state(
                dt=c.utc_datetime,
                lat=c.latitude,
                lon=c.longitude,
            )
            results.append({
                "chart": c.model_dump(),
                "ascendant_rashi": state.ascendant_rashi,
                "ascendant_deg_dms": state.ascendant_deg_dms,
                "moon_rashi": state.grahas["moon"].rashi,
                "moon_nakshatra": state.grahas["moon"].nakshatra,
                "sun_rashi": state.grahas["sun"].rashi,
            })
        return {"reference_charts": results}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
