"""FastAPI routes for S2 Dashas, Multi-Level Vimshottari (Levels 1-6), and S1b Bhava Chalit."""

import io
import csv
import math
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Dict, Any, Tuple
import zoneinfo
from fastapi import APIRouter, HTTPException, Query, Depends, Response
from fastapi.responses import PlainTextResponse
from dateutil import parser as dt_parser
from pydantic import BaseModel, Field

from src.astro.core import AstroEngine
from src.astro.time_utils import datetime_to_jd
from src.storage.app_db import AppDatabase, get_default_app_db_path
from src.astro.dasha import (
    build_vimshottari_dasha_tree,
    get_running_dasha,
    get_running_dasha_6_levels,
    generate_lazy_dasha_nodes,
    subdivide_period_exact,
    DashaNode,
    RunningDasha6,
    LEVEL_NAMES,
    LEVEL_CODES,
)
from src.astro.dasha_systems import (
    compute_yogini_dasha_tree,
    subdivide_yogini_period,
    get_running_yogini_6_levels,
    check_ashtottari_applicability,
    compute_chara_dasha_tree,
    subdivide_chara_period,
    get_running_chara_6_levels,
    YoginiPeriod,
    CharaPeriod,
    CHARA_SIGNS_ORDER,
)
from src.astro.bhava_chalit import compute_bhava_chalit, BhavaChalitState

router = APIRouter(prefix="/api/v1", tags=["Dashas & Chalit"])


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


class BulkDashaRequest(BaseModel):
    dates: List[str] = Field(..., description="List of ISO datetime strings")
    level: int = Field(3, ge=1, le=6, description="Depth level: 1 (MD) to 6 (Deha)")
    year_length: float = Field(365.25, description="Year length in days (365.25, 360.0, 365.256363)")


def _format_tz_info(dt: datetime, tz: zoneinfo.ZoneInfo) -> Tuple[str, str, str]:
    """Returns (zone_abbr, zone_offset, zone_str) for datetime in given timezone."""
    loc = dt.astimezone(tz)
    offset = loc.utcoffset()
    offset_sec = offset.total_seconds() if offset else 0
    sign = "+" if offset_sec >= 0 else "-"
    abs_sec = abs(int(offset_sec))
    hours = abs_sec // 3600
    mins = (abs_sec % 3600) // 60
    offset_str = f"{sign}{hours:02d}:{mins:02d}"
    zone_abbr = loc.tzname() or str(tz)
    return zone_abbr, offset_str, f"{zone_abbr} {offset_str}"


def canonicalize_tz_name(tz_str: Optional[str]) -> str:
    """Canonicalizes timezone names, aliasing Asia/Calcutta to Asia/Kolkata on input."""
    if not tz_str:
        return "Asia/Kolkata"
    cleaned = tz_str.strip()
    if cleaned.lower() in ("asia/calcutta", "calcutta", "ist"):
        return "Asia/Kolkata"
    return cleaned


def _resolve_tz(requested_tz: Optional[str], default_tz: str = "UTC") -> zoneinfo.ZoneInfo:
    """Safely resolves an IANA timezone string, aliasing Asia/Calcutta to Asia/Kolkata on input."""
    if requested_tz and requested_tz.strip():
        canon_req = canonicalize_tz_name(requested_tz)
        try:
            return zoneinfo.ZoneInfo(canon_req)
        except Exception:
            pass
    canon_def = canonicalize_tz_name(default_tz)
    try:
        return zoneinfo.ZoneInfo(canon_def)
    except Exception:
        return zoneinfo.ZoneInfo("UTC")


def _format_node_dict(node: Any, tz: zoneinfo.ZoneInfo) -> Dict[str, Any]:
    """Recursively formats a DashaNode, YoginiPeriod, or CharaPeriod with ISO strings in UTC and local timezone."""
    start_loc = node.start_utc.astimezone(tz)
    end_loc = node.end_utc.astimezone(tz)
    z_abbr, z_off, z_str = _format_tz_info(node.start_utc, tz)

    lord = getattr(node, "lord", None) or getattr(node, "name", None) or getattr(node, "sign_name", "")
    name = getattr(node, "name", None)
    sign_name = getattr(node, "sign_name", None)
    sign_index = getattr(node, "sign_index", None)
    children = getattr(node, "children", []) or getattr(node, "antardashas", [])

    return {
        "lord": lord,
        "name": name,
        "sign_name": sign_name,
        "sign_index": sign_index,
        "level": node.level,
        "level_name": node.level_name,
        "level_code": node.level_code,
        "path": node.path,
        "start_utc": node.start_utc.isoformat(),
        "end_utc": node.end_utc.isoformat(),
        "start_local": start_loc.strftime("%Y-%m-%d %H:%M:%S"),
        "end_local": end_loc.strftime("%Y-%m-%d %H:%M:%S"),
        "zone_abbr": z_abbr,
        "zone_offset": z_off,
        "zone_str": z_str,
        "duration_days": node.duration_days,
        "has_children": node.has_children,
        "children": [_format_node_dict(ch, tz) for ch in children],
        "antardashas": [_format_node_dict(ch, tz) for ch in children] if node.level == 1 else [],
    }


