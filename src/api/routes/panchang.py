"""FastAPI routes for Panchang Page: Day View, Month Calendar, Muhurta Finder, and Marriage Matching.

Classical Citations:
- Surya Siddhanta, Chapter 14 (Astro-calendrical math)
- Muhurta Chintamani & Muhurta Deepika (Muhurta rules & Kala intervals)
- Brihat Parashara Hora Shastra (BPHS), Chapter 3 (Panchanga)
- Kalaprakasika & Narada Samhita (Electional astrology)
"""

import io
import csv
import calendar
from datetime import datetime, date, timedelta, timezone
from typing import Optional, List, Dict, Any, Tuple
import zoneinfo
from fastapi import APIRouter, HTTPException, Query, Depends, Body, Response
from fastapi.responses import PlainTextResponse
from dateutil import parser as dt_parser
from pydantic import BaseModel, Field

from src.api.dependencies import get_engine
from src.astro.core import AstroEngine
from src.storage.app_db import AppDatabase, get_default_app_db_path
from src.astro.panchanga_s5 import (
    calculate_comprehensive_panchanga,
    ComprehensivePanchangaState,
    TITHI_NAMES_EN,
    TITHI_NAMES_HI,
    VARA_NAMES_EN,
    VARA_NAMES_HI,
    NAKSHATRAS,
    NAKSHATRA_NAMES_HI,
    YOGAS,
    YOGA_NAMES_HI,
)
from src.astro.matching import (
    calculate_ashtakoota_matching,
    calculate_avakhada_chakra,
    AshtakootaMatchReport,
    AvakhadaChakra,
)
from src.astro.yogas import evaluate_doshas
from src.astro.time_utils import resolve_timezone_and_utc

router = APIRouter(prefix="/api/v1/panchang", tags=["Panchang & Muhurta"])


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


def canonicalize_tz_name(tz_str: Optional[str]) -> str:
    """Canonicalizes timezone names, aliasing Asia/Calcutta to Asia/Kolkata on input."""
    if not tz_str:
        return "Asia/Kolkata"
    cleaned = tz_str.strip()
    if cleaned.lower() in ("asia/calcutta", "calcutta", "ist"):
        return "Asia/Kolkata"
    return cleaned


def _resolve_tz(tz_str: Optional[str], default_tz: str = "UTC") -> zoneinfo.ZoneInfo:
    if tz_str and tz_str.strip():
        canon_req = canonicalize_tz_name(tz_str)
        try:
            return zoneinfo.ZoneInfo(canon_req)
        except Exception:
            pass
    canon_def = canonicalize_tz_name(default_tz)
    try:
        return zoneinfo.ZoneInfo(canon_def)
    except Exception:
        return zoneinfo.ZoneInfo("UTC")


def _format_tz_offset(dt: datetime, tz: zoneinfo.ZoneInfo) -> Tuple[str, str, str]:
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


# -----------------------------------------------------------------------------
# 1. Day View Endpoint with Transitions Timeline
# -----------------------------------------------------------------------------

