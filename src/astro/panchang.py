"""Vedic Panchanga calculations (Tithi, Vara, Yoga, Karana)."""

import math
from datetime import datetime, timezone
from typing import Tuple

from src.astro.constants import (
    TITHIS,
    YOGAS,
    VARAS,
    NAKSHATRA_SPAN_DEG,
    TITHI_SPAN_DEG,
    KARANA_SPAN_DEG,
    get_karana_name,
)
from src.astro.types import PanchangaState

def calculate_panchanga(
    moon_lon: float,
    sun_lon: float,
    dt_local: datetime,
) -> PanchangaState:
    """Computes the 5 limbs of the Panchanga for given Moon and Sun longitudes.
    
    Parameters:
        moon_lon: Sidereal longitude of Moon [0, 360)
        sun_lon: Sidereal longitude of Sun [0, 360)
        dt_local: Local datetime for Vara calculation
    """
    m_lon = moon_lon % 360.0
    s_lon = sun_lon % 360.0

    # 1. Tithi (Moon - Sun)
    diff = (m_lon - s_lon) % 360.0
    tithi_raw = diff / TITHI_SPAN_DEG
    tithi_idx = int(math.floor(tithi_raw)) + 1
    if tithi_idx > 30:
        tithi_idx = 30
    tithi_fraction = tithi_raw - math.floor(tithi_raw)
    tithi_name = TITHIS[tithi_idx - 1]
    tithi_paksha = "shukla" if tithi_idx <= 15 else "krishna"

    # 2. Yoga (Moon + Sun)
    total_lon = (m_lon + s_lon) % 360.0
    yoga_raw = total_lon / NAKSHATRA_SPAN_DEG
    yoga_idx = int(math.floor(yoga_raw)) + 1
    if yoga_idx > 27:
        yoga_idx = 27
    yoga_name = YOGAS[yoga_idx - 1]

    # 3. Karana (Half-tithi: 1 to 60)
    karana_raw = diff / KARANA_SPAN_DEG
    karana_idx = int(math.floor(karana_raw)) + 1
    if karana_idx > 60:
        karana_idx = 60
    _, karana_name = get_karana_name(karana_idx)

    # 4. Vara (Civil weekday: 0=Sunday/Ravivara .. 6=Saturday/Shanivara)
    # Python weekday(): Monday is 0, Sunday is 6.
    # Convert to Sunday=0 .. Saturday=6:
    py_wd = dt_local.weekday()  # Mon=0..Sun=6
    vara_idx = (py_wd + 1) % 7   # Sun=0, Mon=1, ..., Sat=6
    vara_name = VARAS[vara_idx]

    return PanchangaState(
        vara_idx=vara_idx,
        vara_name=vara_name,
        tithi_idx=tithi_idx,
        tithi_name=tithi_name,
        tithi_paksha=tithi_paksha,
        tithi_fraction=round(tithi_fraction, 6),
        yoga_idx=yoga_idx,
        yoga_name=yoga_name,
        karana_idx=karana_idx,
        karana_name=karana_name,
    )
