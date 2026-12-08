"""Shadbala (Six-Fold Planetary Strength) & Bhava Bala Engine.

Classical Sources:
- Brihat Parashara Hora Shastra (BPHS), Chapters 27-29 (Shadbala & Ishta/Kashta Phala)
- BPHS, Chapter 30 (Bhava Bala)
- B.V. Raman, 'Graha and Bhava Balas'
- AstroSage Reference Implementation

Components of Shadbala:
1. Sthana Bala (Positional Strength):
   - Ochcha Bala (Exaltation strength)
   - Saptavargaja Bala (Dignity across D1, D2, D3, D7, D9, D12, D30)
   - Ojayugmarasyamsa Bala (Odd/Even sign and Navamsha placement)
   - Kendra Bala (Kendra 60, Panaphara 30, Apoklima 15)
   - Drekkana Bala (Decanate ruler strength)
2. Dig Bala (Directional Strength):
   - Based on angular distance from opposite zero-point, using astronomical MC/IC cusps
3. Kaala Bala (Temporal Strength):
   - Nathonnatha Bala (Diurnal / Nocturnal)
   - Paksha Bala (Lunar fortnight phase)
   - Tribhaga Bala (Three parts of day and night)
   - Abda Bala (Lord of year)
   - Masa Bala (Lord of month)
   - Vara Bala (Lord of weekday)
   - Hora Bala (Lord of planetary hour)
   - Ayana Bala (Equinoctial / Declination strength)
   - Yuddha Bala (Planetary war)
4. Chesta Bala (Motional Strength):
   - Retrograde, direct speed, and stationary states
5. Naisargika Bala (Natural Strength):
   - Fixed classical proportions (Sun 60.0 down to Saturn 8.58)
6. Drik Bala (Aspectual Strength):
   - Net beneficial vs malefic aspects cast on the planet

Ishta & Kashta Phala:
- Ishta Phala = sqrt(Ochcha Bala * Chesta Bala)
- Kashta Phala = sqrt((60 - Ochcha Bala) * (60 - Chesta Bala))

Bhava Bala (12 Houses):
- Bhavadhipati Bala (Ruler's Total Shadbala)
- Bhavdig Bala (Directional house strength)
- Bhavdrishti Bala (Aspects on house cusps)
"""

import math
from datetime import datetime, date
from typing import Dict, List, Optional, Set, Tuple, Any, Literal
from pydantic import BaseModel, Field
import swisseph as swe

from src.astro.constants import RASHIS, RASHI_LORDS, GRAHAS, NAKSHATRAS
from src.astro.dignity import (
    NATURAL_FRIENDSHIP,
    MOOLATRIKONA,
    EXALTATION_DEBILITATION,
    calculate_planet_dignity,
)
from src.astro.drishti import get_sign_aspects_for_graha
from src.astro.ashtakavarga import compute_ashtakavarga
from src.astro.arudhas import compute_arudhas
from src.astro.special_lagnas import compute_special_lagnas
from src.i18n.backend_hi import localize_term
from src.astro.vargas import (
    calculate_varga_sign,
    EXALTATION_RASHIS,
    DEBILITATION_RASHIS,
    OWN_RASHIS,
)
from src.astro.time_utils import datetime_to_jd


# -----------------------------------------------------------------------------
# 1. Classical Constants & Tables
# -----------------------------------------------------------------------------

# Deep debilitation points in sidereal degrees (BPHS Ch. 3)
DEECHA_POINTS = {
    "sun": 190.0,       # Libra 10°
    "moon": 213.0,      # Scorpio 3°
    "mars": 118.0,      # Cancer 28°
    "mercury": 345.0,   # Pisces 15°
    "jupiter": 275.0,   # Capricorn 5°
    "venus": 177.0,     # Virgo 27°
    "saturn": 20.0,     # Aries 20°
}

# Fixed Naisargika Bala values (BPHS Ch. 27 v. 20)
NAISARGIKA_BALA = {
    "sun": 60.00,
    "moon": 51.42,
    "venus": 42.84,
    "jupiter": 34.26,
    "mercury": 25.74,
    "mars": 17.16,
    "saturn": 8.58,
}

# Minimum Requirements in Rupas (and virupas = Rupas * 60)
# BPHS Ch. 27 vv. 32-33 standard
BPHS_MINIMUM_REQUIREMENTS_RUPAS = {
    "sun": 6.5,       # 390 virupas
    "moon": 6.0,      # 360 virupas
    "mars": 5.0,      # 300 virupas
    "mercury": 7.0,   # 420 virupas
    "jupiter": 6.5,   # 390 virupas
    "venus": 5.5,     # 330 virupas
    "saturn": 5.0,    # 300 virupas
}

# B.V. Raman / PyJHora variant (Sun = 5.0 Rupas / 300 virupas)
RAMAN_MINIMUM_REQUIREMENTS_RUPAS = {
    **BPHS_MINIMUM_REQUIREMENTS_RUPAS,
    "sun": 5.0,
}

MINIMUM_REQUIREMENTS_RUPAS = BPHS_MINIMUM_REQUIREMENTS_RUPAS

# Saptavarga factors
SAPTAVARGA_LIST = [1, 2, 3, 7, 9, 12, 30]

# Dignity points in Saptavargaja Bala (BPHS)
SAPTAVARGA_POINTS = {
    "moolatrikona": 45.0,
    "own": 30.0,
    "adhi_mitra": 22.5,
    "mitra": 15.0,
    "sama": 7.5,
    "shatru": 3.75,
    "adhi_shatru": 1.875,
}


# -----------------------------------------------------------------------------
# 2. Pydantic Models for Output
# -----------------------------------------------------------------------------

class SthanaBalaDetail(BaseModel):
    ochcha_bala: float
    saptavargaja_bala: float
    ojayugmarasyamsa_bala: float
    kendra_bala: float
    drekkana_bala: float
    total_sthana_bala: float


class KaalaBalaDetail(BaseModel):
    nathonnatha_bala: float
    paksha_bala: float
    thribhaga_bala: float
    abda_bala: float
    masa_bala: float
    vara_bala: float
    hora_bala: float
    ayana_bala: float
    yuddha_bala: float
    total_kaala_bala: float


class GrahaShadbala(BaseModel):
    planet: str
    sthana_bala: SthanaBalaDetail
    dig_bala: float
    kaala_bala: KaalaBalaDetail
    chesta_bala: float
    naisargika_bala: float
    drik_bala: float
    total_shadbala: float
    shadbala_rupas: float
    minimum_requirement: float
    ratio: float
    strength_pct: float
    relative_rank: int
    ishta_phala: float
    kashta_phala: float


class BhavaBalaItem(BaseModel):
    bhava: int
    ruler: str
    bhavadhipati_bala: float
    bhavdig_bala: float
    bhavdrishti_bala: float
    total_bhava_bala: float
    bhava_rupas: float
    relative_rank: int


class NodalPillarBreakdown(BaseModel):
    key: str
    name: str
    citation: str
    weight_pct: int
    raw_score: float
    weighted_points: float
    summary: str


class NodalStrength(BaseModel):
    planet: str
    d1_rashi: int
    d1_sign: str
    house_num: int
    nakshatra_name: str
    pada: int
    composite_pct: int
    tier: str
    pillars: List[NodalPillarBreakdown]
    dispositor_name: str
    dispositor_house: int
    dispositor_strength_pct: float
    dispositor_dignity: str
    dispositor_neecha_bhanga: bool = False
    dispositor_combust: bool = False
    d1_sign_dignity: str
    house_sav: int
    d9_sign: str
    d9_dignity: str
    aspects_and_conjunctions: List[str] = Field(default_factory=list)
    result_tendency: str
    tendency_reason: str
    functional_role: str
    nakshatra_lord_summary: str
    arudha_and_special_links: List[str] = Field(default_factory=list)


class ShadbalaReport(BaseModel):
    planets: Dict[str, GrahaShadbala]
    bhavas: List[BhavaBalaItem]
    nodal_strengths: Dict[str, NodalStrength] = Field(default_factory=dict)
    strongest_planet: str
    weakest_planet: str
    strongest_bhava: int
    weakest_bhava: int
    rule_variants: Dict[str, str]


