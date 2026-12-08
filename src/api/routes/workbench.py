"""FastAPI routes for the Single-Glance Prediction Workbench."""

import re
from datetime import datetime, timezone
from typing import Optional

from dateutil import parser as dt_parser
from fastapi import APIRouter, Depends, HTTPException, Query, Response

from src.astro.audit_export_service import build_full_audit_markdown
from src.astro.core import AstroEngine
from src.astro.workbench_service import build_prediction_workbench
from src.storage.app_db import AppDatabase, get_default_app_db_path

router = APIRouter(tags=["Prediction Workbench"])


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


def _compute_workbench_response(
    kundali_id: str,
    target_dt_str: Optional[str],
    db: AppDatabase,
    engine: AstroEngine,
    transit_lat: Optional[float] = None,
    transit_lon: Optional[float] = None,
    transit_tz: Optional[str] = None,
    lang: str = "en",
):
    record = db.get_kundali(kundali_id)
    if not record:
        raise HTTPException(status_code=404, detail="Kundali not found")

    try:
        dt_utc = dt_parser.parse(record["datetime_utc"])
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=timezone.utc)
        target_dt = dt_parser.parse(target_dt_str) if target_dt_str else datetime.now(timezone.utc)
        if target_dt.tzinfo is None:
            import zoneinfo
            tz_name = transit_tz or record.get("timezone") or "Asia/Kolkata"
            try:
                target_dt = target_dt.replace(tzinfo=zoneinfo.ZoneInfo(tz_name)).astimezone(timezone.utc)
            except Exception:
                target_dt = target_dt.replace(tzinfo=timezone.utc)
        else:
            target_dt = target_dt.astimezone(timezone.utc)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid datetime parameter: {exc}")

    ayanamsa_id = record.get("ayanamsa_id") or "lahiri_chitra_paksha"
    node_calc = record.get("node_calc") or "mean_node"
    active_tz = record.get("timezone") or "Asia/Kolkata"

    state = engine.get_state(
        dt_utc,
        lat=record["lat"],
        lon=record["lon"],
        ayanamsa_id=ayanamsa_id,
        node_calc=node_calc,
    )

    return build_prediction_workbench(
        chart_state=state,
        dt_utc=dt_utc,
        lat=record["lat"],
        lon=record["lon"],
        target_dt_utc=target_dt,
        active_tz=active_tz,
        ayanamsa_id=ayanamsa_id,
        node_calc=node_calc,
        engine=engine,
        transit_lat=transit_lat,
        transit_lon=transit_lon,
        transit_tz=transit_tz,
        lang=lang,
    )


@router.get("/api/v1/kundalis/{kundali_id}/workbench")
@router.get("/api/kundalis/{kundali_id}/workbench")
def get_kundali_workbench(
    kundali_id: str,
    target_datetime: Optional[str] = Query(None, description="Optional ISO target datetime (defaults to now UTC)"),
    transit_lat: Optional[float] = Query(None, ge=-90.0, le=90.0),
    transit_lon: Optional[float] = Query(None, ge=-180.0, le=180.0),
    transit_tz: Optional[str] = Query(None),
    lang: str = Query("en", description="Language code: 'en' or 'hi'"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Returns the complete Single-Glance Prediction Workbench payload for a Kundali."""
    return _compute_workbench_response(
        kundali_id=kundali_id,
        target_dt_str=target_datetime,
        db=db,
        engine=engine,
        transit_lat=transit_lat,
        transit_lon=transit_lon,
        transit_tz=transit_tz,
        lang=lang,
    )


@router.get("/api/v1/workbench")
@router.get("/api/workbench")
def get_workbench_query(
    kundali_id: str = Query(..., description="Kundali profile UUID"),
    target_datetime: Optional[str] = Query(None, description="Optional ISO target datetime (defaults to now UTC)"),
    transit_lat: Optional[float] = Query(None, ge=-90.0, le=90.0),
    transit_lon: Optional[float] = Query(None, ge=-180.0, le=180.0),
    transit_tz: Optional[str] = Query(None),
    lang: str = Query("en", description="Language code: 'en' or 'hi'"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Query-parameter alias for the Single-Glance Prediction Workbench endpoint."""
    return _compute_workbench_response(
        kundali_id=kundali_id,
        target_dt_str=target_datetime,
        db=db,
        engine=engine,
        transit_lat=transit_lat,
        transit_lon=transit_lon,
        transit_tz=transit_tz,
        lang=lang,
    )


@router.get("/api/charts/{chart_id}/full-audit-markdown")
@router.get("/api/v1/charts/{chart_id}/full-audit-markdown")
def get_chart_full_audit_markdown(
    chart_id: str,
    target_datetime: Optional[str] = Query(None, description="Optional ISO target datetime (defaults to now UTC)"),
    lat: Optional[float] = Query(None, ge=-90.0, le=90.0),
    lon: Optional[float] = Query(None, ge=-180.0, le=180.0),
    tz: Optional[str] = Query(None),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Downloads the complete classical & mathematical audit Markdown report for a chart."""
    record = db.get_kundali(chart_id)
    if not record:
        raise HTTPException(status_code=404, detail="Kundali not found")

    try:
        dt_utc = dt_parser.parse(record["datetime_utc"])
        if dt_utc.tzinfo is None:
            dt_utc = dt_utc.replace(tzinfo=timezone.utc)
        target_dt = dt_parser.parse(target_datetime) if target_datetime else datetime.now(timezone.utc)
        if target_dt.tzinfo is None:
            import zoneinfo
            tz_name = tz or record.get("timezone") or "Asia/Kolkata"
            try:
                target_dt = target_dt.replace(tzinfo=zoneinfo.ZoneInfo(tz_name)).astimezone(timezone.utc)
            except Exception:
                target_dt = target_dt.replace(tzinfo=timezone.utc)
        else:
            target_dt = target_dt.astimezone(timezone.utc)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid datetime parameter: {exc}")

    ayanamsa_id = record.get("ayanamsa_id") or "lahiri_chitra_paksha"
    node_calc = record.get("node_calc") or "mean_node"
    active_tz = record.get("timezone") or "Asia/Kolkata"

    state = engine.get_state(
        dt_utc,
        lat=record["lat"],
        lon=record["lon"],
        ayanamsa_id=ayanamsa_id,
        node_calc=node_calc,
    )

    md_text = build_full_audit_markdown(
        chart_name=record.get("name") or chart_id,
        place_name=record.get("place_name") or "",
        chart_state=state,
        dt_utc=dt_utc,
        lat=record["lat"],
        lon=record["lon"],
        target_dt_utc=target_dt,
        active_tz=active_tz,
        ayanamsa_id=ayanamsa_id,
        node_calc=node_calc,
        engine=engine,
        transit_lat=lat,
        transit_lon=lon,
        transit_tz=tz,
    )
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", (record.get("name") or chart_id)).strip("_").lower() or "chart"
    return Response(
        content=md_text,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="full_audit_{safe_slug}.md"'},
    )
