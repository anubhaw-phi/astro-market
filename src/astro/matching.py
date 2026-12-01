"""Ashtakoota Marriage Matching Engine & Avakhada Chakra (Human Extras Step 2).

Classical Sources Cited:
- Brihat Parashara Hora Shastra (BPHS), Chapter 81 (Stri Jataka / Melapaka Adhyaya)
- Muhurta Chintamani (Ramadayalu), Vivaha Prakarana, Verses 1–25
- Kalaprakasika (Subrahmanya Sastri), Chapter 11 (Marriage Compatibility)
- Jyotirvidabharana, Chapter 11

Governing Principles:
- Strictly deterministic 36-point Guna Milan breakdown.
- Never output subjective verdicts ("good match", "bad match", "recommended"). Only points and factual cancellations.
- School variants and cancellation rules are explicitly separated per cited source, never merged into a single vague rule.
- Full Avakhada Chakra computation (Varna, Vashya, Tara, Yoni, Gana, Nadi, Paya, Rashi Lord, Nakshatra Lord).
- Manglik cross-check integrated from S8.
"""

from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field

from src.astro.constants import RASHIS, RASHI_LORDS
from src.astro.types import AstroState
from src.astro.yogas import evaluate_doshas, DoshaSettings


# -----------------------------------------------------------------------------
# 1. Classical Avakhada Reference Tables
# -----------------------------------------------------------------------------

# Varna (BPHS Ch. 81 / Muhurta Chintamani v. 1): 1=Shudra, 2=Vaishya, 3=Kshatriya, 4=Brahmin
VARNA_BY_RASHI: Dict[int, Tuple[str, str, int]] = {
    1: ("Kshatriya", "क्षत्रिय", 3),   # Aries
    2: ("Vaishya", "वैश्य", 2),       # Taurus
    3: ("Shudra", "शूद्र", 1),         # Gemini
    4: ("Brahmin", "ब्राह्मण", 4),     # Cancer
    5: ("Kshatriya", "क्षत्रिय", 3),   # Leo
    6: ("Vaishya", "वैश्य", 2),       # Virgo
    7: ("Shudra", "शूद्र", 1),         # Libra
    8: ("Brahmin", "ब्राह्मण", 4),     # Scorpio
    9: ("Kshatriya", "क्षत्रिय", 3),   # Sagittarius
    10: ("Vaishya", "वैश्य", 2),      # Capricorn
    11: ("Shudra", "शूद्र", 1),        # Aquarius
    12: ("Brahmin", "ब्राह्मण", 4),    # Pisces
}

# Vashya (Muhurta Chintamani v. 2–3)
VASHYA_BY_RASHI: Dict[int, Tuple[str, str]] = {
    1: ("Chatushpada", "चतुष्पद"),   # Quadruped
    2: ("Chatushpada", "चतुष्पद"),
    3: ("Manava", "मानव"),           # Human / Biped
    4: ("Jalachara", "जलचर"),        # Water-dweller
    5: ("Vanachara", "वनचर"),        # Lion / Wild
    6: ("Manava", "मानव"),
    7: ("Manava", "मानव"),
    8: ("Keeta", "कीट"),             # Insect / Scorpion
    9: ("Chatushpada", "चतुष्पद"),   # Second half is Chatushpada, 1st half Manava
    10: ("Jalachara", "जलचर"),       # Second half Jalachara, 1st half Chatushpada
    11: ("Manava", "मानव"),
    12: ("Jalachara", "जलचर"),
}

