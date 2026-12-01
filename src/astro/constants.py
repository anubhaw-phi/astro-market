"""Astrological and astronomical constants for Vedic Jyotish calculations."""

from typing import Final, List, Dict, Tuple

# Ephemeris / Ayanamsa
AYANAMSA_LAHIRI_ID: Final[str] = "lahiri_chitra_paksha"

# Normalized Graha Identifiers (Sun..Ketu, never prunable)
GRAHAS: Final[List[str]] = [
    "sun",
    "moon",
    "mars",
    "mercury",
    "jupiter",
    "venus",
    "saturn",
    "rahu",
    "ketu",
]

# Rashis: 1 to 12
RASHIS: Final[List[str]] = [
    "mesha",       # Aries (1)
    "vrishabha",   # Taurus (2)
    "mithuna",     # Gemini (3)
    "karka",       # Cancer (4)
    "simha",       # Leo (5)
    "kanya",       # Virgo (6)
    "tula",        # Libra (7)
    "vrishchika",  # Scorpio (8)
    "dhanu",       # Sagittarius (9)
    "makara",      # Capricorn (10)
    "kumbha",      # Aquarius (11)
    "meena",       # Pisces (12)
]

# Rashi Lords (1 to 12)
RASHI_LORDS: Final[Dict[int, str]] = {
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

# 27 Nakshatras (1 to 27)
NAKSHATRAS: Final[List[str]] = [
    "ashwini",          # 1
    "bharani",          # 2
    "krittika",         # 3
    "rohini",           # 4
    "mrigashira",       # 5
    "ardra",            # 6
    "punarvasu",        # 7
    "pushya",           # 8
    "ashlesha",         # 9
    "magha",            # 10
    "purva_phalguni",   # 11
    "uttara_phalguni",  # 12
    "hasta",            # 13
    "chitra",           # 14
    "swati",            # 15
    "vishakha",         # 16
    "anuradha",         # 17
    "jyeshtha",         # 18
    "mula",             # 19
    "purva_ashadha",    # 20
    "uttara_ashadha",   # 21
    "shravana",         # 22
    "dhanishta",        # 23
    "shatabhisha",      # 24
    "purva_bhadrapada", # 25
    "uttara_bhadrapada",# 26
    "revati",           # 27
]

# Nakshatra Vimshottari Lords (9 Lords cycle 3 times = 27 nakshatras)
VIMSHOTTARI_LORDS_ORDER: Final[List[str]] = [
    "ketu",
    "venus",
    "sun",
    "moon",
    "mars",
    "rahu",
    "jupiter",
    "saturn",
    "mercury",
]

VIMSHOTTARI_YEARS: Final[Dict[str, float]] = {
    "ketu": 7.0,
    "venus": 20.0,
    "sun": 6.0,
    "moon": 10.0,
    "mars": 7.0,
    "rahu": 18.0,
    "jupiter": 16.0,
    "saturn": 19.0,
    "mercury": 17.0,
}

VIMSHOTTARI_CYCLE_YEARS: Final[float] = 120.0

def get_nakshatra_lord(nakshatra_idx_1_based: int) -> str:
    """Returns the Vimshottari lord for a 1-based nakshatra index (1-27)."""
    return VIMSHOTTARI_LORDS_ORDER[(nakshatra_idx_1_based - 1) % 9]

# Angular Spans
NAKSHATRA_SPAN_DEG: Final[float] = 360.0 / 27.0     # 13.333333333333334 deg (13°20')
PADA_SPAN_DEG: Final[float] = NAKSHATRA_SPAN_DEG / 4.0  # 3.3333333333333335 deg (3°20')
RASHI_SPAN_DEG: Final[float] = 30.0
TITHI_SPAN_DEG: Final[float] = 12.0
KARANA_SPAN_DEG: Final[float] = 6.0

# 30 Tithis
TITHIS: Final[List[str]] = [
    # Shukla Paksha (1 to 15)
    "shukla_pratipat",
    "shukla_dvitiya",
    "shukla_tritiya",
    "shukla_chaturthi",
    "shukla_panchami",
    "shukla_shashthi",
    "shukla_saptami",
    "shukla_ashtami",
    "shukla_navami",
    "shukla_dashami",
    "shukla_ekadashi",
    "shukla_dvadashi",
    "shukla_trayodashi",
    "shukla_chaturdashi",
    "purnima",
    # Krishna Paksha (16 to 30)
    "krishna_pratipat",
    "krishna_dvitiya",
    "krishna_tritiya",
    "krishna_chaturthi",
    "krishna_panchami",
    "krishna_shashthi",
    "krishna_saptami",
    "krishna_ashtami",
    "krishna_navami",
    "krishna_dashami",
    "krishna_ekadashi",
    "krishna_dvadashi",
    "krishna_trayodashi",
    "krishna_chaturdashi",
    "amavasya",
]

# 27 Yogas
YOGAS: Final[List[str]] = [
    "vishkambha",
    "priti",
    "ayushman",
    "saubhagya",
    "shobhana",
    "atiganda",
    "sukarma",
    "dhriti",
    "shula",
    "ganda",
    "vriddhi",
    "dhruva",
    "vyaghata",
    "harshana",
    "vajra",
    "siddhi",
    "vyatipata",
    "variyan",
    "parigha",
    "shiva",
    "siddha",
    "sadhya",
    "shubha",
    "shukla",
    "brahma",
    "indra",
    "vaidhriti",
]

# Karanas: 60 half-tithis
# 1st half of Shukla Pratipat (half-tithi 1): Kimstughna (Fixed)
# Half-tithis 2 through 57 (56 half-tithis): 7 movable karanas repeating 8 times
#   (Bava, Balava, Kaulava, Taitila, Garija, Vanija, Vishti)
# Half-tithis 58, 59, 60 (Fixed):
#   58: Shakuni (2nd half of Krishna Chaturdashi)
#   59: Chatushpada (1st half of Amavasya)
#   60: Naga (2nd half of Amavasya)
MOVABLE_KARANAS: Final[List[str]] = [
    "bava",
    "balava",
    "kaulava",
    "taitila",
    "garija",
    "vanija",
    "vishti",  # Bhadra
]

FIXED_KARANAS: Final[List[str]] = [
    "kimstughna",
    "shakuni",
    "chatushpada",
    "naga",
]

def get_karana_name(half_tithi_1_to_60: int) -> Tuple[int, str]:
    """Returns (karana_index_1_to_60, karana_name).
    
    Classical 60-part mapping:
    - 1: kimstughna (fixed)
    - 2..57: 7 movable repeating 8 times
    - 58: shakuni (fixed)
    - 59: chatushpada (fixed)
    - 60: naga (fixed)
    """
    if half_tithi_1_to_60 == 1:
        return 1, "kimstughna"
    elif 2 <= half_tithi_1_to_60 <= 57:
        idx = (half_tithi_1_to_60 - 2) % 7
        return half_tithi_1_to_60, MOVABLE_KARANAS[idx]
    elif half_tithi_1_to_60 == 58:
        return 58, "shakuni"
    elif half_tithi_1_to_60 == 59:
        return 59, "chatushpada"
    elif half_tithi_1_to_60 == 60:
        return 60, "naga"
    else:
        raise ValueError(f"Invalid half-tithi index: {half_tithi_1_to_60}. Must be 1 to 60.")

# Classical Combustion Orbs in Degrees from Sun
COMBUSTION_ORBS: Final[Dict[str, float]] = {
    "mars": 17.0,
    "mercury_direct": 14.0,
    "mercury_retrograde": 12.0,
    "jupiter": 11.0,
    "venus_direct": 10.0,
    "venus_retrograde": 8.0,
    "saturn": 15.0,
    "moon": 12.0,  # Amavasya combustion orb
}

# 7 Varas (Civil weekday)
VARAS: Final[List[str]] = [
    "ravivara",    # Sunday (0)
    "somavara",    # Monday (1)
    "mangalavara", # Tuesday (2)
    "budhavara",   # Wednesday (3)
    "guruvara",    # Thursday (4)
    "shukravara",  # Friday (5)
    "shanivara",   # Saturday (6)
]
