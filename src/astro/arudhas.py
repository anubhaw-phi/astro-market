"""Classical Arudha Padas (A1 through A12, AL, UL) Engine.

Classical Sources:
- Brihat Parashara Hora Shastra (BPHS), Chapter 29 (Pada Adhyaya / Arudha Bhava)
- Jaimini Upadesha Sutras, 1.1.30–31
- Phaladeepika, Chapter 5
"""

from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from src.astro.constants import RASHIS

# Standard classical rulership for Arudha calculation
RASHI_LORDS_STANDARD = {
    1: "mars",     # Mesha
    2: "venus",    # Vrishabha
    3: "mercury",  # Mithuna
    4: "moon",     # Karka
    5: "sun",      # Simha
    6: "mercury",  # Kanya
    7: "venus",    # Tula
    8: "mars",     # Vrishchika
    9: "jupiter",  # Dhanu
    10: "saturn",  # Makara
    11: "saturn",  # Kumbha
    12: "jupiter", # Meena
}

ARUDHA_METADATA = {
    1:  ("AL", "Arudha Lagna (Pada Lagna)", "आरोह लग्न (पद लग्न)", "Self-image, reputation, status in society"),
    2:  ("A2", "Dhana Pada (Kosa Pada)", "धन पद", "Material wealth, liquid assets, financial reputation"),
    3:  ("A3", "Bhratru Pada (Vikrama Pada)", "भ्रातृ पद", "Siblings, courage, initiative, enterprise"),
    4:  ("A4", "Matru Pada (Sukha Pada)", "मातृ पद", "Mother, vehicles, property, general happiness"),
    5:  ("A5", "Mantra Pada (Putra Pada)", "मंत्र पद (पुत्र पद)", "Children, intellectual pursuits, investments"),
    6:  ("A6", "Roga Pada (Shatru Pada)", "रोग पद (शत्रु पद)", "Litigation, debts, adversaries, disease"),
    7:  ("A7", "Dara Pada (Kalatra Pada)", "दार पद (कलत्र पद)", "Spouse, partners, business relationships"),
    8:  ("A8", "Mrityu Pada (Randhra Pada)", "मृत्यु पद", "Longevity, inheritances, occult, chronic transformations"),
    9:  ("A9", "Bhagya Pada (Dharma Pada)", "भाग्य पद (धर्म पद)", "Fortune, father, higher dharma, prosperity"),
    10: ("A10", "Karma Pada (Rajya Pada)", "कर्म पद (राज्य पद)", "Profession, fame, career achievements, vocation"),
    11: ("A11", "Labha Pada", "लाभ पद", "Gains, professional network, source of recurring profits"),
    12: ("UL", "Upapada Lagna (Gauna Pada)", "उपपद लग्न (गौण पद)", "Marriage longevity, spouse's family, expenditures"),
}


class ArudhaItem(BaseModel):
    house_num: int
    symbol: str
    name: str
    name_hi: str
    signification: str
    bhava_rashi: int
    bhava_lord: str
    lord_rashi: int
    raw_projected_rashi: int
    exception_applied: Optional[str] = None
    rashi: int
    rashi_name: str
    rashi_name_hi: str
    house_from_lagna: int
    source_citation: str = "BPHS Ch. 29 v. 1–5; Jaimini Sutras 1.1.30–31"


class ArudhasResult(BaseModel):
    arudhas: Dict[int, ArudhaItem]
    arudha_lagna_rashi: int
    upapada_lagna_rashi: int


def compute_arudhas(
    ascendant_rashi: int,
    graha_rashis: Dict[str, int],
) -> ArudhasResult:
    """Computes all 12 Arudha Padas applying classical BPHS exceptions."""
    arudhas: Dict[int, ArudhaItem] = {}

    for h in range(1, 13):
        symbol, name, name_hi, sig = ARUDHA_METADATA[h]
        bhava_r = ((ascendant_rashi - 1 + (h - 1)) % 12) + 1
        lord = RASHI_LORDS_STANDARD[bhava_r]
        lord_r = graha_rashis[lord]

        # Distance from bhava to lord (inclusive, 1..12)
        dist = ((lord_r - bhava_r) % 12) + 1
        raw_proj = ((lord_r - 1 + (dist - 1)) % 12) + 1

        # Check classical exceptions (BPHS Ch. 29 v. 4-5):
        # "If the Pada falls in the 1st or the 7th from the house itself,
        # the 10th from the house (or 10th from 7th = 4th) becomes the Pada."
        exception_text = None
        final_rashi = raw_proj

        if raw_proj == bhava_r:
            # Falls in the house itself -> Shift to 10th from the house
            final_rashi = ((bhava_r - 1 + 9) % 12) + 1
            exception_text = "Raw Pada in 1st from Bhava -> Shifted to 10th from Bhava (BPHS 29.4)"
        elif raw_proj == (((bhava_r - 1 + 6) % 12) + 1):
            # Falls in the 7th from the house -> Shift to 10th from 7th = 4th from house
            final_rashi = ((bhava_r - 1 + 3) % 12) + 1
            exception_text = "Raw Pada in 7th from Bhava -> Shifted to 4th from Bhava (BPHS 29.5)"

        h_from_lagna = ((final_rashi - ascendant_rashi) % 12) + 1

        arudhas[h] = ArudhaItem(
            house_num=h,
            symbol=symbol,
            name=name,
            name_hi=name_hi,
            signification=sig,
            bhava_rashi=bhava_r,
            bhava_lord=lord,
            lord_rashi=lord_r,
            raw_projected_rashi=raw_proj,
            exception_applied=exception_text,
            rashi=final_rashi,
            rashi_name=RASHIS[final_rashi - 1].capitalize(),
            rashi_name_hi=name_hi,
            house_from_lagna=h_from_lagna,
        )

    return ArudhasResult(
        arudhas=arudhas,
        arudha_lagna_rashi=arudhas[1].rashi,
        upapada_lagna_rashi=arudhas[12].rashi,
    )

