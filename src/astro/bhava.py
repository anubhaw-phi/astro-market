"""Bhava (House) Table and Aspects Analysis.

Classical Source:
- Brihat Parashara Hora Shastra (BPHS): Chapters 11-13 (Bhavas) and Chapter 26 (Drishti)

Provides complete state for all 12 bhavas:
- Sign and lord
- Cusp degree
- Occupant planets
- Aspects received (Graha Drishti per classical rules)
- Naisargika Karaka (natural house significator)
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from src.astro.constants import RASHIS, RASHI_LORDS
from src.astro.time_utils import format_dms

# Naisargika Karakas for the 12 Bhavas (BPHS Ch. 11-13)
BHAVA_KARAKAS: Dict[int, List[str]] = {
    1: ["sun"],                             # Tanu (Body / Self)
    2: ["jupiter"],                         # Dhana (Wealth / Family)
    3: ["mars"],                            # Sahaja (Siblings / Courage)
    4: ["moon", "mercury"],                 # Bandhu (Mother / Conveyance / Mind)
    5: ["jupiter"],                         # Putra (Children / Intellect)
    6: ["mars", "saturn"],                  # Ari (Enemies / Disease / Debts)
    7: ["venus"],                           # Yuvati (Spouse / Partnership)
    8: ["saturn"],                          # Randhra (Longevity / Transformation)
    9: ["sun", "jupiter"],                  # Dharma (Guru / Fortune / Father)
    10: ["sun", "mercury", "jupiter", "saturn"], # Karma (Profession / Status)
    11: ["jupiter"],                        # Labha (Gains / Elder Siblings)
    12: ["saturn"],                         # Vyaya (Losses / Moksha)
}

# Special aspects cast by planets (house offset 1-indexed from occupant house)
# All planets aspect the 7th house
SPECIAL_ASPECTS: Dict[str, List[int]] = {
    "sun": [7],
    "moon": [7],
    "mars": [4, 7, 8],
    "mercury": [7],
    "jupiter": [5, 7, 9],
    "venus": [7],
    "saturn": [3, 7, 10],
    "rahu": [5, 7, 9],
    "ketu": [5, 7, 9],
}


class DetailedBhava(BaseModel):
    """Detailed state for a single house."""
    house: int
    rashi: int
    rashi_name: str
    cusp_degree: float
    cusp_dms: str
    lord: str
    occupants: List[str]
    aspects_received: List[str]
    karakas: List[str]


def compute_bhava_table(
    asc_rashi: int,
    asc_degree: float,
    graha_rashis: Dict[str, int],
) -> List[DetailedBhava]:
    """Computes the complete 1-12 whole sign bhava table with occupants and aspects received."""
    bhavas: List[DetailedBhava] = []

    for h in range(1, 13):
        # Whole sign: House 1 is asc_rashi, House 2 is next sign
        h_rashi = ((asc_rashi - 1 + (h - 1)) % 12) + 1
        rashi_name = RASHIS[h_rashi - 1]
        lord = RASHI_LORDS[h_rashi]

        # Occupants
        occupants = [p for p, r in graha_rashis.items() if r == h_rashi]

        # Aspects received by this house from all grahas
        aspects_received = []
        for p, p_rashi in graha_rashis.items():
            # House distance from planet to this bhava (1 to 12)
            dist_from_planet = ((h_rashi - p_rashi) % 12) + 1
            allowed_aspects = SPECIAL_ASPECTS.get(p.lower(), [7])
            if dist_from_planet in allowed_aspects:
                aspects_received.append(p)

        bhavas.append(
            DetailedBhava(
                house=h,
                rashi=h_rashi,
                rashi_name=rashi_name,
                cusp_degree=round(asc_degree, 6),
                cusp_dms=format_dms(asc_degree),
                lord=lord,
                occupants=sorted(occupants),
                aspects_received=sorted(aspects_received),
                karakas=BHAVA_KARAKAS.get(h, []),
            )
        )

    return bhavas
