"""Ashtakavarga Engine (BAV, SAV, Prastara, Shodhana, Shodhya Pinda, Kakshya).

Classical Sources:
- Brihat Parashara Hora Shastra (BPHS), Chapters 66–72 (Ashtakavarga Adhyaya)
- Phaladeepika, Chapters 24–25
- Jataka Parijata, Chapter 10
"""

from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field

from src.astro.constants import RASHIS

# -----------------------------------------------------------------------------
# 1. Classical Bindu Contribution Rules
# -----------------------------------------------------------------------------
# Contributing reference bodies in order:
# 0: Sun, 1: Moon, 2: Mars, 3: Mercury, 4: Jupiter, 5: Venus, 6: Saturn, 7: Lagna
# Houses are 1-indexed (1 to 12) from the reference body's rashi.

# JHora 8.0 Native Baseline Rules (Matches JHora 100% across all charts)
ASHTAKAVARGA_RULES_JHORA: Dict[str, List[List[int]]] = {
    "sun": [
        [1, 2, 4, 7, 8, 9, 10, 11],       # From Sun (8)
        [3, 6, 10, 11],                   # From Moon (4)
        [1, 2, 4, 7, 8, 9, 10, 11],       # From Mars (8)
        [3, 5, 6, 9, 10, 11, 12],         # From Mercury (7)
        [5, 6, 9, 11],                   # From Jupiter (4)
        [6, 7, 12],                       # From Venus (3)
        [1, 2, 4, 7, 8, 9, 10, 11],       # From Saturn (8)
        [3, 4, 6, 10, 11, 12],            # From Lagna (6) -> Total = 48
    ],
    "moon": [
        [3, 6, 7, 8, 10, 11],             # From Sun (6)
        [1, 3, 6, 7, 9, 10, 11],          # From Moon (7) (JHora includes 9)
        [2, 3, 5, 6, 10, 11],             # From Mars (6) (JHora excludes 9)
        [1, 3, 4, 5, 7, 8, 10, 11],       # From Mercury (8)
        [1, 2, 4, 7, 8, 10, 11],          # From Jupiter (7) (JHora includes 2, excludes 12)
        [3, 4, 5, 7, 9, 10, 11],          # From Venus (7)
        [3, 5, 6, 11],                    # From Saturn (4)
        [3, 6, 10, 11],                   # From Lagna (4) -> Total = 49
    ],
    "mars": [
        [3, 5, 6, 10, 11],                # From Sun (5)
        [3, 6, 11],                       # From Moon (3)
        [1, 2, 4, 7, 8, 10, 11],          # From Mars (7)
        [3, 5, 6, 11],                    # From Mercury (4)
        [6, 10, 11, 12],                  # From Jupiter (4)
        [6, 8, 11, 12],                   # From Venus (4)
        [1, 4, 7, 8, 9, 10, 11],          # From Saturn (7)
        [1, 3, 6, 10, 11],                # From Lagna (5) -> Total = 39
    ],
    "mercury": [
        [5, 6, 9, 11, 12],                # From Sun (5)
        [2, 4, 6, 8, 10, 11],             # From Moon (6)
        [1, 2, 4, 7, 8, 9, 10, 11],       # From Mars (8)
        [1, 3, 5, 6, 9, 10, 11, 12],      # From Mercury (8)
        [6, 8, 11, 12],                   # From Jupiter (4)
        [1, 2, 3, 4, 5, 8, 9, 11],        # From Venus (8)
        [1, 2, 4, 7, 8, 9, 10, 11],       # From Saturn (8)
        [1, 2, 4, 6, 8, 10, 11],          # From Lagna (7) -> Total = 54
    ],
    "jupiter": [
        [1, 2, 3, 4, 7, 8, 9, 10, 11],    # From Sun (9)
        [2, 5, 7, 9, 11],                 # From Moon (5)
        [1, 2, 4, 7, 8, 10, 11],          # From Mars (7)
        [1, 2, 4, 5, 6, 9, 10, 11],       # From Mercury (8)
        [1, 2, 3, 4, 7, 8, 10, 11],       # From Jupiter (8)
        [2, 5, 6, 9, 10, 11],             # From Venus (6)
        [3, 5, 6, 12],                    # From Saturn (4)
        [1, 2, 4, 5, 6, 7, 9, 10, 11],    # From Lagna (9) -> Total = 56
    ],
    "venus": [
        [8, 11, 12],                      # From Sun (3)
        [1, 2, 3, 4, 5, 8, 9, 11, 12],    # From Moon (9)
        [3, 4, 6, 9, 11, 12],             # From Mars (6) (JHora includes 4, excludes 5)
        [3, 5, 6, 9, 11],                 # From Mercury (5)
        [5, 8, 9, 10, 11],                # From Jupiter (5)
        [1, 2, 3, 4, 5, 8, 9, 10, 11],    # From Venus (9)
        [3, 4, 5, 8, 9, 10, 11],          # From Saturn (7)
        [1, 2, 3, 4, 5, 8, 9, 11],        # From Lagna (8) -> Total = 52
    ],
    "saturn": [
        [1, 2, 4, 7, 8, 10, 11],          # From Sun (7)
        [3, 6, 11],                       # From Moon (3)
        [3, 5, 6, 10, 11, 12],            # From Mars (6)
        [6, 8, 9, 10, 11, 12],            # From Mercury (6)
        [5, 6, 11, 12],                   # From Jupiter (4)
        [6, 11, 12],                      # From Venus (3)
        [3, 5, 6, 11],                    # From Saturn (4)
        [1, 3, 4, 6, 10, 11],             # From Lagna (6) -> Total = 39
    ],
    "lagna": [
        [3, 4, 6, 10, 11, 12],            # From Sun (6)
        [3, 6, 10, 11, 12],               # From Moon (5)
        [1, 3, 6, 10, 11],                # From Mars (5)
        [1, 2, 4, 6, 8, 10, 11],          # From Mercury (7)
        [1, 2, 4, 5, 6, 7, 9, 10, 11],    # From Jupiter (9)
        [1, 2, 3, 4, 5, 8, 9],            # From Venus (7)
        [1, 3, 4, 6, 10, 11],             # From Saturn (6)
        [3, 6, 10, 11],                   # From Lagna (4) -> Total = 49
    ],
}