# -----------------------------------------------------------------------------
# 1. Kundali Dasha Systems Endpoint (Levels 1 to 6 with Date Range)
# -----------------------------------------------------------------------------

@router.get("/kundalis/{kundali_id}/dashas")
def get_kundali_dashas(
    kundali_id: str,
    system: str = Query("vimshottari", description="Dasha system: vimshottari | yogini | ashtottari | chara"),
    level: int = Query(3, ge=1, le=6, description="Depth level: 1 (MD) to 6 (Deha)"),
    from_date: Optional[str] = Query(None, alias="from", description="Filter start date ISO"),
    to_date: Optional[str] = Query(None, alias="to", description="Filter end date ISO"),
    as_of: Optional[str] = Query(None, description="Target evaluation timestamp (ISO)"),
    year_length: float = Query(365.25, description="365.25 (solar) | 360.0 (savana) | 365.256363 (sidereal)"),
    chara_variant: str = Query("kn_rao", description="'kn_rao' or 'bphs'"),
    ashtottari_variant: str = Query("rahu_kendra_trikona", description="'rahu_kendra_trikona' | 'rahu_non_kendra' | 'kendra_plus_paksha'"),
    tz: Optional[str] = Query(None, description="Display timezone (e.g. 'Asia/Kolkata', 'America/New_York', 'UTC'). Defaults to kundali timezone."),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Computes hierarchical dasha periods and active period for selected kundali up to level 6."""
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

    moon_lon = state.grahas["moon"].sidereal_lon
    active_tz = _resolve_tz(tz, kundali.get("timezone", "Asia/Kolkata"))

    if as_of:
        eval_dt = dt_parser.parse(as_of)
        if eval_dt.tzinfo is None:
            eval_dt = eval_dt.replace(tzinfo=active_tz)
        eval_dt = eval_dt.astimezone(timezone.utc)
    else:
        eval_dt = datetime.now(timezone.utc)

    z_abbr, z_off, z_str = _format_tz_info(eval_dt, active_tz)

    parsed_from = dt_parser.parse(from_date) if from_date else None
    if parsed_from and parsed_from.tzinfo is None:
        parsed_from = parsed_from.replace(tzinfo=timezone.utc)

    parsed_to = dt_parser.parse(to_date) if to_date else None
    if parsed_to and parsed_to.tzinfo is None:
        parsed_to = parsed_to.replace(tzinfo=timezone.utc)

    system_clean = system.lower().strip()

    if system_clean == "vimshottari":
        # 1. Active running periods across all 6 levels
        running_6 = get_running_dasha_6_levels(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=moon_lon,
            target_dt_utc=eval_dt,
            year_length_days=year_length,
        )

        running_levels_formatted = []
        for lvl in running_6.levels:
            sl = lvl.start_utc.astimezone(active_tz)
            el = lvl.end_utc.astimezone(active_tz)
            running_levels_formatted.append({
                "level": lvl.level,
                "level_name": lvl.level_name,
                "level_code": lvl.level_code,
                "lord": lvl.lord,
                "start_utc": lvl.start_utc.isoformat(),
                "end_utc": lvl.end_utc.isoformat(),
                "start_local": sl.strftime("%Y-%m-%d %H:%M:%S"),
                "end_local": el.strftime("%Y-%m-%d %H:%M:%S"),
                "zone_abbr": z_abbr,
                "zone_offset": z_off,
                "zone_str": z_str,
                "duration_days": lvl.duration_days,
                "elapsed_seconds": lvl.elapsed_seconds,
                "remaining_seconds": lvl.remaining_seconds,
                "fraction_elapsed": lvl.fraction_elapsed,
            })

        # 2. Lazy range-filtered tree
        tree_nodes = generate_lazy_dasha_nodes(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=moon_lon,
            max_level=level,
            from_dt=parsed_from,
            to_dt=parsed_to,
            year_length_days=year_length,
        )

        formatted_tree = [_format_node_dict(n, active_tz) for n in tree_nodes]

        # Legacy backward-compatible 3-level tree & running object
        legacy_running = get_running_dasha(state.datetime_utc, moon_lon, eval_dt, year_length_days=year_length)

        running_dict = legacy_running.model_dump()
        running_dict["mahadasha_start_local"] = legacy_running.mahadasha_start.astimezone(active_tz).strftime("%Y-%m-%d %H:%M:%S")
        running_dict["mahadasha_end_local"] = legacy_running.mahadasha_end.astimezone(active_tz).strftime("%Y-%m-%d %H:%M:%S")
        running_dict["antardasha_start_local"] = legacy_running.antardasha_start.astimezone(active_tz).strftime("%Y-%m-%d %H:%M:%S")
        running_dict["antardasha_end_local"] = legacy_running.antardasha_end.astimezone(active_tz).strftime("%Y-%m-%d %H:%M:%S")
        running_dict["pratyantardasha_start_local"] = legacy_running.pratyantardasha_start.astimezone(active_tz).strftime("%Y-%m-%d %H:%M:%S")
        running_dict["pratyantardasha_end_local"] = legacy_running.pratyantardasha_end.astimezone(active_tz).strftime("%Y-%m-%d %H:%M:%S")
        running_dict["zone_str"] = z_str

        return {
            "system": "vimshottari",
            "year_length_days": year_length,
            "max_level": level,
            "as_of_utc": eval_dt.isoformat(),
            "as_of_local": eval_dt.astimezone(active_tz).strftime("%Y-%m-%d %H:%M:%S"),
            "timezone": str(active_tz),
            "zone_abbr": z_abbr,
            "zone_offset": z_off,
            "zone_str": z_str,
            "running_path": running_levels_formatted,
            "running_summary": running_6.summary_path,
            "tree": formatted_tree,
            "running_dasha": running_dict,
        }

    elif system_clean == "yogini":
        run_yog = get_running_yogini_6_levels(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=moon_lon,
            target_dt_utc=eval_dt,
            year_length_days=year_length,
        )

        running_levels_formatted = []
        for lvl in run_yog["levels"]:
            sl = lvl["start_utc"].astimezone(active_tz)
            el = lvl["end_utc"].astimezone(active_tz)
            running_levels_formatted.append({
                "level": lvl["level"],
                "level_name": lvl["level_name"],
                "level_code": lvl["level_code"],
                "lord": lvl["lord"],
                "name": lvl["lord"],
                "start_utc": lvl["start_utc"].isoformat(),
                "end_utc": lvl["end_utc"].isoformat(),
                "start_local": sl.strftime("%Y-%m-%d %H:%M:%S"),
                "end_local": el.strftime("%Y-%m-%d %H:%M:%S"),
                "zone_abbr": z_abbr,
                "zone_offset": z_off,
                "zone_str": z_str,
                "duration_days": lvl["duration_days"],
                "elapsed_seconds": lvl["elapsed_seconds"],
                "remaining_seconds": lvl["remaining_seconds"],
                "fraction_elapsed": lvl["fraction_elapsed"],
            })

        tree = compute_yogini_dasha_tree(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=moon_lon,
            year_length_days=year_length,
            cycles=4,
            max_level=level,
            from_dt=parsed_from,
            to_dt=parsed_to,
        )

        formatted_tree = [_format_node_dict(n, active_tz) for n in tree]
        active_md = running_levels_formatted[0] if running_levels_formatted else None
        active_ad = running_levels_formatted[1] if len(running_levels_formatted) > 1 else None

        return {
            "system": "yogini",
            "year_length_days": year_length,
            "max_level": level,
            "as_of_utc": eval_dt.isoformat(),
            "as_of_local": eval_dt.astimezone(active_tz).strftime("%Y-%m-%d %H:%M:%S"),
            "timezone": str(active_tz),
            "zone_abbr": z_abbr,
            "zone_offset": z_off,
            "zone_str": z_str,
            "running_path": running_levels_formatted,
            "running_summary": run_yog["summary_path"],
            "active_md": active_md,
            "active_ad": active_ad,
            "tree": formatted_tree,
            "supported_levels": [1, 2, 3, 4, 5, 6],
            "source_citation": "BPHS Chapter 46, Verses 70-76 (36-Year Cycle, starting from (Nak + 3) % 8)",
        }

    elif system_clean == "ashtottari":
        graha_rashis = {p: g.rashi for p, g in state.grahas.items()}
        is_day = 6.0 <= dt_birth.hour + dt_birth.minute / 60.0 <= 18.0
        applicable, reason, evaluation = check_ashtottari_applicability(
            ascendant_rashi=state.ascendant_rashi,
            graha_rashis=graha_rashis,
            tithi_paksha=state.panchanga.tithi_paksha,
            is_day_birth=is_day,
            rule_variant=ashtottari_variant,
        )

        return {
            "system": "ashtottari",
            "is_applicable": applicable,
            "applicability_reason": reason,
            "active_variant": ashtottari_variant,
            "evaluation": evaluation.model_dump(),
            "year_length_days": year_length,
            "source_citation": "BPHS Chapter 46, Verses 13-14 (108-Year Cycle)",
        }

    elif system_clean == "chara":
        graha_rashis = {p: g.rashi for p, g in state.grahas.items()}
        run_chara = get_running_chara_6_levels(
            birth_dt_utc=state.datetime_utc,
            ascendant_rashi=state.ascendant_rashi,
            graha_rashis=graha_rashis,
            target_dt_utc=eval_dt,
            variant=chara_variant,
            year_length_days=year_length,
        )

        running_levels_formatted = []
        for lvl in run_chara["levels"]:
            sl = lvl["start_utc"].astimezone(active_tz)
            el = lvl["end_utc"].astimezone(active_tz)
            running_levels_formatted.append({
                "level": lvl["level"],
                "level_name": lvl["level_name"],
                "level_code": lvl["level_code"],
                "lord": lvl["lord"],
                "name": lvl["lord"],
                "sign_name": lvl["lord"],
                "sign_index": lvl.get("sign_index"),
                "start_utc": lvl["start_utc"].isoformat(),
                "end_utc": lvl["end_utc"].isoformat(),
                "start_local": sl.strftime("%Y-%m-%d %H:%M:%S"),
                "end_local": el.strftime("%Y-%m-%d %H:%M:%S"),
                "zone_abbr": z_abbr,
                "zone_offset": z_off,
                "zone_str": z_str,
                "duration_days": lvl["duration_days"],
                "elapsed_seconds": lvl["elapsed_seconds"],
                "remaining_seconds": lvl["remaining_seconds"],
                "fraction_elapsed": lvl["fraction_elapsed"],
            })

        tree = compute_chara_dasha_tree(
            birth_dt_utc=state.datetime_utc,
            ascendant_rashi=state.ascendant_rashi,
            graha_rashis=graha_rashis,
            variant=chara_variant,
            year_length_days=year_length,
            max_level=level,
            from_dt=parsed_from,
            to_dt=parsed_to,
        )

        formatted_tree = [_format_node_dict(n, active_tz) for n in tree]
        active_md = running_levels_formatted[0] if running_levels_formatted else None
        active_ad = running_levels_formatted[1] if len(running_levels_formatted) > 1 else None

        return {
            "system": "chara",
            "variant": chara_variant,
            "year_length_days": year_length,
            "max_level": level,
            "as_of_utc": eval_dt.isoformat(),
            "as_of_local": eval_dt.astimezone(active_tz).strftime("%Y-%m-%d %H:%M:%S"),
            "timezone": str(active_tz),
            "zone_abbr": z_abbr,
            "zone_offset": z_off,
            "zone_str": z_str,
            "running_path": running_levels_formatted,
            "running_summary": run_chara["summary_path"],
            "active_md": active_md,
            "active_ad": active_ad,
            "tree": formatted_tree,
            "supported_levels": [1, 2, 3, 4, 5, 6],
            "source_citation": "K.N. Rao, 'Predicting Through Jaimini\'s Chara Dasha' (Vani Graphics, 1995)",
        }

    else:
        raise HTTPException(status_code=400, detail=f"Unknown dasha system: '{system}'")


# -----------------------------------------------------------------------------
# 2. On-Demand Lazy Children Subdivision Endpoint
# -----------------------------------------------------------------------------

@router.get("/kundalis/{kundali_id}/dashas/children")
def get_dasha_children(
    kundali_id: str,
    parent_lord: str = Query(..., description="Lord or sign of the parent period to subdivide"),
    parent_start: str = Query(..., description="Start UTC datetime ISO"),
    parent_end: str = Query(..., description="End UTC datetime ISO"),
    target_level: int = Query(..., ge=2, le=6, description="Hierarchy level for children (2..6)"),
    system: str = Query("vimshottari", description="Dasha system: vimshottari | yogini | chara"),
    parent_path: Optional[str] = Query(None, description="Comma-separated ancestral lord path, e.g. 'Jupiter,Saturn'"),
    as_of: Optional[str] = Query(None, description="Target evaluation timestamp (ISO) for running status"),
    tz: Optional[str] = Query(None, description="Display timezone (e.g. 'Asia/Kolkata', 'America/New_York', 'UTC')"),
    db: AppDatabase = Depends(get_app_db),
):
    """Subdivides a specific parent period on-demand with exact zero-drift arithmetic."""
    kundali = db.get_kundali(kundali_id)
    if not kundali:
        raise HTTPException(status_code=404, detail="Kundali not found")

    p_start = dt_parser.parse(parent_start)
    if p_start.tzinfo is None:
        p_start = p_start.replace(tzinfo=timezone.utc)

    p_end = dt_parser.parse(parent_end)
    if p_end.tzinfo is None:
        p_end = p_end.replace(tzinfo=timezone.utc)

    active_tz = _resolve_tz(tz, kundali.get("timezone", "Asia/Kolkata"))
    z_abbr, z_off, z_str = _format_tz_info(p_start, active_tz)
    path_list = [p.strip().capitalize() for p in parent_path.split(",")] if parent_path else [parent_lord.capitalize()]

    eval_as_of_utc = None
    if as_of:
        parsed_as_of = dt_parser.parse(as_of)
        if parsed_as_of.tzinfo is None:
            eval_as_of_utc = parsed_as_of.replace(tzinfo=active_tz).astimezone(timezone.utc)
        else:
            eval_as_of_utc = parsed_as_of.astimezone(timezone.utc)

    sys_clean = system.lower().strip()
    if sys_clean == "yogini":
        children = subdivide_yogini_period(
            parent_name=parent_lord,
            parent_start=p_start,
            parent_end=p_end,
            target_level=target_level,
            parent_path=path_list,
        )
    elif sys_clean == "chara":
        p_idx = 1
        for i, s_name in enumerate(CHARA_SIGNS_ORDER):
            if s_name.lower() == parent_lord.lower():
                p_idx = i + 1
                break
        children = subdivide_chara_period(
            parent_sign_index=p_idx,
            parent_start=p_start,
            parent_end=p_end,
            target_level=target_level,
            parent_path=path_list,
        )
    else:
        children = subdivide_period_exact(
            parent_start=p_start,
            parent_end=p_end,
            parent_lord=parent_lord,
            target_level=target_level,
            parent_path=path_list,
        )

    formatted_children = []
    for ch in children:
        c_dict = _format_node_dict(ch, active_tz)
        if eval_as_of_utc:
            c_dict["is_running"] = bool(ch.start_utc <= eval_as_of_utc < ch.end_utc)
        formatted_children.append(c_dict)

    return {
        "parent_lord": parent_lord.capitalize(),
        "parent_level": target_level - 1,
        "children_level": target_level,
        "children_level_name": LEVEL_NAMES[target_level],
        "children_level_code": LEVEL_CODES[target_level],
        "children_level_code": LEVEL_CODES[target_level],
        "timezone": str(active_tz),
        "zone_abbr": z_abbr,
        "zone_offset": z_off,
        "zone_str": z_str,
        "as_of_utc": eval_as_of_utc.isoformat() if eval_as_of_utc else None,
        "children": formatted_children,
    }


# -----------------------------------------------------------------------------
# 3. Bulk Multi-Level Running Dasha Endpoint
# -----------------------------------------------------------------------------

@router.post("/kundalis/{kundali_id}/dashas/bulk")
def get_bulk_dashas(
    kundali_id: str,
    payload: BulkDashaRequest,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Evaluates active running path up to target level for a list of transit timestamps."""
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

    moon_lon = state.grahas["moon"].sidereal_lon
    target_dts = []
    for d_str in payload.dates:
        p_dt = dt_parser.parse(d_str)
        if p_dt.tzinfo is None:
            p_dt = p_dt.replace(tzinfo=timezone.utc)
        target_dts.append(p_dt)

    results = []
    tz = zoneinfo.ZoneInfo(kundali.get("timezone", "Asia/Kolkata"))

    for t_dt in target_dts:
        run6 = get_running_dasha_6_levels(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=moon_lon,
            target_dt_utc=t_dt,
            year_length_days=payload.year_length,
        )
        selected_levels = run6.levels[:payload.level]
        results.append({
            "target_dt_utc": t_dt.isoformat(),
            "target_dt_local": t_dt.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
            "summary_path": ":".join(l.lord for l in selected_levels),
            "levels": [
                {
                    "level": l.level,
                    "level_name": l.level_name,
                    "level_code": l.level_code,
                    "lord": l.lord,
                    "start_utc": l.start_utc.isoformat(),
                    "end_utc": l.end_utc.isoformat(),
                    "start_local": l.start_utc.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
                    "end_local": l.end_utc.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
                    "duration_days": l.duration_days,
                    "fraction_elapsed": l.fraction_elapsed,
                }
                for l in selected_levels
            ],
        })

    return {
        "kundali_id": kundali_id,
        "requested_level": payload.level,
        "year_length_days": payload.year_length,
        "count": len(results),
        "results": results,
    }


# -----------------------------------------------------------------------------
# 4. Deterministic Dasha Export Endpoint (Markdown, CSV, JSON)
# -----------------------------------------------------------------------------

def _estimate_dasha_row_count(level: int, from_dt: Optional[datetime], to_dt: Optional[datetime], birth_dt: datetime) -> int:
    """Estimates the number of terminal rows for a given level and date window."""
    total_span_years = 120.0
    if from_dt and to_dt:
        span_days = max(1.0, (to_dt - from_dt).total_seconds() / 86400.0)
        fraction = min(1.0, span_days / (120.0 * 365.25))
    else:
        fraction = 1.0

    total_nodes_at_level = 9 ** level
    return max(1, int(math.ceil(total_nodes_at_level * fraction)))


@router.get("/kundalis/{kundali_id}/dashas/export")
def export_kundali_dashas(
    kundali_id: str,
    format: str = Query("markdown", description="markdown | csv | json"),
    level: int = Query(3, ge=1, le=6, description="Deepest level to export (1..6)"),
    from_date: Optional[str] = Query(None, alias="from", description="Filter start date ISO"),
    to_date: Optional[str] = Query(None, alias="to", description="Filter end date ISO"),
    year_length: float = Query(365.25, description="Year length in days"),
    tz: Optional[str] = Query(None, description="Export timezone (e.g. 'Asia/Kolkata', 'America/New_York', 'UTC')"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Exports dasha schedule deterministically with header settings and >50,000 row safeguard."""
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

    moon_lon = state.grahas["moon"].sidereal_lon
    active_tz = _resolve_tz(tz, kundali.get("timezone", "Asia/Kolkata"))
    z_abbr, z_off, z_str = _format_tz_info(state.datetime_utc, active_tz)

    parsed_from = dt_parser.parse(from_date) if from_date else None
    if parsed_from and parsed_from.tzinfo is None:
        parsed_from = parsed_from.replace(tzinfo=timezone.utc)

    parsed_to = dt_parser.parse(to_date) if to_date else None
    if parsed_to and parsed_to.tzinfo is None:
        parsed_to = parsed_to.replace(tzinfo=timezone.utc)

    est_rows = _estimate_dasha_row_count(level, parsed_from, parsed_to, state.datetime_utc)
    fmt = format.lower().strip()

    if est_rows > 50000 and fmt == "markdown":
        raise HTTPException(
            status_code=400,
            detail=(
                f"Estimated row count ({est_rows:,}) exceeds the 50,000 row safety threshold for Markdown. "
                "Please choose CSV format or narrow your date range filter."
            ),
        )

    # Generate tree
    nodes = generate_lazy_dasha_nodes(
        birth_dt_utc=state.datetime_utc,
        moon_sidereal_lon=moon_lon,
        max_level=level,
        from_dt=parsed_from,
        to_dt=parsed_to,
        year_length_days=year_length,
    )

    # Flatten nodes down to the requested level
    flat_rows: List[Dict[str, Any]] = []

    def collect_leaf_nodes(curr_node: DashaNode):
        if curr_node.level == level:
            s_loc = curr_node.start_utc.astimezone(active_tz)
            e_loc = curr_node.end_utc.astimezone(active_tz)
            flat_rows.append({
                "level": curr_node.level,
                "level_name": curr_node.level_name,
                "level_code": curr_node.level_code,
                "path": " > ".join(curr_node.path),
                "lord": curr_node.lord,
                "start_local": s_loc.strftime("%Y-%m-%d %H:%M:%S"),
                "end_local": e_loc.strftime("%Y-%m-%d %H:%M:%S"),
                "start_utc": curr_node.start_utc.strftime("%Y-%m-%d %H:%M:%S"),
                "end_utc": curr_node.end_utc.strftime("%Y-%m-%d %H:%M:%S"),
                "duration_days": curr_node.duration_days,
                "timezone": z_str,
            })
        else:
            for ch in curr_node.children:
                collect_leaf_nodes(ch)

    for md in nodes:
        collect_leaf_nodes(md)

    if fmt == "json":
        return {
            "kundali_id": kundali_id,
            "export_format": "json",
            "system": "vimshottari",
            "deepest_level": level,
            "level_name": LEVEL_NAMES[level],
            "year_length_days": year_length,
            "timezone": f"{str(active_tz)} ({z_str})",
            "row_count": len(flat_rows),
            "rows": flat_rows,
        }

    elif fmt == "csv":
        output = io.StringIO()
        # Metadata comments in header
        output.write(f"# Kundali ID: {kundali_id}\n")
        output.write(f"# Name: {kundali['name']}\n")
        output.write(f"# System: Vimshottari Dasha\n")
        output.write(f"# Deepest Level: {level} ({LEVEL_NAMES[level]})\n")
        output.write(f"# Year Length: {year_length} days\n")
        output.write(f"# Timezone: {str(active_tz)} ({z_str})\n")
        output.write(f"# Row Count: {len(flat_rows)}\n")

        if flat_rows:
            writer = csv.DictWriter(output, fieldnames=list(flat_rows[0].keys()))
            writer.writeheader()
            writer.writerows(flat_rows)
        return Response(content=output.getvalue(), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=dasha_lvl{level}_{kundali_id}.csv"})

    elif fmt == "markdown":
        output = io.StringIO()
        output.write(f"# Vimshottari Dasha Schedule: {kundali['name']}\n\n")
        output.write(f"- **System**: Vimshottari Dasha (120-Year Cycle)\n")
        output.write(f"- **Deepest Level**: {level} ({LEVEL_NAMES[level]})\n")
        output.write(f"- **Year Length**: {year_length} days\n")
        output.write(f"- **Timezone**: {str(active_tz)} ({z_str})\n")
        output.write(f"- **Periods Tabulated**: {len(flat_rows):,}\n\n")

        output.write("| Hierarchy Path | Lord | Start (Local) | End (Local) | Duration (Days) | Timezone |\n")
        output.write("|:---|:---:|:---:|:---:|:---:|:---:|\n")
        for r in flat_rows:
            output.write(f"| {r['path']} | {r['lord']} | {r['start_local']} | {r['end_local']} | {r['duration_days']:.2f} | {r['timezone']} |\n")

        return PlainTextResponse(content=output.getvalue(), media_type="text/markdown")

    else:
        raise HTTPException(status_code=400, detail=f"Unsupported export format '{format}'. Must be markdown, csv, or json.")


# -----------------------------------------------------------------------------
# 5. Bhava Chalit Endpoint
# -----------------------------------------------------------------------------

@router.get("/kundalis/{kundali_id}/chalit")
def get_kundali_chalit(
    kundali_id: str,
    house_system: str = Query("sripati", description="sripati | equal | placidus"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Computes Bhava Chalit houses, cusps/madhyas, sandhis, and shifted planets."""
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

    jd_ut = datetime_to_jd(state.datetime_utc)
    graha_lons = {p: g.sidereal_lon for p, g in state.grahas.items()}
    graha_ws = {p: g.house for p, g in state.grahas.items()}

    chalit_state = compute_bhava_chalit(
        jd_ut=jd_ut,
        lat=kundali["lat"],
        lon=kundali["lon"],
        ayanamsa_val=state.ayanamsa_value,
        graha_longitudes=graha_lons,
        graha_whole_sign_houses=graha_ws,
        house_system=house_system,
    )

    return chalit_state.model_dump()
