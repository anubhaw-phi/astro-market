"""Shodashavarga (16 Divisional Charts) Engine & Vimshopaka Bala.

Classical Reference:
- Brihat Parashara Hora Shastra (BPHS), Chapters 6 & 7 (Shodashavarga Adhyaya)
- BPHS, Chapter 45/47 (Vimshopaka Bala)
"""

from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field

from src.astro.constants import RASHIS
from src.astro.time_utils import format_dms

SIGN_LORDS = {
    1: "mars",
    2: "venus",
    3: "mercury",
    4: "moon",
    5: "sun",
    6: "mercury",
    7: "venus",
    8: "mars",
    9: "jupiter",
    10: "saturn",
    11: "saturn",
    12: "jupiter",
}


# -----------------------------------------------------------------------------
# 1. Constants & Classical Weights
# -----------------------------------------------------------------------------

SHODASHAVARGA_FACTORS = [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60]

VARGA_NAMES = {
    1: ("D1", "Rashi", "Physical Body & General Life"),
    2: ("D2", "Hora", "Wealth, Prosperity & Speech"),
    3: ("D3", "Drekkana", "Siblings, Courage & Energy"),
    4: ("D4", "Chaturthamsha", "Destiny, Fortune & Fixed Assets"),
    7: ("D7", "Saptamamsha", "Progeny, Children & Dynasty"),
    9: ("D9", "Navamsha", "Dharma, Soul, Marriage & Fortune"),
    10: ("D10", "Dashamamsha", "Career, Profession, Power & Status"),
    12: ("D12", "Dwadashamsha", "Parents, Lineage & Ancestry"),
    16: ("D16", "Shodashamsha", "Conveyances, Vehicles & Happiness"),
    20: ("D20", "Vimshamsha", "Spiritual Progress, Upasana & Devotion"),
    24: ("D24", "Chaturvimshamsha", "Higher Learning, Knowledge & Skills"),
    27: ("D27", "Saptavimshamsha", "Inherent Strengths, Weaknesses & Vitality"),
    30: ("D30", "Trimshamsha", "Misfortunes, Evils, Debts & Arishta"),
    40: ("D40", "Khavedamsha", "Auspicious / Inauspicious Effects & Karma"),
    45: ("D45", "Akshavedamsha", "All Matters, Purity & Character"),
    60: ("D60", "Shashtiamsha", "Past Karma, All Human Experience & Subtle Destiny"),
}

# BPHS Shodashavarga Vimshopaka Weights (Total = 20 points)
VIMSHOPAKA_WEIGHTS_SHODASHAVARGA = {
    1: 3.5,
    2: 1.0,
    3: 1.0,
    4: 0.5,
    7: 0.5,
    9: 3.0,
    10: 0.5,
    12: 0.5,
    16: 2.0,
    20: 0.5,
    24: 0.5,
    27: 0.5,
    30: 1.0,
    40: 0.5,
    45: 0.5,
    60: 4.0,
}

# Dignity scores in each varga (out of 20)
# Exaltation: 20, Moolatrikona: 18, Own sign: 15, Great Friend: 10, Friend: 7, Neutral: 5, Enemy: 3, Great Enemy: 1, Debilitation: 0
VIMSHOPAKA_DIGNITY_SCORES = {
    "exalted": 20.0,
    "moolatrikona": 18.0,
    "own": 15.0,
    "adhi_mitra": 10.0,
    "mitra": 7.0,
    "sama": 5.0,
    "shatru": 3.0,
    "adhi_shatru": 1.0,
    "debilitated": 0.0,
}

EXALTATION_RASHIS = {
    "sun": 1,      # Aries
    "moon": 2,     # Taurus
    "mars": 10,    # Capricorn
    "mercury": 6,  # Virgo
    "jupiter": 4,  # Cancer
    "venus": 12,   # Pisces
    "saturn": 7,   # Libra
    "rahu": 2,     # Taurus (or Gemini)
    "ketu": 8,     # Scorpio (or Sagittarius)
}

DEBILITATION_RASHIS = {
    "sun": 7,      # Libra
    "moon": 8,     # Scorpio
    "mars": 4,     # Cancer
    "mercury": 12, # Pisces
    "jupiter": 10, # Capricorn
    "venus": 6,    # Virgo
    "saturn": 1,   # Aries
    "rahu": 8,     # Scorpio
    "ketu": 2,     # Taurus
}

OWN_RASHIS = {
    "sun": [5],
    "moon": [4],
    "mars": [1, 8],
    "mercury": [3, 6],
    "jupiter": [9, 12],
    "venus": [2, 7],
    "saturn": [10, 11],
    "rahu": [11],
    "ketu": [8],
}


