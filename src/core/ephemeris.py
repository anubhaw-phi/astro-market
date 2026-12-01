"""Core ephemeris helper functions for planetary positions and ascendants."""

import os
from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple, Optional
import swisseph as swe

from src.astro.adapter import AYANAMSA_MAP, SWE_PLANET_MAP
from src.astro.time_utils import datetime_to_jd
from src.astro.varga import get_rashi
from src.core.types import Planet


def _ensure_ephe_path():
    ephe_path = Path("data/ephe")
    if ephe_path.exists():
        swe.set_ephe_path(str(ephe_path.resolve()))


def calculate_planet_positions(
    dt_utc: datetime,
    ayanamsa_id: str = "lahiri_chitra_paksha",
    node_calc: str = "mean_node",
) -> Dict[str, Planet]:
    """Calculates sidereal planetary positions and daily speeds for all 9 grahas."""
    _ensure_ephe_path()
    aid = ayanamsa_id.lower()
    if aid in ("jhora", "jhora_lahiri", "lahiri_jhora", "traditional_lahiri"):
        swe.set_sid_mode(swe.SIDM_USER, 2451545.0, 23.84131238)
    else:
        mode = AYANAMSA_MAP.get(aid, swe.SIDM_LAHIRI)
        swe.set_sid_mode(mode)

    jd_ut = datetime_to_jd(dt_utc)
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED
    ayanamsa_val = swe.get_ayanamsa_ut(jd_ut)

    planets: Dict[str, Planet] = {}

    for p_name, swe_id in SWE_PLANET_MAP.items():
        res, _ = swe.calc_ut(jd_ut, swe_id, flags)
        sid_lon = (res[0] - ayanamsa_val) % 360.0
        speed = res[3]
        planets[p_name] = Planet(
            name=p_name,
            longitude=sid_lon,
            speed=speed,
            retrograde=(speed < 0),
        )

    # Lunar nodes
    node_id = swe.TRUE_NODE if node_calc == "true_node" else swe.MEAN_NODE
    node_res, _ = swe.calc_ut(jd_ut, node_id, flags)
    rahu_sid = (node_res[0] - ayanamsa_val) % 360.0
    ketu_sid = (rahu_sid + 180.0) % 360.0
    node_speed = node_res[3]

    planets["rahu"] = Planet(
        name="rahu",
        longitude=rahu_sid,
        speed=node_speed,
        retrograde=True,
    )
    planets["ketu"] = Planet(
        name="ketu",
        longitude=ketu_sid,
        speed=node_speed,
        retrograde=True,
    )

    return planets


def calculate_lagna(
    dt_utc: datetime,
    lat: float,
    lon: float,
    ayanamsa_id: str = "lahiri_chitra_paksha",
) -> Tuple[int, float]:
    """Calculates sidereal Ascendant (Lagna) (rashi: 1-12, degree_in_rashi: 0-30)."""
    _ensure_ephe_path()
    aid = ayanamsa_id.lower()
    if aid in ("jhora", "jhora_lahiri", "lahiri_jhora", "traditional_lahiri"):
        swe.set_sid_mode(swe.SIDM_USER, 2451545.0, 23.84131238)
    else:
        mode = AYANAMSA_MAP.get(aid, swe.SIDM_LAHIRI)
        swe.set_sid_mode(mode)

    jd_ut = datetime_to_jd(dt_utc)
    ayanamsa_val = swe.get_ayanamsa_ut(jd_ut)
    cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, b'W')
    asc_trop = ascmc[0] % 360.0
    asc_sid = (asc_trop - ayanamsa_val) % 360.0
    rashi, degree = get_rashi(asc_sid)
    return rashi, degree
