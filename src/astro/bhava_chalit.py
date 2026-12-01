"""Vertical Slice S1b: Bhava Chalit (Unequal Houses & Planetary Shifts).

Implements:
1. Sripati Bhava Chalit (Default Vedic Unequal House System, Sripati Paddhati Ch. 2, BPHS Ch. 12)
2. Equal House System (Madhya at Ascendant degree, 30° span per house)
3. Placidus House System (Cusps from semi-arc division, matching AstroSage KP Page)
4. Planet Chalit shifts detection (Chalit House vs Whole-Sign House).
"""

from typing import List, Dict, Tuple, Optional
from pydantic import BaseModel, Field
import swisseph as swe

from src.astro.time_utils import datetime_to_jd, format_dms


class ChalitHouse(BaseModel):
    house: int
    madhya_deg: float
    madhya_dms: str
    start_deg: float
    start_dms: str
    end_deg: float
    end_dms: str
    sign_at_madhya: int
    occupants: List[str] = Field(default_factory=list)


class ShiftedGraha(BaseModel):
    planet: str
    sidereal_lon: float
    deg_dms: str
    whole_sign_house: int
    chalit_house: int
    shifted: bool
    shift_direction: Optional[str] = None  # "forward" (e.g. H1->H2) or "backward" (e.g. H2->H1)


class BhavaChalitState(BaseModel):
    house_system: str
    source_citation: str
    houses: List[ChalitHouse]
    shifted_planets: List[ShiftedGraha]
    total_shifted_count: int


def _is_in_arc(lon: float, start: float, end: float) -> bool:
    """Checks if longitude falls in arc [start, end) on 360 circle."""
    lon = lon % 360.0
    start = start % 360.0
    end = end % 360.0
    if start < end:
        return start <= lon < end
    else:
        return lon >= start or lon < end


def _midpoint_deg(a: float, b: float) -> float:
    """Computes angular midpoint between a and b forward on 360 circle."""
    diff = (b - a) % 360.0
    return (a + diff / 2.0) % 360.0


def compute_bhava_chalit(
    jd_ut: float,
    lat: float,
    lon: float,
    ayanamsa_val: float,
    graha_longitudes: Dict[str, float],
    graha_whole_sign_houses: Dict[str, int],
    house_system: str = "sripati",
) -> BhavaChalitState:
    """Calculates Bhava Chalit houses, cusps/madhyas, sandhis, and shifted planets.
    
    Supported systems:
    - 'sripati' (default): Quadrant trisection with midpoints as cusps (Madhya).
    - 'equal': Ascendant-centered 30-degree spans.
    - 'placidus': Placidus semi-arc cusps (matching KP system).
    """
    system_key = house_system.lower()
    if system_key not in ("sripati", "equal", "placidus"):
        system_key = "sripati"

    # 1. Obtain Ascendant and MC from Swiss Ephemeris
    # Using Placidus ('P') to obtain Ascendant (ascmc[0]) and MC (ascmc[1])
    cusps_p, ascmc = swe.houses_ex(jd_ut, lat, lon, b"P")
    asc_sid = (ascmc[0] - ayanamsa_val) % 360.0
    mc_sid = (ascmc[1] - ayanamsa_val) % 360.0
    ic_sid = (mc_sid + 180.0) % 360.0
    desc_sid = (asc_sid + 180.0) % 360.0

    madhyas: List[float] = [0.0] * 12
    sandhis: List[float] = [0.0] * 12

    if system_key == "sripati":
        citation = "Sripati Paddhati Ch. 2; BPHS Ch. 12 (Quadrant trisection, midpoints as Sandhis)"
        # Trisect Quadrants:
        # 10th to 1st (MC to Asc)
        arc_10_1 = (asc_sid - mc_sid) % 360.0
        step_10_1 = arc_10_1 / 3.0
        m10 = mc_sid
        m11 = (m10 + step_10_1) % 360.0
        m12 = (m11 + step_10_1) % 360.0
        m1 = asc_sid

        # 1st to 4th (Asc to IC)
        arc_1_4 = (ic_sid - asc_sid) % 360.0
        step_1_4 = arc_1_4 / 3.0
        m2 = (m1 + step_1_4) % 360.0
        m3 = (m2 + step_1_4) % 360.0
        m4 = ic_sid

        # Oppositions for remaining houses
        m5 = (m11 + 180.0) % 360.0
        m6 = (m12 + 180.0) % 360.0
        m7 = desc_sid
        m8 = (m2 + 180.0) % 360.0
        m9 = (m3 + 180.0) % 360.0

        madhyas = [m1, m2, m3, m4, m5, m6, m7, m8, m9, m10, m11, m12]

        # Sandhis are exact midpoints between adjacent Madhyas
        for i in range(12):
            sandhis[i] = _midpoint_deg(madhyas[i], madhyas[(i + 1) % 12])

    elif system_key == "equal":
        citation = "Equal House System (Ascendant as Cusp 1 Madhya, 30° uniform spans)"
        for i in range(12):
            madhyas[i] = (asc_sid + i * 30.0) % 360.0
            sandhis[i] = (madhyas[i] + 15.0) % 360.0

    elif system_key == "placidus":
        citation = "Placidus House System (Semi-arc diurnal/nocturnal division; matches KP Cusps)"
        for i in range(12):
            madhyas[i] = (cusps_p[i] - ayanamsa_val) % 360.0

        for i in range(12):
            sandhis[i] = _midpoint_deg(madhyas[i], madhyas[(i + 1) % 12])

    # 2. Build Chalit House Objects
    chalit_houses: List[ChalitHouse] = []
    for i in range(12):
        house_num = i + 1
        m_deg = madhyas[i]
        s_deg = sandhis[(i - 1) % 12]
        e_deg = sandhis[i]
        sign_idx = int(m_deg / 30.0) + 1

        chalit_houses.append(ChalitHouse(
            house=house_num,
            madhya_deg=m_deg,
            madhya_dms=format_dms(m_deg),
            start_deg=s_deg,
            start_dms=format_dms(s_deg),
            end_deg=e_deg,
            end_dms=format_dms(e_deg),
            sign_at_madhya=sign_idx,
            occupants=[],
        ))

    # 3. Determine Planet Occupants and Chalit Shifts
    shifted_list: List[ShiftedGraha] = []
    total_shifted = 0

    for planet, lon_deg in graha_longitudes.items():
        ws_house = graha_whole_sign_houses.get(planet, 1)
        chalit_h = 1

        for h in chalit_houses:
            if _is_in_arc(lon_deg, h.start_deg, h.end_deg):
                chalit_h = h.house
                h.occupants.append(planet)
                break

        is_shifted = (chalit_h != ws_house)
        direction = None
        if is_shifted:
            total_shifted += 1
            diff = (chalit_h - ws_house) % 12
            direction = "forward" if diff < 6 else "backward"

        shifted_list.append(ShiftedGraha(
            planet=planet,
            sidereal_lon=lon_deg,
            deg_dms=format_dms(lon_deg),
            whole_sign_house=ws_house,
            chalit_house=chalit_h,
            shifted=is_shifted,
            shift_direction=direction,
        ))

    return BhavaChalitState(
        house_system=system_key,
        source_citation=citation,
        houses=chalit_houses,
        shifted_planets=shifted_list,
        total_shifted_count=total_shifted,
    )