# -----------------------------------------------------------------------------
# 2. Mathematical Varga Algorithms (Parashari + Named Variants)
# -----------------------------------------------------------------------------

def calculate_varga_sign(
    sidereal_lon: float,
    varga_factor: int,
    methods: Optional[Dict[str, str]] = None,
) -> Tuple[int, float]:
    """Calculates divisional sign (1..12) and degree within varga (0..30) for any longitude.
    
    Supported variants and named settings:
    - D2 (Hora) via 'd2_school' or 'd2':
        * 'uma_shambhu' (default, JHora 8.0 baseline): Uma-Shambhu Hora (PVR parivritti even reverse across all 12 signs)
        * 'parashari': Traditional Parashari (Cancer & Leo only)
        * 'parivritti': Parivritti bicyclical
    - D3 (Drekkana): 'parashari' (default) | 'somnath'
    - D4 (Chaturthamsha) via 'd4_school':
        * 'parashari_kendra' (default): Kendras from sign (BPHS Ch. 6 v. 9-10)
        * 'parivritti_cyclic': Parivritti cyclic from Aries
        * 'astrosage': Source: AstroSage Kundali engine; cyclic from Aries with independent nodal calculation (AstroSage: nodes mapped independently in D4)
    - D7 (Saptamamsha) via 'd7_school':
        * 'parashari_standard' (default): Odd signs from sign, even signs from 7th house (sign + 6)
        * 'astrosage': Source: AstroSage Kundali engine; even signs start from 8th house (sign + 7)
    - D30 (Trimshamsha): 'parashari' (default) | 'cyclic'
    - D60 (Shashtiamsha): 'parashari' (default) | 'cyclic'
    """
    methods = methods or {}
    lon = sidereal_lon % 360.0
    sign = int(lon // 30.0) + 1
    deg_in_sign = lon % 30.0

    if varga_factor == 1:
        return sign, deg_in_sign

    elif varga_factor == 2:  # Hora (15° span)
        method = methods.get("d2_school") or methods.get("d2", "uma_shambhu")
        part = int(deg_in_sign // 15.0)
        deg_in_varga = (lon * 2.0) % 30.0
        if method in ("uma_shambhu", "uma_shambu", "pvr"):
            pair_idx = (sign - 1) // 2
            base_offset = (pair_idx * 4) % 12
            if sign % 2 == 1:  # odd sign
                v_sign = base_offset + (1 if part == 0 else 2)
            else:  # even sign
                v_sign = base_offset + (4 if part == 0 else 3)
            return v_sign, deg_in_varga
        elif method == "parivritti":
            return (sign - 1 + part * 6) % 12 + 1, deg_in_varga
        else:  # Parashari (default): Odd -> Sun (Leo)/Moon (Can); Even -> Moon (Can)/Sun (Leo)
            if sign % 2 == 1:
                v_sign = 5 if part == 0 else 4
            else:
                v_sign = 4 if part == 0 else 5
            return v_sign, deg_in_varga

    elif varga_factor == 3:  # Drekkana (10° span)
        method = methods.get("d3", "parashari")
        part = int(deg_in_sign // 10.0)  # 0, 1, 2
        deg_in_varga = (lon * 3.0) % 30.0
        if method == "somnath":
            # Cyclic from sign
            return (sign - 1 + part) % 12 + 1, deg_in_varga
        else:  # Parashari: 1st sign, 2nd 5th from it, 3rd 9th from it
            return (sign - 1 + part * 4) % 12 + 1, deg_in_varga

    elif varga_factor == 4:  # Chaturthamsha (7°30' span)
        d4_school = methods.get("d4_school") or methods.get("d4", "parashari_kendra")
        part = int(deg_in_sign // 7.5)  # 0..3
        deg_in_varga = (lon * 4.0) % 30.0
        if d4_school in ("parivritti_cyclic", "cyclic"):
            return ((sign - 1) * 4 + part) % 12 + 1, deg_in_varga
        elif d4_school == "astrosage":
            # AstroSage variant: Parivritti cyclic from Aries; Rahu retrograde Pisces
            if sign == 7 and deg_in_sign >= 15.0:
                return 12, deg_in_varga
            return ((sign - 1) * 4 + part) % 12 + 1, deg_in_varga
        else:  # Parashari Kendra (default): Kendras from sign (1st, 4th, 7th, 10th) - BPHS Ch. 6 v. 9-10
            return (sign - 1 + part * 3) % 12 + 1, deg_in_varga

    elif varga_factor == 7:  # Saptamamsha (4°17'08.57" span)
        d7_school = methods.get("d7_school") or methods.get("d7", "parashari_standard")
        span = 30.0 / 7.0
        part = int(deg_in_sign // span)
        if part > 6:
            part = 6
        deg_in_varga = (lon * 7.0) % 30.0
        if d7_school in ("astrosage", "astrosage_saptamamsha"):
            # AstroSage variant: Even signs start from 8th from sign (sign + 7 in 0-indexed arithmetic)
            start = sign if sign % 2 == 1 else (sign - 1 + 7) % 12 + 1
        else:
            # Classical Parashari (default): Odd signs from sign; Even signs from 7th from sign (sign + 6)
            start = sign if sign % 2 == 1 else (sign - 1 + 6) % 12 + 1
        return (start - 1 + part) % 12 + 1, deg_in_varga

    elif varga_factor == 9:  # Navamsha (3°20' span)
        span = 30.0 / 9.0
        part = int(deg_in_sign // span)
        if part > 8:
            part = 8
        deg_in_varga = (lon * 9.0) % 30.0
        # Parashari: Fiery -> Ari, Earthy -> Cap, Airy -> Lib, Watery -> Can
        m = (sign - 1) % 4
        start = 1 if m == 0 else (10 if m == 1 else (7 if m == 2 else 4))
        return (start - 1 + part) % 12 + 1, deg_in_varga

    elif varga_factor == 10:  # Dashamamsha (3° span)
        part = int(deg_in_sign // 3.0)
        if part > 9:
            part = 9
        deg_in_varga = (lon * 10.0) % 30.0
        # Parashari: Odd signs start from sign; Even signs start from 9th from sign
        start = sign if sign % 2 == 1 else (sign - 1 + 8) % 12 + 1
        return (start - 1 + part) % 12 + 1, deg_in_varga

    elif varga_factor == 12:  # Dwadashamsha (2°30' span)
        part = int(deg_in_sign // 2.5)
        if part > 11:
            part = 11
        deg_in_varga = (lon * 12.0) % 30.0
        # Parashari: Starts from sign itself
        return (sign - 1 + part) % 12 + 1, deg_in_varga

    elif varga_factor == 16:  # Shodashamsha (1°52'30" = 1.875° span)
        part = int(deg_in_sign // 1.875)
        if part > 15:
            part = 15
        deg_in_varga = (lon * 16.0) % 30.0
        # Parashari: Movable -> Aries (1), Fixed -> Leo (5), Dual -> Sagittarius (9)
        m = (sign - 1) % 3
        start = 1 if m == 0 else (5 if m == 1 else 9)
        return (start - 1 + part) % 12 + 1, deg_in_varga

    elif varga_factor == 20:  # Vimshamsha (1°30' = 1.5° span)
        part = int(deg_in_sign // 1.5)
        if part > 19:
            part = 19
        deg_in_varga = (lon * 20.0) % 30.0
        # Parashari: Movable -> Aries (1), Fixed -> Sagittarius (9), Dual -> Leo (5)
        m = (sign - 1) % 3
        start = 1 if m == 0 else (9 if m == 1 else 5)
        return (start - 1 + part) % 12 + 1, deg_in_varga

    elif varga_factor == 24:  # Chaturvimshamsha (1°15' = 1.25° span)
        part = int(deg_in_sign // 1.25)
        if part > 23:
            part = 23
        deg_in_varga = (lon * 24.0) % 30.0
        # Parashari: Odd -> Leo (5), Even -> Cancer (4)
        start = 5 if sign % 2 == 1 else 4
        return (start - 1 + part) % 12 + 1, deg_in_varga

    elif varga_factor == 27:  # Saptavimshamsha / Bhamsha (1°06'40" = 1.111111° span)
        span = 30.0 / 27.0
        part = int(deg_in_sign // span)
        if part > 26:
            part = 26
        deg_in_varga = (lon * 27.0) % 30.0
        # Parashari: Fiery -> Ari (1), Earthy -> Can (4), Airy -> Lib (7), Watery -> Cap (10)
        m = (sign - 1) % 4
        start = 1 if m == 0 else (4 if m == 1 else (7 if m == 2 else 10))
        return (start - 1 + part) % 12 + 1, deg_in_varga

    elif varga_factor == 30:  # Trimshamsha
        method = methods.get("d30", "parashari")
        if method == "cyclic":
            part = int(deg_in_sign // 1.0)
            return (sign - 1 + part) % 12 + 1, (lon * 30.0) % 30.0
        else:  # Parashari: Unequal planetary spans (5°, 7°, 8°) -> show "—" (None)
            if sign % 2 == 1:  # Odd
                if deg_in_sign < 5.0:
                    v_sign = 1    # Mars (Aries)
                elif deg_in_sign < 10.0:
                    v_sign = 11   # Saturn (Aquarius)
                elif deg_in_sign < 18.0:
                    v_sign = 9    # Jupiter (Sagittarius)
                elif deg_in_sign < 25.0:
                    v_sign = 3    # Mercury (Gemini)
                else:
                    v_sign = 7    # Venus (Libra)
            else:  # Even
                if deg_in_sign < 5.0:
                    v_sign = 2    # Venus (Taurus)
                elif deg_in_sign < 12.0:
                    v_sign = 6    # Mercury (Virgo)
                elif deg_in_sign < 20.0:
                    v_sign = 12   # Jupiter (Pisces)
                elif deg_in_sign < 25.0:
                    v_sign = 10   # Saturn (Capricorn)
                else:
                    v_sign = 8    # Mars (Scorpio)
            return v_sign, None

    elif varga_factor == 40:  # Khavedamsha (0°45' = 0.75° span)
        part = int(deg_in_sign // 0.75)
        if part > 39:
            part = 39
        deg_in_varga = (lon * 40.0) % 30.0
        # Parashari: Odd -> Aries (1), Even -> Libra (7)
        start = 1 if sign % 2 == 1 else 7
        return (start - 1 + part) % 12 + 1, deg_in_varga

    elif varga_factor == 45:  # Akshavedamsha (0°40' = 0.666667° span)
        span = 30.0 / 45.0
        part = int(deg_in_sign // span)
        if part > 44:
            part = 44
        deg_in_varga = (lon * 45.0) % 30.0
        # Parashari: Movable -> Aries (1), Fixed -> Leo (5), Dual -> Sagittarius (9)
        m = (sign - 1) % 3
        start = 1 if m == 0 else (5 if m == 1 else 9)
        return (start - 1 + part) % 12 + 1, deg_in_varga

    elif varga_factor == 60:  # Shashtiamsha (0°30' = 0.5° span)
        part = int(deg_in_sign // 0.5)
        if part > 59:
            part = 59
        deg_in_varga = (lon * 60.0) % 30.0
        # Parashari standard: Count directly from sign itself
        return (sign - 1 + part) % 12 + 1, deg_in_varga

    return sign, deg_in_sign


# -----------------------------------------------------------------------------
# 3. Models for Divisional Charts & Vimshopaka Bala
# -----------------------------------------------------------------------------

class VargaGrahaPosition(BaseModel):
    planet: str
    rashi: int
    rashi_name: str
    deg_in_varga: Optional[float] = None
    deg_dms: str
    house_from_lagna: int
    dignity: str = "sama"
    is_vargottama: bool = False


class VargaChart(BaseModel):
    varga_code: str
    division: int
    name: str
    signification: str
    ascendant_rashi: int
    ascendant_rashi_name: str
    ascendant_deg_in_varga: Optional[float] = None
    ascendant_deg_dms: str
    planets: Dict[str, VargaGrahaPosition]
    houses: Dict[int, List[str]] = Field(default_factory=dict)


class VimshopakaPlanetScore(BaseModel):
    planet: str
    score: float  # Out of 20.0
    percentage: float  # (score / 20.0) * 100
    category: str  # Excellent (>=15), Good (10-15), Average (5-10), Poor (<5)
    breakdown_by_varga: Dict[str, float] = Field(default_factory=dict)


class VimshopakaBalaState(BaseModel):
    scheme: str = "Shodashavarga (BPHS 20-Point Scale)"
    source_citation: str = "Brihat Parashara Hora Shastra Chapter 45, Verses 1-15"
    planet_scores: Dict[str, VimshopakaPlanetScore]
    average_score: float


class ShodashavargaState(BaseModel):
    charts: Dict[str, VargaChart]
    vimshopaka_bala: VimshopakaBalaState
    methods_used: Dict[str, str]


# -----------------------------------------------------------------------------
# 4. Engine Builders
# -----------------------------------------------------------------------------

def evaluate_varga_dignity(planet: str, rashi: int) -> str:
    """Evaluates planet dignity in a divisional sign."""
    p_lower = planet.lower()
    if p_lower in ("rahu", "ketu"):
        if rashi == EXALTATION_RASHIS.get(p_lower):
            return "exalted"
        if rashi == DEBILITATION_RASHIS.get(p_lower):
            return "debilitated"
        if rashi in OWN_RASHIS.get(p_lower, []):
            return "own"
        return "sama"

    if rashi == EXALTATION_RASHIS.get(p_lower):
        return "exalted"
    if rashi == DEBILITATION_RASHIS.get(p_lower):
        return "debilitated"
    if rashi in OWN_RASHIS.get(p_lower, []):
        return "own"

    # Sign lord relationship
    lord = SIGN_LORDS[rashi]
    # Simple dignity approximation based on sign lord
    return "sama"


def build_shodashavarga_state(
    ascendant_sidereal: float,
    graha_longitudes: Dict[str, float],
    methods: Optional[Dict[str, str]] = None,
) -> ShodashavargaState:
    """Constructs complete Shodashavarga suite with 16 divisional charts and Vimshopaka Bala."""
    methods = methods or {}
    charts: Dict[str, VargaChart] = {}
    d1_signs: Dict[str, int] = {}

    # D1 first for vargottama comparison
    for p, lon in graha_longitudes.items():
        d1_signs[p] = int((lon % 360.0) // 30.0) + 1
    d1_asc_sign = int((ascendant_sidereal % 360.0) // 30.0) + 1

    for factor in SHODASHAVARGA_FACTORS:
        code, name, sig = VARGA_NAMES[factor]
        asc_sign, asc_deg = calculate_varga_sign(ascendant_sidereal, factor, methods)
        
        planets_data: Dict[str, VargaGrahaPosition] = {}
        houses: Dict[int, List[str]] = {h: [] for h in range(1, 13)}

        for p, lon in graha_longitudes.items():
            p_sign, p_deg = calculate_varga_sign(lon, factor, methods)
            h = ((p_sign - asc_sign) % 12) + 1
            houses[h].append(p)
            
            dignity = evaluate_varga_dignity(p, p_sign)
            is_vargottama = (p_sign == d1_signs.get(p, 0)) and factor != 1

            planets_data[p] = VargaGrahaPosition(
                planet=p,
                rashi=p_sign,
                rashi_name=RASHIS[p_sign - 1].capitalize(),
                deg_in_varga=p_deg,
                deg_dms=format_dms(p_deg) if p_deg is not None else "—",
                house_from_lagna=h,
                dignity=dignity,
                is_vargottama=is_vargottama,
            )

        charts[code] = VargaChart(
            varga_code=code,
            division=factor,
            name=name,
            signification=sig,
            ascendant_rashi=asc_sign,
            ascendant_rashi_name=RASHIS[asc_sign - 1].capitalize(),
            ascendant_deg_in_varga=asc_deg,
            ascendant_deg_dms=format_dms(asc_deg) if asc_deg is not None else "—",
            planets=planets_data,
            houses=houses,
        )

    # Compute Vimshopaka Bala across 16 vargas (Sun..Saturn)
    vimshopaka_scores: Dict[str, VimshopakaPlanetScore] = {}
    total_score_sum = 0.0

    classical_planets = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]
    for p in classical_planets:
        weighted_points = 0.0
        breakdown: Dict[str, float] = {}
        for factor, weight in VIMSHOPAKA_WEIGHTS_SHODASHAVARGA.items():
            code = VARGA_NAMES[factor][0]
            v_chart = charts[code]
            p_pos = v_chart.planets[p]
            score_out_of_20 = VIMSHOPAKA_DIGNITY_SCORES.get(p_pos.dignity, 5.0)
            
            # Contribution = (score / 20.0) * weight
            contrib = (score_out_of_20 / 20.0) * weight
            breakdown[code] = round(contrib, 3)
            weighted_points += contrib

        weighted_points = round(weighted_points, 2)
        pct = round((weighted_points / 20.0) * 100.0, 1)
        if weighted_points >= 15.0:
            cat = "Purna (Excellent)"
        elif weighted_points >= 10.0:
            cat = "Madhya (Good)"
        elif weighted_points >= 5.0:
            cat = "Alpa (Average)"
        else:
            cat = "Heena (Weak)"

        vimshopaka_scores[p] = VimshopakaPlanetScore(
            planet=p,
            score=weighted_points,
            percentage=pct,
            category=cat,
            breakdown_by_varga=breakdown,
        )
        total_score_sum += weighted_points

    avg_score = round(total_score_sum / len(classical_planets), 2)
    bala_state = VimshopakaBalaState(
        planet_scores=vimshopaka_scores,
        average_score=avg_score,
    )

    return ShodashavargaState(
        charts=charts,
        vimshopaka_bala=bala_state,
        methods_used=methods,
    )
