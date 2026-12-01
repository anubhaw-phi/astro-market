"""Mundane Astrology Engine: Sign Ingresses, Eclipses, and Lunations.

Calculates:
1. Surya Sankranti (Sun ingress into each of the 12 signs)
2. Solar and Lunar Eclipses via Swiss Ephemeris with NASA catalogue benchmarking
3. Lunations (New Moon / Amavasya and Full Moon / Purnima)
4. Chart casting at ingress/eclipse/lunation instants for any location and timezone
"""

from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Tuple
import zoneinfo
import swisseph as swe

from src.core.ephemeris import (
    calculate_planet_positions,
    calculate_lagna,
    AYANAMSA_MAP,
)
from src.core.types import Planet
from src.astro.panchanga_s5 import _find_angle_boundary, jd_to_datetime_utc

RASHI_NAMES_EN = [
    "Mesha (Aries)", "Vrishabha (Taurus)", "Mithuna (Gemini)", "Karka (Cancer)",
    "Simha (Leo)", "Kanya (Virgo)", "Tula (Libra)", "Vrishchika (Scorpio)",
    "Dhanu (Sagittarius)", "Makara (Capricorn)", "Kumbha (Aquarius)", "Meena (Pisces)"
]

RASHI_NAMES_HI = [
    "मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या",
    "तुला", "वृश्चिक", "धनु", "मकर", "कुम्भ", "मीन"
]

SANKRANTI_NAMES = [
    "Mesha Sankranti", "Vrishabha Sankranti", "Mithuna Sankranti", "Karka Sankranti (Dakshinayana)",
    "Simha Sankranti", "Kanya Sankranti", "Tula Sankranti", "Vrishchika Sankranti",
    "Dhanu Sankranti", "Makara Sankranti (Uttarayana)", "Kumbha Sankranti", "Meena Sankranti"
]


def _calc_sun_lon_speed(jd: float, ayanamsa_val: float) -> Tuple[float, float]:
    """Returns sidereal Sun longitude and daily speed."""
    res, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SPEED)
    tropical_lon = res[0]
    speed = res[3]
    sidereal_lon = (tropical_lon - ayanamsa_val) % 360.0
    return sidereal_lon, speed