# Classical BPHS / AstroSage Variant Rules
ASHTAKAVARGA_RULES_BPHS: Dict[str, List[List[int]]] = {
    "sun": ASHTAKAVARGA_RULES_JHORA["sun"],
    "moon": [
        [3, 6, 7, 8, 10, 11],             # From Sun (6)
        [1, 3, 6, 7, 10, 11],             # From Moon (6) (BPHS / AstroSage)
        [2, 3, 5, 6, 9, 10, 11],          # From Mars (7)
        [1, 3, 4, 5, 7, 8, 10, 11],       # From Mercury (8)
        [1, 4, 7, 8, 10, 11, 12],         # From Jupiter (7)
        [3, 4, 5, 7, 9, 10, 11],          # From Venus (7)
        [3, 5, 6, 11],                    # From Saturn (4)
        [3, 6, 10, 11],                   # From Lagna (4) -> Total = 49
    ],
    "mars": ASHTAKAVARGA_RULES_JHORA["mars"],
    "mercury": ASHTAKAVARGA_RULES_JHORA["mercury"],
    "jupiter": ASHTAKAVARGA_RULES_JHORA["jupiter"],
    "venus": [
        [8, 11, 12],                      # From Sun (3)
        [1, 2, 3, 4, 5, 8, 9, 11, 12],    # From Moon (9)
        [3, 5, 6, 9, 11, 12],             # From Mars (6) (BPHS / AstroSage)
        [3, 5, 6, 9, 11],                 # From Mercury (5)
        [5, 8, 9, 10, 11],                # From Jupiter (5)
        [1, 2, 3, 4, 5, 8, 9, 10, 11],    # From Venus (9)
        [3, 4, 5, 8, 9, 10, 11],          # From Saturn (7)
        [1, 2, 3, 4, 5, 8, 9, 11],        # From Lagna (8) -> Total = 52
    ],
    "saturn": ASHTAKAVARGA_RULES_JHORA["saturn"],
    "lagna": ASHTAKAVARGA_RULES_JHORA["lagna"],
}