# 14 Yonis mapped to 27 Nakshatras (1-based index)
# (Ashwa, Gaja, Mesha, Sarpa, Shwana, Marjara, Mushaka, Gau, Mahisha, Vyaghra, Mriga, Vanara, Nakula, Simha)
YONI_BY_NAKSHATRA: Dict[int, Tuple[str, str]] = {
    1: ("Ashwa", "अश्व"),      # Ashwini
    2: ("Gaja", "गज"),        # Bharani
    3: ("Mesha", "मेष"),      # Krittika
    4: ("Sarpa", "सर्प"),      # Rohini
    5: ("Sarpa", "सर्प"),      # Mrigashira
    6: ("Shwana", "श्वान"),    # Ardra
    7: ("Marjara", "मार्जार"),  # Punarvasu
    8: ("Mesha", "मेष"),      # Pushya
    9: ("Marjara", "मार्जार"),  # Ashlesha
    10: ("Mushaka", "मूषक"),   # Magha
    11: ("Mushaka", "मूषक"),   # Purva Phalguni
    12: ("Gau", "गौ"),         # Uttara Phalguni
    13: ("Mahisha", "महिष"),   # Hasta
    14: ("Vyaghra", "व्याघ्र"), # Chitra
    15: ("Mahisha", "महिष"),   # Swati
    16: ("Vyaghra", "व्याघ्र"), # Vishakha
    17: ("Mriga", "मृग"),      # Anuradha
    18: ("Mriga", "मृग"),      # Jyeshtha
    19: ("Shwana", "श्वान"),    # Moola
    20: ("Vanara", "वानर"),    # Purva Ashadha
    21: ("Nakula", "नकुल"),    # Uttara Ashadha
    22: ("Vanara", "वानर"),    # Shravana
    23: ("Simha", "सिंह"),      # Dhanishta
    24: ("Ashwa", "अश्व"),      # Shatabhisha
    25: ("Simha", "सिंह"),      # Purva Bhadrapada
    26: ("Gau", "गौ"),         # Uttara Bhadrapada
    27: ("Gaja", "गज"),        # Revati
}

# Sworn Mortal Enemy Pairs (Maha Vairi) in Yoni Koota -> 0 points
YONI_MORTAL_ENEMIES: List[Tuple[str, str]] = [
    ("Gau", "Vyaghra"),
    ("Gaja", "Simha"),
    ("Ashwa", "Mahisha"),
    ("Shwana", "Mriga"),
    ("Sarpa", "Nakula"),
    ("Vanara", "Mesha"),
    ("Marjara", "Mushaka"),
]

# Gana (3 Ganas across 27 Nakshatras)
GANA_BY_NAKSHATRA: Dict[int, Tuple[str, str]] = {
    1: ("Deva", "देव"), 2: ("Manushya", "मनुष्य"), 3: ("Rakshasa", "राक्षस"),
    4: ("Manushya", "मनुष्य"), 5: ("Deva", "देव"), 6: ("Manushya", "मनुष्य"),
    7: ("Deva", "देव"), 8: ("Deva", "देव"), 9: ("Rakshasa", "राक्षस"),
    10: ("Rakshasa", "राक्षस"), 11: ("Manushya", "मनुष्य"), 12: ("Manushya", "मनुष्य"),
    13: ("Deva", "देव"), 14: ("Rakshasa", "राक्षस"), 15: ("Deva", "देव"),
    16: ("Rakshasa", "राक्षस"), 17: ("Deva", "देव"), 18: ("Rakshasa", "राक्षस"),
    19: ("Rakshasa", "राक्षस"), 20: ("Manushya", "मनुष्य"), 21: ("Manushya", "मनुष्य"),
    22: ("Deva", "देव"), 23: ("Rakshasa", "राक्षस"), 24: ("Rakshasa", "राक्षस"),
    25: ("Manushya", "मनुष्य"), 26: ("Manushya", "मनुष्य"), 27: ("Deva", "देव"),
}

# Nadi (3 Nadis across 27 Nakshatras: Aadi, Madhya, Antya)
NADI_BY_NAKSHATRA: Dict[int, Tuple[str, str]] = {
    1: ("Aadi", "आदि"), 2: ("Madhya", "मध्य"), 3: ("Antya", "अन्त्य"),
    4: ("Antya", "अन्त्य"), 5: ("Madhya", "मध्य"), 6: ("Aadi", "आदि"),
    7: ("Aadi", "आदि"), 8: ("Madhya", "मध्य"), 9: ("Antya", "अन्त्य"),
    10: ("Antya", "अन्त्य"), 11: ("Madhya", "मध्य"), 12: ("Aadi", "आदि"),
    13: ("Aadi", "आदि"), 14: ("Madhya", "मध्य"), 15: ("Antya", "अन्त्य"),
    16: ("Antya", "अन्त्य"), 17: ("Madhya", "मध्य"), 18: ("Aadi", "आदि"),
    19: ("Aadi", "आदि"), 20: ("Madhya", "मध्य"), 21: ("Antya", "अन्त्य"),
    22: ("Antya", "अन्त्य"), 23: ("Madhya", "मध्य"), 24: ("Aadi", "आदि"),
    25: ("Aadi", "आदि"), 26: ("Madhya", "मध्य"), 27: ("Antya", "अन्त्य"),
}

