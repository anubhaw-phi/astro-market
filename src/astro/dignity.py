"""Planetary Dignity, Natural, Temporal, and Five-Fold Friendship (Maitri).

Classical Source:
- Brihat Parashara Hora Shastra (BPHS): Chapter 3, Verses 55-61
- Phaladeepika: Chapter 2, Verses 21-23

Dignity hierarchy:
1. Exalted (Uchcha)
2. Moolatrikona
3. Own Sign (Swakshetra)
4. Great Friend's Sign (Adhi Mitra)
5. Friend's Sign (Mitra)
6. Neutral Sign (Sama)
7. Enemy's Sign (Shatru)
8. Bitter Enemy's Sign (Adhi Shatru)
9. Debilitated (Neecha)
"""

from typing import Dict, List, Tuple, Optional
from pydantic import BaseModel, Field

from src.astro.constants import RASHIS, RASHI_LORDS

# Natural Friendship Matrix (BPHS Ch. 3 v. 55-57)
NATURAL_FRIENDSHIP: Dict[str, Dict[str, List[str]]] = {
    "sun": {
        "friends": ["moon", "mars", "jupiter"],
        "neutral": ["mercury"],
        "enemies": ["venus", "saturn"],
    },
    "moon": {
        "friends": ["sun", "mercury"],
        "neutral": ["mars", "jupiter", "venus", "saturn"],
        "enemies": [],
    },
    "mars": {
        "friends": ["sun", "moon", "jupiter"],
        "neutral": ["venus", "saturn"],
        "enemies": ["mercury"],
    },
    "mercury": {
        "friends": ["sun", "venus"],
        "neutral": ["mars", "jupiter", "saturn"],
        "enemies": ["moon"],
    },
    "jupiter": {
        "friends": ["sun", "moon", "mars"],
        "neutral": ["saturn"],
        "enemies": ["mercury", "venus"],
    },
    "venus": {
        "friends": ["mercury", "saturn"],
        "neutral": ["mars", "jupiter"],
        "enemies": ["sun", "moon"],
    },
    "saturn": {
        "friends": ["mercury", "venus"],
        "neutral": ["jupiter"],
        "enemies": ["sun", "moon", "mars"],
    },
    "rahu": {
        "friends": ["mercury", "venus", "saturn"],
        "neutral": ["jupiter"],
        "enemies": ["sun", "moon", "mars"],
    },
    "ketu": {
        "friends": ["mars", "venus", "saturn"],
        "neutral": ["jupiter", "mercury"],
        "enemies": ["sun", "moon"],
    },
}

# Exaltation & Debilitation definitions: (exalt_rashi, deep_degree, debil_rashi)
EXALTATION_DEBILITATION: Dict[str, Tuple[int, float, int]] = {
    "sun": (1, 10.0, 7),       # Aries 10° / Libra
    "moon": (2, 3.0, 8),       # Taurus 3° / Scorpio
    "mars": (10, 28.0, 4),     # Capricorn 28° / Cancer
    "mercury": (6, 15.0, 12),  # Virgo 15° / Pisces
    "jupiter": (4, 5.0, 10),   # Cancer 5° / Capricorn
    "venus": (12, 27.0, 6),    # Pisces 27° / Virgo
    "saturn": (7, 20.0, 1),    # Libra 20° / Aries
    "rahu": (2, 20.0, 8),      # Taurus / Scorpio (classical variant)
    "ketu": (8, 20.0, 2),      # Scorpio / Taurus
}

# Moolatrikona ranges: (rashi, start_deg, end_deg)
MOOLATRIKONA: Dict[str, Tuple[int, float, float]] = {
    "sun": (5, 0.0, 20.0),       # Leo 0-20°
    "moon": (2, 3.0, 30.0),      # Taurus 3-30°
    "mars": (1, 0.0, 12.0),      # Aries 0-12°
    "mercury": (6, 15.0, 20.0),  # Virgo 15-20°
    "jupiter": (9, 0.0, 10.0),   # Sagittarius 0-10°
    "venus": (7, 0.0, 15.0),     # Libra 0-15°
    "saturn": (11, 0.0, 20.0),   # Aquarius 0-20°
}


class GrahaDignity(BaseModel):
    """Planetary dignity assessment."""
    planet: str
    rashi: int
    rashi_lord: str
    natural_relationship: str     # "friend", "neutral", "enemy", "own"
    temporal_relationship: str    # "friend", "enemy", "self"
    panchadha_relationship: str   # "adhi_mitra", "mitra", "sama", "shatru", "adhi_shatru", "own"
    dignity: str                  # "exalted", "moolatrikona", "own_sign", "adhi_mitra", "mitra", "sama", "shatru", "adhi_shatru", "debilitated"
    dignity_score: int            # Numeric score: Exalted=4, Moolatrikona=3, Own=2, AdhiMitra=1, Mitra=0, Sama=-1, Shatru=-2, AdhiShatru=-3, Debil=-4


def get_natural_relationship(planet: str, other: str) -> str:
    """Returns natural relationship of planet towards other: friend, neutral, enemy."""
    if planet == other:
        return "own"
    p_data = NATURAL_FRIENDSHIP.get(planet.lower(), {})
    if other.lower() in p_data.get("friends", []):
        return "friend"
    if other.lower() in p_data.get("enemies", []):
        return "enemy"
    return "neutral"