def _serialize_event_chart(
    dt_utc: datetime,
    lat: float,
    lon: float,
    tz: zoneinfo.ZoneInfo,
    tz_str: str,
    ayanamsa_id: str,
) -> Dict[str, Any]:
    """Computes DD-MM-YYYY local timestamp, lagna, and planet positions for a mundane event."""
    chart_planets = calculate_planet_positions(dt_utc, ayanamsa_id=ayanamsa_id)
    lagna_rashi, lagna_deg = calculate_lagna(dt_utc, lat, lon, ayanamsa_id=ayanamsa_id)
    dt_local_str = dt_utc.astimezone(tz).strftime("%d-%m-%Y %H:%M:%S")
    lagna_idx = (lagna_rashi - 1) % 12

    serialized_planets: Dict[str, Any] = {}
    for p, pos in chart_planets.items():
        lon_val = pos.longitude if pos.longitude is not None else 0.0
        p_rashi = int(lon_val // 30.0) + 1
        p_house = ((p_rashi - lagna_rashi) % 12) + 1
        serialized_planets[p] = {
            "longitude": pos.longitude,
            "rashi": p_rashi,
            "degree": lon_val % 30.0,
            "house": p_house,
            "retrograde": bool(getattr(pos, "retrograde", False)),
        }

    return {
        "datetime_utc": dt_utc.isoformat(),
        "datetime_local": f"{dt_local_str} ({tz_str})",
        "lagna": {
            "rashi": lagna_rashi,
            "degree": lagna_deg,
            "rashi_en": RASHI_NAMES_EN[lagna_idx],
            "rashi_hi": RASHI_NAMES_HI[lagna_idx],
        },
        "planets": serialized_planets,
    }


def find_sun_ingresses(
    year: int,
    ayanamsa_id: str = "lahiri_chitra_paksha",
    lat: float = 23.8,
    lon: float = 86.45,
    tz_str: str = "UTC",
) -> List[Dict[str, Any]]:
    """
    Computes all 12 Sun sign ingresses (Sankrantis) for a calendar year.
    Returns list of ingresses with exact UTC, local time, and cast chart positions.
    """
    tz = zoneinfo.ZoneInfo(tz_str)
    swe_code = AYANAMSA_MAP.get(ayanamsa_id, swe.SIDM_LAHIRI)
    swe.set_sid_mode(swe_code)

    ingresses = []
    # Start slightly before Jan 1
    jd_cur = swe.julday(year, 1, 1, 0.0) - 20.0
    jd_end = swe.julday(year + 1, 1, 10, 0.0)

    # Step through the year finding the next ingress into (k * 30.0)
    while jd_cur < jd_end:
        # Get Sun position
        res, _ = swe.calc_ut(jd_cur, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED)
        cur_lon = res[0] % 360.0
        cur_sign = int(cur_lon // 30.0)
        target_sign = (cur_sign + 1) % 12
        target_deg = target_sign * 30.0

        ayanamsa_val = swe.get_ayanamsa_ut(jd_cur)
        calc_fn = lambda j: _calc_sun_lon_speed(j, ayanamsa_val)

        jd_ingress = _find_angle_boundary(jd_cur, calc_fn, target_deg, forward=True)
        dt_ingress_utc = jd_to_datetime_utc(jd_ingress)

        if dt_ingress_utc.year == year:
            event_chart = _serialize_event_chart(
                dt_ingress_utc, lat=lat, lon=lon, tz=tz, tz_str=tz_str, ayanamsa_id=ayanamsa_id
            )
            ingresses.append({
                "sign_index": target_sign,
                "sign_en": RASHI_NAMES_EN[target_sign],
                "sign_hi": RASHI_NAMES_HI[target_sign],
                "sankranti_name": SANKRANTI_NAMES[target_sign],
                "ingress_utc": event_chart["datetime_utc"],
                "ingress_local": event_chart["datetime_local"],
                "julian_day": jd_ingress,
                "lagna": event_chart["lagna"],
                "planets": event_chart["planets"],
            })

        # Advance by 25 days
        jd_cur = jd_ingress + 25.0

    return ingresses


def find_eclipses(
    start_year: int,
    end_year: int,
    lat: float = 23.8,
    lon: float = 86.45,
    tz_str: str = "UTC",
    ayanamsa_id: str = "lahiri_chitra_paksha",
) -> List[Dict[str, Any]]:
    """
    Finds all solar and lunar eclipses between start_year and end_year.
    Computes exact greatest eclipse instant and casts chart.
    """
    tz = zoneinfo.ZoneInfo(tz_str)
    eclipses = []

    jd_start = swe.julday(start_year, 1, 1, 0.0)
    jd_end = swe.julday(end_year + 1, 1, 1, 0.0)

    # 1. Solar Eclipses
    jd_cur = jd_start
    while jd_cur < jd_end:
        retflag, tret = swe.sol_eclipse_when_glob(jd_cur)
        if retflag < 0 or tret[0] <= 0:
            break
        jd_max = tret[0]
        if jd_max >= jd_end:
            break

        dt_utc = jd_to_datetime_utc(jd_max)
        
        # Determine solar subtype
        if retflag & swe.ECL_TOTAL:
            subtype = "Total"
        elif retflag & swe.ECL_ANNULAR:
            subtype = "Annular"
        elif retflag & (swe.ECL_HYBRID | swe.ECL_ANNULAR_TOTAL):
            subtype = "Hybrid"
        elif retflag & swe.ECL_PARTIAL:
            subtype = "Partial"
        else:
            subtype = "Solar Eclipse"

        event_chart = _serialize_event_chart(
            dt_utc, lat=lat, lon=lon, tz=tz, tz_str=tz_str, ayanamsa_id=ayanamsa_id
        )
        sun_lon = event_chart["planets"]["sun"]["longitude"] if "sun" in event_chart["planets"] else 0.0
        sun_sign = int((sun_lon or 0.0) // 30.0)

        eclipses.append({
            "type": "Solar",
            "subtype": subtype,
            "datetime_utc": event_chart["datetime_utc"],
            "datetime_local": event_chart["datetime_local"],
            "julian_day": jd_max,
            "sun_longitude": sun_lon,
            "sign_en": RASHI_NAMES_EN[sun_sign],
            "sign_hi": RASHI_NAMES_HI[sun_sign],
            "lagna": event_chart["lagna"],
            "planets": event_chart["planets"],
        })

        # Advance by 25 days past max
        jd_cur = jd_max + 25.0

    # 2. Lunar Eclipses
    jd_cur = jd_start
    while jd_cur < jd_end:
        retflag, tret = swe.lun_eclipse_when(jd_cur)
        if retflag < 0 or tret[0] <= 0:
            break
        jd_max = tret[0]
        if jd_max >= jd_end:
            break

        dt_utc = jd_to_datetime_utc(jd_max)

        # Determine lunar subtype
        if retflag & swe.ECL_TOTAL:
            subtype = "Total"
        elif retflag & swe.ECL_PARTIAL:
            subtype = "Partial"
        elif retflag & swe.ECL_PENUMBRAL:
            subtype = "Penumbral"
        else:
            subtype = "Lunar Eclipse"

        event_chart = _serialize_event_chart(
            dt_utc, lat=lat, lon=lon, tz=tz, tz_str=tz_str, ayanamsa_id=ayanamsa_id
        )
        moon_lon = event_chart["planets"]["moon"]["longitude"] if "moon" in event_chart["planets"] else 0.0
        moon_sign = int((moon_lon or 0.0) // 30.0)

        eclipses.append({
            "type": "Lunar",
            "subtype": subtype,
            "datetime_utc": event_chart["datetime_utc"],
            "datetime_local": event_chart["datetime_local"],
            "julian_day": jd_max,
            "moon_longitude": moon_lon,
            "sign_en": RASHI_NAMES_EN[moon_sign],
            "sign_hi": RASHI_NAMES_HI[moon_sign],
            "lagna": event_chart["lagna"],
            "planets": event_chart["planets"],
        })

        # Advance by 25 days past max
        jd_cur = jd_max + 25.0

    # Sort all eclipses chronologically
    eclipses.sort(key=lambda x: x["julian_day"])
    return eclipses


def _calc_moon_sun_diff_speed(jd: float) -> Tuple[float, float]:
    """Returns (Moon - Sun) longitude difference and relative elongation speed."""
    res_m, _ = swe.calc_ut(jd, swe.MOON, swe.FLG_SWIEPH | swe.FLG_SPEED)
    res_s, _ = swe.calc_ut(jd, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SPEED)
    diff = (res_m[0] - res_s[0]) % 360.0
    rel_speed = res_m[3] - res_s[3]
    return diff, rel_speed


def find_lunations(
    start_year: int,
    end_year: int,
    lat: float = 23.8,
    lon: float = 86.45,
    tz_str: str = "UTC",
    ayanamsa_id: str = "lahiri_chitra_paksha",
) -> List[Dict[str, Any]]:
    """
    Finds all New Moons (Amavasya, Moon-Sun = 0°) and Full Moons (Purnima, Moon-Sun = 180°).
    """
    tz = zoneinfo.ZoneInfo(tz_str)
    lunations = []

    jd_cur = swe.julday(start_year, 1, 1, 0.0)
    jd_end = swe.julday(end_year + 1, 1, 5, 0.0)

    while jd_cur < jd_end:
        diff, _ = _calc_moon_sun_diff_speed(jd_cur)
        
        # Next boundary is either 0° (New Moon) or 180° (Full Moon)
        if diff < 180.0:
            target_deg = 180.0
            l_type = "Full Moon (Purnima)"
            l_type_hi = "पूर्णिमा"
        else:
            target_deg = 0.0
            l_type = "New Moon (Amavasya)"
            l_type_hi = "अमावस्या"

        jd_event = _find_angle_boundary(jd_cur, _calc_moon_sun_diff_speed, target_deg, forward=True)
        dt_utc = jd_to_datetime_utc(jd_event)

        if dt_utc.year <= end_year:
            event_chart = _serialize_event_chart(
                dt_utc, lat=lat, lon=lon, tz=tz, tz_str=tz_str, ayanamsa_id=ayanamsa_id
            )
            moon_lon = event_chart["planets"]["moon"]["longitude"] if "moon" in event_chart["planets"] else 0.0
            sun_lon = event_chart["planets"]["sun"]["longitude"] if "sun" in event_chart["planets"] else 0.0
            moon_sign = int((moon_lon or 0.0) // 30.0)
            sun_sign = int((sun_lon or 0.0) // 30.0)

            lunations.append({
                "type": l_type,
                "type_hi": l_type_hi,
                "datetime_utc": event_chart["datetime_utc"],
                "datetime_local": event_chart["datetime_local"],
                "julian_day": jd_event,
                "moon_longitude": moon_lon,
                "sun_longitude": sun_lon,
                "sign_en": RASHI_NAMES_EN[moon_sign],
                "sign_hi": RASHI_NAMES_HI[moon_sign],
                "sun_sign_en": RASHI_NAMES_EN[sun_sign],
                "sun_sign_hi": RASHI_NAMES_HI[sun_sign],
                "lagna": event_chart["lagna"],
                "planets": event_chart["planets"],
            })

        # Advance by 13 days
        jd_cur = jd_event + 13.0

    lunations.sort(key=lambda x: x["julian_day"])
    return lunations