@router.get("/day")
def get_panchang_day(
    date_str: str = Query(..., alias="date", description="Target date YYYY-MM-DD"),
    lat: float = Query(23.8, description="Latitude"),
    lon: float = Query(86.45, description="Longitude"),
    tz: str = Query("Asia/Kolkata", description="IANA Timezone"),
    kundali_id: Optional[str] = Query(None, description="Optional kundali for Tarabala/Chandrabala"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Computes comprehensive daily Vedic Panchanga with transitions timeline."""
    active_tz = _resolve_tz(tz, "Asia/Kolkata")
    try:
        target_date = date.fromisoformat(date_str)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Expected YYYY-MM-DD.")

    # Target noon local time converted to UTC for robust daily snapshot
    noon_local = datetime(target_date.year, target_date.month, target_date.day, 12, 0, 0, tzinfo=active_tz)
    dt_utc = noon_local.astimezone(timezone.utc)

    natal_nak = None
    natal_rashi = None
    if kundali_id:
        k = db.get_kundali(kundali_id)
        if k:
            b_dt = dt_parser.parse(k["datetime_utc"])
            b_state = engine.get_state(b_dt, lat=k["lat"], lon=k["lon"])
            natal_nak = b_state.grahas["moon"].nakshatra
            natal_rashi = b_state.grahas["moon"].rashi

    state = calculate_comprehensive_panchanga(
        dt_utc=dt_utc,
        lat=lat,
        lon=lon,
        tz_str=str(active_tz),
        natal_moon_nakshatra=natal_nak,
        natal_moon_rashi=natal_rashi,
    )

    z_abbr, z_off, z_str = _format_tz_offset(dt_utc, active_tz)

    # Build transitions timeline for the day
    timeline: List[Dict[str, Any]] = []
    if state.tithi.end_time_local:
        timeline.append({
            "limb": "Tithi",
            "current_name": state.tithi.name_en,
            "current_name_hi": state.tithi.name_hi,
            "end_time_utc": state.tithi.end_time_utc,
            "end_time_local": state.tithi.end_time_local,
            "next_name": TITHI_NAMES_EN[state.tithi.index % 30],
            "next_name_hi": TITHI_NAMES_HI[state.tithi.index % 30],
        })

    if state.nakshatra.end_time_local:
        timeline.append({
            "limb": "Nakshatra",
            "current_name": state.nakshatra.name_en,
            "current_name_hi": state.nakshatra.name_hi,
            "end_time_utc": state.nakshatra.end_time_utc,
            "end_time_local": state.nakshatra.end_time_local,
            "next_name": NAKSHATRAS[state.nakshatra.index % 27].capitalize(),
            "next_name_hi": NAKSHATRA_NAMES_HI[state.nakshatra.index % 27],
        })

    if state.yoga.end_time_local:
        timeline.append({
            "limb": "Yoga",
            "current_name": state.yoga.name_en,
            "current_name_hi": state.yoga.name_hi,
            "end_time_utc": state.yoga.end_time_utc,
            "end_time_local": state.yoga.end_time_local,
            "next_name": YOGAS[state.yoga.index % 27].capitalize(),
            "next_name_hi": YOGA_NAMES_HI[state.yoga.index % 27],
        })

    if state.karana.end_time_local:
        timeline.append({
            "limb": "Karana",
            "current_name": state.karana.name_en,
            "current_name_hi": state.karana.name_hi,
            "end_time_utc": state.karana.end_time_utc,
            "end_time_local": state.karana.end_time_local,
            "next_name": "Next Karana",
            "next_name_hi": "अगला करण",
        })

    return {
        "date": date_str,
        "timezone": str(active_tz),
        "zone_abbr": z_abbr,
        "zone_offset": z_off,
        "zone_str": z_str,
        "state": state.model_dump(),
        "transitions_timeline": timeline,
    }


# -----------------------------------------------------------------------------
# 2. Month Calendar Endpoint
# -----------------------------------------------------------------------------

@router.get("/month")
def get_panchang_month(
    year: int = Query(..., ge=1800, le=2400, description="Calendar year"),
    month: int = Query(..., ge=1, le=12, description="Month (1..12)"),
    lat: float = Query(23.8, description="Latitude"),
    lon: float = Query(86.45, description="Longitude"),
    tz: str = Query("Asia/Kolkata", description="IANA Timezone"),
):
    """Computes monthly calendar grid with daily tithi, nakshatra, paksha, and key religious markers."""
    active_tz = _resolve_tz(tz, "Asia/Kolkata")
    first_weekday_py, num_days = calendar.monthrange(year, month)
    days: List[Dict[str, Any]] = []

    for d in range(1, num_days + 1):
        noon_local = datetime(year, month, d, 12, 0, 0, tzinfo=active_tz)
        dt_utc = noon_local.astimezone(timezone.utc)
        p_state = calculate_comprehensive_panchanga(
            dt_utc=dt_utc,
            lat=lat,
            lon=lon,
            tz_str=str(active_tz),
        )

        # Detect markers
        markers: List[str] = []
        t_idx = p_state.tithi.index
        if t_idx == 15:
            markers.append("Purnima (Full Moon)")
        elif t_idx == 30:
            markers.append("Amavasya (New Moon)")
        elif t_idx in (11, 26):
            markers.append("Ekadashi")
        elif t_idx in (13, 28):
            markers.append("Pradosha")

        days.append({
            "date": f"{year:04d}-{month:02d}-{d:02d}",
            "day": d,
            "weekday": p_state.vara.name_en,
            "weekday_hi": p_state.vara.name_hi,
            "tithi_name": p_state.tithi.name_en,
            "tithi_name_hi": p_state.tithi.name_hi,
            "tithi_end_local": p_state.tithi.end_time_local,
            "nakshatra_name": p_state.nakshatra.name_en,
            "nakshatra_name_hi": p_state.nakshatra.name_hi,
            "nakshatra_end_local": p_state.nakshatra.end_time_local,
            "paksha": p_state.masa.paksha,
            "paksha_hi": p_state.masa.paksha_hi,
            "sunrise_local": p_state.solar_times.sunrise_local,
            "sunset_local": p_state.solar_times.sunset_local,
            "markers": markers,
        })

    return {
        "year": year,
        "month": month,
        "month_name": calendar.month_name[month],
        "first_weekday_py": first_weekday_py,
        "first_weekday_name": calendar.day_name[first_weekday_py],
        "sun_start_offset": (first_weekday_py + 1) % 7,
        "mon_start_offset": first_weekday_py,
        "total_days": num_days,
        "timezone": str(active_tz),
        "days": days,
    }


# -----------------------------------------------------------------------------
# 3. Muhurta Finder (Classical Rule Engine - Pass / Fail Only)
# -----------------------------------------------------------------------------

SUITABLE_NAKSHATRAS = {
    "buying": [1, 4, 5, 8, 14, 17, 27],           # Ashwini, Rohini, Mrigashira, Pushya, Chitra, Anuradha, Revati
    "new_shop_business": [1, 4, 5, 8, 13, 14, 17, 22, 27],
    "new_work": [1, 4, 5, 8, 13, 14, 15, 17, 22, 27],
    "travel": [1, 5, 7, 8, 13, 17, 22, 23, 27],
    "griha_pravesh": [4, 5, 12, 14, 17, 21, 26, 27],  # Rohini, Mrigashira, U.Phalguni, Chitra, Anuradha, U.Ashadha, U.Bhadrapada, Revati
    "marriage": [4, 5, 10, 12, 13, 15, 17, 19, 21, 26, 27],
    "vehicle_purchase": [1, 4, 7, 8, 13, 15, 22, 23, 24, 27],
}

AVOID_VARAS = {
    "griha_pravesh": [2, 6],  # Tuesday (2), Saturday (6)
    "marriage": [2, 6],
    "buying": [2],
    "new_shop_business": [2],
    "new_work": [2, 6],
    "travel": [],
    "vehicle_purchase": [2, 6],
}


PANCHAKA_BANS = {
    "buying": [1, 6],
    "new_shop_business": [1, 2],
    "new_work": [1, 4],
    "travel": [1, 6],
    "griha_pravesh": [1, 2],
    "marriage": [1, 8],
    "vehicle_purchase": [1, 6],
}

PANCHAKA_NAMES = {
    1: "Mrityu Panchaka (Danger/Fatal)",
    2: "Agni Panchaka (Fire Hazard)",
    4: "Raja Panchaka (Conflict)",
    6: "Chora Panchaka (Loss/Theft)",
    8: "Roga Panchaka (Disease)",
}


class MuhurtaRequest(BaseModel):
    activity: str = Field(..., description="buying | new_shop_business | new_work | travel | griha_pravesh | marriage | vehicle_purchase")
    from_date: str = Field(..., description="Start date YYYY-MM-DD")
    to_date: str = Field(..., description="End date YYYY-MM-DD")
    lat: float = 23.8
    lon: float = 86.45
    tz: str = "Asia/Kolkata"
    kundali_id: Optional[str] = None
    rule_variant: str = "classical_chintamani"
    treat_preferred_as_mandatory: bool = Field(False, description="When true, Tarabala and Chandrabala failures eliminate windows")


@router.post("/muhurta")
def find_muhurta(
    req: MuhurtaRequest,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Evaluates 30-minute time windows, merges contiguous passed intervals, and separates Mandatory vs Preferred tiers.
    
    All rule sets marked [?] unverified.
    """
    active_tz = _resolve_tz(req.tz, "Asia/Kolkata")
    try:
        start_d = date.fromisoformat(req.from_date)
        end_d = date.fromisoformat(req.to_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date range format. Use YYYY-MM-DD.")

    if (end_d - start_d).days > 60:
        raise HTTPException(status_code=400, detail="Maximum date range is 60 days.")

    natal_nak = None
    natal_rashi = None
    if req.kundali_id:
        k = db.get_kundali(req.kundali_id)
        if k:
            b_dt = dt_parser.parse(k["datetime_utc"])
            if b_dt.tzinfo is None:
                b_dt = b_dt.replace(tzinfo=timezone.utc)
            b_state = engine.get_state(b_dt, lat=k["lat"], lon=k["lon"])
            natal_nak = b_state.grahas["moon"].nakshatra
            natal_rashi = b_state.grahas["moon"].rashi

    allowed_naks = SUITABLE_NAKSHATRAS.get(req.activity, [])
    avoid_varas = AVOID_VARAS.get(req.activity, [])
    activity_panchaka_bans = PANCHAKA_BANS.get(req.activity, [1])

    # Tracking counters for two-tier funnel
    total_slots = 0
    t1_fail_vara = 0
    t1_fail_tithi = 0
    t1_fail_nakshatra = 0
    t1_fail_yoga_karana = 0
    t1_fail_panchaka = 0
    t1_fail_time_window = 0
    t1_survivors = 0

    t2_fail_tarabala = 0
    t2_fail_chandrabala = 0
    t2_survivors = 0

    passed_slots: List[Dict[str, Any]] = []

    curr = start_d
    while curr <= end_d:
        noon_local = datetime(curr.year, curr.month, curr.day, 12, 0, 0, tzinfo=active_tz)
        base_state = calculate_comprehensive_panchanga(
            dt_utc=noon_local.astimezone(timezone.utc),
            lat=req.lat,
            lon=req.lon,
            tz_str=str(active_tz),
        )

        sunrise_dt = datetime.strptime(base_state.solar_times.sunrise_local, "%Y-%m-%d %H:%M:%S").replace(tzinfo=active_tz)
        sunset_dt = datetime.strptime(base_state.solar_times.sunset_local, "%Y-%m-%d %H:%M:%S").replace(tzinfo=active_tz)
        rahu_start = datetime.strptime(base_state.rahu_kala.start_local, "%Y-%m-%d %H:%M:%S").replace(tzinfo=active_tz)
        rahu_end = datetime.strptime(base_state.rahu_kala.end_local, "%Y-%m-%d %H:%M:%S").replace(tzinfo=active_tz)
        yama_start = datetime.strptime(base_state.yamaganda.start_local, "%Y-%m-%d %H:%M:%S").replace(tzinfo=active_tz)
        yama_end = datetime.strptime(base_state.yamaganda.end_local, "%Y-%m-%d %H:%M:%S").replace(tzinfo=active_tz)
        gulika_start = datetime.strptime(base_state.gulika_kala.start_local, "%Y-%m-%d %H:%M:%S").replace(tzinfo=active_tz)
        gulika_end = datetime.strptime(base_state.gulika_kala.end_local, "%Y-%m-%d %H:%M:%S").replace(tzinfo=active_tz)

        slot = sunrise_dt
        while slot + timedelta(minutes=30) <= sunset_dt + timedelta(minutes=5):
            total_slots += 1
            w_start = slot
            w_end = min(slot + timedelta(minutes=30), sunset_dt)
            w_mid = w_start + (w_end - w_start) / 2
            w_mid_utc = w_mid.astimezone(timezone.utc)

            p_slot = calculate_comprehensive_panchanga(
                dt_utc=w_mid_utc,
                lat=req.lat,
                lon=req.lon,
                tz_str=str(active_tz),
                natal_moon_nakshatra=natal_nak,
                natal_moon_rashi=natal_rashi,
            )

            # Ascendant and Panchaka
            slot_chart = engine.get_state(w_mid_utc, lat=req.lat, lon=req.lon)
            lagna_sign = int(slot_chart.ascendant_sidereal // 30.0) + 1
            panchaka_val = (p_slot.tithi.index + p_slot.vara.index + p_slot.nakshatra.index + lagna_sign) % 9

            # -------------------------------------------------------------
            # TIER 1: MANDATORY RULES (Decides Window Pass/Fail)
            # -------------------------------------------------------------
            # 1. Vara
            v_fail = p_slot.vara.index in avoid_varas
            # 2. Tithi (Rikta 4, 9, 14 or Amavasya 30)
            t_fail = ((p_slot.tithi.index % 15) in (4, 9, 14)) or p_slot.tithi.index == 30
            # 3. Nakshatra group per activity
            n_fail = p_slot.nakshatra.index not in allowed_naks if allowed_naks else False
            # 4. Inauspicious Yoga (Vyatipata 17, Vaidhrithi 27) & Karana (Vishti/Bhadra)
            y_fail = p_slot.yoga.index in (17, 27)
            k_fail = p_slot.karana.index in (8, 15, 22, 29, 36, 43, 50, 57)
            yk_fail = y_fail or k_fail
            # 5. Panchaka Dosha
            p_fail = panchaka_val in activity_panchaka_bans
            # 6. Time-Window Bans (Rahu Kala, Yamaganda, Gulika Kala)
            in_rahu = (w_start < rahu_end and w_end > rahu_start)
            in_yama = (w_start < yama_end and w_end > yama_start)
            in_gulika = (w_start < gulika_end and w_end > gulika_start)
            tw_fail = in_rahu or in_yama or in_gulika

            # Sequential elimination breakdown for Tier 1
            if v_fail:
                t1_fail_vara += 1
            elif t_fail:
                t1_fail_tithi += 1
            elif n_fail:
                t1_fail_nakshatra += 1
            elif yk_fail:
                t1_fail_yoga_karana += 1
            elif p_fail:
                t1_fail_panchaka += 1
            elif tw_fail:
                t1_fail_time_window += 1
            else:
                t1_survivors += 1

            t1_passed = not (v_fail or t_fail or n_fail or yk_fail or p_fail or tw_fail)

            # -------------------------------------------------------------
            # TIER 2: PREFERRED RULES (Shown per window; do not eliminate unless toggled)
            # -------------------------------------------------------------
            tarabala_fav = p_slot.tarabala.is_favorable if p_slot.tarabala else True
            chandrabala_fav = p_slot.chandrabala.is_favorable if p_slot.chandrabala else True
            t2_passed = tarabala_fav and chandrabala_fav

            if t1_passed:
                if not tarabala_fav:
                    t2_fail_tarabala += 1
                elif not chandrabala_fav:
                    t2_fail_chandrabala += 1
                else:
                    t2_survivors += 1

            # Final acceptance based on toggle
            is_accepted = (t1_passed and t2_passed) if req.treat_preferred_as_mandatory else t1_passed

            if is_accepted:
                passed_slots.append({
                    "date": curr.isoformat(),
                    "weekday": VARA_NAMES_EN[p_slot.vara.index],
                    "start_dt": w_start,
                    "end_dt": w_end,
                    "tithi_name": p_slot.tithi.name_en,
                    "nakshatra_name": p_slot.nakshatra.name_en,
                    "nakshatra_id": p_slot.nakshatra.index,
                    "hora_lord": p_slot.current_hora.lord if p_slot.current_hora else "",
                    "panchaka_idx": panchaka_val,
                    "panchaka_name": PANCHAKA_NAMES.get(panchaka_val, "Shubha (Auspicious)"),
                    "preferred": {
                        "tarabala": {
                            "tara": p_slot.tarabala.tara_name_en if p_slot.tarabala else None,
                            "is_favorable": tarabala_fav,
                            "rule_tier": "PREFERRED [?]",
                            "source": "BPHS Chapter 43 [?]",
                        },
                        "chandrabala": {
                            "house": p_slot.chandrabala.house_from_moon if p_slot.chandrabala else None,
                            "is_favorable": chandrabala_fav,
                            "rule_tier": "PREFERRED [?]",
                            "source": "Muhurta Chintamani Chapter 1 [?]",
                        },
                        "all_preferred_passed": t2_passed,
                    },
                })

            slot += timedelta(minutes=30)

        curr += timedelta(days=1)

    # -------------------------------------------------------------
    # Contiguous Window Merging
    # -------------------------------------------------------------
    merged_windows: List[Dict[str, Any]] = []
    if passed_slots:
        current_win = dict(passed_slots[0])
        for nxt in passed_slots[1:]:
            # Check if contiguous: same date, nxt.start_dt == current_win.end_dt, same nakshatra & preferred status
            is_contig = (
                nxt["date"] == current_win["date"]
                and nxt["start_dt"] == current_win["end_dt"]
                and nxt["nakshatra_id"] == current_win["nakshatra_id"]
                and nxt["preferred"]["all_preferred_passed"] == current_win["preferred"]["all_preferred_passed"]
            )
            if is_contig:
                current_win["end_dt"] = nxt["end_dt"]
            else:
                dur = int((current_win["end_dt"] - current_win["start_dt"]).total_seconds() / 60)
                merged_windows.append({
                    "date": current_win["date"],
                    "weekday": current_win["weekday"],
                    "start_local": current_win["start_dt"].strftime("%Y-%m-%d %H:%M"),
                    "end_local": current_win["end_dt"].strftime("%Y-%m-%d %H:%M"),
                    "time_window": f"{current_win['start_dt'].strftime('%H:%M')} - {current_win['end_dt'].strftime('%H:%M')}",
                    "duration_minutes": dur,
                    "tithi": current_win["tithi_name"],
                    "nakshatra": current_win["nakshatra_name"],
                    "hora_lord": current_win["hora_lord"],
                    "panchaka": current_win["panchaka_name"],
                    "preferred": current_win["preferred"],
                })
                current_win = dict(nxt)

        dur = int((current_win["end_dt"] - current_win["start_dt"]).total_seconds() / 60)
        merged_windows.append({
            "date": current_win["date"],
            "weekday": current_win["weekday"],
            "start_local": current_win["start_dt"].strftime("%Y-%m-%d %H:%M"),
            "end_local": current_win["end_dt"].strftime("%Y-%m-%d %H:%M"),
            "time_window": f"{current_win['start_dt'].strftime('%H:%M')} - {current_win['end_dt'].strftime('%H:%M')}",
            "duration_minutes": dur,
            "tithi": current_win["tithi_name"],
            "nakshatra": current_win["nakshatra_name"],
            "hora_lord": current_win["hora_lord"],
            "panchaka": current_win["panchaka_name"],
            "preferred": current_win["preferred"],
        })

    # Build Funnel Response per Tier
    r_curr = total_slots
    t1_steps = [
        {"step": "Total 30-Min Windows Evaluated", "eliminated": 0, "remaining": r_curr, "tier": "ALL"},
    ]
    r_curr -= t1_fail_vara
    t1_steps.append({"step": "1. Vara Filter (Avoid Inauspicious Days)", "eliminated": t1_fail_vara, "remaining": r_curr, "tier": "MANDATORY [?]"})
    r_curr -= t1_fail_tithi
    t1_steps.append({"step": "2. Tithi Filter (Exclude Rikta 4/9/14 & Amavasya 30)", "eliminated": t1_fail_tithi, "remaining": r_curr, "tier": "MANDATORY [?]"})
    r_curr -= t1_fail_nakshatra
    t1_steps.append({"step": "3. Nakshatra Group (Approved Activity Stars)", "eliminated": t1_fail_nakshatra, "remaining": r_curr, "tier": "MANDATORY [?]"})
    r_curr -= t1_fail_yoga_karana
    t1_steps.append({"step": "4. Yoga & Karana Mahadosha (Exclude Vyatipata/Vaidhrithi & Vishti)", "eliminated": t1_fail_yoga_karana, "remaining": r_curr, "tier": "MANDATORY [?]"})
    r_curr -= t1_fail_panchaka
    t1_steps.append({"step": "5. Panchaka Dosha (Mrityu/Agni/Raja/Chora/Roga)", "eliminated": t1_fail_panchaka, "remaining": r_curr, "tier": "MANDATORY [?]"})
    r_curr -= t1_fail_time_window
    t1_steps.append({"step": "6. Time-Window Bans (Avoid Rahu Kala, Yamaganda, Gulika)", "eliminated": t1_fail_time_window, "remaining": r_curr, "tier": "MANDATORY [?]"})

    t2_steps = []
    if natal_nak:
        t2_rem = t1_survivors
        t2_steps.append({"step": "Tier 1 Mandatory Survivors", "eliminated": 0, "remaining": t2_rem, "tier": "TIER-1 BASE"})
        t2_rem -= t2_fail_tarabala
        t2_steps.append({"step": "7. Tarabala Filter (Exclude Inauspicious Taras)", "eliminated": t2_fail_tarabala, "remaining": t2_rem, "tier": "PREFERRED [?]"})
        t2_rem -= t2_fail_chandrabala
        t2_steps.append({"step": "8. Chandrabala Filter (Exclude 6/8/12 from Natal Moon)", "eliminated": t2_fail_chandrabala, "remaining": t2_rem, "tier": "PREFERRED [?]"})

    return {
        "activity": req.activity,
        "from_date": req.from_date,
        "to_date": req.to_date,
        "timezone": str(active_tz),
        "rule_setting": f"{req.rule_variant} [?]",
        "treat_preferred_as_mandatory": req.treat_preferred_as_mandatory,
        "total_windows_evaluated": total_slots,
        "passed_windows_count": len(merged_windows),
        "funnel": {
            "total_slots": total_slots,
            "mandatory_survivors_slots": t1_survivors,
            "preferred_survivors_slots": t2_survivors,
            "merged_windows_count": len(merged_windows),
            "tier1_mandatory_funnel": t1_steps,
            "tier2_preferred_funnel": t2_steps,
        },
        "windows": merged_windows,
    }


# -----------------------------------------------------------------------------
# 4. Marriage Muhurta & Ashtakoota Matching
# -----------------------------------------------------------------------------

class MarriageMatchRequest(BaseModel):
    groom_kundali_id: Optional[str] = None
    bride_kundali_id: Optional[str] = None
    from_date: Optional[str] = Field(None, description="Start date YYYY-MM-DD (optional if only matching)")
    to_date: Optional[str] = Field(None, description="End date YYYY-MM-DD (optional if only matching)")
    lat: float = 23.8
    lon: float = 86.45
    tz: str = "Asia/Kolkata"
    vashya_variant: str = "muhurta_chintamani"
    graha_maitri_variant: str = "benefic_affinity"


@router.get("/kundalis/{kundali_id}/avakhada")
def get_native_avakhada(
    kundali_id: str,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Computes exact Avakhada Chakra for a saved kundali."""
    k = db.get_kundali(kundali_id)
    if not k:
        raise HTTPException(status_code=404, detail="Kundali not found")
    dt = dt_parser.parse(k["datetime_utc"])
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    st = engine.get_state(dt, lat=k["lat"], lon=k["lon"])
    moon = st.grahas["moon"]
    av = calculate_avakhada_chakra(moon.rashi, moon.nakshatra, moon.pada)
    return av.model_dump()


@router.post("/marriage-muhurta")
def evaluate_marriage_muhurta(
    req: MarriageMatchRequest,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Evaluates marriage muhurta windows and Ashtakoota matching with zero subjective verdicts."""
    active_tz = _resolve_tz(req.tz, "Asia/Kolkata")
    
    # 1. Muhurta finder for marriage activity if dates provided
    muhurta_res = None
    if req.from_date and req.to_date:
        muhurta_res = find_muhurta(
            MuhurtaRequest(
                activity="marriage",
                from_date=req.from_date,
                to_date=req.to_date,
                lat=req.lat,
                lon=req.lon,
                tz=req.tz,
                kundali_id=req.groom_kundali_id or req.bride_kundali_id,
            ),
            db=db,
            engine=engine,
        )

    # 2. Ashtakoota matching if both charts provided
    ashtakoota_res = None
    if req.groom_kundali_id and req.bride_kundali_id:
        g = db.get_kundali(req.groom_kundali_id)
        b = db.get_kundali(req.bride_kundali_id)
        if g and b:
            g_dt = dt_parser.parse(g["datetime_utc"])
            b_dt = dt_parser.parse(b["datetime_utc"])
            if g_dt.tzinfo is None:
                g_dt = g_dt.replace(tzinfo=timezone.utc)
            if b_dt.tzinfo is None:
                b_dt = b_dt.replace(tzinfo=timezone.utc)
            g_st = engine.get_state(g_dt, lat=g["lat"], lon=g["lon"])
            b_st = engine.get_state(b_dt, lat=b["lat"], lon=b["lon"])

            g_moon = g_st.grahas["moon"]
            b_moon = b_st.grahas["moon"]

            # Evaluate S8 Manglik status for cross-check
            g_dosha = evaluate_doshas(g_st)
            b_dosha = evaluate_doshas(b_st)
            g_m_obj = g_dosha.get("manglik")
            b_m_obj = b_dosha.get("manglik")
            g_manglik = getattr(g_m_obj, "is_present", False) if g_m_obj else False
            b_manglik = getattr(b_m_obj, "is_present", False) if b_m_obj else False

            report = calculate_ashtakoota_matching(
                groom_rashi=g_moon.rashi,
                groom_nakshatra=g_moon.nakshatra,
                groom_pada=g_moon.pada,
                bride_rashi=b_moon.rashi,
                bride_nakshatra=b_moon.nakshatra,
                bride_pada=b_moon.pada,
                groom_is_manglik=g_manglik,
                bride_is_manglik=b_manglik,
                vashya_variant=req.vashya_variant,
                graha_maitri_variant=req.graha_maitri_variant,
            )
            ashtakoota_res = report.model_dump()

    return {
        "muhurta_windows": muhurta_res["windows"] if muhurta_res else [],
        "funnel": muhurta_res["funnel"] if muhurta_res else None,
        "ashtakoota_matching": ashtakoota_res,
        "school": f"Ashtakoota (36 Points) [{req.vashya_variant}, {req.graha_maitri_variant}]",
    }


# -----------------------------------------------------------------------------
# 5. Export Endpoint (Day or Month View in Chosen Zone)
# -----------------------------------------------------------------------------

@router.get("/export")
def export_panchang(
    mode: str = Query("day", description="'day' or 'month'"),
    date_str: Optional[str] = Query(None, alias="date", description="YYYY-MM-DD for day mode"),
    year: Optional[int] = Query(None, description="Year for month mode"),
    month: Optional[int] = Query(None, description="Month (1..12) for month mode"),
    lat: float = Query(23.8, description="Latitude"),
    lon: float = Query(86.45, description="Longitude"),
    tz: str = Query("Asia/Kolkata", description="IANA Timezone"),
    kundali_id: Optional[str] = Query(None, description="Optional kundali for Tarabala/Chandrabala"),
    format: str = Query("markdown", description="'markdown' or 'csv'"),
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Exports Panchang day or month view formatted in the selected timezone."""
    active_tz = _resolve_tz(tz, "Asia/Kolkata")
    fmt = format.lower().strip()

    if mode == "day":
        if not date_str:
            date_str = date.today().isoformat()
        res = get_panchang_day(
            date_str=date_str,
            lat=lat,
            lon=lon,
            tz=str(active_tz),
            kundali_id=kundali_id,
            db=db,
            engine=engine,
        )
        st = res["state"]

        if fmt == "csv":
            output = io.StringIO()
            output.write(f"# Panchanga Day Export - {date_str}\n")
            output.write(f"# Timezone: {str(active_tz)} ({res['zone_str']})\n")
            output.write(f"# Place: Lat {lat}, Lon {lon}\n")
            writer = csv.writer(output)
            writer.writerow(["Limb", "Name", "Start/End (Local)", "Details"])
            writer.writerow(["Tithi", st["tithi"]["name_en"], st["tithi"]["end_time_local"] or "Full Day", st["masa"]["paksha"]])
            writer.writerow(["Vara", st["vara"]["name_en"], "-", "Solar Day"])
            writer.writerow(["Nakshatra", st["nakshatra"]["name_en"], st["nakshatra"]["end_time_local"] or "Full Day", f"Pada {st['nakshatra']['index']}"])
            writer.writerow(["Yoga", st["yoga"]["name_en"], st["yoga"]["end_time_local"] or "Full Day", "-"])
            writer.writerow(["Karana", st["karana"]["name_en"], st["karana"]["end_time_local"] or "Full Day", "-"])
            writer.writerow(["Sunrise", "-", st["solar_times"]["sunrise_local"], "-"])
            writer.writerow(["Sunset", "-", st["solar_times"]["sunset_local"], "-"])
            writer.writerow(["Rahu Kala", "-", f"{st['rahu_kala']['start_local']} to {st['rahu_kala']['end_local']}", "Inauspicious"])
            writer.writerow(["Abhijit", "-", f"{st['abhijit_muhurta']['start_local']} to {st['abhijit_muhurta']['end_local']}", "Auspicious"])
            return Response(content=output.getvalue(), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=panchang_{date_str}.csv"})

        else:  # Markdown
            output = io.StringIO()
            output.write(f"# Vedic Panchanga: {date_str}\n\n")
            output.write(f"- **Timezone**: {str(active_tz)} ({res['zone_str']})\n")
            output.write(f"- **Coordinates**: {lat}° N, {lon}° E\n")
            output.write(f"- **Sunrise**: {st['solar_times']['sunrise_local']} | **Sunset**: {st['solar_times']['sunset_local']}\n")
            output.write(f"- **Masa**: {st['masa']['amanta_name']} ({st['masa']['paksha']}) | **Ritu**: {st['ritu']} | **Ayana**: {st['ayana']}\n\n")
            output.write("| Limb | Name (EN) | Name (HI) | End Time (Local) |\n")
            output.write("|:---|:---|:---|:---|\n")
            output.write(f"| Tithi | {st['tithi']['name_en']} | {st['tithi']['name_hi']} | {st['tithi']['end_time_local'] or 'Throughout Day'} |\n")
            output.write(f"| Nakshatra | {st['nakshatra']['name_en']} | {st['nakshatra']['name_hi']} | {st['nakshatra']['end_time_local'] or 'Throughout Day'} |\n")
            output.write(f"| Yoga | {st['yoga']['name_en']} | {st['yoga']['name_hi']} | {st['yoga']['end_time_local'] or 'Throughout Day'} |\n")
            output.write(f"| Karana | {st['karana']['name_en']} | {st['karana']['name_hi']} | {st['karana']['end_time_local'] or 'Throughout Day'} |\n")
            output.write(f"| Vara | {st['vara']['name_en']} | {st['vara']['name_hi']} | - |\n\n")
            output.write("### Auspicious & Inauspicious Intervals\n")
            output.write(f"- **Abhijit Muhurta**: {st['abhijit_muhurta']['start_local']} to {st['abhijit_muhurta']['end_local']} (Auspicious)\n")
            output.write(f"- **Rahu Kala**: {st['rahu_kala']['start_local']} to {st['rahu_kala']['end_local']} (Inauspicious)\n")
            output.write(f"- **Yamaganda**: {st['yamaganda']['start_local']} to {st['yamaganda']['end_local']} (Inauspicious)\n")
            output.write(f"- **Gulika Kala**: {st['gulika_kala']['start_local']} to {st['gulika_kala']['end_local']} (Inauspicious)\n")
            return PlainTextResponse(content=output.getvalue(), media_type="text/markdown")

    else:  # Month mode
        y = year or date.today().year
        m = month or date.today().month
        m_res = get_panchang_month(year=y, month=m, lat=lat, lon=lon, tz=str(active_tz))

        if fmt == "csv":
            output = io.StringIO()
            output.write(f"# Panchanga Month Export - {calendar.month_name[m]} {y}\n")
            output.write(f"# Timezone: {str(active_tz)}\n")
            writer = csv.writer(output)
            writer.writerow(["Date", "Weekday", "Tithi", "Nakshatra", "Paksha", "Sunrise", "Sunset", "Markers"])
            for row in m_res["days"]:
                writer.writerow([row["date"], row["weekday"], row["tithi_name"], row["nakshatra_name"], row["paksha"], row["sunrise_local"], row["sunset_local"], "; ".join(row["markers"])])
            return Response(content=output.getvalue(), media_type="text/csv", headers={"Content-Disposition": f"attachment; filename=panchang_month_{y}_{m:02d}.csv"})

        else:
            output = io.StringIO()
            output.write(f"# Vedic Calendar: {calendar.month_name[m]} {y}\n\n")
            output.write(f"- **Timezone**: {str(active_tz)}\n")
            output.write(f"- **Place**: Lat {lat}, Lon {lon}\n\n")
            output.write("| Date | Day | Tithi | Nakshatra | Paksha | Markers |\n")
            output.write("|:---|:---|:---|:---|:---|:---|\n")
            for row in m_res["days"]:
                output.write(f"| {row['date']} | {row['weekday']} | {row['tithi_name']} | {row['nakshatra_name']} | {row['paksha']} | {', '.join(row['markers']) or '-'} |\n")
            return PlainTextResponse(content=output.getvalue(), media_type="text/markdown")
