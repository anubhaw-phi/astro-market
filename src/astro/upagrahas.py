"""Classical Upagrahas (Secondary/Shadow Planets).

Classical Sources:
- Brihat Parashara Hora Shastra (BPHS): Chapter 3, Verses 62-75
- Phaladeepika: Chapter 25

Features:
- Gulika and Mandi computed from classical 8-fold division of Dinamana (day) and Ratrimana (night).
- Configurable named setting: `gulika_mandi_mode` ("middle" default, "start", "end") with source citation.
- 5 Non-Luminous Solar Upagrahas:
  1. Dhuma = Sun + 133° 20'
  2. Vyatipata = 360° - Dhuma
  3. Parivesha = (Vyatipata + 180°) % 360°
  4. Indrachaapa = 360° - Parivesha
  5. Upaketu = (Indrachaapa + 16° 40') % 360°
"""

from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Tuple
from pydantic import BaseModel, Field
import swisseph as swe

from src.astro.constants import RASHIS, RASHI_LORDS
from src.astro.varga import get_rashi
from src.astro.time_utils import datetime_to_jd, format_dms

# Weekday order of lords: Sunday=0, Monday=1, ..., Saturday=6
WEEKDAY_LORDS = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]


class UpagrahaItem(BaseModel):
    """Single Upagraha coordinate and state."""
    name: str
    symbol: str
    sidereal_lon: float
    rashi: int
    degree: float
    deg_dms: str
    rashi_lord: str
    source_citation: str


class UpagrahasResult(BaseModel):
    """Complete collection of classical Upagrahas."""
    gulika_mandi_mode: str = Field("middle", description="Portion calculation mode ('middle', 'start', 'end')")
    items: Dict[str, UpagrahaItem]


def compute_solar_upagrahas(sun_sidereal_lon: float) -> Dict[str, UpagrahaItem]:
    """Computes the 5 mathematical non-luminous solar upagrahas per BPHS Ch. 3 v. 62-75."""
    sun_lon = sun_sidereal_lon % 360.0

    dhuma = (sun_lon + 133.0 + 20.0 / 60.0) % 360.0
    vyatipata = (360.0 - dhuma) % 360.0
    parivesha = (vyatipata + 180.0) % 360.0
    indrachaapa = (360.0 - parivesha) % 360.0
    upaketu = (indrachaapa + 16.0 + 40.0 / 60.0) % 360.0

    solar_dict = {
        "dhuma": (dhuma, "Dhuma", "Dh", "BPHS Ch. 3 v. 62 (Sun + 133°20')"),
        "vyatipata": (vyatipata, "Vyatipata", "Vy", "BPHS Ch. 3 v. 63 (360° - Dhuma)"),
        "parivesha": (parivesha, "Parivesha", "Pv", "BPHS Ch. 3 v. 64 (Vyatipata + 180°)"),
        "indrachaapa": (indrachaapa, "Indrachaapa", "In", "BPHS Ch. 3 v. 65 (360° - Parivesha)"),
        "upaketu": (upaketu, "Upaketu", "Uk", "BPHS Ch. 3 v. 66 (Indrachaapa + 16°40')"),
    }

    results: Dict[str, UpagrahaItem] = {}
    for key, (lon, name, sym, citation) in solar_dict.items():
        rashi, deg = get_rashi(lon)
        results[key] = UpagrahaItem(
            name=name,
            symbol=sym,
            sidereal_lon=round(lon, 6),
            rashi=rashi,
            degree=round(deg, 6),
            deg_dms=format_dms(deg),
            rashi_lord=RASHI_LORDS[rashi],
            source_citation=citation,
        )
    return results