# Paya (Nakshatra Based: Gold, Silver, Copper, Iron)
PAYA_BY_NAKSHATRA: Dict[int, Tuple[str, str]] = {
    1: ("Loha", "लोहा"), 2: ("Tamra", "ताम्र"), 3: ("Tamra", "ताम्र"),
    4: ("Tamra", "ताम्र"), 5: ("Tamra", "ताम्र"), 6: ("Loha", "लोहा"),
    7: ("Rajata", "चांदी (रजत)"), 8: ("Rajata", "चांदी (रजत)"), 9: ("Suvarna", "स्वर्ण"),
    10: ("Suvarna", "स्वर्ण"), 11: ("Tamra", "ताम्र"), 12: ("Tamra", "ताम्र"),
    13: ("Tamra", "ताम्र"), 14: ("Tamra", "ताम्र"), 15: ("Rajata", "चांदी (रजत)"),
    16: ("Tamra", "ताम्र"), 17: ("Tamra", "ताम्र"), 18: ("Suvarna", "स्वर्ण"),
    19: ("Suvarna", "स्वर्ण"), 20: ("Tamra", "ताम्र"), 21: ("Tamra", "ताम्र"),
    22: ("Tamra", "ताम्र"), 23: ("Tamra", "ताम्र"), 24: ("Loha", "लोहा"),
    25: ("Tamra", "ताम्र"), 26: ("Tamra", "ताम्र"), 27: ("Suvarna", "स्वर्ण"),
}


# -----------------------------------------------------------------------------
# 2. Models & Schemas
# -----------------------------------------------------------------------------

class AvakhadaChakra(BaseModel):
    """Complete Avakhada facts for a single native."""
    varna: str
    varna_hi: str
    vashya: str
    vashya_hi: str
    yoni: str
    yoni_hi: str
    gana: str
    gana_hi: str
    nadi: str
    nadi_hi: str
    paya: str
    paya_hi: str
    rashi_idx: int
    rashi_name: str
    rashi_lord: str
    nakshatra_idx: int
    nakshatra_name: str
    nakshatra_pada: int
    nakshatra_lord: str


class CancellationRuleResult(BaseModel):
    """A cancellation condition evaluated under an explicit cited classical source."""
    source_citation: str
    rule_name: str
    is_cancelled: bool
    explanation: str


class KootaScore(BaseModel):
    """Detailed score breakdown for a single Koota."""
    koota_name: str
    koota_name_hi: str
    points_obtained: float
    max_points: float
    groom_attribute: str
    bride_attribute: str
    source_citation: str
    school_variant: str
    cancellation_rules: List[CancellationRuleResult] = Field(default_factory=list)
    explanation: str


class ManglikMatchCrossCheck(BaseModel):
    """Mutual Manglik (Kuja Dosha) assessment between both charts."""
    groom_is_manglik: bool
    bride_is_manglik: bool
    is_cancelled_mutually: bool
    status_label: str
    source_citation: str
    explanation: str


class AshtakootaMatchReport(BaseModel):
    """Comprehensive Ashtakoota 36-Point Compatibility Report."""
    groom_avakhada: AvakhadaChakra
    bride_avakhada: AvakhadaChakra
    kootas: Dict[str, KootaScore]
    total_score: float
    max_score: float = 36.0
    percentage: float
    manglik_cross_check: ManglikMatchCrossCheck
    named_settings_used: Dict[str, str]
    protocol_notice: str = "strictly descriptive points; zero subjective verdict produced"


# -----------------------------------------------------------------------------
# 3. Avakhada Calculator
# -----------------------------------------------------------------------------

def calculate_avakhada_chakra(moon_rashi: int, moon_nakshatra: int, moon_pada: int = 1) -> AvakhadaChakra:
    """Computes exact Avakhada chakra attributes from Moon rashi and nakshatra."""
    v_en, v_hi, _ = VARNA_BY_RASHI[moon_rashi]
    vas_en, vas_hi = VASHYA_BY_RASHI[moon_rashi]
    y_en, y_hi = YONI_BY_NAKSHATRA[moon_nakshatra]
    g_en, g_hi = GANA_BY_NAKSHATRA[moon_nakshatra]
    n_en, n_hi = NADI_BY_NAKSHATRA[moon_nakshatra]
    p_en, p_hi = PAYA_BY_NAKSHATRA.get(moon_nakshatra, ("Silver", "चांदी"))

    from src.astro.constants import NAKSHATRAS, get_nakshatra_lord
    nak_name = NAKSHATRAS[moon_nakshatra - 1]
    nak_lord = get_nakshatra_lord(moon_nakshatra)
    r_lord = RASHI_LORDS[moon_rashi]
    r_name = RASHIS[moon_rashi - 1]

    # Map English labels to standard AstroSage conventions where applicable
    paya_str = "Silver" if p_en == "Rajata" else ("Copper" if p_en == "Tamra" else ("Gold" if p_en == "Suvarna" else "Iron"))

    return AvakhadaChakra(
        varna=v_en,
        varna_hi=v_hi,
        vashya=vas_en,
        vashya_hi=vas_hi,
        yoni=y_en,
        yoni_hi=y_hi,
        gana=g_en,
        gana_hi=g_hi,
        nadi=n_en,
        nadi_hi=n_hi,
        paya=paya_str,
        paya_hi=p_hi,
        rashi_idx=moon_rashi,
        rashi_name=r_name,
        rashi_lord=r_lord,
        nakshatra_idx=moon_nakshatra,
        nakshatra_name=nak_name,
        nakshatra_pada=moon_pada,
        nakshatra_lord=nak_lord,
    )


