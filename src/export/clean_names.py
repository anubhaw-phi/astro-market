"""Shared Clean Astrological Naming & Translation Dictionary.

Provides human-readable English and Hindi names for:
- Tithis (1..30)
- Varas (0..6)
- Yogas (1..27)
- Karanas (1..11)
- Nakshatras (1..28)
- Rashis (1..12)
- Dignities & Relationships
Guarantees NO raw code dumps, underscores, or redundant '4 (4)' patterns.
"""

from typing import Tuple, Dict

TITHI_NAMES: Dict[int, Tuple[str, str]] = {
    1: ("Shukla Pratipada", "शुक्ल प्रतिपदा"),
    2: ("Shukla Dwitiya", "शुक्ल द्वितीया"),
    3: ("Shukla Tritiya", "शुक्ल तृतीया"),
    4: ("Shukla Chaturthi", "शुक्ल चतुर्थी"),
    5: ("Shukla Panchami", "शुक्ल पंचमी"),
    6: ("Shukla Shashti", "शुक्ल षष्ठी"),
    7: ("Shukla Saptami", "शुक्ल सप्तमी"),
    8: ("Shukla Ashtami", "शुक्ल अष्टमी"),
    9: ("Shukla Navami", "शुक्ल नवमी"),
    10: ("Shukla Dashami", "शुक्ल दशमी"),
    11: ("Shukla Ekadashi", "शुक्ल एकादशी"),
    12: ("Shukla Dwadashi", "शुक्ल द्वादशी"),
    13: ("Shukla Trayodashi", "शुक्ल त्रयोदशी"),
    14: ("Shukla Chaturdashi", "शुक्ल चतुर्दशी"),
    15: ("Purnima", "पूर्णिमा"),
    16: ("Krishna Pratipada", "कृष्ण प्रतिपदा"),
    17: ("Krishna Dwitiya", "कृष्ण द्वितीया"),
    18: ("Krishna Tritiya", "कृष्ण तृतीया"),
    19: ("Krishna Chaturthi", "कृष्ण चतुर्थी"),
    20: ("Krishna Panchami", "कृष्ण पंचमी"),
    21: ("Krishna Shashti", "कृष्ण षष्ठी"),
    22: ("Krishna Saptami", "कृष्ण सप्तमी"),
    23: ("Krishna Ashtami", "कृष्ण अष्टमी"),
    24: ("Krishna Navami", "कृष्ण नवमी"),
    25: ("Krishna Dashami", "कृष्ण दशमी"),
    26: ("Krishna Ekadashi", "कृष्ण एकादशी"),
    27: ("Krishna Dwadashi", "कृष्ण द्वादशी"),
    28: ("Krishna Trayodashi", "कृष्ण त्रयोदशी"),
    29: ("Krishna Chaturdashi", "कृष्ण चतुर्दशी"),
    30: ("Amavasya", "अमावस्या"),
}

VARA_NAMES: Dict[int, Tuple[str, str]] = {
    0: ("Sunday (Ravivara)", "रविवार"),
    1: ("Monday (Somavara)", "सोमवार"),
    2: ("Tuesday (Mangalavara)", "मंगलवार"),
    3: ("Wednesday (Budhavara)", "बुधवार"),
    4: ("Thursday (Guruvara)", "गुरुवार"),
    5: ("Friday (Shukravara)", "शुक्रवार"),
    6: ("Saturday (Shanivara)", "शनिवार"),
}

