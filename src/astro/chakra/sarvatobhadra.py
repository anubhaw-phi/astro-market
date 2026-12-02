"""Sarvatobhadra Chakra Calculation Engine.

Classical Sources:
- Narapati Jayacharya Swarodaya (Swarodaya Prakarana, Verses 1-55)
- Mansagari (Adhyaya 5, Sarvatobhadra Chakra Adhyaya)

81-Cell (9x9) concentric grid mapping 28 Nakshatras (including Abhijit),
16 Sanskrit vowels, consonants (nama-aksharas), 12 rashis, 5 tithi categories,
and 7 weekdays with ray-piercing (vedha) logic.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
import zoneinfo

from src.core.ephemeris import calculate_planet_positions, calculate_lagna
from src.core.types import Planet


NAKSHATRAS_28 = [
    {"id": 1, "name": "Ashwini", "name_hi": "अश्विनी", "abbr": "Asw"},
    {"id": 2, "name": "Bharani", "name_hi": "भरणी", "abbr": "Bha"},
    {"id": 3, "name": "Krittika", "name_hi": "कृत्तिका", "abbr": "Kri"},
    {"id": 4, "name": "Rohini", "name_hi": "रोहिणी", "abbr": "Roh"},
    {"id": 5, "name": "Mrigashira", "name_hi": "मृगशिरा", "abbr": "Mrig"},
    {"id": 6, "name": "Ardra", "name_hi": "आर्द्रा", "abbr": "Ardr"},
    {"id": 7, "name": "Punarvasu", "name_hi": "पुनर्वसु", "abbr": "Puna"},
    {"id": 8, "name": "Pushya", "name_hi": "पुष्य", "abbr": "Push"},
    {"id": 9, "name": "Ashlesha", "name_hi": "आश्लेषा", "abbr": "Asre"},
    {"id": 10, "name": "Magha", "name_hi": "मघा", "abbr": "Magh"},
    {"id": 11, "name": "Purva Phalguni", "name_hi": "पूर्वाफाल्गुनी", "abbr": "PPha"},
    {"id": 12, "name": "Uttara Phalguni", "name_hi": "उत्तराफाल्गुनी", "abbr": "UPha"},
    {"id": 13, "name": "Hasta", "name_hi": "हस्त", "abbr": "Hast"},
    {"id": 14, "name": "Chitra", "name_hi": "चित्रा", "abbr": "Chit"},
    {"id": 15, "name": "Swati", "name_hi": "स्वाति", "abbr": "Swat"},
    {"id": 16, "name": "Vishakha", "name_hi": "विशाखा", "abbr": "Visa"},
    {"id": 17, "name": "Anuradha", "name_hi": "अनुराधा", "abbr": "Anu"},
    {"id": 18, "name": "Jyeshtha", "name_hi": "ज्येष्ठा", "abbr": "Jye"},
    {"id": 19, "name": "Moola", "name_hi": "मूल", "abbr": "Mool"},
    {"id": 20, "name": "Purva Ashadha", "name_hi": "पूर्वाषाढ़ा", "abbr": "PSha"},
    {"id": 21, "name": "Uttara Ashadha", "name_hi": "उत्तराषाढ़ा", "abbr": "USha"},
    {"id": 22, "name": "Shravana", "name_hi": "श्रवण", "abbr": "Srav"},
    {"id": 23, "name": "Dhanishta", "name_hi": "धनिष्ठा", "abbr": "Dhan"},
    {"id": 24, "name": "Shatabhisha", "name_hi": "शतभिषा", "abbr": "Sat"},
    {"id": 25, "name": "Purva Bhadrapada", "name_hi": "पूर्वाभाद्रपद", "abbr": "PBha"},
    {"id": 26, "name": "Uttara Bhadrapada", "name_hi": "उत्तराभाद्रपद", "abbr": "UBha"},
    {"id": 27, "name": "Revati", "name_hi": "रेवती", "abbr": "Rev"},
    {"id": 28, "name": "Abhijit", "name_hi": "अभिजित", "abbr": "Abhi"},
]

NAKSHATRA_BY_ID = {n["id"]: n for n in NAKSHATRAS_28}


SARVATOBHADRA_GRID_TEMPLATE = [
    [
        {"type": "vowel", "code": "ii", "label": "ई", "label_en": "ii"},
        {"type": "nakshatra", "code": 23, "label": "धनिष्ठा", "label_en": "Dhanishta"},
        {"type": "nakshatra", "code": 24, "label": "शतभिषा", "label_en": "Shatabhisha"},
        {"type": "nakshatra", "code": 25, "label": "पूर्वाभाद्र.", "label_en": "P.Bhadra"},
        {"type": "nakshatra", "code": 26, "label": "उत्तराभाद्र.", "label_en": "U.Bhadra"},
        {"type": "nakshatra", "code": 27, "label": "रेवती", "label_en": "Revati"},
        {"type": "nakshatra", "code": 1, "label": "अश्विनी", "label_en": "Ashwini"},
        {"type": "nakshatra", "code": 2, "label": "भरणी", "label_en": "Bharani"},
        {"type": "vowel", "code": "a", "label": "अ", "label_en": "a"},
    ],
    [
        {"type": "nakshatra", "code": 22, "label": "श्रवण", "label_en": "Shravana"},
        {"type": "vowel", "code": "rii", "label": "ॠ", "label_en": "rii"},
        {"type": "consonant", "code": "g", "label": "ग", "label_en": "g"},
        {"type": "consonant", "code": "s", "label": "स", "label_en": "s"},
        {"type": "consonant", "code": "d", "label": "द", "label_en": "d"},
        {"type": "consonant", "code": "ch", "label": "च", "label_en": "ch"},
        {"type": "consonant", "code": "l", "label": "ल", "label_en": "l"},
        {"type": "vowel", "code": "u", "label": "उ", "label_en": "u"},
        {"type": "nakshatra", "code": 3, "label": "कृत्तिका", "label_en": "Krittika"},
    ],
    [
        {"type": "nakshatra", "code": 28, "label": "अभिजित", "label_en": "Abhijit"},
        {"type": "consonant", "code": "kh", "label": "ख", "label_en": "kh"},
        {"type": "vowel", "code": "ai", "label": "ऐ", "label_en": "ai"},
        {"type": "rashi", "code": 11, "label": "कुम्भ (11)", "label_en": "Aquarius"},
        {"type": "rashi", "code": 12, "label": "मीन (12)", "label_en": "Pisces"},
        {"type": "rashi", "code": 1, "label": "मेष (1)", "label_en": "Aries"},
        {"type": "vowel", "code": "lu", "label": "ऌ", "label_en": "lu"},
        {"type": "consonant", "code": "a_cons", "label": "अ", "label_en": "a"},
        {"type": "nakshatra", "code": 4, "label": "रोहिणी", "label_en": "Rohini"},
    ],
    [
        {"type": "nakshatra", "code": 21, "label": "उत्तराषाढ़ा", "label_en": "U.Ashadha"},
        {"type": "consonant", "code": "j", "label": "ज", "label_en": "j"},
        {"type": "rashi", "code": 10, "label": "मकर (10)", "label_en": "Capricorn"},
        {"type": "vowel", "code": "ah", "label": "अः", "label_en": "ah"},
        {"type": "tithi_vara", "code": "rikta", "label": "रिक्ता (4,9,14)\nशुक्र", "label_en": "Rikta (Fri)"},
        {"type": "vowel", "code": "o", "label": "ओ", "label_en": "o"},
        {"type": "rashi", "code": 2, "label": "वृषभ (2)", "label_en": "Taurus"},
        {"type": "consonant", "code": "v", "label": "व", "label_en": "v"},
        {"type": "nakshatra", "code": 5, "label": "मृगशिरा", "label_en": "Mrigashira"},
    ],
    [
        {"type": "nakshatra", "code": 20, "label": "पूर्वाषाढ़ा", "label_en": "P.Ashadha"},
        {"type": "consonant", "code": "bh", "label": "भ", "label_en": "bh"},
        {"type": "rashi", "code": 9, "label": "धनु (9)", "label_en": "Sagittarius"},
        {"type": "tithi_vara", "code": "jaya", "label": "जया (3,8,13)\nगुरु", "label_en": "Jaya (Thu)"},
        {"type": "tithi_vara", "code": "poorna", "label": "पूर्णा (5,10,15)\nशनि", "label_en": "Poorna (Sat)"},
        {"type": "tithi_vara", "code": "nanda", "label": "नन्दा (1,6,11)\nरवि, भौम", "label_en": "Nanda (Sun/Tue)"},
        {"type": "rashi", "code": 3, "label": "मिथुन (3)", "label_en": "Gemini"},
        {"type": "consonant", "code": "k", "label": "क", "label_en": "k"},
        {"type": "nakshatra", "code": 6, "label": "आर्द्रा", "label_en": "Ardra"},
    ],
    [
        {"type": "nakshatra", "code": 19, "label": "मूल", "label_en": "Moola"},
        {"type": "consonant", "code": "y", "label": "य", "label_en": "y"},
        {"type": "rashi", "code": 8, "label": "वृश्चिक (8)", "label_en": "Scorpio"},
        {"type": "vowel", "code": "am", "label": "अं", "label_en": "am"},
        {"type": "tithi_vara", "code": "bhadra", "label": "भद्रा (2,7,12)\nचन्द्र, बुध", "label_en": "Bhadra (Mon/Wed)"},
        {"type": "vowel", "code": "au", "label": "औ", "label_en": "au"},
        {"type": "rashi", "code": 4, "label": "कर्क (4)", "label_en": "Cancer"},
        {"type": "consonant", "code": "h", "label": "ह", "label_en": "h"},
        {"type": "nakshatra", "code": 7, "label": "पुनर्वसु", "label_en": "Punarvasu"},
    ],
    [
        {"type": "nakshatra", "code": 18, "label": "ज्येष्ठा", "label_en": "Jyeshtha"},
        {"type": "consonant", "code": "n", "label": "न", "label_en": "n"},
        {"type": "vowel", "code": "e", "label": "ए", "label_en": "e"},
        {"type": "rashi", "code": 7, "label": "तुला (7)", "label_en": "Libra"},
        {"type": "rashi", "code": 6, "label": "कन्या (6)", "label_en": "Virgo"},
        {"type": "rashi", "code": 5, "label": "सिंह (5)", "label_en": "Leo"},
        {"type": "vowel", "code": "luu", "label": "ॡ", "label_en": "luu"},
        {"type": "consonant", "code": "d_cons", "label": "ड", "label_en": "d"},
        {"type": "nakshatra", "code": 8, "label": "पुष्य", "label_en": "Pushya"},
    ],
    [
        {"type": "nakshatra", "code": 17, "label": "अनुराधा", "label_en": "Anuradha"},
        {"type": "vowel", "code": "ri", "label": "ऋ", "label_en": "ri"},
        {"type": "consonant", "code": "t", "label": "त", "label_en": "t"},
        {"type": "consonant", "code": "r", "label": "र", "label_en": "r"},
        {"type": "consonant", "code": "p", "label": "प", "label_en": "p"},
        {"type": "consonant", "code": "t_tilde", "label": "ट", "label_en": "t~"},
        {"type": "consonant", "code": "m", "label": "म", "label_en": "m"},
        {"type": "vowel", "code": "uu", "label": "ऊ", "label_en": "uu"},
        {"type": "nakshatra", "code": 9, "label": "आश्लेषा", "label_en": "Ashlesha"},
    ],
    [
        {"type": "vowel", "code": "i", "label": "इ", "label_en": "i"},
        {"type": "nakshatra", "code": 16, "label": "विशाखा", "label_en": "Vishakha"},
        {"type": "nakshatra", "code": 15, "label": "स्वाति", "label_en": "Swati"},
        {"type": "nakshatra", "code": 14, "label": "चित्रा", "label_en": "Chitra"},
        {"type": "nakshatra", "code": 13, "label": "हस्त", "label_en": "Hasta"},
        {"type": "nakshatra", "code": 12, "label": "उत्तराफाल्गुनी", "label_en": "U.Phalguni"},
        {"type": "nakshatra", "code": 11, "label": "पूर्वाफाल्गुनी", "label_en": "P.Phalguni"},
        {"type": "nakshatra", "code": 10, "label": "मघा", "label_en": "Magha"},
        {"type": "vowel", "code": "aa", "label": "आ", "label_en": "aa"},
    ],
]


def get_cell_coordinates_map() -> Dict[str, Tuple[int, int]]:
    """Maps every nakshatra id (e.g. 'nak_3'), rashi ('rashi_1'), vowel, consonant to (r, c)."""
    coords = {}
    for r in range(9):
        for c in range(9):
            cell = SARVATOBHADRA_GRID_TEMPLATE[r][c]
            ctype = cell["type"]
            code = cell["code"]
            if ctype == "nakshatra":
                coords[f"nak_{code}"] = (r, c)
            elif ctype == "rashi":
                coords[f"rashi_{code}"] = (r, c)
            elif ctype in ("vowel", "consonant"):
                coords[f"letter_{code}"] = (r, c)
            elif ctype == "tithi_vara":
                coords[f"tv_{code}"] = (r, c)
    return coords


CELL_COORDS = get_cell_coordinates_map()


def longitude_to_28_nakshatra(
    longitude: float,
    calculation_mode: str = "classical_unequal",
) -> Tuple[int, str, float]:
    """
    Computes the 28-nakshatra index (1..28 including Abhijit).
    
    Under 'classical_unequal':
    - Nakshatras 1..20: standard 13°20' (0° to 266°40')
    - 21 Uttara Ashadha (USha): 266°40' to 276°40' (10°00', 3 padas)
    - 28 Abhijit: 276°40' to 280°53'20" (4°13'20")
    - 22 Shravana: 280°53'20" to 293°20' (12°26'40")
    - 23..27: standard 13°20' (293°20' to 360°00')
    """
    lon = longitude % 360.0
    usha_start = 266.0 + 40.0 / 60.0        # 266.666667
    abhijit_start = 276.0 + 40.0 / 60.0     # 276.666667
    shravana_start = 280.0 + 53.0 / 60.0 + 20.0 / 3600.0 # 280.888889
    dhanishta_start = 293.0 + 20.0 / 60.0   # 293.333333
    span_standard = 40.0 / 3.0              # 13.333333

    if calculation_mode == "equal_28":
        span_28 = 360.0 / 28.0              # 12.857142857
        idx = int(lon // span_28) + 1
        rem = lon % span_28
        # Map 1..28 in classical order where 22=Srav, 28=Abhi
        return idx, NAKSHATRA_BY_ID[idx]["name"], rem

    # Classical unequal
    if lon < usha_start:
        idx = int(lon // span_standard) + 1
        rem = lon % span_standard
    elif lon < abhijit_start:
        idx = 21  # Uttara Ashadha
        rem = lon - usha_start
    elif lon < shravana_start:
        idx = 28  # Abhijit
        rem = lon - abhijit_start
    elif lon < dhanishta_start:
        idx = 22  # Shravana
        rem = lon - shravana_start
    else:
        offset = int((lon - dhanishta_start) // span_standard)
        idx = 23 + offset
        rem = (lon - dhanishta_start) % span_standard

    return idx, NAKSHATRA_BY_ID[idx]["name"], rem


def compute_vedha_rays(
    start_r: int,
    start_c: int,
    ray_system: str = "classical_three_ray",
) -> List[Dict[str, Any]]:
    """
    Computes all cells pierced (vedha) by a planet at (start_r, start_c).
    Returns list of dicts with:
      {'target_r': r, 'target_c': c, 'ray_type': 'sammukha'|'vama'|'dakshina'|'kona', 'cell': cell_dict}
    """
    rays = []
    
    # 1. Straight (Sammukha) Vedha: horizontal and vertical across the entire grid
    # If on top or bottom border (row 0 or 8): vertical ray across the column
    # If on left or right border (col 0 or 8): horizontal ray across the row
    if start_r in (0, 8):
        # Vertical ray across column
        step_r = 1 if start_r == 0 else -1
        r = start_r + step_r
        while 0 <= r <= 8:
            rays.append({
                "target_r": r,
                "target_c": start_c,
                "ray_type": "sammukha",
                "cell": SARVATOBHADRA_GRID_TEMPLATE[r][start_c],
            })
            r += step_r

    if start_c in (0, 8):
        # Horizontal ray across row
        step_c = 1 if start_c == 0 else -1
        c = start_c + step_c
        while 0 <= c <= 8:
            rays.append({
                "target_r": start_r,
                "target_c": c,
                "ray_type": "sammukha",
                "cell": SARVATOBHADRA_GRID_TEMPLATE[start_r][c],
            })
            c += step_c

    # 2. Diagonal rays (Left / Vama and Right / Dakshina)
    # Direction conventions from classical Mansagari:
    # A planet looks inwards into the chakra:
    # If on top row (Row 0): looking downwards (increasing r):
    # - Left (Vama) is down-left (+r, -c)
    # - Right (Dakshina) is down-right (+r, +c)
    # If on right col (Col 8): looking leftwards (decreasing c):
    # - Left (Vama) is down-left (+r, -c)
    # - Right (Dakshina) is up-left (-r, -c)
    # If on bottom row (Row 8): looking upwards (decreasing r):
    # - Left (Vama) is up-right (-r, +c)
    # - Right (Dakshina) is up-left (-r, -c)
    # If on left col (Col 0): looking rightwards (increasing c):
    # - Left (Vama) is up-right (-r, +c)
    # - Right (Dakshina) is down-right (+r, +c)

    # Let's emit both diagonal ray paths systematically
    diagonals = []
    if start_r == 0:
        diagonals = [("vama", 1, -1), ("dakshina", 1, 1)]
    elif start_r == 8:
        diagonals = [("vama", -1, 1), ("dakshina", -1, -1)]
    elif start_c == 8:
        diagonals = [("vama", 1, -1), ("dakshina", -1, -1)]
    elif start_c == 0:
        diagonals = [("vama", -1, 1), ("dakshina", 1, 1)]
    else:
        # Internal cell: all 4 diagonal quadrants
        diagonals = [
            ("diagonal_dr", 1, 1),
            ("diagonal_dl", 1, -1),
            ("diagonal_ur", -1, 1),
            ("diagonal_ul", -1, -1),
        ]

    for ray_name, dr, dc in diagonals:
        r, c = start_r + dr, start_c + dc
        while 0 <= r <= 8 and 0 <= c <= 8:
            rays.append({
                "target_r": r,
                "target_c": c,
                "ray_type": ray_name,
                "cell": SARVATOBHADRA_GRID_TEMPLATE[r][c],
            })
            r += dr
            c += dc

    return rays


# Classical First Syllable (Nama-Akshara) to Nakshatra & Pada Mapping Table
NAMA_AKSHARA_MAP: List[Dict[str, Any]] = [
    {"syllables": ["chu", "che", "cho", "la", "चु", "चे", "चो", "ला"], "nakshatra_id": 1, "nakshatra": "Ashwini", "letter": "ch"},
    {"syllables": ["li", "lu", "le", "lo", "ली", "लू", "ले", "लो"], "nakshatra_id": 2, "nakshatra": "Bharani", "letter": "l"},
    {"syllables": ["a", "ee", "u", "ea", "अ", "ई", "उ", "ए"], "nakshatra_id": 3, "nakshatra": "Krittika", "letter": "a"},
    {"syllables": ["o", "va", "vi", "vu", "ओ", "वा", "वी", "वू"], "nakshatra_id": 4, "nakshatra": "Rohini", "letter": "v"},
    {"syllables": ["ve", "vo", "ka", "kee", "वे", "वो", "का", "की"], "nakshatra_id": 5, "nakshatra": "Mrigashira", "letter": "k"},
    {"syllables": ["ku", "gha", "ng", "chha", "कु", "घ", "ङ", "छ"], "nakshatra_id": 6, "nakshatra": "Ardra", "letter": "k"},
    {"syllables": ["ke", "ko", "ha", "hi", "के", "को", "हा", "ही"], "nakshatra_id": 7, "nakshatra": "Punarvasu", "letter": "h"},
    {"syllables": ["hu", "he", "ho", "da", "हू", "हे", "हो", "डा"], "nakshatra_id": 8, "nakshatra": "Pushya", "letter": "d"},
    {"syllables": ["dee", "doo", "de", "do", "डी", "डू", "डे", "डो"], "nakshatra_id": 9, "nakshatra": "Ashlesha", "letter": "d"},
    {"syllables": ["ma", "mee", "moo", "me", "मा", "मी", "मू", "मे"], "nakshatra_id": 10, "nakshatra": "Magha", "letter": "m"},
    {"syllables": ["mo", "ta", "tee", "too", "मो", "टा", "टी", "टू"], "nakshatra_id": 11, "nakshatra": "Purva Phalguni", "letter": "t_tilde"},
    {"syllables": ["te", "to", "pa", "pee", "टे", "टो", "पा", "पी"], "nakshatra_id": 12, "nakshatra": "Uttara Phalguni", "letter": "p"},
    {"syllables": ["poo", "sha", "na", "tha", "पू", "ष", "ण", "ठ"], "nakshatra_id": 13, "nakshatra": "Hasta", "letter": "p"},
    {"syllables": ["pe", "po", "ra", "ree", "पे", "पो", "रा", "री"], "nakshatra_id": 14, "nakshatra": "Chitra", "letter": "r"},
    {"syllables": ["roo", "re", "ro", "taa", "रू", "रे", "रो", "ता"], "nakshatra_id": 15, "nakshatra": "Swati", "letter": "t"},
    {"syllables": ["tee", "too", "te", "to", "ती", "तू", "ते", "तो"], "nakshatra_id": 16, "nakshatra": "Vishakha", "letter": "t"},
    {"syllables": ["na", "nee", "noo", "ne", "ना", "नी", "नू", "ने"], "nakshatra_id": 17, "nakshatra": "Anuradha", "letter": "n"},
    {"syllables": ["no", "ya", "yee", "yoo", "नो", "या", "यी", "यू"], "nakshatra_id": 18, "nakshatra": "Jyeshtha", "letter": "y"},
    {"syllables": ["ye", "yo", "bha", "bhee", "ये", "यो", "भा", "भी"], "nakshatra_id": 19, "nakshatra": "Moola", "letter": "bh"},
    {"syllables": ["bhoo", "dha", "pha", "dha", "भू", "धा", "फा", "ढा"], "nakshatra_id": 20, "nakshatra": "Purva Ashadha", "letter": "bh"},
    {"syllables": ["bhe", "bho", "ja", "jee", "भे", "भो", "जा", "जी"], "nakshatra_id": 21, "nakshatra": "Uttara Ashadha", "letter": "j"},
    {"syllables": ["ju", "je", "jo", "kh", "जु", "जे", "जो", "ख"], "nakshatra_id": 28, "nakshatra": "Abhijit", "letter": "kh"},
    {"syllables": ["khee", "khoo", "khe", "kho", "खी", "खू", "खे", "खो"], "nakshatra_id": 22, "nakshatra": "Shravana", "letter": "kh"},
    {"syllables": ["ga", "gee", "goo", "ge", "गा", "गी", "गू", "गे"], "nakshatra_id": 23, "nakshatra": "Dhanishta", "letter": "g"},
    {"syllables": ["go", "sa", "see", "soo", "si", "su", "shi", "shu", "गो", "सा", "सी", "सू", "शि", "शु"], "nakshatra_id": 24, "nakshatra": "Shatabhisha", "letter": "s"},
    {"syllables": ["se", "so", "da", "dee", "से", "सो", "दा", "दी"], "nakshatra_id": 25, "nakshatra": "Purva Bhadrapada", "letter": "d"},
    {"syllables": ["du", "sya", "jna", "tha", "दू", "थ", "झ", "ञ"], "nakshatra_id": 26, "nakshatra": "Uttara Bhadrapada", "letter": "ch"},
    {"syllables": ["de", "do", "cha", "chee", "दे", "दो", "चा", "ची"], "nakshatra_id": 27, "nakshatra": "Revati", "letter": "ch"},
]


def resolve_name_to_nakshatra(name: str) -> Optional[Dict[str, Any]]:
    """Resolves a person's or asset's name to its starting syllable, 28-nakshatra, and akshara cell."""
    if not name:
        return None
    clean = name.strip().lower()
    
    # Collect all matches and pick longest matching prefix
    matches = []
    for entry in NAMA_AKSHARA_MAP:
        for syl in entry["syllables"]:
            syl_clean = syl.lower()
            if clean.startswith(syl_clean):
                matches.append((len(syl_clean), entry, syl))
                
    if matches:
        matches.sort(key=lambda m: m[0], reverse=True)
        _, best_entry, best_syl = matches[0]
        cell_coord = CELL_COORDS.get(f"nak_{best_entry['nakshatra_id']}")
        return {
            "matched_syllable": best_syl,
            "nakshatra_id": best_entry["nakshatra_id"],
            "nakshatra_name": best_entry["nakshatra"],
            "letter_code": best_entry["letter"],
            "cell_coord": cell_coord,
        }

    # Fallback to first character
    first_char = clean[0]
    return {
        "matched_syllable": first_char,
        "nakshatra_id": 1,
        "nakshatra_name": "Ashwini",
        "letter_code": first_char,
        "cell_coord": CELL_COORDS.get("nak_1"),
    }


def compute_sarvatobhadra_state(
    dt_utc: datetime,
    natal_positions: Optional[Dict[str, Any]] = None,
    calculation_mode: str = "classical_unequal",
    ray_system: str = "classical_three_ray",
    ayanamsa_id: str = "lahiri_chitra_paksha",
    sensitive_stars_system: str = "28_star",
) -> Dict[str, Any]:
    """
    Computes complete Sarvatobhadra Chakra state:
    1. Grid layout with static elements
    2. Transiting planet positions mapped to 28-nakshatra cells
    3. Active vedha rays cast by all planets
    4. Afflicted nakshatras, rashis, vowels, and consonants
    5. Natal points check (if natal_positions provided)
    
    sensitive_stars_system:
      - '28_star' (default): Narapatijayacharya Svarodaya (28 stars incl. Abhijit, 28th Abhishekha) [?]
      - '27_star': Mansagari (27 stars excl. Abhijit, 19th Adhana) [?]
    """
    planets = calculate_planet_positions(dt_utc, ayanamsa_id=ayanamsa_id)
    
    # Active planet positions in 28-nakshatra system
    placed_planets = []
    cell_occupants: Dict[Tuple[int, int], List[Dict[str, Any]]] = {}

    for p_name, pos in planets.items():
        if p_name in ("rahu", "ketu") and pos.longitude is None:
            continue
        lon = pos.longitude
        nak_id, nak_name, nak_rem = longitude_to_28_nakshatra(lon, calculation_mode)
        cell_key = f"nak_{nak_id}"
        r, c = CELL_COORDS.get(cell_key, (0, 0))

        is_malefic = p_name in ("sun", "mars", "saturn", "rahu", "ketu")
        # Mercury with malefic or Moon in Krishna paksha could vary, standard baseline:
        if p_name == "moon":
            is_malefic = False
        if p_name == "mercury":
            is_malefic = False

        p_info = {
            "planet": p_name,
            "longitude": lon,
            "speed": pos.speed,
            "retrograde": pos.speed < 0,
            "nakshatra_id": nak_id,
            "nakshatra_name": nak_name,
            "cell_r": r,
            "cell_c": c,
            "is_malefic": is_malefic,
        }
        placed_planets.append(p_info)
        cell_occupants.setdefault((r, c), []).append(p_info)

    # Compute all vedha rays
    all_vedhas = []
    afflicted_cells: Dict[Tuple[int, int], List[Dict[str, Any]]] = {}

    for p in placed_planets:
        rays = compute_vedha_rays(p["cell_r"], p["cell_c"], ray_system=ray_system)
        for ray in rays:
            tr = ray["target_r"]
            tc = ray["target_c"]
            hit = {
                "source_planet": p["planet"],
                "source_nakshatra": p["nakshatra_name"],
                "is_malefic": p["is_malefic"],
                "is_retrograde": p["retrograde"],
                "ray_type": ray["ray_type"],
                "target_r": tr,
                "target_c": tc,
                "target_cell": ray["cell"],
            }
            all_vedhas.append(hit)
            afflicted_cells.setdefault((tr, tc), []).append(hit)

    # Build enriched 9x9 grid representation
    grid_enriched = []
    for r in range(9):
        row = []
        for c in range(9):
            base_cell = SARVATOBHADRA_GRID_TEMPLATE[r][c]
            occupants = cell_occupants.get((r, c), [])
            vedhas = afflicted_cells.get((r, c), [])
            row.append({
                **base_cell,
                "label_hi": base_cell.get("label_hi", base_cell.get("label", "")),
                "r": r,
                "c": c,
                "occupants": occupants,
                "vedhas": vedhas,
                "has_malefic_vedha": any(v["is_malefic"] for v in vedhas),
                "has_benefic_vedha": any(not v["is_malefic"] for v in vedhas),
            })
        grid_enriched.append(row)

    # Natal sensitive points analysis (Special Nakshatras)
    special_nakshatras = {}
    if natal_positions and "moon" in natal_positions:
        m_lon = natal_positions["moon"].longitude if hasattr(natal_positions["moon"], "longitude") else natal_positions["moon"]
        janma_nak_28, janma_name, _ = longitude_to_28_nakshatra(m_lon, calculation_mode)
        janma_nak_27 = int(m_lon / (360.0 / 27.0)) + 1
        
        # 9 Sensitive Nakshatras in Sarvatobhadra:
        # 28-Star (Narapati Jayacharya Swarodaya): includes Abhijit, 28th Abhishekha
        # 27-Star (Mansagari): excludes Abhijit, 19th Adhana
        if sensitive_stars_system == "27_star":
            offsets_27 = {
                "janma": 1,
                "karma": 10,
                "sanghatika": 16,
                "samudayika": 18,
                "adhana": 19,
                "vainashika": 23,
                "manasa": 25,
                "jati": 26,
                "desha": 27,
            }
            for s_key, off in offsets_27.items():
                nak_27 = ((janma_nak_27 - 1) + (off - 1)) % 27 + 1
                nak_num = nak_27  # In 28-star grid, standard 27 nakshatras retain IDs 1..27; Abhijit is 28
                coord = CELL_COORDS.get(f"nak_{nak_num}", (0, 0))
                special_nakshatras[s_key] = {
                    "offset": off,
                    "nakshatra_id": nak_num,
                    "nakshatra_name": NAKSHATRA_BY_ID[nak_num]["name"],
                    "cell_coord": coord,
                    "vedhas": afflicted_cells.get(coord, []),
                    "is_afflicted": any(v["is_malefic"] for v in afflicted_cells.get(coord, [])),
                }
        else:
            offsets_28 = {
                "janma": 1,
                "karma": 10,
                "sanghatika": 16,
                "samudayika": 18,
                "vainashika": 23,
                "manasa": 25,
                "jati": 26,
                "desha": 27,
                "abhishekha": 28,
            }
            for s_key, off in offsets_28.items():
                nak_num = ((janma_nak_28 - 1) + (off - 1)) % 28 + 1
                coord = CELL_COORDS.get(f"nak_{nak_num}", (0, 0))
                special_nakshatras[s_key] = {
                    "offset": off,
                    "nakshatra_id": nak_num,
                    "nakshatra_name": NAKSHATRA_BY_ID[nak_num]["name"],
                    "cell_coord": coord,
                    "vedhas": afflicted_cells.get(coord, []),
                    "is_afflicted": any(v["is_malefic"] for v in afflicted_cells.get(coord, [])),
                }

    source_txt = (
        "Narapati Jayacharya Swarodaya (28-star system with Abhijit)"
        if sensitive_stars_system == "28_star"
        else "Mansagari Adhyaya 5 (27-star system without Abhijit)"
    )

    return {
        "datetime_utc": dt_utc.isoformat(),
        "calculation_mode": calculation_mode,
        "ray_system": ray_system,
        "sensitive_stars_system": sensitive_stars_system,
        "rule_variant": {
            "sensitive_stars_system": sensitive_stars_system,
            "calculation_mode": calculation_mode,
            "ray_system": ray_system,
        },
        "placed_planets": placed_planets,
        "grid": grid_enriched,
        "total_vedha_rays": len(all_vedhas),
        "active_vedha_rays": all_vedhas,
        "special_nakshatras": special_nakshatras,
        "source_citation": source_txt,
    }