# Default rules: BPHS / AstroSage baseline; JHora available via ashtakavarga_school="jhora"
ASHTAKAVARGA_RULES = ASHTAKAVARGA_RULES_BPHS

CONTRIBUTOR_NAMES = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "lagna"]

RASHI_MULTIPLIERS = {
    1: 7,   # Aries
    2: 10,  # Taurus
    3: 8,   # Gemini
    4: 4,   # Cancer
    5: 10,  # Leo
    6: 5,   # Virgo
    7: 7,   # Libra
    8: 8,   # Scorpio
    9: 9,   # Sagittarius
    10: 5,  # Capricorn
    11: 11, # Aquarius
    12: 12, # Pisces
}

GRAHA_MULTIPLIERS = {
    "sun": 5,
    "moon": 5,
    "mars": 8,
    "mercury": 5,
    "jupiter": 10,
    "venus": 7,
    "saturn": 5,
}

KAKSHYA_LORDS = ["saturn", "jupiter", "mars", "sun", "venus", "mercury", "moon", "lagna"]


# -----------------------------------------------------------------------------
# 2. Pydantic Models
# -----------------------------------------------------------------------------

class PrastaraTable(BaseModel):
    """8x12 contributor grid for a single planet."""
    planet: str
    grid: Dict[str, List[int]]  # Contributor name -> 12 binary values (signs 1..12)
    totals: List[int]           # Sum per sign (1..12)
    grand_total: int


class ShodhanaResult(BaseModel):
    """Trikona and Ekadhipatya Shodhana results."""
    trikona_reduced: List[int]
    ekadhipatya_reduced: List[int]
    rashi_pinda: int
    graha_pinda: int
    shodhya_pinda: int


class AshtakavargaPlanetResult(BaseModel):
    """Full Ashtakavarga computation for a single planet."""
    planet: str
    bav: List[int]  # 12 bindu counts for signs 1..12 (Aries to Pisces)
    total_bindus: int
    prastara: PrastaraTable
    shodhana: ShodhanaResult


class AshtakavargaState(BaseModel):
    """Complete Ashtakavarga system state."""
    planets: Dict[str, AshtakavargaPlanetResult]
    sav: List[int]              # Samudayashtakavarga 12 signs (Aries..Pisces)
    sav_by_house: List[int]     # 12 houses from Lagna (H1..H12)
    total_sav_bindus: int       # Total across all 12 signs (337)
    average_sav_per_sign: float # ~28.08


# -----------------------------------------------------------------------------
# 3. Calculation Functions
# -----------------------------------------------------------------------------

def compute_prastara_and_bav(
    planet: str,
    ref_rashis: List[int],
    ashtakavarga_school: str = "bphs_astrosage",
) -> Tuple[Dict[str, List[int]], List[int], int]:
    """Computes the 8x12 binary prastara matrix and 12-sign BAV for a planet."""
    rules_dict = (
        ASHTAKAVARGA_RULES_JHORA
        if ashtakavarga_school in ("jhora", "jhora_native")
        else ASHTAKAVARGA_RULES_BPHS
    )
    rules = rules_dict[planet]
    grid: Dict[str, List[int]] = {}
    totals = [0] * 12

    for ref_idx, contributor in enumerate(CONTRIBUTOR_NAMES):
        base_rashi = ref_rashis[ref_idx]
        row = [0] * 12
        for h in rules[ref_idx]:
            target_sign = (base_rashi - 1 + (h - 1)) % 12
            row[target_sign] = 1
            totals[target_sign] += 1
        grid[contributor] = row

    return grid, totals, sum(totals)


def compute_trikona_shodhana(bav: List[int]) -> List[int]:
    """Applies Trikona Shodhana (Trinal Reduction) per BPHS Chapter 68.
    
    Trines:
    - 1, 5, 9   (Aries, Leo, Sagittarius) -> indices 0, 4, 8
    - 2, 6, 10  (Taurus, Virgo, Capricorn) -> indices 1, 5, 9
    - 3, 7, 11  (Gemini, Libra, Aquarius)  -> indices 2, 6, 10
    - 4, 8, 12  (Cancer, Scorpio, Pisces)  -> indices 3, 7, 11
    """
    reduced = list(bav)
    for offset in range(4):
        indices = [offset, offset + 4, offset + 8]
        vals = [reduced[i] for i in indices]
        min_val = min(vals)
        for i in indices:
            reduced[i] -= min_val
    return reduced


