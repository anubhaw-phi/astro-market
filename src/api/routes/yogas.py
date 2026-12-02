"""FastAPI routes for S8 Yogas and Doshas (canonical citations, named variants, and bulk API)."""

from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
from dateutil import parser as dt_parser
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, Field

from src.astro.core import AstroEngine
from src.astro.yogas import (
    evaluate_chart_yogas_and_doshas,
    YogasDoshasReport,
    DoshaSettings,
)
from src.storage.app_db import AppDatabase, get_default_app_db_path

router = APIRouter(prefix="/api/v1", tags=["yogas-doshas"])


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


# -----------------------------------------------------------------------------
# Bulk API Schemas
# -----------------------------------------------------------------------------

class BulkChartItem(BaseModel):
    id: str
    datetime_utc: str
    lat: float
    lon: float
    ayanamsa_id: Optional[str] = "lahiri_chitra_paksha"
    node_calc: Optional[str] = "mean_node"


class BulkYogasDoshasRequest(BaseModel):
    kundali_ids: Optional[List[str]] = Field(
        default=None,
        description="List of stored kundali IDs to evaluate",
    )
    charts: Optional[List[BulkChartItem]] = Field(
        default=None,
        description="Direct list of chart parameters (datetime_utc, lat, lon) to evaluate",
    )
    settings: Optional[DoshaSettings] = Field(
        default=None,
        description="Custom named settings for Dosha variants",
    )


class KundaliYogaDoshaFlags(BaseModel):
    id: str
    active_yoga_ids: List[str]
    active_yoga_names: List[str]
    active_groups: List[str]
    doshas_present: Dict[str, bool]
    manglik_details: Dict[str, Any]
    kalsarpa_details: Dict[str, Any]
    chart_summary: Dict[str, Any]


class BulkYogasDoshasResponse(BaseModel):
    results: List[KundaliYogaDoshaFlags]
    total_processed: int


# -----------------------------------------------------------------------------
# Routes
# -----------------------------------------------------------------------------

@router.get("/kundalis/{kundali_id}/yogas", response_model=YogasDoshasReport)
@router.get("/kundalis/{kundali_id}/doshas", response_model=YogasDoshasReport)
def get_kundali_yogas_and_doshas(
    kundali_id: str,
    manglik_refs: Optional[str] = Query("lagna,moon", description="Comma-separated reference points: lagna,moon,venus"),
    manglik_houses: Optional[str] = Query("1,2,4,7,8,12", description="Comma-separated houses for Kuja Dosha"),
    apply_exceptions: bool = Query(True, description="Apply classical exception rules for Kuja Dosha"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Computes canonical yogas (with text citations, cancellation rules) and 6 classical doshas."""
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

    # Parse named settings
    ref_list = [r.strip().lower() for r in manglik_refs.split(",") if r.strip()]
    try:
        house_list = [int(h.strip()) for h in manglik_houses.split(",") if h.strip()]
    except ValueError:
        house_list = [1, 2, 4, 7, 8, 12]

    settings = DoshaSettings(
        manglik_reference_points=ref_list or ["lagna", "moon"],
        manglik_houses=house_list or [1, 2, 4, 7, 8, 12],
        manglik_apply_exceptions=apply_exceptions,
    )

    report = evaluate_chart_yogas_and_doshas(chart_state, dosha_settings=settings)
    return report


@router.post("/kundalis/bulk-yogas-doshas", response_model=BulkYogasDoshasResponse)
def evaluate_bulk_yogas_doshas(
    req: BulkYogasDoshasRequest,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Bulk evaluation: evaluates yogas and doshas flags across multiple kundalis or datetime points."""
    settings = req.settings or DoshaSettings()
    results: List[KundaliYogaDoshaFlags] = []

    # 1. Process stored Kundali IDs
    if req.kundali_ids:
        for k_id in req.kundali_ids:
            k = db.get_kundali(k_id)
            if not k:
                continue
            try:
                dt_utc = dt_parser.parse(k["datetime_utc"])
                if dt_utc.tzinfo is None:
                    dt_utc = dt_utc.replace(tzinfo=timezone.utc)
            except Exception:
                continue

            chart_state = engine.get_state(
                dt_utc,
                lat=k["lat"],
                lon=k["lon"],
                ayanamsa_id=k.get("ayanamsa_id") or "lahiri_chitra_paksha",
                node_calc=k.get("node_calc") or "mean_node",
            )
            report = evaluate_chart_yogas_and_doshas(chart_state, dosha_settings=settings)

            flags = KundaliYogaDoshaFlags(
                id=k_id,
                active_yoga_ids=[y.id for y in report.active_yogas],
                active_yoga_names=[y.name for y in report.active_yogas],
                active_groups=list(set(y.group for y in report.active_yogas)),
                doshas_present={k: d.is_present for k, d in report.doshas.items()},
                manglik_details=report.doshas["manglik"].details,
                kalsarpa_details=report.doshas["kalsarpa"].details,
                chart_summary=report.chart_summary,
            )
            results.append(flags)

    # 2. Process arbitrary chart parameters
    if req.charts:
        for item in req.charts:
            try:
                dt_utc = dt_parser.parse(item.datetime_utc)
                if dt_utc.tzinfo is None:
                    dt_utc = dt_utc.replace(tzinfo=timezone.utc)
            except Exception:
                continue

            chart_state = engine.get_state(
                dt_utc,
                lat=item.lat,
                lon=item.lon,
                ayanamsa_id=item.ayanamsa_id or "lahiri_chitra_paksha",
                node_calc=item.node_calc or "mean_node",
            )
            report = evaluate_chart_yogas_and_doshas(chart_state, dosha_settings=settings)

            flags = KundaliYogaDoshaFlags(
                id=item.id,
                active_yoga_ids=[y.id for y in report.active_yogas],
                active_yoga_names=[y.name for y in report.active_yogas],
                active_groups=list(set(y.group for y in report.active_yogas)),
                doshas_present={k: d.is_present for k, d in report.doshas.items()},
                manglik_details=report.doshas["manglik"].details,
                kalsarpa_details=report.doshas["kalsarpa"].details,
                chart_summary=report.chart_summary,
            )
            results.append(flags)

    return BulkYogasDoshasResponse(
        results=results,
        total_processed=len(results),
    )
