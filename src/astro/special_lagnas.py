"""Classical Special Lagnas (Vishesha Lagnas).

Classical Sources:
- Brihat Parashara Hora Shastra (BPHS): Chapter 5, Verses 1-25
- Jaimini Upadesha Sutras: Adhyaya 1, Pada 1

Includes:
1. Hora Lagna (HL): Progresses 30° per hora (1 hr = 2.5 ghatis) from Sun at sunrise.
2. Ghati Lagna (GL): Progresses 30° per ghati (24 mins) from Sun at sunrise.
3. Sri Lagna (SL): Based on Moon's elapsed fraction in birth nakshatra added to Lagna.
4. Indu Lagna (IL): Wealth lagna from kala rays of 9th lords from Lagna and Moon.
5. Bhava Lagna (BL): Progresses 30° per 2 hours (5 ghatis) from Sun at sunrise.
6. Pranapada Lagna (PP): Life-breath lagna based on elapsed ghatis from sunrise.
"""

from datetime import datetime
from typing import Dict, Optional, Tuple
from pydantic import BaseModel, Field
import swisseph as swe

from src.astro.constants import RASHIS, RASHI_LORDS
from src.astro.varga import get_rashi
from src.astro.time_utils import datetime_to_jd, format_dms

# Indu Lagna Kala Rays (BPHS Ch. 39 / classical texts)
INDU_KALA_RAYS = {
    "sun": 30,
    "moon": 16,
    "mars": 6,
    "mercury": 8,
    "jupiter": 10,
    "venus": 12,
    "saturn": 1,
}


class SpecialLagnaItem(BaseModel):
    """Coordinates of a Special Lagna."""
    name: str
    symbol: str
    sidereal_lon: float
    rashi: int
    degree: float
    deg_dms: str
    rashi_lord: str
    source_citation: str


class SpecialLagnasResult(BaseModel):
    """Collection of calculated special lagnas."""
    hora_lagna_mode: str = Field("continuous", description="Progression mode ('continuous' default or 'discrete')")
    items: Dict[str, SpecialLagnaItem]