def compute_gulika_mandi(
    dt_utc: datetime,
    lat: float,
    lon: float,
    ayanamsa_val: float,
    gulika_mandi_mode: str = "middle",
) -> Tuple[UpagrahaItem, UpagrahaItem]:
    """Computes Gulika and Mandi longitudes from 8-fold day/night division.

    Parameters:
        dt_utc: UTC birth datetime
        lat, lon: Geographic coordinates
        ayanamsa_val: Current sidereal ayanamsa in degrees
        gulika_mandi_mode: 'start', 'middle' (BPHS standard), or 'end'
    """
    jd_ut = datetime_to_jd(dt_utc)

    # 1. Determine Sunrise and Sunset for the day
    res_rise = swe.rise_trans(
        jd_ut - 1.0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0)
    )
    sunrise_jd = res_rise[1][0]

    res_set = swe.rise_trans(
        sunrise_jd, swe.SUN, swe.CALC_SET | swe.BIT_DISC_CENTER, (lon, lat, 0.0)
    )
    sunset_jd = res_set[1][0]

    res_next_rise = swe.rise_trans(
        sunset_jd, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0)
    )
    next_sunrise_jd = res_next_rise[1][0]

    # Handle birth before sunrise on calendar date
    if jd_ut < sunrise_jd:
        # Previous sunset and sunrise
        res_prev_set = swe.rise_trans(
            sunrise_jd - 1.0, swe.SUN, swe.CALC_SET | swe.BIT_DISC_CENTER, (lon, lat, 0.0)
        )
        prev_sunset_jd = res_prev_set[1][0]
        res_prev_rise = swe.rise_trans(
            prev_sunset_jd - 1.0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0)
        )
        sunrise_jd = res_prev_rise[1][0]
        sunset_jd = prev_sunset_jd
        next_sunrise_jd = res_rise[1][0]

    # 2. Day or Night birth
    is_day = (sunrise_jd <= jd_ut < sunset_jd)

    # Weekday of the rising Sun (astrological day, 0=Sun..6=Sat)
    # JD 2451545.0 was Saturday, so (int(floor(jd + 1.5)) % 7) is 0 for Sun
    weekday_idx = int((sunrise_jd + 1.5)) % 7

    if is_day:
        span = sunset_jd - sunrise_jd
        part_len = span / 8.0
        # Saturn portion index during day:
        # Portions start from lord of day, sequence of 7 weekday lords
        # Saturn is 6. Offset from weekday: (6 - weekday_idx) % 7
        sat_part_idx = (6 - weekday_idx) % 7
        start_jd = sunrise_jd + sat_part_idx * part_len
    else:
        span = next_sunrise_jd - sunset_jd
        part_len = span / 8.0
        # Saturn portion index during night:
        # Night starts from 5th lord from day lord: start_lord = (weekday_idx + 4) % 7
        night_start_lord = (weekday_idx + 4) % 7
        sat_part_idx = (6 - night_start_lord) % 7
        start_jd = sunset_jd + sat_part_idx * part_len

    # Apply calculation mode (start vs middle vs end)
    mid_jd = start_jd + 0.5 * part_len
    end_jd = start_jd + part_len

    mode = gulika_mandi_mode.lower()
    if mode == "start":
        eval_jd_gulika = start_jd
        eval_jd_mandi = start_jd
    elif mode == "end":
        eval_jd_gulika = end_jd
        eval_jd_mandi = end_jd
    else:  # "middle" (BPHS standard: Mandi is middle, Gulika is start/middle)
        eval_jd_gulika = start_jd
        eval_jd_mandi = mid_jd

    # Ascendant rising at target JDs gives Gulika and Mandi longitudes
    cusps_g, ascmc_g = swe.houses_ex(eval_jd_gulika, lat, lon, b'W')
    gulika_trop = ascmc_g[0] % 360.0
    gulika_sid = (gulika_trop - ayanamsa_val) % 360.0
    g_rashi, g_deg = get_rashi(gulika_sid)

    cusps_m, ascmc_m = swe.houses_ex(eval_jd_mandi, lat, lon, b'W')
    mandi_trop = ascmc_m[0] % 360.0
    mandi_sid = (mandi_trop - ayanamsa_val) % 360.0
    m_rashi, m_deg = get_rashi(mandi_sid)

    gulika_item = UpagrahaItem(
        name="Gulika",
        symbol="Gk",
        sidereal_lon=round(gulika_sid, 6),
        rashi=g_rashi,
        degree=round(g_deg, 6),
        deg_dms=format_dms(g_deg),
        rashi_lord=RASHI_LORDS[g_rashi],
        source_citation=f"BPHS Ch. 3 v. 67-72 (mode={mode})",
    )

    mandi_item = UpagrahaItem(
        name="Mandi",
        symbol="Md",
        sidereal_lon=round(mandi_sid, 6),
        rashi=m_rashi,
        degree=round(m_deg, 6),
        deg_dms=format_dms(m_deg),
        rashi_lord=RASHI_LORDS[m_rashi],
        source_citation=f"BPHS Ch. 3 v. 73-75 (mode={mode})",
    )

    return gulika_item, mandi_item


def compute_all_upagrahas(
    dt_utc: datetime,
    lat: float,
    lon: float,
    sun_sidereal_lon: float,
    ayanamsa_val: float,
    gulika_mandi_mode: str = "middle",
) -> UpagrahasResult:
    """Computes all 7 classical upagrahas (Gulika, Mandi, and 5 solar upagrahas)."""
    items = compute_solar_upagrahas(sun_sidereal_lon)
    gk, md = compute_gulika_mandi(dt_utc, lat, lon, ayanamsa_val, gulika_mandi_mode)
    items["gulika"] = gk
    items["mandi"] = md

    return UpagrahasResult(
        gulika_mandi_mode=gulika_mandi_mode,
        items=items,
    )