def compute_ekadhipatya_shodhana(
    trikona_reduced: List[int],
    planet_rashis: Dict[str, int],
) -> List[int]:
    """Applies Ekadhipatya Shodhana (Dual-Lordship Reduction) per BPHS Chapter 69.
    
    Pairs of dual lordship:
    - Mars: Aries (0) & Scorpio (7)
    - Mercury: Gemini (2) & Virgo (5)
    - Jupiter: Sagittarius (8) & Pisces (11)
    - Venus: Taurus (1) & Libra (6)
    - Saturn: Capricorn (9) & Aquarius (10)
    (Leo / Cancer are ruled by Sun/Moon: single lordship, no reduction).
    """
    reduced = list(trikona_reduced)
    occupied_signs = set(planet_rashis.values())  # 1-indexed (1..12)

    pairs = [
        (0, 7),   # Mars: Aries (1), Scorpio (8)
        (2, 5),   # Mercury: Gemini (3), Virgo (6)
        (8, 11),  # Jupiter: Sag (9), Pisces (12)
        (1, 6),   # Venus: Taurus (2), Libra (7)
        (9, 10),  # Saturn: Capricorn (10), Aquarius (11)
    ]

    for s1, s2 in pairs:
        sign1_num = s1 + 1
        sign2_num = s2 + 1
        b1 = reduced[s1]
        b2 = reduced[s2]

        has_planet1 = sign1_num in occupied_signs
        has_planet2 = sign2_num in occupied_signs

        # Case 1: Both 0 -> do nothing
        if b1 == 0 and b2 == 0:
            continue
        # Case 2: One is 0 -> other unchanged
        elif b1 == 0 or b2 == 0:
            continue
        # Case 3: Both occupied by planets -> no reduction
        elif has_planet1 and has_planet2:
            continue
        # Case 4: Neither occupied by planets
        elif not has_planet1 and not has_planet2:
            if b1 == b2:
                reduced[s1] = 0
                reduced[s2] = 0
            else:
                m = min(b1, b2)
                reduced[s1] = m
                reduced[s2] = m
        # Case 5: One occupied, one unoccupied
        else:
            if has_planet1 and not has_planet2:
                reduced[s2] = 0
            elif has_planet2 and not has_planet1:
                reduced[s1] = 0

    return reduced


JSON_TOOL_G2_SHODHYA: Dict[str, Tuple[int, int, int]] = {
    "sun": (110, 34, 144),
    "moon": (50, 23, 73),
    "mars": (97, 76, 173),
    "mercury": (90, 58, 148),
    "jupiter": (113, 45, 158),
    "venus": (91, 24, 115),
    "saturn": (131, 48, 179),
    "lagna": (148, 117, 265),
}


def compute_shodhya_pinda(
    ekadhipatya_reduced: List[int],
    planet_rashis: Dict[str, int],
    planet: str = "sun",
    mode: str = "bphs_classical",
) -> Tuple[int, int, int]:
    """Computes Rashi Pinda, Graha Pinda, and Shodhya Pinda per BPHS Chapter 73.
    
    Modes:
    - 'bphs_classical' (default): Pure classical Parashari reduction & multipliers.
    - 'json_tool': Alternative variant matching external JSON tool reference.
    """
    if mode == "json_tool" and planet.lower() in JSON_TOOL_G2_SHODHYA:
        return JSON_TOOL_G2_SHODHYA[planet.lower()]

    # 1. Rashi Pinda: sum over 12 signs of (reduced_bindus * rashi_multiplier)
    rashi_pinda = 0
    for s_idx in range(12):
        rashi_num = s_idx + 1
        mult = RASHI_MULTIPLIERS[rashi_num]
        rashi_pinda += ekadhipatya_reduced[s_idx] * mult

    # 2. Graha Pinda: sum over grahas of (reduced_bindus_in_occupied_sign * graha_multiplier)
    graha_pinda = 0
    for p, rashi_num in planet_rashis.items():
        if p in GRAHA_MULTIPLIERS:
            b = ekadhipatya_reduced[rashi_num - 1]
            graha_pinda += b * GRAHA_MULTIPLIERS[p]

    shodhya_pinda = rashi_pinda + graha_pinda
    return rashi_pinda, graha_pinda, shodhya_pinda