def compute_special_lagnas(
    dt_utc: datetime,
    lat: float,
    lon: float,
    asc_sidereal: float,
    moon_sidereal: float,
    sun_sidereal: float,
    ayanamsa_val: float,
    hora_lagna_mode: str = "continuous",
) -> SpecialLagnasResult:
    """Computes all classical special lagnas."""
    jd_ut = datetime_to_jd(dt_utc)

    # 1. Sunrise on the day
    res_rise = swe.rise_trans(
        jd_ut - 1.0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0)
    )
    sunrise_jd = res_rise[1][0]
    if jd_ut < sunrise_jd:
        # Pre-sunrise: use previous day's sunrise
        res_rise = swe.rise_trans(
            sunrise_jd - 1.0, swe.SUN, swe.CALC_RISE | swe.BIT_DISC_CENTER, (lon, lat, 0.0)
        )
        sunrise_jd = res_rise[1][0]

    # Sun's position at sunrise
    sun_rise_res, _ = swe.calc_ut(sunrise_jd, swe.SUN, swe.FLG_SWIEPH | swe.FLG_SPEED)
    sun_rise_sid = (sun_rise_res[0] - ayanamsa_val) % 360.0

    # Elapsed time from sunrise in minutes and ghatis (1 ghati = 24 mins)
    elapsed_days = jd_ut - sunrise_jd
    elapsed_minutes = elapsed_days * 1440.0
    elapsed_ghatis = elapsed_days * 60.0

    # 1. Hora Lagna (HL): 30° per hour = 0.5° per minute (BPHS Ch. 5 v. 3-4)
    if hora_lagna_mode == "discrete":
        horas = int(elapsed_minutes // 60.0)
        hl_lon = (sun_rise_sid + horas * 30.0) % 360.0
    else:  # "continuous"
        hl_lon = (sun_rise_sid + elapsed_minutes * 0.5) % 360.0

    # 2. Ghati Lagna (GL): 30° per ghati = 1.25° per minute (BPHS Ch. 5 v. 5-6)
    if hora_lagna_mode == "discrete":
        ghatis = int(elapsed_ghatis)
        gl_lon = (sun_rise_sid + ghatis * 30.0) % 360.0
    else:  # "continuous"
        gl_lon = (sun_rise_sid + elapsed_minutes * 1.25) % 360.0

    # 3. Bhava Lagna (BL): 30° per 2 hours = 0.25° per minute (BPHS Ch. 5 v. 1-2)
    bl_lon = (sun_rise_sid + elapsed_minutes * 0.25) % 360.0

    # 4. Sri Lagna (SL): Moon nakshatra portion added to Lagna (BPHS Ch. 5 v. 14-16)
    nak_span = 360.0 / 27.0
    nak_rem = moon_sidereal % nak_span
    nak_fraction = nak_rem / nak_span
    sl_lon = (asc_sidereal + nak_fraction * 360.0) % 360.0

    # 5. Indu Lagna (IL): Wealth Lagna (BPHS Ch. 39)
    # Find 9th house from Lagna and 9th house from Moon
    asc_rashi, _ = get_rashi(asc_sidereal)
    moon_rashi, _ = get_rashi(moon_sidereal)
    ninth_from_asc = ((asc_rashi - 1 + 8) % 12) + 1
    ninth_from_moon = ((moon_rashi - 1 + 8) % 12) + 1
    lord_asc_9 = RASHI_LORDS[ninth_from_asc]
    lord_moon_9 = RASHI_LORDS[ninth_from_moon]

    rays_asc = INDU_KALA_RAYS.get(lord_asc_9, 0)
    rays_moon = INDU_KALA_RAYS.get(lord_moon_9, 0)
    total_rays = rays_asc + rays_moon
    indu_rashi_offset = (total_rays % 12)
    if indu_rashi_offset == 0:
        indu_rashi_offset = 12
    indu_rashi = ((moon_rashi - 1 + (indu_rashi_offset - 1)) % 12) + 1
    # Degree in Indu sign equals Lagna degree
    _, asc_deg = get_rashi(asc_sidereal)
    il_lon = ((indu_rashi - 1) * 30.0 + asc_deg) % 360.0

    # 6. Pranapada Lagna (PP): BPHS Ch. 5 v. 7-13
    # Progresses through zodiac based on elapsed ghatis and Sun rashi
    sun_rashi, _ = get_rashi(sun_rise_sid)
    # Move 1 sign per ghati from Sun rashi (movable/fixed/dual base)
    if sun_rashi in (1, 4, 7, 10):  # Chara (Movable)
        pp_base = sun_rashi
    elif sun_rashi in (2, 5, 8, 11):  # Sthira (Fixed)
        pp_base = ((sun_rashi - 1 + 8) % 12) + 1  # 9th from Sun
    else:  # Dvisvabhava (Dual)
        pp_base = ((sun_rashi - 1 + 4) % 12) + 1  # 5th from Sun
    pp_lon = ((pp_base - 1) * 30.0 + elapsed_ghatis * 30.0) % 360.0

    # Format items
    spl_defs = [
        ("hora_lagna", "Hora Lagna", "HL", hl_lon, "BPHS Ch. 5 v. 3-4 (30°/hour from sunrise Sun)"),
        ("ghati_lagna", "Ghati Lagna", "GL", gl_lon, "BPHS Ch. 5 v. 5-6 (30°/ghati from sunrise Sun)"),
        ("sri_lagna", "Sri Lagna", "SL", sl_lon, "BPHS Ch. 5 v. 14-16 (Moon nakshatra elapsed on Lagna)"),
        ("indu_lagna", "Indu Lagna", "IL", il_lon, "BPHS Ch. 39 (9th lords kala rays from Moon)"),
        ("bhava_lagna", "Bhava Lagna", "BL", bl_lon, "BPHS Ch. 5 v. 1-2 (30°/2-hours from sunrise Sun)"),
        ("pranapada_lagna", "Pranapada Lagna", "PP", pp_lon, "BPHS Ch. 5 v. 7-13 (Life-breath lagna)"),
    ]

    items: Dict[str, SpecialLagnaItem] = {}
    for key, name, sym, lon_val, citation in spl_defs:
        r, d = get_rashi(lon_val)
        items[key] = SpecialLagnaItem(
            name=name,
            symbol=sym,
            sidereal_lon=round(lon_val, 6),
            rashi=r,
            degree=round(d, 6),
            deg_dms=format_dms(d),
            rashi_lord=RASHI_LORDS[r],
            source_citation=citation,
        )

    return SpecialLagnasResult(
        hora_lagna_mode=hora_lagna_mode,
        items=items,
    )