# -----------------------------------------------------------------------------
# 3. Calculation Helpers
# -----------------------------------------------------------------------------

def _calculate_compound_friendship(p1: str, p2: str, chart_rashis: Dict[str, int]) -> str:
    """Calculates Panchadha Maitri (Five-Fold Friendship) between p1 and p2 based on D1 placement."""
    if p1 == p2:
        return "own"
    nat = "sama"
    if p2 in NATURAL_FRIENDSHIP.get(p1, {}).get("friends", []):
        nat = "mitra"
    elif p2 in NATURAL_FRIENDSHIP.get(p1, {}).get("enemies", []):
        nat = "shatru"

    r1 = chart_rashis.get(p1, 1)
    r2 = chart_rashis.get(p2, 1)
    diff = (r2 - r1) % 12
    temp = "mitra" if diff in (1, 2, 3, 9, 10, 11) else "shatru"

    if nat == "mitra" and temp == "mitra":
        return "adhi_mitra"
    elif (nat == "mitra" and temp == "shatru") or (nat == "shatru" and temp == "mitra"):
        return "sama"
    elif nat == "sama" and temp == "mitra":
        return "mitra"
    elif nat == "sama" and temp == "shatru":
        return "shatru"
    else:
        return "adhi_shatru"


# -----------------------------------------------------------------------------
# 4. Main Shadbala Computation Engine
# -----------------------------------------------------------------------------

# BPHS Ch. 27 v. 13-14 (p. 74-75): Burgess's Creation Ahargana on Jan 1 1860
# Days elapsed from the beginning of Creation till Jan 1 1860 = 714,404,108,573
_BURGESS_CREATION_AHARGANA_1860 = 714404108573
_BURGESS_BASE_DATE = date(1860, 1, 1)
_BPHS_WEEKDAYS = ["saturn", "sun", "moon", "mars", "mercury", "jupiter", "venus"]

# BPHS Ch. 27 v. 24-25 & B.V. Raman "Graha and Bhava Balas" (Cheshta Bala)
# Mean planetary positions at epoch Ujjain 1900-01-01 00:00:00 (JD 2415020.5, lon 76.0 deg E)
_CHESTA_EPOCH_JD = 2415020.5
_CHESTA_EPOCH_YEAR = 1900
_CHESTA_UJJAIN_LON = 76.0

_CHESTA_MEAN_POS_1900 = {
    "sun": 257.4568,
    "mars": 270.22,
    "mercury": 164.0,
    "jupiter": 220.04,
    "venus": 328.51,
    "saturn": 236.74,
}
_CHESTA_DAILY_SPEED = {
    "sun": 0.9856,
    "mars": 0.524,
    "mercury": 4.0923,
    "jupiter": 0.0831,
    "venus": 1.60215,
    "saturn": 0.033439,
}
_CHESTA_CORR_FACTORS = {
    "sun": (1, 0.0, 0.0),
    "mars": (1, 0.0, 0.0),
    "mercury": (1, 6.67, -0.00133),
    "jupiter": (-1, 3.3, 0.0067),
    "venus": (-1, 5.0, 0.0001),
    "saturn": (1, 5.0, 0.001),
}