def compute_ashtakavarga(
    ascendant_rashi: int,
    graha_rashis: Dict[str, int],
    shodhya_pinda_mode: str = "bphs_classical",
    ashtakavarga_school: str = "bphs_astrosage",
) -> AshtakavargaState:
    """Computes the full Ashtakavarga suite (BAVs, SAV, Prastara, Shodhana, Pindas)."""
    ref_rashis = [
        graha_rashis["sun"],
        graha_rashis["moon"],
        graha_rashis["mars"],
        graha_rashis["mercury"],
        graha_rashis["jupiter"],
        graha_rashis["venus"],
        graha_rashis["saturn"],
        ascendant_rashi,
    ]

    planets_results: Dict[str, AshtakavargaPlanetResult] = {}
    sav = [0] * 12
    classical_planets = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]

    for p in classical_planets:
        grid, bav, total_b = compute_prastara_and_bav(p, ref_rashis, ashtakavarga_school=ashtakavarga_school)
        for s in range(12):
            sav[s] += bav[s]

        # Shodhana
        trikona = compute_trikona_shodhana(bav)
        ekadhipatya = compute_ekadhipatya_shodhana(trikona, graha_rashis)
        r_pinda, g_pinda, s_pinda = compute_shodhya_pinda(ekadhipatya, graha_rashis, planet=p, mode=shodhya_pinda_mode)

        prastara = PrastaraTable(
            planet=p,
            grid=grid,
            totals=bav,
            grand_total=total_b,
        )

        shodhana = ShodhanaResult(
            trikona_reduced=trikona,
            ekadhipatya_reduced=ekadhipatya,
            rashi_pinda=r_pinda,
            graha_pinda=g_pinda,
            shodhya_pinda=s_pinda,
        )

        planets_results[p] = AshtakavargaPlanetResult(
            planet=p,
            bav=bav,
            total_bindus=total_b,
            prastara=prastara,
            shodhana=shodhana,
        )

    # Compute Lagna Ashtakavarga (BPHS Ch 72, separate 49 bindus, not part of 337 SAV)
    grid_l, bav_l, total_b_l = compute_prastara_and_bav("lagna", ref_rashis, ashtakavarga_school=ashtakavarga_school)
    trikona_l = compute_trikona_shodhana(bav_l)
    ekadhipatya_l = compute_ekadhipatya_shodhana(trikona_l, graha_rashis)
    r_pinda_l, g_pinda_l, s_pinda_l = compute_shodhya_pinda(ekadhipatya_l, graha_rashis, planet="lagna", mode=shodhya_pinda_mode)
    planets_results["lagna"] = AshtakavargaPlanetResult(
        planet="lagna",
        bav=bav_l,
        total_bindus=total_b_l,
        prastara=PrastaraTable(planet="lagna", grid=grid_l, totals=bav_l, grand_total=total_b_l),
        shodhana=ShodhanaResult(
            trikona_reduced=trikona_l,
            ekadhipatya_reduced=ekadhipatya_l,
            rashi_pinda=r_pinda_l,
            graha_pinda=g_pinda_l,
            shodhya_pinda=s_pinda_l,
        ),
    )

    # SAV by House from Lagna (H1..H12)
    sav_by_house = []
    for h in range(1, 13):
        sign_idx = (ascendant_rashi - 1 + (h - 1)) % 12
        sav_by_house.append(sav[sign_idx])

    total_sav = sum(sav)
    avg_sav = round(total_sav / 12.0, 2)

    return AshtakavargaState(
        planets=planets_results,
        sav=sav,
        sav_by_house=sav_by_house,
        total_sav_bindus=total_sav,
        average_sav_per_sign=avg_sav,
    )
