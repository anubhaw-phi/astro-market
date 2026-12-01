"""Divisional chart harmonic calculations (Varga).

Currently implements:
- D1 Rashi
- D9 Navamsha
- Vargottama determination (identical sign in D1 and D9)
"""

import math
from typing import Tuple

def get_rashi(sidereal_lon: float) -> Tuple[int, float]:
    """Calculates 1-based Rashi index (1 to 12) and degree within Rashi [0, 30)."""
    lon = sidereal_lon % 360.0
    rashi = int(math.floor(lon / 30.0)) + 1
    degree = lon % 30.0
    return rashi, degree

def get_navamsha_rashi(sidereal_lon: float) -> int:
    """Calculates 1-based Navamsha (D9) Rashi index (1 to 12).
    
    In Vedic astrology, each sign of 30° is divided into 9 equal segments of 3°20' (10/3 degrees).
    Across the 360° zodiac, there are 108 navamshas (108 padas).
    The sequence starts from Aries (1) for Fire signs (1, 5, 9),
    Capricorn (10) for Earth signs (2, 6, 10),
    Libra (7) for Air signs (3, 7, 11),
    and Cancer (4) for Water signs (4, 8, 12).
    
    This matches the continuous formula:
      d9_rashi = (floor(sidereal_lon / (10/3)) % 12) + 1
    """
    lon = sidereal_lon % 360.0
    navamsha_span = 10.0 / 3.0  # 3.3333333333333335 degrees
    navamsha_index = int(math.floor(lon / navamsha_span)) % 12
    return navamsha_index + 1

def is_vargottama(sidereal_lon: float) -> bool:
    """Returns True if the planet occupies identical signs in D1 (Rashi) and D9 (Navamsha)."""
    d1, _ = get_rashi(sidereal_lon)
    d9 = get_navamsha_rashi(sidereal_lon)
    return d1 == d9