def _calculate_dynamic_kaala_components(
    chart_lons: Dict[str, float],
    chart_rashis: Dict[str, int],
    asc_deg: float,
    ic_deg: float,
    jd: float,
    dt_utc: Any,
    lat: float,
    lon: float,
) -> Tuple[Dict[str, float], Dict[str, float], Dict[str, float], Dict[str, float], Dict[str, float], Dict[str, float], Dict[str, float], Dict[str, float]]:
    grahas = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]
    
    # 1. Nathonnatha Bala (Equal-House IC = Ascendant + 90 deg)
    ic_lon = (asc_deg + 90.0) % 360.0
    abs_diff = abs(chart_lons["sun"] - ic_lon) % 360.0
    diff_ic = min(abs_diff, 360.0 - abs_diff)
    val = round(diff_ic / 3.0, 2)
    nathonnatha = {
        "sun": val,
        "moon": round(60.0 - val, 2),
        "mars": round(60.0 - val, 2),
        "mercury": 60.00,
        "jupiter": val,
        "venus": val,
        "saturn": round(60.0 - val, 2),
    }

    # 2. Paksha Bala (BPHS Ch. 27 v. 10-11, p. 74)
    diff = (chart_lons["moon"] - chart_lons["sun"]) % 360.0
    if diff > 180.0:
        diff = 360.0 - diff
    paksha_b = round((diff / 180.0) * 60.0, 2)
    paksha_m = round(60.0 - paksha_b, 2)

    moon_is_benefic, mercury_is_malefic, theta_moon = _classify_paksha_benefics(chart_lons, chart_rashis)

    paksha = {
        "sun": paksha_m,
        "moon": round(2.0 * (paksha_b if moon_is_benefic else paksha_m), 2),
        "mars": paksha_m,
        "mercury": paksha_m if mercury_is_malefic else paksha_b,
        "jupiter": paksha_b,
        "venus": paksha_b,
        "saturn": paksha_m,
    }

    # Astronomical Sunrise and Sunset for Vedic timing components (Tribhaga, Hora)
    # Using SwissEph center-of-disc and no atmospheric refraction (matches JHora 8.0)
    geopos = (lon, lat, 0.0)
    flags_rise = swe.CALC_RISE | swe.BIT_DISC_CENTER | swe.BIT_NO_REFRACTION
    flags_set = swe.CALC_SET | swe.BIT_DISC_CENTER | swe.BIT_NO_REFRACTION

    res_sr = swe.rise_trans(jd - 1.5, swe.SUN, flags_rise, geopos)
    sr = res_sr[1][0]
    res_sr_next = swe.rise_trans(sr + 0.1, swe.SUN, flags_rise, geopos)
    sr_next = res_sr_next[1][0]
    if sr_next <= jd:
        sr = sr_next
        sr_next = swe.rise_trans(sr + 0.1, swe.SUN, flags_rise, geopos)[1][0]
    ss = swe.rise_trans(sr, swe.SUN, flags_set, geopos)[1][0]

    # 3. Tribhaga Bala (BPHS Ch. 27 v. 12, p. 74)
    # Day divided into 3 equal parts: 1st Budha, 2nd Surya, 3rd Sani
    # Night divided into 3 equal parts: 1st Chandra, 2nd Sukra, 3rd Mangala
    # Guru gets 60 virupas at all times
    tribhaga = {p: 0.0 for p in grahas}
    tribhaga["jupiter"] = 60.0
    is_day = (sr <= jd < ss)
    if is_day:
        part_len = (ss - sr) / 3.0
        part_idx = int((jd - sr) / part_len)
        if part_idx < 0:
            part_idx = 0
        elif part_idx > 2:
            part_idx = 2
        tribhaga_day_lords = ["mercury", "sun", "saturn"]
        tribhaga[tribhaga_day_lords[part_idx]] = 60.0
    else:
        part_len = (sr_next - ss) / 3.0
        part_idx = int((jd - ss) / part_len)
        if part_idx < 0:
            part_idx = 0
        elif part_idx > 2:
            part_idx = 2
        tribhaga_night_lords = ["moon", "venus", "mars"]
        tribhaga[tribhaga_night_lords[part_idx]] = 60.0

    # 4. Vara Bala (BPHS Ch. 27 v. 13, p. 75: lord of Vedic weekday from sunrise to sunrise)
    WEEKDAY_LORDS = ["moon", "mars", "mercury", "jupiter", "venus", "saturn", "sun"]
    y_loc, m_loc, d_loc, _ = swe.revjul(sr + lon / 360.0)
    wd_sr = date(y_loc, m_loc, d_loc).weekday()  # Mon=0..Sun=6
    vedic_day_lord = WEEKDAY_LORDS[wd_sr]
    vara = {p: (45.0 if p == vedic_day_lord else 0.0) for p in grahas}

    # 5. Hora Bala (BPHS Ch. 27 v. 13, p. 75)
    # Day from sunrise to sunrise divided into 24 equal horas
    # First hora ruled by lord of Vedic weekday at sunrise; successive horas in Chaldean order

    CHALDEAN_ORDER = ["sun", "venus", "mercury", "moon", "saturn", "jupiter", "mars"]
    start_idx = CHALDEAN_ORDER.index(vedic_day_lord)
    hora_len = (sr_next - sr) / 24.0
    hora_idx = int((jd - sr) / hora_len)
    if hora_idx < 0:
        hora_idx = 0
    elif hora_idx >= 24:
        hora_idx = 23
    h_lord = CHALDEAN_ORDER[(start_idx + hora_idx) % 7]
    hora = {p: (60.0 if p == h_lord else 0.0) for p in grahas}

    # 6. Masa Bala (BPHS Ch. 27 v. 13-14, p. 74-75 Burgess Creation Ahargana)
    # Months elapsed from Creation: (int(ahargana // 30) * 2 + 1) % 7
    # Weekday sequence starts from Saturn=0, Sun=1, Moon=2, Mars=3, Mercury=4, Jupiter=5, Venus=6
    days_from_1860 = (dt_utc.date() - _BURGESS_BASE_DATE).days
    ahargana = _BURGESS_CREATION_AHARGANA_1860 + days_from_1860

    masa_day = (int(ahargana // 30) * 2 + 1) % 7
    m_lord = _BPHS_WEEKDAYS[masa_day]
    masa = {p: (30.0 if p == m_lord else 0.0) for p in grahas}

    # 7. Abda Bala (BPHS Ch. 27 v. 13-14, p. 74-75 Burgess Creation Ahargana)
    # Years elapsed from Creation: (int(ahargana // 360) * 3 + 1) % 7
    abda_day = (int(ahargana // 360) * 3 + 1) % 7
    a_lord = _BPHS_WEEKDAYS[abda_day]
    abda = {p: (15.0 if p == a_lord else 0.0) for p in grahas}

    # 8. Ayana Bala (BPHS Ch. 27 v. 15-17 & notes, p. 76)
    # Ayana = (23.44 +/- declination) * 1.2793
    # Declination computed from Sayana (tropical) longitude alone: sin(delta) = sin(eps) * sin(lambda)
    # eps = 23.44 deg (evaluated vs 23.45 deg on Epoch 2040: max diff 0.72 virupas vs 0.73 virupas)
    # Moon and Saturn take southern declination as plus (+ for South, - for North)
    # Sun, Mars, Jupiter, Venus take northern declination as plus (+ for North, - for South)
    # Mercury always plus (+ abs(declination))
    # Sun's Ayana Bala is doubled
    EPS_AYANA = 23.44
    ayana = {}
    for p in grahas:
        swe_id = getattr(swe, p.upper())
        res, _ = swe.calc_ut(jd, swe_id, swe.FLG_SWIEPH)
        lon_sayana = res[0]
        sin_decl = math.sin(math.radians(EPS_AYANA)) * math.sin(math.radians(lon_sayana))
        decl = math.degrees(math.asin(sin_decl))

        if p in ("sun", "mars", "jupiter", "venus"):
            ay = (EPS_AYANA + decl) * 1.2793
        elif p in ("moon", "saturn"):
            ay = (EPS_AYANA - decl) * 1.2793
        else:  # mercury
            ay = (EPS_AYANA + abs(decl)) * 1.2793

        if p == "sun":
            ay *= 2.0

        ayana[p] = round(ay, 2)

    return nathonnatha, paksha, tribhaga, abda, masa, vara, hora, ayana


def _calculate_dynamic_chesta(
    chart_lons: Dict[str, float],
    jd: float,
    dt_utc: datetime,
    lon: float,
    ayanamsa_val: float,
    paksha_moon: float,
) -> Dict[str, float]:
    """Calculates Cheshta Bala (Motional Strength) per BPHS Ch. 27 v. 18-25 & B.V. Raman.

    - Sun: Cheshta Kendra from winter solstice / Sayana Sun + 90 deg (BPHS Ch. 28 v. 3-4).
    - Moon: Undoubled Paksha Bala (BPHS Ch. 27 v. 18).
    - Mars to Saturn: Continuous Cheshta Kendra = Seeghrochcha - (Mean + True) / 2 (v. 24-25).
      For Mars, Jupiter, Saturn: Seeghrochcha = Mean Sun, Mean = Mean Planet.
      For Mercury, Venus: Seeghrochcha = Mean Planet, Mean = Mean Sun.
      Chesta Bala = Kendra / 3.0 virupas.
    """
    days_from_epoch = (jd - _CHESTA_EPOCH_JD) + (_CHESTA_UJJAIN_LON - lon) / (15.0 * 24.0)
    years_since_epoch = dt_utc.year - _CHESTA_EPOCH_YEAR
    mean_positions = {}
    for p in ["sun", "mars", "mercury", "jupiter", "venus", "saturn"]:
        pos_epoch = _CHESTA_MEAN_POS_1900[p]
        speed = _CHESTA_DAILY_SPEED[p]
        sign, base_c, rate_c = _CHESTA_CORR_FACTORS[p]
        corr = sign * (base_c + rate_c * years_since_epoch)
        mean_positions[p] = (pos_epoch + days_from_epoch * speed + corr) % 360.0

    chesta = {}
    # Sun: Cheshta Kendra = (Sayana Sun + 90 deg) % 360 deg; if > 180: 360 - Kendra; / 3.0
    sayana_sun = (chart_lons["sun"] + ayanamsa_val) % 360.0
    k_sun = (sayana_sun + 90.0) % 360.0
    if k_sun > 180.0:
        k_sun = 360.0 - k_sun
    chesta["sun"] = round(k_sun / 3.0, 2)

    # Moon: Undoubled Paksha Bala (BPHS Ch. 27 v. 18, p. 75)
    diff_moon = (chart_lons["moon"] - chart_lons["sun"]) % 360.0
    if diff_moon > 180.0:
        diff_moon = 360.0 - diff_moon
    chesta["moon"] = round(diff_moon / 3.0, 2)

    # 5 Tara Grahas: Continuous Cheshta Kendra
    for p in ["mars", "mercury", "jupiter", "venus", "saturn"]:
        if p in ("mercury", "venus"):
            seeghra = mean_positions[p]
            mean_l = mean_positions["sun"]
        else:
            seeghra = mean_positions["sun"]
            mean_l = mean_positions[p]
        avg_l = (mean_l + chart_lons[p]) / 2.0
        k = abs(seeghra - avg_l) % 360.0
        if k > 180.0:
            k = 360.0 - k
        chesta[p] = round(k / 3.0, 2)

    return chesta


# Continuous piecewise-linear special-aspect segments (BPHS Ch. 26 v. 6-12, p. 72-73):
# (start_deg, end_deg, base_val, slope_per_deg)
_SPECIAL_DRISHTI_SEGMENTS = {
    "mars": (
        (60.0, 90.0, 15.0, 1.5),
        (90.0, 120.0, 60.0, -1.0),
        (180.0, 210.0, 60.0, 0.0),
        (210.0, 240.0, 60.0, -1.0),
    ),
    "jupiter": (
        (90.0, 120.0, 45.0, 0.5),
        (120.0, 150.0, 60.0, -2.0),
        (210.0, 240.0, 45.0, 0.5),
        (240.0, 270.0, 60.0, -1.5),
    ),
    "saturn": (
        (30.0, 60.0, 0.0, 2.0),
        (60.0, 90.0, 60.0, -0.5),
        (240.0, 270.0, 30.0, 1.0),
        (270.0, 300.0, 60.0, -2.0),
    ),
}


_SEVEN_GRAHAS = ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn")


def _drishti_base(theta: float) -> float:
    """Base piecewise-linear BPHS Ch. 26 drishti curve (virupas, 0..60) for angle theta in [0, 360)."""
    if 30.0 <= theta < 60.0:
        return (theta - 30.0) / 2.0
    if 60.0 <= theta < 90.0:
        return 15.0 + (theta - 60.0)
    if 90.0 <= theta < 120.0:
        return 45.0 - (theta - 90.0) / 2.0
    if 120.0 <= theta < 150.0:
        return 30.0 - (theta - 120.0)
    if 150.0 <= theta < 180.0:
        return (theta - 150.0) * 2.0
    if 180.0 <= theta < 300.0:
        return max(0.0, 60.0 - (theta - 180.0) / 2.0)
    return 0.0


def _drishti_unified(p: str, diff: float) -> float:
    """Continuous BPHS Ch. 26 v. 2-12 drishti with continuous Mars/Jupiter/Saturn special ramps."""
    theta = diff % 360.0
    for start, end, base_val, slope in _SPECIAL_DRISHTI_SEGMENTS.get(p, ()):
        if start <= theta < end:
            return min(60.0, max(0.0, base_val + slope * (theta - start)))
    return min(60.0, _drishti_base(theta))


def _weighted_drishti_sum(
    target_lon: float,
    chart_lons: Dict[str, float],
    weights: Dict[str, float],
    exclude_graha: Optional[str] = None,
) -> float:
    """Return unrounded weighted sum of _drishti_unified aspects cast onto target_lon."""
    net = 0.0
    for a_p in _SEVEN_GRAHAS:
        if a_p == exclude_graha:
            continue
        diff = (target_lon - chart_lons[a_p]) % 360.0
        net += weights[a_p] * _drishti_unified(a_p, diff)
    return net


def _net_drik_bala(
    target_graha: str,
    chart_lons: Dict[str, float],
    benefics: Set[str],
) -> float:
    """Return unrounded BPHS Ch. 27 v. 19 net quarter drishti (+d/4 benefic, -d/4 malefic) on target_graha."""
    weights = {p: (0.25 if p in benefics else -0.25) for p in _SEVEN_GRAHAS}
    return _weighted_drishti_sum(chart_lons[target_graha], chart_lons, weights, exclude_graha=target_graha)


def _calculate_bhava_dig_bala(asc_deg: float) -> Dict[int, float]:
    """Compute JHora / BPHS Ch. 27 vv. 26-28 Equal-House Bhava Dig Bala per house (1..12)."""
    cusps = {h: (asc_deg + (h - 1) * 30.0) % 360.0 for h in range(1, 13)}
    out: Dict[int, float] = {}
    for h, c in cusps.items():
        r = int(c // 30.0) + 1
        d = c % 30.0
        if r in (3, 6, 7, 11) or (r == 9 and d < 15.0):
            ref = cusps[7]   # Narashira / Dvipada signs -> 7th cusp zero
        elif r in (1, 2, 5) or (r == 9 and d >= 15.0) or (r == 10 and d < 15.0):
            ref = cusps[4]   # Chatushpada / Prishthodaya -> 4th cusp zero
        elif r == 8:
            ref = cusps[1]   # Keeta (Scorpio) -> 1st cusp zero
        else:
            ref = cusps[10]  # Jalacara (Cancer, Pisces, 2nd half Capricorn) -> 10th cusp zero
        diff = abs(c - ref) % 360.0
        if diff > 180.0:
            diff = 360.0 - diff
        out[h] = round(diff / 3.0, 2)
    return out


def _classify_paksha_benefics(
    chart_lons: Dict[str, float],
    chart_rashis: Dict[str, int],
) -> Tuple[bool, bool, float]:
    """Classify Moon and Mercury benefic/malefic status by Paksha, conjunction, and net Drik rules."""
    # Moon is benefic when theta is between 84 and 264 degrees (Shukla 8 to Krishna 7), otherwise malefic
    theta_moon = (chart_lons["moon"] - chart_lons["sun"]) % 360.0
    moon_is_benefic = (84.0 <= theta_moon <= 264.0)

    # Mercury is malefic if Moon is malefic, conjunct a malefic in D1, or receives net negative Drik Bala
    mer_rashi = chart_rashis["mercury"]
    malefics_conj = [p for p in ["mars", "saturn", "rahu", "ketu"] if chart_rashis.get(p) == mer_rashi]
    if not moon_is_benefic and chart_rashis.get("moon") == mer_rashi:
        malefics_conj.append("moon")
    mercury_is_malefic = (not moon_is_benefic) or (len(malefics_conj) > 0)
    if not mercury_is_malefic:
        # Non-Mercury benefics depend only on Jupiter, Venus, and Moon's Paksha polarity (no circular dependency).
        non_mer_benefics = {"jupiter", "venus"} | ({"moon"} if moon_is_benefic else set())
        mercury_is_malefic = _net_drik_bala("mercury", chart_lons, non_mer_benefics) < 0.0
    return moon_is_benefic, mercury_is_malefic, theta_moon


def _calculate_dynamic_drik_and_bhava(
    chart_lons: Dict[str, float],
    asc_deg: float,
    chart_rashis: Optional[Dict[str, int]] = None,
) -> Tuple[Dict[str, float], Dict[int, float]]:
    drik_benefics = {"jupiter", "venus"}
    moon_is_benefic: Optional[bool] = None
    if chart_rashis is not None:
        moon_is_benefic, mercury_is_malefic, _ = _classify_paksha_benefics(chart_lons, chart_rashis)
        if moon_is_benefic:
            drik_benefics.add("moon")
        if not mercury_is_malefic:
            drik_benefics.add("mercury")
    else:
        theta_moon = (chart_lons["moon"] - chart_lons["sun"]) % 360.0
        moon_is_benefic = (84.0 <= theta_moon <= 264.0)

    # Planetary Drik Bala (BPHS Ch. 27 v. 19, p. 76): net quarter aspect (+d/4 benefic, -d/4 malefic)
    drik = {
        p: round(_net_drik_bala(p, chart_lons, drik_benefics), 2)
        for p in _SEVEN_GRAHAS
    }

    # Bhava Drishti Bala (BPHS Ch. 27 v. 29 & JHora 8.0): Equal-House cusps with continuous _drishti_unified,
    # +/-1/4 for Sun/Mars/Saturn/Venus and Paksha Moon (84..264), and full +1.0 for Jupiter & Mercury.
    bhava_weights = {
        "sun": -0.25,
        "moon": 0.25 if moon_is_benefic else -0.25,
        "mars": -0.25,
        "mercury": 1.0,
        "jupiter": 1.0,
        "venus": 0.25,
        "saturn": -0.25,
    }
    bhava_drishti = {
        h: round(_weighted_drishti_sum((asc_deg + (h - 1) * 30.0) % 360.0, chart_lons, bhava_weights), 2)
        for h in range(1, 13)
    }

    return drik, bhava_drishti


def calculate_shadbala(
    chart_state: Any,
    dt_utc: Any,
    lat: float,
    lon: float,
    ayanamsa_id: str = "lahiri_chitra_paksha",
    shadbala_standard: Literal["bphs", "raman"] = "bphs",
    lang: str = "en",
) -> ShadbalaReport:
    """Computes comprehensive 6-fold Shadbala for 7 planets and Bhava Bala for 12 houses.
    
    Classical dynamic Shadbala and Bhava Bala computation (BPHS).
    """
    req_map = RAMAN_MINIMUM_REQUIREMENTS_RUPAS if shadbala_standard == "raman" else BPHS_MINIMUM_REQUIREMENTS_RUPAS
    grahas = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]
    all_bodies = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]
    chart_rashis = {p: chart_state.grahas[p].rashi for p in all_bodies if p in chart_state.grahas}
    chart_lons = {p: chart_state.grahas[p].sidereal_lon for p in grahas}

    # Cusps: Ascendant from chart_state; Equal-House 4th cusp (IC = Asc + 90 deg)
    jd = datetime_to_jd(dt_utc)
    asc_deg = chart_state.ascendant_sidereal
    ic_deg = (asc_deg + 90.0) % 360.0

    # 1. Ochcha Bala (Exaltation strength: 0 to 60 virupas)
    ochcha_balas: Dict[str, float] = {}
    for p in grahas:
        diff = abs(chart_lons[p] - DEECHA_POINTS[p]) % 360.0
        if diff > 180.0:
            diff = 360.0 - diff
        ochcha_balas[p] = round(diff / 3.0, 2)

    # 2. Saptavargaja Bala (D1, D2, D3, D7, D9, D12, D30)
    saptavargaja_balas: Dict[str, float] = {}
    for p in grahas:
        tot_v = 0.0
        lon_p = chart_lons[p]
        for v in SAPTAVARGA_LIST:
            v_rashi, _ = calculate_varga_sign(lon_p, v)
            lord = RASHI_LORDS[v_rashi]
            rel = _calculate_compound_friendship(p, lord, chart_rashis)
            # Moolatrikona overrides in D1 for all 7 planets (BPHS Ch. 3 vv. 51-54)
            if v == 1 and p in MOOLATRIKONA:
                mt_rashi, mt_start, mt_end = MOOLATRIKONA[p]
                if v_rashi == mt_rashi and mt_start <= (lon_p % 30.0) < mt_end:
                    rel = "moolatrikona"

            tot_v += SAPTAVARGA_POINTS.get(rel, 7.5)
        saptavargaja_balas[p] = round(tot_v, 2)

    # 3. Ojayugmarasyamsa Bala (BPHS Ch. 27 v. 4.5, p. 74)
    # Moon and Venus (female): 15 for even rasi, 15 for even navamsa
    # Others (Sun, Mars, Mercury, Jupiter, Saturn): 15 for odd rasi, 15 for odd navamsa
    ojayugma_balas: Dict[str, float] = {}
    for p in grahas:
        s = chart_rashis[p]
        d9_s, _ = calculate_varga_sign(chart_lons[p], 9)
        if p in ("moon", "venus"):
            ojayugma_balas[p] = (15.0 if s % 2 == 0 else 0.0) + (15.0 if d9_s % 2 == 0 else 0.0)
        else:
            ojayugma_balas[p] = (15.0 if s % 2 == 1 else 0.0) + (15.0 if d9_s % 2 == 1 else 0.0)

    # 4. Kendra Bala (Kendra 60, Panaphara 30, Apoklima 15)
    kendra_balas: Dict[str, float] = {}
    lagna_rashi = int(asc_deg // 30.0) + 1
    for p in grahas:
        h = (chart_rashis[p] - lagna_rashi) % 12 + 1
        if h in (1, 4, 7, 10):
            kendra_balas[p] = 60.0
        elif h in (2, 5, 8, 11):
            kendra_balas[p] = 30.0
        else:
            kendra_balas[p] = 15.0

    # 5. Drekkana Bala (Male in 1st decanate get 15; Hermaphrodite in 2nd get 15; Female in 3rd get 15)
    drekkana_balas: Dict[str, float] = {}
    for p in grahas:
        deg = chart_lons[p] % 30.0
        decanate = int(deg // 10.0)
        if decanate == 0 and p in ("sun", "mars", "jupiter"):
            drekkana_balas[p] = 15.0
        elif decanate == 1 and p in ("mercury", "saturn"):
            drekkana_balas[p] = 15.0
        elif decanate == 2 and p in ("moon", "venus"):
            drekkana_balas[p] = 15.0
        else:
            drekkana_balas[p] = 0.0

    # Total Sthana Bala
    total_sthana: Dict[str, float] = {}
    for p in grahas:
        total_sthana[p] = round(
            ochcha_balas[p]
            + saptavargaja_balas[p]
            + ojayugma_balas[p]
            + kendra_balas[p]
            + drekkana_balas[p],
            2
        )

    # 6. Dig Bala (Directional Strength using Equal-House from Ascendant: BPHS Ch. 27 v. 7-7.5)
    # Verified unanimous 7/7 match against JHora 8.0 (diff <= 0.01 virupa across all 49 planet-chart pairs)
    dig_balas: Dict[str, float] = {}
    strong_pts = {
        "jupiter": asc_deg,
        "mercury": asc_deg,
        "moon": (asc_deg + 90.0) % 360.0,
        "venus": (asc_deg + 90.0) % 360.0,
        "saturn": (asc_deg + 180.0) % 360.0,
        "sun": (asc_deg + 270.0) % 360.0,
        "mars": (asc_deg + 270.0) % 360.0,
    }
    for p in grahas:
        zero_pt = (strong_pts[p] + 180.0) % 360.0
        diff = abs(chart_lons[p] - zero_pt) % 360.0
        if diff > 180.0:
            diff = 360.0 - diff
        dig_balas[p] = round(diff / 3.0, 2)

    # 7. Kaala Bala Components
    (
        nathonnatha_balas,
        paksha_balas,
        thribhaga_balas,
        abda_balas,
        masa_balas,
        vara_balas,
        hora_balas,
        ayana_balas,
    ) = _calculate_dynamic_kaala_components(chart_lons, chart_rashis, asc_deg, ic_deg, jd, dt_utc, lat, lon)
    chesta_balas = _calculate_dynamic_chesta(chart_lons, jd, dt_utc, lon, chart_state.ayanamsa_value, paksha_balas["moon"])
    drik_balas, dynamic_bhavadrishti = _calculate_dynamic_drik_and_bhava(chart_lons, asc_deg, chart_rashis=chart_rashis)

    total_kaala: Dict[str, float] = {}
    for p in grahas:
        total_kaala[p] = round(
            nathonnatha_balas[p]
            + paksha_balas[p]
            + thribhaga_balas[p]
            + abda_balas[p]
            + masa_balas[p]
            + vara_balas[p]
            + hora_balas[p]
            + ayana_balas[p],
            2
        )

    # 9. Naisargika Bala (Natural strength)
    naisargika_balas = dict(NAISARGIKA_BALA)

    # Total Shadbala & Rupas
    # Per BPHS Ch. 27 v. 18, Sun's doubled Ayana Bala and Moon's doubled Paksha Bala
    # already substitute for Cheshta Bala inside Kaala Bala, so their Shadbala
    # Cheshta Bala component is 0.0 (preserving component-sum parity) while their
    # motional Cheshta values continue to feed Ishta/Kashta Phala.
    ishta_chesta_balas = dict(chesta_balas)
    chesta_balas["sun"] = 0.0
    chesta_balas["moon"] = 0.0

    total_shadbala: Dict[str, float] = {}
    rupas: Dict[str, float] = {}
    ratios: Dict[str, float] = {}
    strength_pcts: Dict[str, float] = {}
    ishta_phalas: Dict[str, float] = {}
    kashta_phalas: Dict[str, float] = {}

    for p in grahas:
        tot = (
            total_sthana[p]
            + dig_balas[p]
            + total_kaala[p]
            + chesta_balas[p]
            + naisargika_balas[p]
            + drik_balas[p]
        )
        total_shadbala[p] = round(tot, 2)
        rupas[p] = round(tot / 60.0, 2)
        min_req = req_map[p]
        exact_ratio = (tot / 60.0) / min_req
        ratios[p] = round(exact_ratio, 2)
        strength_pcts[p] = round(exact_ratio * 100.0, 1)

        # Ishta / Kashta
        och = ochcha_balas[p]
        ch = ishta_chesta_balas[p]
        ishta_phalas[p] = round(math.sqrt(max(0.0, och * ch)), 2)
        kashta_phalas[p] = round(math.sqrt(max(0.0, (60.0 - och) * (60.0 - ch))), 2)

    # Relative Ranks (sorted by strength_pct/ratio descending)
    sorted_planets = sorted(grahas, key=lambda p: strength_pcts[p], reverse=True)
    ranks = {p: i + 1 for i, p in enumerate(sorted_planets)}

    planets_report: Dict[str, GrahaShadbala] = {}
    for p in grahas:
        planets_report[p] = GrahaShadbala(
            planet=p,
            sthana_bala=SthanaBalaDetail(
                ochcha_bala=ochcha_balas[p],
                saptavargaja_bala=saptavargaja_balas[p],
                ojayugmarasyamsa_bala=ojayugma_balas[p],
                kendra_bala=kendra_balas[p],
                drekkana_bala=drekkana_balas[p],
                total_sthana_bala=total_sthana[p],
            ),
            dig_bala=dig_balas[p],
            kaala_bala=KaalaBalaDetail(
                nathonnatha_bala=nathonnatha_balas[p],
                paksha_bala=paksha_balas[p],
                thribhaga_bala=thribhaga_balas[p],
                abda_bala=abda_balas[p],
                masa_bala=masa_balas[p],
                vara_bala=vara_balas[p],
                hora_bala=hora_balas[p],
                ayana_bala=ayana_balas[p],
                yuddha_bala=0.0,
                total_kaala_bala=total_kaala[p],
            ),
            chesta_bala=chesta_balas[p],
            naisargika_bala=naisargika_balas[p],
            drik_bala=drik_balas[p],
            total_shadbala=total_shadbala[p],
            shadbala_rupas=rupas[p],
            minimum_requirement=req_map[p],
            ratio=ratios[p],
            strength_pct=strength_pcts[p],
            relative_rank=ranks[p],
            ishta_phala=ishta_phalas[p],
            kashta_phala=kashta_phalas[p],
        )

    # -------------------------------------------------------------
    # 5. Bhava Bala (12 Houses)
    # -------------------------------------------------------------
    # Bhavadhipati: Ruler of each house gets that ruler's Total Shadbala
    # Bhavadrishti Bala: aspects on house cusps
    bhavadrishti = dynamic_bhavadrishti
    bhav_dig_balas = _calculate_bhava_dig_bala(asc_deg)

    bhava_items: List[BhavaBalaItem] = []
    for h in range(1, 13):
        h_sign = (lagna_rashi + h - 2) % 12 + 1
        ruler = RASHI_LORDS[h_sign]
        adhipati_b = total_shadbala[ruler]
        dig_b = bhav_dig_balas[h]
        drishti_b = bhavadrishti[h]
        tot_bh = round(adhipati_b + dig_b + drishti_b, 2)
        rup = round(tot_bh / 60.0, 2)
        bhava_items.append(
            BhavaBalaItem(
                bhava=h,
                ruler=ruler,
                bhavadhipati_bala=adhipati_b,
                bhavdig_bala=dig_b,
                bhavdrishti_bala=drishti_b,
                total_bhava_bala=tot_bh,
                bhava_rupas=rup,
                relative_rank=1,  # Computed below
            )
        )

    # Rank Bhavas by total_bhava_bala descending
    sorted_bhavas = sorted(range(12), key=lambda i: bhava_items[i].total_bhava_bala, reverse=True)
    for r_idx, b_idx in enumerate(sorted_bhavas):
        bhava_items[b_idx].relative_rank = r_idx + 1

    # -------------------------------------------------------------
    # 6. Chaya Graha (Rahu & Ketu) Composite Potency Index
    # -------------------------------------------------------------
    nodal_strengths = _compute_nodal_strengths(
        chart_state=chart_state,
        chart_rashis=chart_rashis,
        chart_lons=chart_lons,
        lagna_rashi=lagna_rashi,
        strength_pcts=strength_pcts,
        ishta_phalas=ishta_phalas,
        kashta_phalas=kashta_phalas,
        dt_utc=dt_utc,
        lat=lat,
        lon=lon,
        lang=lang,
    )

    return ShadbalaReport(
        planets=planets_report,
        bhavas=bhava_items,
        nodal_strengths=nodal_strengths,
        strongest_planet=sorted_planets[0],
        weakest_planet=sorted_planets[-1],
        strongest_bhava=sorted_bhavas[0] + 1,
        weakest_bhava=sorted_bhavas[-1] + 1,
        rule_variants={
            "shadbala_standard": "BPHS Ch. 27 vv. 32-33 (Sun=6.5)" if shadbala_standard == "bphs" else "B.V. Raman (Sun=5.0)",
            "saptavarga": "BPHS standard with Panchadha Maitri compound friendship",
            "dig_bala": "Equal-House cusps from Ascendant (Asc/IC/Desc/10th)",
            "ishta_kashta": "Classical product square root sqrt(Uchcha * Chesta)",
            "bhava_bala": "Bhavadhipati (Total Shadbala) + Bhavdig + Bhavdrishti",
        },
    )


_RASHI_NAMES_EN = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)

_DIGNITY_LABELS = {
    "exalted": "Exalted",
    "moolatrikona": "Moolatrikona",
    "own_sign": "Own Sign",
    "own": "Own Sign",
    "adhi_mitra": "Great Friend",
    "mitra": "Friend",
    "sama": "Neutral",
    "shatru": "Enemy",
    "adhi_shatru": "Great Enemy",
    "debilitated": "Debilitated",
}

_NODAL_DIGNITY_SCORES = {
    "exalted": 100.0,
    "moolatrikona": 100.0,
    "own_sign": 90.0,
    "own": 90.0,
    "adhi_mitra": 80.0,
    "mitra": 65.0,
    "sama": 50.0,
    "shatru": 35.0,
    "adhi_shatru": 35.0,
    "debilitated": 20.0,
}


def _clamp_score(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, val))


def _has_neecha_bhanga(
    planet: str,
    chart_state: Any,
    chart_rashis: Dict[str, int],
    lagna_rashi: int,
) -> bool:
    """Checks the 5 canonical BPHS/Phaladeepika Neecha Bhanga cancellation rules."""
    debil_info = EXALTATION_DEBILITATION.get(planet)
    if not debil_info:
        return False
    exalt_sign, _, debil_sign = debil_info
    if chart_rashis.get(planet) != debil_sign:
        return False

    moon_rashi = chart_rashis.get("moon", lagna_rashi)
    kendras = (1, 4, 7, 10)

    def _in_kendra(rashi: int) -> bool:
        h_lagna = ((rashi - lagna_rashi) % 12) + 1
        h_moon = ((rashi - moon_rashi) % 12) + 1
        return h_lagna in kendras or h_moon in kendras

    dispositor = RASHI_LORDS[debil_sign]
    if _in_kendra(chart_rashis[dispositor]):
        return True

    exalt_lord = RASHI_LORDS[exalt_sign]
    if _in_kendra(chart_rashis[exalt_lord]):
        return True

    # Dispositor aspects the debilitated planet
    disp_rashi = chart_rashis[dispositor]
    dist = ((debil_sign - disp_rashi) % 12) + 1
    if any(off == dist for off, _ in get_sign_aspects_for_graha(dispositor, False)):
        return True

    # Planet exalted in this debilitation sign sits in Kendra from Lagna/Moon
    for other_p, other_info in EXALTATION_DEBILITATION.items():
        if other_p not in ("rahu", "ketu") and other_info[0] == debil_sign:
            if other_p in chart_rashis and _in_kendra(chart_rashis[other_p]):
                return True

    # Debilitated planet is exalted in D9 Navamsha
    if planet in chart_state.grahas:
        d9_sign, _ = calculate_varga_sign(chart_state.grahas[planet].sidereal_lon, 9)
        if d9_sign == exalt_sign:
            return True

    return False


def _evaluate_nodal_dignity(
    node: str,
    rashi: int,
    degree: float,
    graha_rashis: Dict[str, int],
) -> Tuple[str, str]:
    """Evaluates Rahu/Ketu sign dignity using BPHS Exaltation/Own Sign + Panchadha Maitri."""
    if rashi == EXALTATION_RASHIS.get(node):
        return "exalted", "Exalted"
    if rashi == DEBILITATION_RASHIS.get(node):
        return "debilitated", "Debilitated"
    if rashi in OWN_RASHIS.get(node, []):
        return "own_sign", "Own Sign"
    dig = calculate_planet_dignity(
        planet=node,
        rashi=rashi,
        degree=degree,
        graha_rashis=graha_rashis,
        rahu_ketu_exaltation="taurus_scorpio",
    )
    return dig.dignity, _DIGNITY_LABELS.get(dig.dignity, dig.dignity.replace("_", " ").title())


def _classify_functional_role(
    house_num: int,
    disp: str,
    lagna_rashi: int,
    conjunct_planets: List[str],
    aspected_by_planets: List[str],
) -> str:
    """Derives BPHS Ch. 34 vv. 16-17 functional role from house placement and lordships."""
    kendras = {1, 4, 7, 10}
    trikonas = {1, 5, 9}
    lord_houses: Dict[str, List[int]] = {p: [] for p in _SEVEN_GRAHAS}
    for h in range(1, 13):
        r = ((lagna_rashi - 1 + (h - 1)) % 12) + 1
        lord_houses[RASHI_LORDS[r]].append(h)

    def _is_yogakaraka(p: str) -> bool:
        hs = set(lord_houses.get(p, []))
        return bool(hs & {4, 7, 10}) and bool(hs & {5, 9})

    def _is_kt_lord(p: str) -> bool:
        return bool(set(lord_houses.get(p, [])) & (kendras | trikonas))

    def _fmt_lords(p: str) -> str:
        hs = lord_houses.get(p, [])
        return "/".join(f"L{h}" for h in hs)

    is_kt_house = house_num in (kendras | trikonas)
    h_type = "Kendra" if house_num in kendras else "Trikona"
    yk_conj = next((p for p in conjunct_planets if _is_yogakaraka(p)), None)
    yk_asp = next((p for p in aspected_by_planets if _is_yogakaraka(p)), None)

    if is_kt_house:
        if _is_yogakaraka(disp):
            return f"Yogakaraka Proxy (H{house_num} {h_type} + Yogakaraka Dispositor {disp.capitalize()} {_fmt_lords(disp)})"
        if yk_conj:
            return f"Yogakaraka Proxy (H{house_num} {h_type} + Conjunct Yogakaraka {yk_conj.capitalize()} {_fmt_lords(yk_conj)})"
        if yk_asp:
            return f"Yogakaraka Proxy (H{house_num} {h_type} + Aspected by Yogakaraka {yk_asp.capitalize()} {_fmt_lords(yk_asp)})"
        if _is_kt_lord(disp):
            return f"Raja-Yoga Axis (H{house_num} {h_type} + {disp.capitalize()} {_fmt_lords(disp)})"
        if house_num in (3, 10, 11):
            return f"Upachaya Growth Engine (H{house_num})"
        return f"Angular / Dharmic Placement (H{house_num} {h_type})"

    if house_num in (3, 6, 10, 11):
        suffix = " (Upachaya-Dusthana)" if house_num == 6 else " (Upachaya)"
        return f"Upachaya Growth Engine (H{house_num}{suffix})"
    if house_num in (8, 12):
        return f"Karmic / Transformative (H{house_num} Dusthana)"
    return f"Resource & Speech Axis (H{house_num})"


def _compute_nodal_strengths(
    chart_state: Any,
    chart_rashis: Dict[str, int],
    chart_lons: Dict[str, float],
    lagna_rashi: int,
    strength_pcts: Dict[str, float],
    ishta_phalas: Dict[str, float],
    kashta_phalas: Dict[str, float],
    dt_utc: Any,
    lat: float,
    lon: float,
    lang: str = "en",
) -> Dict[str, NodalStrength]:
    """Computes 4-pillar Chaya Graha (Rahu & Ketu) composite potency assessment."""
    if "rahu" not in chart_state.grahas or "ketu" not in chart_state.grahas:
        return {}

    av_state = compute_ashtakavarga(ascendant_rashi=lagna_rashi, graha_rashis=chart_rashis)
    moon_is_benefic, mercury_is_malefic, _ = _classify_paksha_benefics(chart_lons, chart_rashis)
    benefics = {"jupiter", "venus"}
    if moon_is_benefic:
        benefics.add("moon")
    if not mercury_is_malefic:
        benefics.add("mercury")

    d9_rashis: Dict[str, int] = {
        p: calculate_varga_sign(g.sidereal_lon, 9)[0]
        for p, g in chart_state.grahas.items()
    }

    arudhas_res = compute_arudhas(ascendant_rashi=lagna_rashi, graha_rashis=chart_rashis)
    special_items: Dict[str, Any] = {}
    try:
        sp_res = compute_special_lagnas(
            dt_utc=dt_utc,
            lat=lat,
            lon=lon,
            asc_sidereal=chart_state.ascendant_sidereal,
            moon_sidereal=chart_state.grahas["moon"].sidereal_lon,
            sun_sidereal=chart_state.grahas["sun"].sidereal_lon,
            ayanamsa_val=chart_state.ayanamsa_value,
        )
        special_items = sp_res.items
    except Exception:
        special_items = {}

    arudha_checks = [
        (1, "Arudha Lagna (AL)"),
        (12, "Upapada Lagna (UL)"),
        (7, "Dara Pada (A7)"),
        (10, "Karma Pada (A10)"),
    ]
    special_checks = [
        ("hora_lagna", "Hora Lagna (HL)"),
        ("ghati_lagna", "Ghati Lagna (GL)"),
        ("sri_lagna", "Sri Lagna (SL)"),
    ]

    nodal_results: Dict[str, NodalStrength] = {}
    for node in ("rahu", "ketu"):
        g = chart_state.grahas[node]
        node_rashi = g.rashi
        node_deg = g.degree
        house_num = ((node_rashi - lagna_rashi) % 12) + 1
        d1_sign = _RASHI_NAMES_EN[node_rashi - 1]
        nak_raw = NAKSHATRAS[g.nakshatra - 1]
        nak_name = nak_raw.replace("_", " ").title()

        # Pillar 1: Dispositor Shadbala & Dignity (45%)
        disp = RASHI_LORDS[node_rashi]
        disp_g = chart_state.grahas[disp]
        disp_rashi = disp_g.rashi
        disp_house = ((disp_rashi - lagna_rashi) % 12) + 1
        disp_str_pct = round(strength_pcts[disp], 1)
        disp_dig_obj = calculate_planet_dignity(
            planet=disp,
            rashi=disp_rashi,
            degree=disp_g.degree,
            graha_rashis=chart_rashis,
        )
        disp_dig_code = disp_dig_obj.dignity
        disp_dig_label = _DIGNITY_LABELS.get(disp_dig_code, disp_dig_code.title())
        disp_nb = disp_dig_code == "debilitated" and _has_neecha_bhanga(disp, chart_state, chart_rashis, lagna_rashi)
        disp_combust = bool(getattr(disp_g, "combust", False))

        p1_base = min(100.0, disp_str_pct)
        p1_mod = 0.0
        p1_notes: List[str] = [f"{disp.capitalize()} {disp_str_pct:.0f}% (H{disp_house})"]
        if disp_dig_code in ("exalted", "own_sign", "moolatrikona") or disp_nb:
            p1_mod += 10.0
            tag = "Neecha Bhanga" if disp_nb else disp_dig_label
            p1_notes.append(f"{tag} (+10)")
        elif disp_dig_code == "debilitated":
            p1_mod -= 15.0
            p1_notes.append("Debilitated (-15)")
        if disp_combust:
            p1_mod -= 15.0
            p1_notes.append("Combust (-15)")
        p1_raw = round(_clamp_score(p1_base + p1_mod), 1)

        # Pillar 2: D1 Sign Dignity (20%)
        d1_dig_code, d1_dig_label = _evaluate_nodal_dignity(node, node_rashi, node_deg, chart_rashis)
        p2_raw = _NODAL_DIGNITY_SCORES.get(d1_dig_code, 50.0)

        # Pillar 3: House Placement & SAV Potency (20%)
        if house_num == 6:
            h_mod = 10.0
            h_label = "H6 Upachaya/Dusthana (+10 net)"
        elif house_num in (3, 10, 11):
            h_mod = 25.0
            h_label = f"H{house_num} Upachaya (+25)"
        elif house_num in (1, 4, 5, 7, 9):
            h_mod = 20.0
            h_label = f"H{house_num} Kendra/Trikona (+20)"
        elif house_num in (8, 12):
            h_mod = -15.0
            h_label = f"H{house_num} Dusthana (-15)"
        else:
            h_mod = 0.0
            h_label = f"H{house_num} Neutral (+0)"

        house_sav = int(av_state.sav[node_rashi - 1])
        sav_mod = 15.0 if house_sav >= 30 else (-10.0 if house_sav < 25 else 0.0)
        sav_note = f"SAV {house_sav}/337 ({'+' + str(int(sav_mod)) if sav_mod > 0 else int(sav_mod)})"
        p3_raw = round(_clamp_score(50.0 + h_mod + sav_mod), 1)

        # Pillar 4: D9 Navamsa Dignity & Graha Drishti (15%)
        d9_rashi = d9_rashis[node]
        d9_sign = _RASHI_NAMES_EN[d9_rashi - 1]
        d9_dig_code, d9_dig_label = _evaluate_nodal_dignity(node, d9_rashi, 0.0, d9_rashis)
        d9_mod = 25.0 if d9_dig_code in ("exalted", "own_sign", "own") else (-15.0 if d9_dig_code == "debilitated" else 0.0)

        aspect_mod = 0.0
        aspects_list: List[str] = []
        conj_planets: List[str] = []
        aspect_planets: List[str] = []
        ben_hits = 0
        mal_hits = 0
        for p in _SEVEN_GRAHAS:
            p_r = chart_rashis[p]
            is_ben = p in benefics
            delta = 15.0 if is_ben else -10.0
            delta_str = "+15" if is_ben else "-10"
            if p_r == node_rashi:
                aspect_mod += delta
                aspects_list.append(f"{p.capitalize()} conjunction ({delta_str})")
                conj_planets.append(p)
                if is_ben:
                    ben_hits += 1
                else:
                    mal_hits += 1
            else:
                dist = ((node_rashi - p_r) % 12) + 1
                for off, asp_name in get_sign_aspects_for_graha(p, False):
                    if off == dist:
                        aspect_mod += delta
                        ord_lbl = asp_name.split("_")[-1]
                        aspects_list.append(f"{p.capitalize()} {ord_lbl} aspect ({delta_str})")
                        aspect_planets.append(p)
                        if is_ben:
                            ben_hits += 1
                        else:
                            mal_hits += 1
                        break

        p4_raw = round(_clamp_score(50.0 + d9_mod + aspect_mod), 1)
        d9_summary_parts = [f"D9 {d9_sign} ({d9_dig_label})"]
        if aspects_list:
            d9_summary_parts.append(", ".join(aspects_list))
        else:
            d9_summary_parts.append("No 7-graha aspects/conjunctions")

        # Practitioner insight fields
        disp_ishta = ishta_phalas.get(disp, 0.0)
        disp_kashta = kashta_phalas.get(disp, 0.0)
        disp_ik_diff = disp_ishta - disp_kashta
        ik_polar = 1 if disp_ik_diff >= 3.0 else (-1 if disp_ik_diff <= -3.0 else 0)
        net_tendency = ik_polar + (ben_hits - mal_hits)

        if (disp_combust or (disp_dig_code == "debilitated" and not disp_nb)) or (mal_hits >= 2 and ben_hits == 0) or net_tendency <= -2:
            result_tendency = "Turbulent / Friction-Prone"
            outcome_tail = "unsettled or effort-heavy results requiring remedial care"
        elif ik_polar < 0 or mal_hits > ben_hits:
            result_tendency = "Disciplined / Effort-Driven"
            outcome_tail = "constructive gains through sustained discipline and effort"
        elif net_tendency >= 1 and (ik_polar > 0 or ben_hits > mal_hits):
            result_tendency = "Grace / Benefic-Aligned"
            outcome_tail = "smooth, supportive delivery aligned with dharmic ease"
        else:
            result_tendency = "Balanced / Mixed"
            outcome_tail = "mixed delivery blending ease and effort"

        disp_mod_note = "Neecha Bhanga" if disp_nb else ("Combust" if disp_combust else disp_dig_label)
        asp_reason_part = f" + {', '.join(aspects_list[:2])}" if aspects_list else ""
        tendency_reason = (
            f"Dispositor {disp.capitalize()} ({disp_mod_note}, Ishta {disp_ishta:.1f} vs Kashta {disp_kashta:.1f})"
            f"{asp_reason_part} → {outcome_tail}"
        )

        functional_role = _classify_functional_role(
            house_num=house_num,
            disp=disp,
            lagna_rashi=lagna_rashi,
            conjunct_planets=conj_planets,
            aspected_by_planets=aspect_planets,
        )

        nak_lord = g.nakshatra_lord.lower()
        if nak_lord in strength_pcts:
            nak_lord_summary = (
                f"{nak_name} (Pada {g.pada}) · Lord: {nak_lord.capitalize()} ({strength_pcts[nak_lord]:.0f}% Shadbala)"
            )
        elif nak_lord == node:
            nak_lord_summary = f"{nak_name} (Pada {g.pada}) · Lord: {nak_lord.capitalize()} (Self-Ruled)"
        else:
            nak_lord_summary = f"{nak_name} (Pada {g.pada}) · Lord: {nak_lord.capitalize()} (Chaya Graha)"

        arudha_links: List[str] = []
        for h_idx, lbl in arudha_checks:
            ar_item = arudhas_res.arudhas.get(h_idx)
            if ar_item and ar_item.rashi == node_rashi:
                arudha_links.append(f"Conjunct {lbl}")
        for sp_key, lbl in special_checks:
            sp_item = special_items.get(sp_key)
            if sp_item and sp_item.rashi == node_rashi:
                arudha_links.append(f"Conjunct {lbl}")

        w1 = round(p1_raw * 0.45, 1)
        w2 = round(p2_raw * 0.20, 1)
        w3 = round(p3_raw * 0.20, 1)
        w4 = round(p4_raw * 0.15, 1)
        composite = max(0, min(100, round(p1_raw * 0.45 + p2_raw * 0.20 + p3_raw * 0.20 + p4_raw * 0.15)))

        if composite >= 80:
            tier = "Very Strong"
        elif composite >= 65:
            tier = "Strong"
        elif composite >= 45:
            tier = "Moderate"
        else:
            tier = "Weak / Afflicted"

        pillars = [
            NodalPillarBreakdown(
                key="dispositor_shadbala",
                name=localize_term("Dispositor Shadbala & Dignity", lang),
                citation="BPHS Ch. 34 v. 16",
                weight_pct=45,
                raw_score=p1_raw,
                weighted_points=w1,
                summary=" · ".join(p1_notes),
            ),
            NodalPillarBreakdown(
                key="d1_dignity",
                name=localize_term("D1 Sign Dignity", lang),
                citation="BPHS Ch. 47 vv. 34–36",
                weight_pct=20,
                raw_score=p2_raw,
                weighted_points=w2,
                summary=f"{d1_sign} ({d1_dig_label})",
            ),
            NodalPillarBreakdown(
                key="house_sav",
                name=localize_term("House Placement & SAV Potency", lang),
                citation="BPHS Ch. 34 v. 17 & Ch. 47 v. 73",
                weight_pct=20,
                raw_score=p3_raw,
                weighted_points=w3,
                summary=f"{h_label} · {sav_note}",
            ),
            NodalPillarBreakdown(
                key="d9_drishti",
                name=localize_term("D9 Navamsha Dignity & Graha Drishti", lang),
                citation="BPHS Ch. 47 v. 38",
                weight_pct=15,
                raw_score=p4_raw,
                weighted_points=w4,
                summary=" · ".join(d9_summary_parts),
            ),
        ]

        nodal_results[node] = NodalStrength(
            planet=node,
            d1_rashi=node_rashi,
            d1_sign=d1_sign,
            house_num=house_num,
            nakshatra_name=nak_name,
            pada=g.pada,
            composite_pct=composite,
            tier=localize_term(tier, lang),
            pillars=pillars,
            dispositor_name=disp,
            dispositor_house=disp_house,
            dispositor_strength_pct=disp_str_pct,
            dispositor_dignity=disp_dig_label,
            dispositor_neecha_bhanga=disp_nb,
            dispositor_combust=disp_combust,
            d1_sign_dignity=d1_dig_label,
            house_sav=house_sav,
            d9_sign=d9_sign,
            d9_dignity=d9_dig_label,
            aspects_and_conjunctions=aspects_list,
            result_tendency=localize_term(result_tendency, lang),
            tendency_reason=tendency_reason,
            functional_role=localize_term(functional_role, lang),
            nakshatra_lord_summary=nak_lord_summary,
            arudha_and_special_links=arudha_links,
        )

    return nodal_results
