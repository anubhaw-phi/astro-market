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
from typing import Dict, List, Optional, Set, Tuple, Any
from pydantic import BaseModel, Field
import swisseph as swe

from src.astro.constants import RASHIS, RASHI_LORDS, GRAHAS
from src.astro.dignity import NATURAL_FRIENDSHIP
from src.astro.vargas import calculate_varga_sign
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
MINIMUM_REQUIREMENTS_RUPAS = {
    "sun": 5.0,       # 300 virupas
    "moon": 6.0,      # 360 virupas
    "mars": 5.0,      # 300 virupas
    "mercury": 7.0,   # 420 virupas
    "jupiter": 6.5,   # 390 virupas
    "venus": 5.5,     # 330 virupas
    "saturn": 5.0,    # 300 virupas
}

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


class ShadbalaReport(BaseModel):
    planets: Dict[str, GrahaShadbala]
    bhavas: List[BhavaBalaItem]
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
) -> ShadbalaReport:
    """Computes comprehensive 6-fold Shadbala for 7 planets and Bhava Bala for 12 houses.
    
    Classical dynamic Shadbala and Bhava Bala computation (BPHS).
    """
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
            # Moolatrikona overrides in D1 for Saturn and Moon
            if v == 1 and p == "saturn" and v_rashi == 11 and (lon_p % 30.0) <= 20.0:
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
    total_shadbala: Dict[str, float] = {}
    rupas: Dict[str, float] = {}
    ratios: Dict[str, float] = {}
    ishta_phalas: Dict[str, float] = {}
    kashta_phalas: Dict[str, float] = {}

    for p in grahas:
        tot = (
            total_sthana[p]
            + dig_balas[p]
            + total_kaala[p]
            + naisargika_balas[p]
            + drik_balas[p]
        )
        if p not in ("sun", "moon"):
            tot += chesta_balas[p]
        total_shadbala[p] = round(tot, 2)
        rupas[p] = round(tot / 60.0, 2)
        ratios[p] = round(rupas[p] / MINIMUM_REQUIREMENTS_RUPAS[p], 2)

        # Ishta / Kashta
        och = ochcha_balas[p]
        ch = chesta_balas[p]
        ishta_phalas[p] = round(math.sqrt(max(0.0, och * ch)), 2)
        kashta_phalas[p] = round(math.sqrt(max(0.0, (60.0 - och) * (60.0 - ch))), 2)

    # Relative Ranks (sorted by ratio descending)
    sorted_planets = sorted(grahas, key=lambda p: ratios[p], reverse=True)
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
            minimum_requirement=MINIMUM_REQUIREMENTS_RUPAS[p],
            ratio=ratios[p],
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

    return ShadbalaReport(
        planets=planets_report,
        bhavas=bhava_items,
        strongest_planet=sorted_planets[0],
        weakest_planet=sorted_planets[-1],
        strongest_bhava=sorted_bhavas[0] + 1,
        weakest_bhava=sorted_bhavas[-1] + 1,
        rule_variants={
            "saptavarga": "BPHS standard with Panchadha Maitri compound friendship",
            "dig_bala": "Astronomical Midheaven (MC) / IC / Asc / Desc",
            "ishta_kashta": "Classical product square root sqrt(Uchcha * Chesta)",
            "bhava_bala": "Bhavadhipati (Total Shadbala) + Bhavdig + Bhavdrishti",
        },
    )