def get_temporal_relationship(p_rashi: int, other_rashi: int) -> str:
    """Computes Tatkalika Maitri (BPHS Ch. 3 v. 58-59).

    Planets in signs 2, 3, 4, 10, 11, 12 from planet are temporary friends (+1).
    Planets in signs 1, 5, 6, 7, 8, 9 from planet are temporary enemies (-1).
    """
    if p_rashi == other_rashi:
        return "enemy"  # Co-present in same sign is enemy per verse 59
    dist = ((other_rashi - p_rashi) % 12) + 1
    if dist in (2, 3, 4, 10, 11, 12):
        return "friend"
    return "enemy"


def get_panchadha_relationship(nat_rel: str, temp_rel: str) -> str:
    """Combines Natural and Temporal friendships into 5-fold relationship (BPHS Ch. 3 v. 60-61)."""
    if nat_rel == "own":
        return "own"
    nat_val = 1 if nat_rel == "friend" else (-1 if nat_rel == "enemy" else 0)
    temp_val = 1 if temp_rel == "friend" else -1
    combined = nat_val + temp_val
    matrix = {
        2: "adhi_mitra",
        1: "mitra",
        0: "sama",
        -1: "shatru",
        -2: "adhi_shatru",
    }
    return matrix.get(combined, "sama")


def calculate_planet_dignity(
    planet: str,
    rashi: int,
    degree: float,
    graha_rashis: Dict[str, int],
    rahu_ketu_exaltation: str = "none",
) -> GrahaDignity:
    """Calculates complete classical dignity of a planet in its current sign."""
    p = planet.lower()
    sign_lord = RASHI_LORDS[rashi]

    # Check Exaltation / Debilitation
    is_exalted = False
    is_debilitated = False

    if p in ("rahu", "ketu"):
        if rahu_ketu_exaltation == "taurus_scorpio":
            ex_r = 2 if p == "rahu" else 8
            deb_r = 8 if p == "rahu" else 2
            is_exalted = (rashi == ex_r)
            is_debilitated = (rashi == deb_r)
        elif rahu_ketu_exaltation == "gemini_sagittarius":
            ex_r = 3 if p == "rahu" else 9
            deb_r = 9 if p == "rahu" else 3
            is_exalted = (rashi == ex_r)
            is_debilitated = (rashi == deb_r)
        # default "none": no exaltation/debilitation for nodes
    elif p in EXALTATION_DEBILITATION:
        ex_r, _, deb_r = EXALTATION_DEBILITATION[p]
        is_exalted = (rashi == ex_r)
        is_debilitated = (rashi == deb_r)

    if is_exalted:
        return GrahaDignity(
            planet=planet,
            rashi=rashi,
            rashi_lord=sign_lord,
            natural_relationship="own" if sign_lord == p else get_natural_relationship(p, sign_lord),
            temporal_relationship="self" if sign_lord == p else get_temporal_relationship(rashi, graha_rashis.get(sign_lord, rashi)),
            panchadha_relationship="own" if sign_lord == p else "adhi_mitra",
            dignity="exalted",
            dignity_score=4,
        )
    if is_debilitated:
        return GrahaDignity(
            planet=planet,
            rashi=rashi,
            rashi_lord=sign_lord,
            natural_relationship=get_natural_relationship(p, sign_lord),
            temporal_relationship=get_temporal_relationship(rashi, graha_rashis.get(sign_lord, rashi)),
            panchadha_relationship="adhi_shatru",
            dignity="debilitated",
            dignity_score=-4,
        )

    # Check Moolatrikona
    if p in MOOLATRIKONA:
        mt_rashi, mt_start, mt_end = MOOLATRIKONA[p]
        if rashi == mt_rashi and mt_start <= degree < mt_end:
            return GrahaDignity(
                planet=planet,
                rashi=rashi,
                rashi_lord=sign_lord,
                natural_relationship="own",
                temporal_relationship="self",
                panchadha_relationship="own",
                dignity="moolatrikona",
                dignity_score=3,
            )

    # Check Own Sign
    if sign_lord == p:
        return GrahaDignity(
            planet=planet,
            rashi=rashi,
            rashi_lord=sign_lord,
            natural_relationship="own",
            temporal_relationship="self",
            panchadha_relationship="own",
            dignity="own_sign",
            dignity_score=2,
        )

    # Relationship with sign lord
    lord_rashi = graha_rashis.get(sign_lord, rashi)
    nat_rel = get_natural_relationship(p, sign_lord)
    temp_rel = get_temporal_relationship(rashi, lord_rashi)
    panchadha = get_panchadha_relationship(nat_rel, temp_rel)

    score_map = {
        "adhi_mitra": 1,
        "mitra": 0,
        "sama": -1,
        "shatru": -2,
        "adhi_shatru": -3,
    }

    return GrahaDignity(
        planet=planet,
        rashi=rashi,
        rashi_lord=sign_lord,
        natural_relationship=nat_rel,
        temporal_relationship=temp_rel,
        panchadha_relationship=panchadha,
        dignity=panchadha,
        dignity_score=score_map.get(panchadha, -1),
    )
