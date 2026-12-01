"""Jaimini Chara Karakas, Sthira Karakas, and Naisargika Karakas.

Classical Sources:
- Jaimini Upadesha Sutras: Chapter 1, Pada 1, Sutras 11-24
- Brihat Parashara Hora Shastra (BPHS): Chapter 32

Settings:
- `karaka_scheme`: "7_karakas" (default, classical Parasara/Jaimini excluding Rahu)
  or "8_karakas" (includes Rahu with effective degree 30 - deg).

Tie-breaking Rule:
- Degrees in sign are compared with full floating precision (micro-degrees).
- If two planets have identical degrees in sign to within 1e-6 degrees,
  the tie is broken deterministically by canonical planet order:
  ['sun', 'moon', 'mars', 'mercury', 'jupiter', 'venus', 'saturn', 'rahu'].
"""

from typing import Dict, List, Optional, Tuple
from pydantic import BaseModel, Field

# 7-Karaka labels (unique 3-letter codes)
KARAKA_NAMES_7 = [
    ("AtK", "Atmakaraka", "Self / Soul"),
    ("AmK", "Amatyakaraka", "Career / Intellect / Minister"),
    ("BhK", "Bhratrikaraka", "Siblings / Courage / Father"),
    ("MaK", "Matrikaraka", "Mother / Home / Education"),
    ("PuK", "Putrakaraka", "Children / Creativity / Followers"),
    ("GnK", "Gnatikaraka", "Kinsmen / Rivals / Obstacles"),
    ("DaK", "Darakaraka", "Spouse / Partner"),
]

# 8-Karaka labels (unique 3-letter codes)
KARAKA_NAMES_8 = [
    ("AtK", "Atmakaraka", "Self / Soul"),
    ("AmK", "Amatyakaraka", "Career / Intellect / Minister"),
    ("BhK", "Bhratrikaraka", "Siblings / Courage"),
    ("MaK", "Matrikaraka", "Mother / Home / Education"),
    ("PiK", "Pitrikaraka", "Father / Ancestors"),
    ("PuK", "Putrakaraka", "Children / Creativity / Followers"),
    ("GnK", "Gnatikaraka", "Kinsmen / Rivals / Obstacles"),
    ("DaK", "Darakaraka", "Spouse / Partner"),
]

# Sthira (Fixed) Karakas (BPHS Ch. 32 v. 14-19)
STHIRA_KARAKAS = {
    "sun": "Father",
    "moon": "Mother",
    "mars": "Younger Siblings / Courage",
    "mercury": "Maternal Relations / Speech",
    "jupiter": "Children / Wealth / Knowledge",
    "venus": "Spouse / Sensual Pleasures",
    "saturn": "Longevity / Sorrow / Death",
}

# Naisargika (Natural) Karakas (BPHS Ch. 32 v. 20-24)
NAISARGIKA_KARAKAS = {
    "sun": "Soul / Self / Authority",
    "moon": "Mind / Emotions",
    "mars": "Prowess / Energy",
    "mercury": "Intellect / Speech / Logic",
    "jupiter": "Wisdom / Expansion / Dharma",
    "venus": "Desire / Beauty / Harmony",
    "saturn": "Grief / Discipline / Endurance",
    "rahu": "Illusion / Material Appetite",
    "ketu": "Moksha / Detachment",
}

CANONICAL_ORDER = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu"]


class KarakaAssignment(BaseModel):
    """Assignment of a Karaka to a planet."""
    symbol: str
    name: str
    signification: str
    planet: str
    degree_in_rashi: float
    deg_dms: str


class KarakasResult(BaseModel):
    """Complete Karakas state for both schemes."""
    active_scheme: str = Field("7_karakas", description="Active calculation scheme ('7_karakas' or '8_karakas')")
    assignments: List[KarakaAssignment]
    sthira_karakas: Dict[str, str] = Field(default_factory=dict)
    naisargika_karakas: Dict[str, str] = Field(default_factory=dict)
    tie_broken: bool = False
    tie_break_notes: Optional[str] = None


def compute_charakarakas(
    planet_degrees: Dict[str, Tuple[float, str]],  # planet -> (degree_in_rashi, deg_dms)
    karaka_scheme: str = "7_karakas",
) -> KarakasResult:
    """Computes Jaimini Chara Karakas with explicit tie-breaking and named scheme."""
    is_8 = (karaka_scheme.lower() == "8_karakas")
    labels = KARAKA_NAMES_8 if is_8 else KARAKA_NAMES_7

    planets_to_rank: List[Tuple[str, float, str]] = []
    for p in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
        if p in planet_degrees:
            deg, dms = planet_degrees[p]
            planets_to_rank.append((p, deg, dms))

    if is_8 and "rahu" in planet_degrees:
        rahu_deg, rahu_dms = planet_degrees["rahu"]
        # In 8-karaka scheme, Rahu is retrograde; classical degree = 30° - deg
        rahu_eff_deg = round((30.0 - (rahu_deg % 30.0)) % 30.0, 6)
        planets_to_rank.append(("rahu", rahu_eff_deg, f"{rahu_eff_deg:.4f}°"))

    # Explicit deterministic sorting: descending degree, then canonical order index
    tie_broken = False
    tie_notes = None

    def sort_key(item: Tuple[str, float, str]):
        p_name, deg_val, _ = item
        # Invert canonical index so lower index (higher priority) comes first in case of tie
        canon_priority = -CANONICAL_ORDER.index(p_name) if p_name in CANONICAL_ORDER else -99
        return (deg_val, canon_priority)

    planets_to_rank.sort(key=sort_key, reverse=True)

    # Check for exact ties
    for i in range(len(planets_to_rank) - 1):
        if abs(planets_to_rank[i][1] - planets_to_rank[i + 1][1]) < 1e-6:
            tie_broken = True
            tie_notes = f"Exact tie between {planets_to_rank[i][0]} and {planets_to_rank[i + 1][0]} broken by canonical planet priority."
            break

    assignments: List[KarakaAssignment] = []
    for i, (p, deg, dms) in enumerate(planets_to_rank[:len(labels)]):
        sym, name, sig = labels[i]
        assignments.append(
            KarakaAssignment(
                symbol=sym,
                name=name,
                signification=sig,
                planet=p,
                degree_in_rashi=deg,
                deg_dms=dms,
            )
        )

    return KarakasResult(
        active_scheme="8_karakas" if is_8 else "7_karakas",
        assignments=assignments,
        sthira_karakas=STHIRA_KARAKAS,
        naisargika_karakas=NAISARGIKA_KARAKAS,
        tie_broken=tie_broken,
        tie_break_notes=tie_notes,
    )