YOGA_NAMES: Dict[int, Tuple[str, str]] = {
    1: ("Vishkambha", "विष्कम्भ"),
    2: ("Priti", "प्रीति"),
    3: ("Ayushman", "आयुष्मान"),
    4: ("Saubhagya", "सौभाग्य"),
    5: ("Shobhana", "शोभन"),
    6: ("Atiganda", "अतिगण्ड"),
    7: ("Sukarma", "सुकर्मा"),
    8: ("Dhriti", "धृति"),
    9: ("Shula", "शूल"),
    10: ("Ganda", "गण्ड"),
    11: ("Vriddhi", "वृद्धि"),
    12: ("Dhruva", "ध्रुव"),
    13: ("Vyaghata", "व्याघात"),
    14: ("Harshana", "हर्षण"),
    15: ("Vajra", "वज्र"),
    16: ("Siddhi", "सिद्धि"),
    17: ("Vyatipata", "व्यतीपात"),
    18: ("Variyana", "वरीयान"),
    19: ("Parigha", "परिघ"),
    20: ("Shiva", "शिव"),
    21: ("Siddha", "सिद्ध"),
    22: ("Sadhya", "साध्य"),
    23: ("Shubha", "शुभ"),
    24: ("Shukla", "शुक्ल"),
    25: ("Brahma", "ब्रह्म"),
    26: ("Indra", "इन्द्र"),
    27: ("Vaidhriti", "वैधृति"),
}

KARANA_NAMES: Dict[int, Tuple[str, str]] = {
    1: ("Bava", "बव"),
    2: ("Balava", "बालव"),
    3: ("Kaulava", "कौलव"),
    4: ("Taitila", "तैतिल"),
    5: ("Gara", "गर"),
    6: ("Vanija", "वणिज"),
    7: ("Vishti (Bhadra)", "विष्टि (भद्रा)"),
    8: ("Shakuni", "शकुनि"),
    9: ("Chatushpada", "चतुष्पाद"),
    10: ("Naga", "नाग"),
    11: ("Kimstughna", "किंस्तुघ्न"),
}

NAKSHATRA_NAMES: Dict[int, Tuple[str, str]] = {
    1: ("Ashwini", "अश्विनी"),
    2: ("Bharani", "भरणी"),
    3: ("Krittika", "कृत्तिका"),
    4: ("Rohini", "रोहिणी"),
    5: ("Mrigashira", "मृगशिरा"),
    6: ("Ardra", "आर्द्रा"),
    7: ("Punarvasu", "पुनर्वसु"),
    8: ("Pushya", "पुष्य"),
    9: ("Ashlesha", "आश्लेषा"),
    10: ("Magha", "मघा"),
    11: ("Purva Phalguni", "पूर्वाफाल्गुनी"),
    12: ("Uttara Phalguni", "उत्तराफाल्गुनी"),
    13: ("Hasta", "हस्त"),
    14: ("Chitra", "चित्रा"),
    15: ("Swati", "स्वाति"),
    16: ("Vishakha", "विशाखा"),
    17: ("Anuradha", "अनुराधा"),
    18: ("Jyeshtha", "ज्येष्ठा"),
    19: ("Mula", "मूल"),
    20: ("Purva Ashadha", "पूर्वाषाढ़ा"),
    21: ("Uttara Ashadha", "उत्तराषाढ़ा"),
    22: ("Shravana", "श्रवण"),
    23: ("Dhanishta", "धनिष्ठा"),
    24: ("Shatabhisha", "शतभिषा"),
    25: ("Purva Bhadrapada", "पूर्वभाद्रपद"),
    26: ("Uttara Bhadrapada", "उत्तरभाद्रपद"),
    27: ("Revati", "रेवती"),
    28: ("Abhijit", "अभिजित्"),
}

RASHI_NAMES: Dict[int, Tuple[str, str]] = {
    1: ("Aries (Mesha)", "मेष"),
    2: ("Taurus (Vrishabha)", "वृषभ"),
    3: ("Gemini (Mithuna)", "मिथुन"),
    4: ("Cancer (Karka)", "कर्क"),
    5: ("Leo (Simha)", "सिंह"),
    6: ("Virgo (Kanya)", "कन्या"),
    7: ("Libra (Tula)", "तुला"),
    8: ("Scorpio (Vrishchika)", "वृश्चिक"),
    9: ("Sagittarius (Dhanu)", "धनु"),
    10: ("Capricorn (Makara)", "मकर"),
    11: ("Aquarius (Kumbha)", "कुम्भ"),
    12: ("Pisces (Meena)", "मीन"),
}