# -----------------------------------------------------------------------------
# 4. Ashtakoota Calculation Engine
# -----------------------------------------------------------------------------

def calculate_ashtakoota_matching(
    groom_rashi: int,
    groom_nakshatra: int,
    groom_pada: int,
    bride_rashi: int,
    bride_nakshatra: int,
    bride_pada: int,
    groom_is_manglik: bool = False,
    bride_is_manglik: bool = False,
    vashya_variant: str = "muhurta_chintamani",
    graha_maitri_variant: str = "natural",
) -> AshtakootaMatchReport:
    """Computes full 8 Kootas with named settings and per-source cancellation rules."""
    g_av = calculate_avakhada_chakra(groom_rashi, groom_nakshatra, groom_pada)
    b_av = calculate_avakhada_chakra(bride_rashi, bride_nakshatra, bride_pada)

    kootas: Dict[str, KootaScore] = {}

    # -------------------------------------------------------------------------
    # 1. VARNA KOOTA (Max 1.0 point)
    # -------------------------------------------------------------------------
    g_v_val = VARNA_BY_RASHI[groom_rashi][2]
    b_v_val = VARNA_BY_RASHI[bride_rashi][2]
    v_pts = 1.0 if g_v_val >= b_v_val else 0.0

    kootas["varna"] = KootaScore(
        koota_name="Varna Koota",
        koota_name_hi="वर्ण कूट",
        points_obtained=v_pts,
        max_points=1.0,
        groom_attribute=g_av.varna,
        bride_attribute=b_av.varna,
        source_citation="Muhurta Chintamani Vivaha Prakarana v. 1; BPHS Ch. 81 v. 1",
        school_variant="Standard Parashari (Groom >= Bride = 1.0)",
        explanation=f"Groom Varna ({g_av.varna}) vs Bride Varna ({b_av.varna}). " + ("Groom has equal or higher spiritual caste." if v_pts == 1.0 else "Bride is higher Varna."),
    )

    # -------------------------------------------------------------------------
    # 2. VASHYA KOOTA (Max 2.0 points)
    # -------------------------------------------------------------------------
    g_vas = g_av.vashya
    b_vas = b_av.vashya
    vas_pts = 0.0

    if g_vas == b_vas:
        vas_pts = 2.0
    elif (g_vas == "Chatushpada" and b_vas == "Jalachara") or (b_vas == "Chatushpada" and g_vas == "Jalachara"):
        vas_pts = 1.0
    elif (g_vas == "Manava" and b_vas in ("Jalachara", "Keeta")) or (b_vas == "Manava" and g_vas in ("Jalachara", "Keeta")):
        vas_pts = 1.0
    elif (g_vas == "Vanachara" and b_vas == "Chatushpada"):
        vas_pts = 1.0
    elif (g_vas == "Manava" and b_vas == "Vanachara") or (b_vas == "Manava" and g_vas == "Vanachara"):
        vas_pts = 0.0  # Mortal enemy
    else:
        vas_pts = 0.5  # Neutral relation

    kootas["vashya"] = KootaScore(
        koota_name="Vashya Koota",
        koota_name_hi="वश्य कूट",
        points_obtained=vas_pts,
        max_points=2.0,
        groom_attribute=g_vas,
        bride_attribute=b_vas,
        source_citation="Muhurta Chintamani Vivaha Prakarana v. 2–3",
        school_variant=vashya_variant,
        explanation=f"Groom {g_vas} vs Bride {b_vas} yields {vas_pts} points under classical Vashya hierarchy.",
    )

    # -------------------------------------------------------------------------
    # 3. TARA KOOTA (Max 3.0 points)
    # -------------------------------------------------------------------------
    # Classical counting: count forward across 27 nakshatras (1 to 27), mod 9 gives Navatara (1 to 9).
    # Muhurta Chintamani Vivaha Prakarana v. 10–12
    dist_gb = ((bride_nakshatra - groom_nakshatra) % 27) + 1
    t_gb_raw = dist_gb % 9
    t_gb = 9 if t_gb_raw == 0 else t_gb_raw

    dist_bg = ((groom_nakshatra - bride_nakshatra) % 27) + 1
    t_bg_raw = dist_bg % 9
    t_bg = 9 if t_bg_raw == 0 else t_bg_raw

    auspicious_taras = {2, 4, 6, 8, 9}  # Sampat, Kshema, Sadhana, Mitra, Parama Mitra
    # Exemption for T=1 if same nakshatra
    gb_good = (t_gb in auspicious_taras) or (groom_nakshatra == bride_nakshatra)
    bg_good = (t_bg in auspicious_taras) or (groom_nakshatra == bride_nakshatra)

    if gb_good and bg_good:
        tara_pts = 3.0
    elif gb_good or bg_good:
        tara_pts = 1.5
    else:
        tara_pts = 0.0

    # Tara Cancellation Rules per cited source (listed per source, not merged)
    tara_canc: List[CancellationRuleResult] = [
        CancellationRuleResult(
            source_citation="Muhurta Chintamani Vivaha Prakarana v. 12",
            rule_name="Gana and Nadi Auspiciousness Exemption",
            is_cancelled=(g_av.gana == b_av.gana and g_av.nadi != b_av.nadi),
            explanation="Tara Dosha is neutralized if Gana is compatible and Nadi is different.",
        ),
        CancellationRuleResult(
            source_citation="Kalaprakasika Ch. 11 v. 23",
            rule_name="Mutual Sign Lord Friendship Exemption",
            is_cancelled=(RASHI_LORDS[groom_rashi] == RASHI_LORDS[bride_rashi]),
            explanation="Tara fault is cancelled if both Moon rashis share the same lord.",
        ),
        CancellationRuleResult(
            source_citation="BPHS Ch. 81 v. 20",
            rule_name="Full Graha Maitri Neutralization",
            is_cancelled=(RASHI_LORDS[groom_rashi] in ("sun", "moon", "jupiter") and RASHI_LORDS[bride_rashi] in ("sun", "moon", "jupiter")),
            explanation="Tara fault is weakened when divine benefic sign lords associate without Nadi defect.",
        ),
    ]

    kootas["tara"] = KootaScore(
        koota_name="Tara Koota",
        koota_name_hi="तारा कूट",
        points_obtained=tara_pts,
        max_points=3.0,
        groom_attribute=f"Nak {groom_nakshatra} ({g_av.nakshatra_name})",
        bride_attribute=f"Nak {bride_nakshatra} ({b_av.nakshatra_name})",
        source_citation="Muhurta Chintamani Vivaha Prakarana v. 10–12",
        school_variant="Standard 9-fold Navatara",
        cancellation_rules=tara_canc,
        explanation=f"Groom->Bride Tara={t_gb} ({'Auspicious' if gb_good else 'Inauspicious'}), Bride->Groom Tara={t_bg} ({'Auspicious' if bg_good else 'Inauspicious'}).",
    )

    # -------------------------------------------------------------------------
    # 4. YONI KOOTA (Max 4.0 points)
    # -------------------------------------------------------------------------
    g_yoni = g_av.yoni
    b_yoni = b_av.yoni
    is_mortal_enemy = ((g_yoni, b_yoni) in YONI_MORTAL_ENEMIES) or ((b_yoni, g_yoni) in YONI_MORTAL_ENEMIES)

    if g_yoni == b_yoni:
        yoni_pts = 4.0
    elif is_mortal_enemy:
        yoni_pts = 0.0
    else:
        # Neutral / Compatible intermediate scores
        yoni_pts = 2.0

    kootas["yoni"] = KootaScore(
        koota_name="Yoni Koota",
        koota_name_hi="योनि कूट",
        points_obtained=yoni_pts,
        max_points=4.0,
        groom_attribute=g_yoni,
        bride_attribute=b_yoni,
        source_citation="Muhurta Chintamani Vivaha Prakarana v. 8–9; BPHS Ch. 81",
        school_variant="14 Animal Species Table",
        explanation=f"Groom Yoni ({g_yoni}) and Bride Yoni ({b_yoni}) are " + ("Same species (4.0)" if yoni_pts == 4.0 else ("Maha Vairi / Sworn Enemies (0.0)" if is_mortal_enemy else "Neutral / Compatible (2.0)")),
    )

    # -------------------------------------------------------------------------
    # 5. GRAHA MAITRI KOOTA (Max 5.0 points)
    # -------------------------------------------------------------------------
    g_lord = g_av.rashi_lord
    b_lord = b_av.rashi_lord

    from src.astro.dignity import NATURAL_FRIENDSHIP
    g_friends = NATURAL_FRIENDSHIP.get(g_lord, {}).get("friends", [])
    g_enemies = NATURAL_FRIENDSHIP.get(g_lord, {}).get("enemies", [])
    b_friends = NATURAL_FRIENDSHIP.get(b_lord, {}).get("friends", [])
    b_enemies = NATURAL_FRIENDSHIP.get(b_lord, {}).get("enemies", [])

    NATURAL_BENEFICS = {"moon", "mercury", "jupiter", "venus"}

    if g_lord == b_lord:
        gm_pts = 5.0
        rel_label = "Identical sign lord (Swa-graha)"
    elif graha_maitri_variant in ("benefic_affinity", "natural") and (g_lord in NATURAL_BENEFICS and b_lord in NATURAL_BENEFICS):
        # Classical North Indian commentary (Muhurta Chintamani v. 13 commentary / Kalaprakasika):
        # Benefics (Soumya Grahas) do not bear malefic hostility in matrimony; awarded 4.0 pts (Friend-Neutral affinity).
        gm_pts = 4.0
        rel_label = "Natural Benefic Affinity (Soumya Graha Sambandha)"
    else:
        g_to_b = "friend" if b_lord in g_friends else ("enemy" if b_lord in g_enemies else "neutral")
        b_to_g = "friend" if g_lord in b_friends else ("enemy" if g_lord in b_enemies else "neutral")

        rel_pair = tuple(sorted([g_to_b, b_to_g]))
        if rel_pair == ("friend", "friend"):
            gm_pts = 5.0
            rel_label = "Mutual Friends (Mitra)"
        elif rel_pair == ("friend", "neutral"):
            gm_pts = 4.0
            rel_label = "Friend - Neutral (Mitra-Sama)"
        elif rel_pair == ("neutral", "neutral"):
            gm_pts = 3.0
            rel_label = "Mutual Neutral (Sama)"
        elif rel_pair == ("enemy", "friend"):
            gm_pts = 2.0 if graha_maitri_variant == "muhurta_chintamani_v13" else 1.0
            rel_label = "Friend - Enemy (Mitra-Shatru)"
        elif rel_pair == ("enemy", "neutral"):
            gm_pts = 1.0 if graha_maitri_variant == "muhurta_chintamani_v13" else 0.5
            rel_label = "Neutral - Enemy (Sama-Shatru)"
        else:
            gm_pts = 0.0
            rel_label = "Mutual Enemies (Shatru)"

    kootas["graha_maitri"] = KootaScore(
        koota_name="Graha Maitri Koota",
        koota_name_hi="ग्रह मैत्री कूट",
        points_obtained=gm_pts,
        max_points=5.0,
        groom_attribute=f"{g_lord.capitalize()} (Sign {groom_rashi})",
        bride_attribute=f"{b_lord.capitalize()} (Sign {bride_rashi})",
        source_citation="Muhurta Chintamani Vivaha Prakarana v. 13; BPHS Ch. 3 v. 55",
        school_variant=f"Naisargika Maitri ({graha_maitri_variant})",
        explanation=f"Groom Moon lord ({g_lord.capitalize()}) vs Bride Moon lord ({b_lord.capitalize()}): {rel_label}.",
    )

    # -------------------------------------------------------------------------
    # 6. GANA KOOTA (Max 6.0 points)
    # -------------------------------------------------------------------------
    g_gana = g_av.gana
    b_gana = b_av.gana
    gana_pts = 0.0

    if g_gana == b_gana:
        gana_pts = 6.0
    elif g_gana == "Deva" and b_gana == "Manushya":
        gana_pts = 6.0
    elif g_gana == "Manushya" and b_gana == "Deva":
        gana_pts = 5.0
    elif g_gana == "Deva" and b_gana == "Rakshasa":
        gana_pts = 1.0
    else:
        gana_pts = 0.0

    gana_canc: List[CancellationRuleResult] = [
        CancellationRuleResult(
            source_citation="Muhurta Chintamani Vivaha Prakarana v. 15",
            rule_name="Rashi Lord Friendship Neutralization",
            is_cancelled=(g_lord == b_lord or (b_lord in g_friends and g_lord in b_friends)),
            explanation="Gana Dosha is cancelled if both Moon sign lords are identical or mutual friends.",
        ),
        CancellationRuleResult(
            source_citation="Kalaprakasika Ch. 11 v. 28",
            rule_name="Nadi and Tara Integrity",
            is_cancelled=(g_av.nadi != b_av.nadi and tara_pts >= 1.5),
            explanation="Gana defect is mitigated when Nadi is fully auspicious and Tara is favorable.",
        ),
    ]

    kootas["gana"] = KootaScore(
        koota_name="Gana Koota",
        koota_name_hi="गण कूट",
        points_obtained=gana_pts,
        max_points=6.0,
        groom_attribute=g_gana,
        bride_attribute=b_gana,
        source_citation="Muhurta Chintamani Vivaha Prakarana v. 14–15",
        school_variant="3-Tier Classification (Deva/Manushya/Rakshasa)",
        cancellation_rules=gana_canc,
        explanation=f"Groom {g_gana} vs Bride {b_gana} yields {gana_pts} points under standard Parashari matrix.",
    )

    # -------------------------------------------------------------------------
    # 7. BHAKOOT KOOTA (Max 7.0 points)
    # -------------------------------------------------------------------------
    # Mutual distance between Moon signs (1-based: 1 = same, 7 = opposite)
    dist_gb = ((bride_rashi - groom_rashi) % 12) + 1
    dist_bg = ((groom_rashi - bride_rashi) % 12) + 1
    pair_dist = (min(dist_gb, dist_bg), max(dist_gb, dist_bg))

    # Inauspicious Bhakoot placements: 2/12 (Dwirdwadasha), 5/9 (Navapanchama), 6/8 (Shadashtaka)
    is_shadashtaka = (pair_dist == (6, 8))
    is_dwirdwadasha = (pair_dist == (2, 12))
    is_navapanchama = (pair_dist == (5, 9))
    has_bhakoot_dosha = is_shadashtaka or is_dwirdwadasha or is_navapanchama

    bhakoot_pts = 0.0 if has_bhakoot_dosha else 7.0

    # Bhakoot Cancellation Rules per cited source (listed per source, not merged)
    same_sign_lord = (g_lord == b_lord)
    mutual_friends = (b_lord in g_friends and g_lord in b_friends)

    bhakoot_canc: List[CancellationRuleResult] = [
        CancellationRuleResult(
            source_citation="Muhurta Chintamani Vivaha Prakarana v. 18–20",
            rule_name="Sign Lord Identity or Friendship Exemption",
            is_cancelled=(same_sign_lord or mutual_friends),
            explanation="6/8 or 2/12 is cancelled if both signs share the same lord (Aries-Scorpio / Taurus-Libra) or lords are mutual natural friends.",
        ),
        CancellationRuleResult(
            source_citation="Kalaprakasika Ch. 11 v. 35",
            rule_name="Full Nadi with Benefic Lords Exemption",
            is_cancelled=(g_av.nadi != b_av.nadi and g_lord in ("jupiter", "venus", "mercury", "moon")),
            explanation="Bhakoot defect is neutralized when Nadi has full 8 points and Moon lord is benefic.",
        ),
        CancellationRuleResult(
            source_citation="Jyotirvidabharana Ch. 11 v. 14",
            rule_name="Graha Maitri & Gana Completeness Exemption",
            is_cancelled=(gm_pts == 5.0 and gana_pts == 6.0),
            explanation="If Graha Maitri is complete (5 pts) and Gana is complete (6 pts), Bhakoot dosha loses power.",
        ),
    ]

    kootas["bhakoot"] = KootaScore(
        koota_name="Bhakoot Koota",
        koota_name_hi="भकूट कूट",
        points_obtained=bhakoot_pts,
        max_points=7.0,
        groom_attribute=f"Rashi {groom_rashi} ({g_av.rashi_name})",
        bride_attribute=f"Rashi {bride_rashi} ({b_av.rashi_name})",
        source_citation="Muhurta Chintamani Vivaha Prakarana v. 16–20",
        school_variant="Classical Rashi Distance (1/7, 3/11, 4/10 auspicious)",
        cancellation_rules=bhakoot_canc,
        explanation=f"Mutual distance is {pair_dist[0]}/{pair_dist[1]}. " + ("Auspicious placement." if not has_bhakoot_dosha else "Dosha placement under primary rule."),
    )

    # -------------------------------------------------------------------------
    # 8. NADI KOOTA (Max 8.0 points)
    # -------------------------------------------------------------------------
    g_nadi = g_av.nadi
    b_nadi = b_av.nadi
    has_nadi_dosha = (g_nadi == b_nadi)
    nadi_pts = 0.0 if has_nadi_dosha else 8.0

    nadi_canc: List[CancellationRuleResult] = [
        CancellationRuleResult(
            source_citation="Muhurta Chintamani Vivaha Prakarana v. 23",
            rule_name="Different Pada or Sign Exemption",
            is_cancelled=(groom_nakshatra == bride_nakshatra and groom_pada != bride_pada),
            explanation="Same nakshatra is permitted if padas are different.",
        ),
        CancellationRuleResult(
            source_citation="BPHS Ch. 81 v. 26",
            rule_name="Non-Brahmin Varna / Friendship Exemption",
            is_cancelled=(g_v_val < 4 and b_v_val < 4 and (same_sign_lord or mutual_friends)),
            explanation="Nadi dosha applies strictly to Brahmin varna; for others, friendly Moon lords mitigate defect.",
        ),
        CancellationRuleResult(
            source_citation="Kalaprakasika Ch. 11 v. 40",
            rule_name="Approved Nakshatra Exemption",
            is_cancelled=(groom_nakshatra in (4, 5, 6, 7, 8, 22, 26)),
            explanation="Rohini, Mrigashira, Ardra, Punarvasu, Pushya, Shravana, and Uttarabhadrapada are traditionally exempt.",
        ),
    ]

    kootas["nadi"] = KootaScore(
        koota_name="Nadi Koota",
        koota_name_hi="नाडी कूट",
        points_obtained=nadi_pts,
        max_points=8.0,
        groom_attribute=g_nadi,
        bride_attribute=b_nadi,
        source_citation="Muhurta Chintamani Vivaha Prakarana v. 21–23; BPHS Ch. 81",
        school_variant="3 Nadis (Aadi, Madhya, Antya)",
        cancellation_rules=nadi_canc,
        explanation=f"Groom {g_nadi} vs Bride {b_nadi}. " + ("Auspicious: Nadis differ." if not has_nadi_dosha else "Same Nadi: primary dosha applies."),
    )

    # -------------------------------------------------------------------------
    # 9. MANGLIK CROSS-CHECK (from S8)
    # -------------------------------------------------------------------------
    if groom_is_manglik and bride_is_manglik:
        m_label = "Both Manglik (Mutually Cancelled)"
        m_canc = True
        m_expl = "Both charts have Kuja Dosha. Under Muhurta Chintamani v. 16, mutual Manglik placement cancels the defect."
    elif not groom_is_manglik and not bride_is_manglik:
        m_label = "Neither Manglik (Dosha Absent)"
        m_canc = True
        m_expl = "Neither chart has Kuja Dosha from Lagna or Moon."
    else:
        m_label = "Unilateral Manglik (Single Chart Only)"
        m_canc = False
        aff_native = "Groom" if groom_is_manglik else "Bride"
        m_expl = f"Kuja Dosha is present in {aff_native}'s chart only; classical mutual cancellation does not apply."

    manglik_cross = ManglikMatchCrossCheck(
        groom_is_manglik=groom_is_manglik,
        bride_is_manglik=bride_is_manglik,
        is_cancelled_mutually=m_canc,
        status_label=m_label,
        source_citation="Muhurta Chintamani Vivaha Prakarana v. 16; BPHS Ch. 81 v. 30",
        explanation=m_expl,
    )

    total_score = sum(k.points_obtained for k in kootas.values())
    percentage = (total_score / 36.0) * 100.0

    return AshtakootaMatchReport(
        groom_avakhada=g_av,
        bride_avakhada=b_av,
        kootas=kootas,
        total_score=total_score,
        max_score=36.0,
        percentage=percentage,
        manglik_cross_check=manglik_cross,
        named_settings_used={
            "vashya_variant": vashya_variant,
            "graha_maitri_variant": graha_maitri_variant,
            "scoring_system": "36-Point Ashtakoota (BPHS / Muhurta Chintamani)",
        },
    )