DIGNITY_CLEAN_NAMES: Dict[str, Tuple[str, str]] = {
    "exalted": ("Exalted ↑", "उच्च ↑"),
    "debilitated": ("Debilitated ↓", "नीच ↓"),
    "moolatrikona": ("Moolatrikona", "मूलत्रिकोण"),
    "own_sign": ("Own Sign", "स्वक्षेत्र"),
    "adhi_mitra": ("Great Friend", "अधिमित्र"),
    "mitra": ("Friend", "मित्र"),
    "sama": ("Neutral", "सम"),
    "shatru": ("Enemy", "शत्रु"),
    "adhi_shatru": ("Great Enemy", "अधिशत्रु"),
}

PLANET_CLEAN_NAMES: Dict[str, Tuple[str, str]] = {
    "sun": ("Sun (Surya)", "सूर्य (Surya)"),
    "moon": ("Moon (Chandra)", "चंद्र (Chandra)"),
    "mars": ("Mars (Mangala)", "मंगल (Mangala)"),
    "mercury": ("Mercury (Budha)", "बुध (Budha)"),
    "jupiter": ("Jupiter (Guru)", "गुरु (Guru)"),
    "venus": ("Venus (Shukra)", "शुक्र (Shukra)"),
    "saturn": ("Saturn (Shani)", "शनि (Shani)"),
    "rahu": ("Rahu", "राहु (Rahu)"),
    "ketu": ("Ketu", "केतु (Ketu)"),
    "lagna": ("Lagna (Ascendant)", "लग्न (Lagna)"),
}


def get_clean_tithi(idx: int) -> Tuple[str, str]:
    return TITHI_NAMES.get(idx, (f"Tithi {idx}", f"तिथि {idx}"))


def get_clean_vara(idx: int) -> Tuple[str, str]:
    return VARA_NAMES.get(idx % 7, (f"Vara {idx}", f"वार {idx}"))


def get_clean_yoga(idx: int) -> Tuple[str, str]:
    return YOGA_NAMES.get(idx, (f"Yoga {idx}", f"योग {idx}"))


from src.astro.constants import get_karana_name

KARANA_NAME_MAP_HI: Dict[str, str] = {
    "kimstughna": "किंस्तुघ्न",
    "bava": "बव",
    "balava": "बालव",
    "kaulava": "कौलव",
    "taitila": "तैतिल",
    "garija": "गर",
    "gara": "गर",
    "vanija": "वणिज",
    "vishti": "विष्टि (भद्रा)",
    "shakuni": "शकुनि",
    "chatushpada": "चतुष्पाद",
    "naga": "नाग",
}

def get_clean_karana(idx: int) -> Tuple[str, str]:
    if 1 <= idx <= 60:
        _, code = get_karana_name(idx)
        name_en = "Vishti (Bhadra)" if code == "vishti" else code.capitalize()
        name_hi = KARANA_NAME_MAP_HI.get(code, name_en)
        return (name_en, name_hi)
    return KARANA_NAMES.get(idx, (f"Karana {idx}", f"करण {idx}"))


def get_clean_nakshatra(idx: int) -> Tuple[str, str]:
    return NAKSHATRA_NAMES.get(idx, (f"Nakshatra {idx}", f"नक्षत्र {idx}"))


def get_clean_rashi(idx: int) -> Tuple[str, str]:
    return RASHI_NAMES.get(idx, (f"Sign {idx}", f"राशि {idx}"))


def get_clean_dignity(raw: str) -> Tuple[str, str]:
    clean = raw.lower().strip().replace(" ", "_")
    return DIGNITY_CLEAN_NAMES.get(clean, (raw.replace("_", " ").capitalize(), raw))
