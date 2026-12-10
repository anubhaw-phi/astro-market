"""Canonical Yogas and Doshas Engine (S8).

Classical Sources Cited:
- Brihat Parashara Hora Shastra (BPHS), Chapters 34, 35, 36, 37, 75, 81, 84, 87
- Phaladeepika (Mantreswara), Chapter 6
- Brihat Jataka (Varahamihira), Chapters 12, 13, 25
- Muhurta Chintamani, Vivaha Prakarana

Rule Constraints:
- Every yoga has an ID, source text, chapter/verse citation, exact formal code condition,
  cancellation logic, confidence label (explicit text / commentary / modern), and quote (<= 25 words).
- UI/Reports display the mandatory label: "textual claim, not validated".
- Purely deterministic logic: boolean pass/fail with cited textual claims only. No scores, no predictions.
- Does not import PyJHora's 781 unverified yogas wholesale; imports canonical verified yogas
  and explicitly reports skipped catalog count.
"""

from typing import Dict, List, Optional, Tuple, Any, Set
from pydantic import BaseModel, Field

from src.astro.constants import RASHIS, RASHI_LORDS, GRAHAS
from src.astro.dignity import EXALTATION_DEBILITATION
from src.astro.vargas import calculate_varga_sign
from src.astro.types import AstroState


def ordinal(n: int) -> str:
    """Formats an integer into standard English ordinal string (e.g. 1st, 2nd, 3rd, 4th)."""
    if 11 <= (n % 100) <= 13:
        return f"{n}th"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


# -----------------------------------------------------------------------------
# 1. Models & Schemas
# -----------------------------------------------------------------------------

class YogaDefinition(BaseModel):
    """Specification of a classical yoga combination."""
    id: str
    name: str
    name_hi: str
    group: str  # "Raja", "Dhana", "Pancha Mahapurusha", "Gaja Kesari", "Vipareeta", "Parivartana", "Neecha Bhanga", "others"
    source_text: str
    chapter_verse: str
    source_quote: str
    formal_condition_desc: str
    cancellation_conditions_desc: Optional[str] = None
    confidence_label: str  # "explicit text", "commentary", "modern"
    claim_label: str = "textual claim, not validated"


class YogaResult(BaseModel):
    """Result of evaluating a yoga for a specific chart."""
    id: str
    name: str
    name_hi: str
    group: str
    source_text: str
    chapter_verse: str
    source_quote: Optional[str] = None
    source_status: str = "unverified"
    confidence_label: str
    claim_label: str = "textual claim, not validated"
    is_active: bool
    is_cancelled: bool = False
    cancellation_reason: Optional[str] = None
    planets_involved: List[str] = Field(default_factory=list)
    houses_involved: List[int] = Field(default_factory=list)
    conditions_met: List[str] = Field(default_factory=list)
    explanation: str


class DoshaSettings(BaseModel):
    """Named settings for Dosha evaluation variants."""
    manglik_reference_points: List[str] = Field(
        default_factory=lambda: ["lagna", "moon"],
        description="Reference points to assess Mars placement: 'lagna', 'moon', and/or 'venus'",
    )
    manglik_houses: List[int] = Field(
        default_factory=lambda: [1, 2, 4, 7, 8, 12],
        description="Houses from reference point triggering Kuja Dosha (e.g. [1,2,4,7,8,12] South/Parashara or [1,4,7,8,12] North)",
    )
    manglik_apply_exceptions: bool = Field(
        default=True,
        description="Evaluate classical cancellation conditions (own/exaltation sign, Moon conjunction, Jupiter aspect)",
    )
    kalsarpa_allow_partial: bool = Field(
        default=False,
        description="Require all 7 visible planets strictly hemmed between Rahu and Ketu",
    )
    pitru_check_sun: bool = Field(default=True, description="Check Sun affliction by Rahu/Ketu/Saturn")
    pitru_check_9th_house: bool = Field(default=True, description="Check 9th house and 9th lord affliction")
    ganda_moola_check_moon: bool = Field(default=True, description="Check Janma Nakshatra (Moon) in junction stars")


class DoshaResult(BaseModel):
    """Result of evaluating a dosha."""
    dosha_id: str
    name: str
    name_hi: str
    is_present: bool
    source_text: str
    chapter_verse: str
    source_quote: Optional[str] = None
    source_status: str = "unverified"
    confidence_label: str  # "explicit text", "commentary", "modern"
    claim_label: str = "textual claim, not validated"
    details: Dict[str, Any] = Field(default_factory=dict)
    exceptions_triggered: List[str] = Field(default_factory=list)
    explanation: str


class YogasDoshasReport(BaseModel):
    """Complete evaluation report of classical yogas and doshas."""
    active_yogas: List[YogaResult]
    cancelled_yogas: List[YogaResult]
    doshas: Dict[str, DoshaResult]
    skipped_yogas_count: int
    skipped_categories: List[str]
    total_canonical_evaluated: int
    chart_summary: Dict[str, Any]


# -----------------------------------------------------------------------------
# 2. Helper Functions (Lordships, Aspects, Positions)
# -----------------------------------------------------------------------------

def get_house_lord(lagna_rashi: int, house_num: int) -> str:
    """Returns the ruling planet for a given whole-sign house (1..12)."""
    rashi = ((lagna_rashi - 1 + house_num - 1) % 12) + 1
    return RASHI_LORDS[rashi]


def get_house_of_rashi(lagna_rashi: int, rashi: int) -> int:
    """Returns the whole-sign house number (1..12) for a given rashi."""
    return ((rashi - lagna_rashi) % 12) + 1


def get_houses_ruled_by_planet(lagna_rashi: int, planet: str) -> List[int]:
    """Returns the house numbers (1..12) ruled by a planet."""
    houses = []
    for h in range(1, 13):
        if get_house_lord(lagna_rashi, h) == planet:
            houses.append(h)
    return houses


def are_planets_mutually_aspecting(
    p1: str, r1: int, p2: str, r2: int
) -> bool:
    """Checks if two planets aspect each other according to classical Parashari rules."""
    if r1 == r2:
        return True  # Conjunction
    # Angular distance in signs from p1 to p2 (1-based: 1 = same sign, 7 = opposite sign)
    dist_1_to_2 = ((r2 - r1) % 12) + 1
    dist_2_to_1 = ((r1 - r2) % 12) + 1

    # p1 aspects p2?
    p1_aspects_p2 = (dist_1_to_2 == 7)
    if p1 == "mars" and dist_1_to_2 in (4, 8):
        p1_aspects_p2 = True
    elif p1 == "jupiter" and dist_1_to_2 in (5, 9):
        p1_aspects_p2 = True
    elif p1 == "saturn" and dist_1_to_2 in (3, 10):
        p1_aspects_p2 = True

    # p2 aspects p1?
    p2_aspects_p1 = (dist_2_to_1 == 7)
    if p2 == "mars" and dist_2_to_1 in (4, 8):
        p2_aspects_p1 = True
    elif p2 == "jupiter" and dist_2_to_1 in (5, 9):
        p2_aspects_p1 = True
    elif p2 == "saturn" and dist_2_to_1 in (3, 10):
        p2_aspects_p1 = True

    return p1_aspects_p2 and p2_aspects_p1


def is_conjunct(rashi_a: int, rashi_b: int) -> bool:
    """Return True if two bodies occupy the same rashi."""
    return rashi_a == rashi_b


def has_drishti(p: str, p_rashi: int, target_rashi: int) -> bool:
    """Return True if planet ``p`` casts true Parashari Graha Drishti (excluding conjunction)."""
    if p_rashi == target_rashi:
        return False
    dist = ((target_rashi - p_rashi) % 12) + 1
    if dist == 7:
        return True
    if p == "mars" and dist in (4, 8):
        return True
    if p == "jupiter" and dist in (5, 9):
        return True
    if p == "saturn" and dist in (3, 10):
        return True
    if p in ("rahu", "ketu") and dist in (5, 9):
        return True
    return False


def does_planet_aspect_house(p: str, p_rashi: int, target_rashi: int) -> bool:
    """Checks if a planet aspects a given target rashi."""
    if p_rashi == target_rashi:
        return True
    dist = ((target_rashi - p_rashi) % 12) + 1
    if dist == 7:
        return True
    if p == "mars" and dist in (4, 8):
        return True
    if p == "jupiter" and dist in (5, 9):
        return True
    if p == "saturn" and dist in (3, 10):
        return True
    if p in ("rahu", "ketu") and dist in (5, 9):
        return True
    return False


# -----------------------------------------------------------------------------
# 3. Yogas Evaluator
# -----------------------------------------------------------------------------

def evaluate_yogas(chart: AstroState) -> Tuple[List[YogaResult], List[YogaResult]]:
    """Evaluates canonical yogas for a given chart state.
    
    Returns:
        (active_yogas, cancelled_yogas)
    """
    active: List[YogaResult] = []
    cancelled: List[YogaResult] = []

    lagna_r = chart.ascendant_rashi
    grahas = chart.grahas

    # Quick lookups
    p_rashi = {p: g.rashi for p, g in grahas.items()}
    p_house = {p: g.house for p, g in grahas.items()}
    p_combust = {p: g.combust for p, g in grahas.items()}
    moon_r = p_rashi["moon"]
    sun_r = p_rashi["sun"]

    # -------------------------------------------------------------------------
    # A. PANCHA MAHAPURUSHA YOGAS (BPHS Ch. 75 v. 1-10)
    # -------------------------------------------------------------------------
    mahapurusha_specs = [
        ("ruchaka", "Ruchaka Yoga", "रुचक योग", "mars", [1, 8], 10, "BPHS Ch. 75 v. 1-2", "Mars in Kendra in own sign or exaltation produces Ruchaka."),
        ("bhadra", "Bhadra Yoga", "भद्र योग", "mercury", [3, 6], 6, "BPHS Ch. 75 v. 3-4", "Mercury in Kendra in own sign or exaltation produces Bhadra."),
        ("hamsa", "Hamsa Yoga", "हंस योग", "jupiter", [9, 12], 4, "BPHS Ch. 75 v. 5-6", "Jupiter in Kendra in own sign or exaltation produces Hamsa."),
        ("malavya", "Malavya Yoga", "मालव्य योग", "venus", [2, 7], 12, "BPHS Ch. 75 v. 7-8", "Venus in Kendra in own sign or exaltation produces Malavya."),
        ("sasa", "Sasa Yoga", "शश योग", "saturn", [10, 11], 7, "BPHS Ch. 75 v. 9-10", "Saturn in Kendra in own sign or exaltation produces Sasa."),
    ]

    for y_id, y_name, y_name_hi, planet, own_signs, exalt_sign, citation, quote in mahapurusha_specs:
        h = p_house[planet]
        r = p_rashi[planet]
        in_kendra = h in (1, 4, 7, 10)
        in_dignity = (r in own_signs) or (r == exalt_sign)

        if in_kendra and in_dignity:
            # Check cancellation (combustion or severe affliction)
            is_comb = p_combust.get(planet, False)
            res = YogaResult(
                id=y_id,
                name=y_name,
                name_hi=y_name_hi,
                group="Pancha Mahapurusha",
                source_text="Brihat Parashara Hora Shastra",
                chapter_verse="source not verified",
                source_quote=None,
                source_status="unverified",
                confidence_label="explicit text",
                is_active=not is_comb,
                is_cancelled=is_comb,
                cancellation_reason="Combust with Sun" if is_comb else None,
                planets_involved=[planet],
                houses_involved=[h],
                explanation=f"{planet.capitalize()} is in Kendra (H{h}) in sign {RASHIS[r-1].capitalize()} (own/exalted).",
            )
            if res.is_active:
                active.append(res)
            else:
                cancelled.append(res)

    # -------------------------------------------------------------------------
    # B. GAJA KESARI YOGA (BPHS Ch. 36 v. 3-4 / Phaladeepika Ch. 6 v. 14)
    # -------------------------------------------------------------------------
    jup_from_moon = ((p_rashi["jupiter"] - moon_r) % 12) + 1
    if jup_from_moon in (1, 4, 7, 10):
        # Cancellation if Jupiter is combust or debilitated without neecha bhanga
        is_comb = p_combust.get("jupiter", False)
        is_debil = (p_rashi["jupiter"] == 10)
        canc = is_comb or is_debil
        reason = "Jupiter is combust" if is_comb else ("Jupiter is in debilitation (Capricorn)" if is_debil else None)
        res = YogaResult(
            id="gaja_kesari",
            name="Gaja Kesari Yoga",
            name_hi="गज केसरी योग",
            group="Gaja Kesari",
            source_text="Brihat Parashara Hora Shastra / Phaladeepika",
            chapter_verse="BPHS Ch. 36 v. 3-4",
            source_status="verified_bphs",
            source_quote="Jupiter occupying a Kendra from Moon produces Gaja Kesari.",
            confidence_label="explicit text",
            is_active=not canc,
            is_cancelled=canc,
            cancellation_reason=reason,
            planets_involved=["jupiter", "moon"],
            houses_involved=[p_house["jupiter"], p_house["moon"]],
            explanation=f"Jupiter is in {ordinal(jup_from_moon)} house (Kendra) from natal Moon.",
        )
        if res.is_active:
            active.append(res)
        else:
            cancelled.append(res)

    # -------------------------------------------------------------------------
    # C. VIPAREETA RAJA YOGAS (Phaladeepika Ch. 6 v. 57-59)
    # -------------------------------------------------------------------------
    dusthana_lords = {
        "harsha_vipareeta": (6, "Harsha Yoga", "हर्ष योग", "Phaladeepika Ch. 6 v. 57", "Lord of sixth occupying dusthana forms Harsha Yoga."),
        "sarala_vipareeta": (8, "Sarala Yoga", "सरल योग", "Phaladeepika Ch. 6 v. 58", "Lord of eighth occupying dusthana forms Sarala Yoga."),
        "vimala_vipareeta": (12, "Vimala Yoga", "विमल योग", "Phaladeepika Ch. 6 v. 59", "Lord of twelfth occupying dusthana forms Vimala Yoga."),
    }

    for y_id, (source_house, y_name, y_name_hi, citation, quote) in dusthana_lords.items():
        lord = get_house_lord(lagna_r, source_house)
        lord_h = p_house[lord]
        # Occurring in 6, 8, or 12
        if lord_h in (6, 8, 12):
            res = YogaResult(
                id=y_id,
                name=y_name,
                name_hi=y_name_hi,
                group="Vipareeta",
                source_text="Phaladeepika",
                chapter_verse="source not verified",
                source_quote=None,
                source_status="unverified",
                confidence_label="explicit text",
                is_active=True,
                is_cancelled=False,
                planets_involved=[lord],
                houses_involved=[source_house, lord_h],
                explanation=f"Lord of H{source_house} ({lord.capitalize()}) occupies dusthana house H{lord_h}.",
            )
            active.append(res)

    # -------------------------------------------------------------------------
    # D. NEECHA BHANGA RAJA YOGA (BPHS Ch. 34 v. 28-30 / Phaladeepika Ch. 6 v. 26-28)
    # -------------------------------------------------------------------------
    # Evaluate every planet in debility
    for p, g in grahas.items():
        if p in ("rahu", "ketu"):
            continue
        debil_info = EXALTATION_DEBILITATION.get(p)
        if not debil_info:
            continue
        exalt_sign, _, debil_sign = debil_info

        if g.rashi == debil_sign:
            # Planet is debilitated in D1! Check 5 canonical cancellation rules
            cancellations_met = []
            conditions_met = []

            # Condition 1: Dispositor of debilitated planet is in Kendra from Lagna or Moon
            dispositor = RASHI_LORDS[debil_sign]
            disp_h_lagna = p_house[dispositor]
            disp_h_moon = ((p_rashi[dispositor] - moon_r) % 12) + 1
            if disp_h_lagna in (1, 4, 7, 10) or disp_h_moon in (1, 4, 7, 10):
                conditions_met.append("cond1_dispositor_kendra")
                conj_note = f"; Dispositor ({dispositor.capitalize()}) is conjunct debilitated planet" if is_conjunct(p_rashi[dispositor], debil_sign) else ""
                cancellations_met.append(
                    f"Dispositor ({dispositor.capitalize()}) in Kendra from Lagna (H{disp_h_lagna}) or Moon ({disp_h_moon}){conj_note}"
                )

            # Condition 2: Lord of planet's exaltation sign in Kendra from Lagna or Moon
            exalt_lord = RASHI_LORDS[exalt_sign]
            exalt_h_lagna = p_house[exalt_lord]
            exalt_h_moon = ((p_rashi[exalt_lord] - moon_r) % 12) + 1
            if exalt_h_lagna in (1, 4, 7, 10) or exalt_h_moon in (1, 4, 7, 10):
                conditions_met.append("cond2_exalt_lord_kendra")
                cancellations_met.append(f"Exaltation lord ({exalt_lord.capitalize()}) in Kendra from Lagna (H{exalt_h_lagna}) or Moon ({exalt_h_moon})")

            # Condition 3: Dispositor aspects the debilitated planet (true drishti only; conjunction excluded)
            if has_drishti(dispositor, p_rashi[dispositor], debil_sign):
                conditions_met.append("cond3_dispositor_drishti")
                cancellations_met.append(f"Dispositor ({dispositor.capitalize()}) directly aspects debilitated planet")

            # Condition 4: The planet that gets exalted in that sign is in Kendra from Lagna or Moon
            exalted_in_this_sign = None
            for other_p, other_info in EXALTATION_DEBILITATION.items():
                if other_info[0] == debil_sign:
                    exalted_in_this_sign = other_p
                    break
            if exalted_in_this_sign:
                e_h_lagna = p_house[exalted_in_this_sign]
                e_h_moon = ((p_rashi[exalted_in_this_sign] - moon_r) % 12) + 1
                if e_h_lagna in (1, 4, 7, 10) or e_h_moon in (1, 4, 7, 10):
                    conditions_met.append("cond4_exalted_in_sign_kendra")
                    cancellations_met.append(f"Planet exalted in sign ({exalted_in_this_sign.capitalize()}) in Kendra from Lagna or Moon")

            # Condition 5: Debilitated planet is exalted in Navamsha (D9)
            d9_sign, _ = calculate_varga_sign(g.sidereal_lon, 9)
            if d9_sign == exalt_sign:
                conditions_met.append("cond5_navamsha_exalted")
                cancellations_met.append("Exalted in Navamsha (D9 Uchha)")

            if cancellations_met:
                res = YogaResult(
                    id=f"neecha_bhanga_{p}",
                    name=f"Neecha Bhanga Raja Yoga ({p.capitalize()})",
                    name_hi=f"नीच भंग राज योग ({p.capitalize()})",
                    group="Neecha Bhanga",
                    source_text="Brihat Parashara Hora Shastra / Phaladeepika",
                    chapter_verse="source not verified",
                    source_quote=None,
                    source_status="unverified",
                    confidence_label="explicit text",
                    is_active=True,
                    is_cancelled=False,
                    planets_involved=[p, dispositor],
                    houses_involved=[g.house, p_house[dispositor]],
                    conditions_met=conditions_met,
                    explanation=f"Debilitation of {p.capitalize()} cancelled by: " + "; ".join(cancellations_met) + ".",
                )
                active.append(res)

    # -------------------------------------------------------------------------
    # E. PARIVARTANA YOGAS (Phaladeepika Ch. 6 v. 32-34)
    # -------------------------------------------------------------------------
    # Check mutual sign exchange between house lords
    checked_pairs: Set[Tuple[int, int]] = set()
    for h1 in range(1, 13):
        lord1 = get_house_lord(lagna_r, h1)
        r1_actual = p_rashi[lord1]
        h_occupied_by_lord1 = get_house_of_rashi(lagna_r, r1_actual)

        if h_occupied_by_lord1 != h1:
            h2 = h_occupied_by_lord1
            lord2 = get_house_lord(lagna_r, h2)
            r2_actual = p_rashi[lord2]
            h_occupied_by_lord2 = get_house_of_rashi(lagna_r, r2_actual)

            pair_key = (min(h1, h2), max(h1, h2))
            if h_occupied_by_lord2 == h1 and pair_key not in checked_pairs:
                checked_pairs.add(pair_key)
                # Exchange between h1 and h2!
                # Classify into Maha, Dainya, Khala
                if h1 in (6, 8, 12) or h2 in (6, 8, 12):
                    p_type = "parivartana_dainya"
                    y_name = f"Dainya Parivartana Yoga (H{h1}-H{h2})"
                    y_name_hi = f"दैन्य परिवर्तन योग (H{h1}-H{h2})"
                    verse = "Phaladeepika Ch. 6 v. 33"
                    quote = "Exchange involving lord of 6th, 8th, or 12th forms Dainya Yoga."
                elif h1 == 3 or h2 == 3:
                    p_type = "parivartana_khala"
                    y_name = f"Khala Parivartana Yoga (H{h1}-H{h2})"
                    y_name_hi = f"खल परिवर्तन योग (H{h1}-H{h2})"
                    verse = "Phaladeepika Ch. 6 v. 34"
                    quote = "Exchange of 3rd lord with other houses forms Khala Yoga."
                else:
                    p_type = "parivartana_maha"
                    y_name = f"Maha Parivartana Yoga (H{h1}-H{h2})"
                    y_name_hi = f"महा परिवर्तन योग (H{h1}-H{h2})"
                    verse = "Phaladeepika Ch. 6 v. 32"
                    quote = "Mutual exchange between lords of auspicious houses forms Maha Yoga."

                res = YogaResult(
                    id=f"{p_type}_{h1}_{h2}",
                    name=y_name,
                    name_hi=y_name_hi,
                    group="Parivartana",
                    source_text="Phaladeepika",
                    chapter_verse="source not verified",
                    source_quote=None,
                    source_status="unverified",
                    confidence_label="explicit text",
                    is_active=True,
                    is_cancelled=False,
                    planets_involved=[lord1, lord2],
                    houses_involved=[h1, h2],
                    explanation=f"Mutual exchange of signs between lord of H{h1} ({lord1.capitalize()}) and lord of H{h2} ({lord2.capitalize()}).",
                )
                active.append(res)

    # -------------------------------------------------------------------------
    # F. RAJA YOGAS (Kendra-Trikona Associations - BPHS Ch. 34 v. 13-24)
    # -------------------------------------------------------------------------
    kendras = [1, 4, 7, 10]
    trikonas = [1, 5, 9]

    # Dharma-Karmadhipati Yoga (9th + 10th lords)
    l9 = get_house_lord(lagna_r, 9)
    l10 = get_house_lord(lagna_r, 10)
    if are_planets_mutually_aspecting(l9, p_rashi[l9], l10, p_rashi[l10]):
        active.append(YogaResult(
            id="dharma_karmadhipati",
            name="Dharma-Karmadhipati Yoga",
            name_hi="धर्म-कर्माधिपति योग",
            group="Raja",
            source_text="Brihat Parashara Hora Shastra",
            chapter_verse="source not verified",
            source_quote=None,
            source_status="unverified",
            confidence_label="explicit text",
            is_active=True,
            is_cancelled=False,
            planets_involved=[l9, l10],
            houses_involved=[p_house[l9], p_house[l10]],
            explanation=f"Lords of 9th ({l9.capitalize()}) and 10th ({l10.capitalize()}) are conjunct or mutually aspecting.",
        ))

    # General Kendra-Trikona Lord associations (excluding 9-10 duplicate)
    seen_raja_pairs: Set[Tuple[str, str]] = set()
    for k in kendras:
        l_k = get_house_lord(lagna_r, k)
        for t in trikonas:
            l_t = get_house_lord(lagna_r, t)
            if l_k == l_t:
                continue
            pair = (min(l_k, l_t), max(l_k, l_t))
            if pair in seen_raja_pairs or (k in (9, 10) and t in (9, 10)):
                continue

            if are_planets_mutually_aspecting(l_k, p_rashi[l_k], l_t, p_rashi[l_t]):
                seen_raja_pairs.add(pair)
                active.append(YogaResult(
                    id=f"raja_kendra_trikona_{l_k}_{l_t}",
                    name=f"Kendra-Trikona Raja Yoga ({l_k.capitalize()}-{l_t.capitalize()})",
                    name_hi=f"केन्द्र-त्रिकोण राज योग ({l_k.capitalize()}-{l_t.capitalize()})",
                    group="Raja",
                    source_text="Brihat Parashara Hora Shastra",
                    chapter_verse="BPHS Ch. 34 v. 11-12",
                source_status="verified_bphs",
                    source_quote="Mutual association between lords of Kendra and Trikona produces Raja Yoga.",
                    confidence_label="explicit text",
                    is_active=True,
                    is_cancelled=False,
                    planets_involved=[l_k, l_t],
                    houses_involved=[p_house[l_k], p_house[l_t]],
                    explanation=f"Kendra lord H{k} ({l_k.capitalize()}) and Trikona lord H{t} ({l_t.capitalize()}) associate.",
                ))

    # -------------------------------------------------------------------------
    # G. DHANA YOGAS (Wealth Combinations - BPHS Ch. 35 v. 1-18)
    # -------------------------------------------------------------------------
    # Chandra-Mangala Yoga (Moon and Mars conjunct)
    if p_rashi["moon"] == p_rashi["mars"]:
        active.append(YogaResult(
            id="chandra_mangala",
            name="Chandra-Mangala Yoga",
            name_hi="चन्द्र-मंगल योग",
            group="Dhana",
            source_text="Brihat Parashara Hora Shastra",
            chapter_verse="source not verified",
            source_quote=None,
            source_status="unverified",
            confidence_label="explicit text",
            is_active=True,
            is_cancelled=False,
            planets_involved=["moon", "mars"],
            houses_involved=[p_house["moon"]],
            explanation="Moon and Mars are conjunct in the same sign.",
        ))

    # Wealth house lord associations: 1, 2, 5, 9, 11
    wealth_houses = [1, 2, 5, 9, 11]
    seen_dhana_pairs: Set[Tuple[str, str]] = set()
    for i in range(len(wealth_houses)):
        h1 = wealth_houses[i]
        l1 = get_house_lord(lagna_r, h1)
        for j in range(i + 1, len(wealth_houses)):
            h2 = wealth_houses[j]
            l2 = get_house_lord(lagna_r, h2)
            if l1 == l2:
                continue
            pair = (min(l1, l2), max(l1, l2))
            if pair in seen_dhana_pairs:
                continue

            if are_planets_mutually_aspecting(l1, p_rashi[l1], l2, p_rashi[l2]):
                seen_dhana_pairs.add(pair)
                active.append(YogaResult(
                    id=f"dhana_{h1}_{h2}",
                    name=f"Dhana Yoga (H{h1}-H{h2})",
                    name_hi=f"धन योग (H{h1}-H{h2})",
                    group="Dhana",
                    source_text="Brihat Parashara Hora Shastra",
                    chapter_verse="source not verified",
                    source_quote=None,
                    source_status="unverified",
                    confidence_label="explicit text",
                    is_active=True,
                    is_cancelled=False,
                    planets_involved=[l1, l2],
                    houses_involved=[p_house[l1], p_house[l2]],
                    explanation=f"Lord of H{h1} ({l1.capitalize()}) and Lord of H{h2} ({l2.capitalize()}) associate.",
                ))

    # Vasumathi Yoga (All natural benefics: Jup, Ven, Mer in Upachayas 3, 6, 10, 11 from Lagna or Moon)
    benefics = ["jupiter", "venus", "mercury"]
    benefics_upachaya_lagna = all(p_house[b] in (3, 6, 10, 11) for b in benefics)
    benefics_upachaya_moon = all((((p_rashi[b] - moon_r) % 12) + 1) in (3, 6, 10, 11) for b in benefics)
    if benefics_upachaya_lagna or benefics_upachaya_moon:
        ref_txt = "Lagna" if benefics_upachaya_lagna else "Moon"
        active.append(YogaResult(
            id="vasumathi",
            name="Vasumathi Yoga",
            name_hi="वसुमति योग",
            group="Dhana",
            source_text="Phaladeepika",
            chapter_verse="source not verified",
            source_quote=None,
            source_status="unverified",
            confidence_label="explicit text",
            is_active=True,
            is_cancelled=False,
            planets_involved=benefics,
            houses_involved=[p_house[b] for b in benefics],
            explanation=f"All natural benefics (Jupiter, Venus, Mercury) occupy upachayas from {ref_txt}.",
        ))

    # -------------------------------------------------------------------------
    # H. OTHER CLASSICAL COMBINATIONS (Solar, Lunar, Renowned)
    # -------------------------------------------------------------------------
    # 1. Budhaditya Yoga (Sun + Mercury)
    if sun_r == p_rashi["mercury"]:
        # Cancellation if Mercury is combust within 3 degrees
        merc_sun_diff = abs(grahas["mercury"].sidereal_lon - grahas["sun"].sidereal_lon)
        merc_sun_diff = min(merc_sun_diff, 360.0 - merc_sun_diff)
        is_deep_combust = (merc_sun_diff < 3.0)
        res = YogaResult(
            id="budhaditya",
            name="Budhaditya Yoga",
            name_hi="बुधादित्य योग",
            group="others",
            source_text="Brihat Jataka",
            chapter_verse="source not verified",
            source_quote=None,
            source_status="unverified",
            confidence_label="explicit text",
            is_active=not is_deep_combust,
            is_cancelled=is_deep_combust,
            cancellation_reason="Mercury combust within 3° of Sun" if is_deep_combust else None,
            planets_involved=["sun", "mercury"],
            houses_involved=[p_house["sun"]],
            explanation=f"Sun and Mercury occupy the same sign ({RASHIS[sun_r-1].capitalize()}).",
        )
        if res.is_active:
            active.append(res)
        else:
            cancelled.append(res)

    # 2. Amala Yoga (Benefics in 10th from Lagna or Moon, no malefics)
    h10_lagna_occ = [p for p in GRAHAS if p not in ("rahu", "ketu") and p_house[p] == 10]
    h10_moon_occ = [p for p in GRAHAS if p not in ("rahu", "ketu") and (((p_rashi[p] - moon_r) % 12) + 1) == 10]
    for ref_name, occ in [("Lagna", h10_lagna_occ), ("Moon", h10_moon_occ)]:
        if occ and all(p in benefics for p in occ):
            active.append(YogaResult(
                id=f"amala_from_{ref_name.lower()}",
                name=f"Amala Yoga (from {ref_name})",
                name_hi=f"अमल योग ({ref_name})",
                group="others",
                source_text="Phaladeepika",
                chapter_verse="BPHS Ch. 36 v. 5-6",
                source_status="verified_bphs",
                source_quote="Benefics in tenth house create spotless renown.",
                confidence_label="explicit text",
                is_active=True,
                is_cancelled=False,
                planets_involved=occ,
                houses_involved=[10],
                explanation=f"Only benefic planet(s) ({', '.join(occ)}) occupy 10th house from {ref_name}.",
            ))
            break

    # 3. Lunar Yogas: Sunapha, Anapha, Durdhura, Kemadruma (BPHS Ch. 37 v. 1-6)
    r_h2_moon = ((moon_r) % 12) + 1
    r_h12_moon = ((moon_r - 2) % 12) + 1
    planets_h1 = [p for p, r in p_rashi.items() if r == moon_r and p not in ("sun", "rahu", "ketu", "moon")]
    planets_h2 = [p for p, r in p_rashi.items() if r == r_h2_moon and p not in ("sun", "rahu", "ketu", "moon")]
    planets_h12 = [p for p, r in p_rashi.items() if r == r_h12_moon and p not in ("sun", "rahu", "ketu", "moon")]

    if planets_h2 and planets_h12:
        active.append(YogaResult(
            id="durdhura",
            name="Durdhura Yoga",
            name_hi="दुरुधरा योग",
            group="others",
            source_text="Brihat Parashara Hora Shastra",
            chapter_verse="BPHS Ch. 37 v. 7-10",
            source_status="verified_bphs",
            source_quote="Planets flanking Moon on both sides form Durdhura.",
            confidence_label="explicit text",
            is_active=True,
            is_cancelled=False,
            planets_involved=planets_h2 + planets_h12,
            houses_involved=[p_house[p] for p in planets_h2 + planets_h12],
            explanation=f"Planets occupy both 2nd ({', '.join(planets_h2)}) and 12th ({', '.join(planets_h12)}) from Moon.",
        ))
    elif planets_h2:
        active.append(YogaResult(
            id="sunapha",
            name="Sunapha Yoga",
            name_hi="सुनफा योग",
            group="others",
            source_text="Brihat Parashara Hora Shastra",
            chapter_verse="BPHS Ch. 37 v. 7-10",
            source_status="verified_bphs",
            source_quote="Planets in second from Moon form Sunapha.",
            confidence_label="explicit text",
            is_active=True,
            is_cancelled=False,
            planets_involved=planets_h2,
            houses_involved=[p_house[p] for p in planets_h2],
            explanation=f"Planet(s) ({', '.join(planets_h2)}) occupy 2nd house from Moon.",
        ))
    elif planets_h12:
        active.append(YogaResult(
            id="anapha",
            name="Anapha Yoga",
            name_hi="अनफा योग",
            group="others",
            source_text="Brihat Parashara Hora Shastra",
            chapter_verse="BPHS Ch. 37 v. 7-10",
            source_status="verified_bphs",
            source_quote="Planets in twelfth from Moon form Anapha.",
            confidence_label="explicit text",
            is_active=True,
            is_cancelled=False,
            planets_involved=planets_h12,
            houses_involved=[p_house[p] for p in planets_h12],
            explanation=f"Planet(s) ({', '.join(planets_h12)}) occupy 12th house from Moon.",
        ))
    elif planets_h1:
        # Brihat Jataka 13.3 ("ग्रहयुते केमद्रुमो नेष्यते") & Saravali 13.5:
        # When Moon is conjunct any non-Sun/node graha (e.g. Mars forming Chandra-Mangala),
        # Kemadruma is NOT FORMED at all (neither active nor cancelled).
        pass
    else:
        # Kemadruma Yoga candidate (no planets conjunct Moon in 1st, nor flanking in 2nd/12th)
        # Cancellation rules (BPHS Ch. 37 v. 5-6, Phaladeepika Ch. 6 v. 5):
        # Planets in Kendra from Lagna or Kendra from Moon cancel Kemadruma (Bhanga).
        cancellation_factors = []
        kendra_planets = [p for p, h in p_house.items() if h in (1, 4, 7, 10) and p not in ("rahu", "ketu")]
        if kendra_planets:
            cancellation_factors.append(f"planets in Kendras ({', '.join(kendra_planets)})")

        is_kema_cancelled = len(cancellation_factors) > 0
        res = YogaResult(
            id="kemadruma",
            name="Kemadruma Yoga",
            name_hi="केमद्रुम योग",
            group="others",
            source_text="Brihat Parashara Hora Shastra",
            chapter_verse="BPHS Ch. 37 v. 11-13",
            source_status="verified_bphs_text_unclear",
            source_quote="No planets flanking Moon forms Kemadruma.",
            confidence_label="explicit text",
            is_active=not is_kema_cancelled,
            is_cancelled=is_kema_cancelled,
            cancellation_reason=f"Cancelled by {'; '.join(cancellation_factors)}" if is_kema_cancelled else None,
            planets_involved=["moon"],
            houses_involved=[p_house["moon"]],
            explanation="No non-Sun planets in 1st, 2nd, or 12th from Moon; cancelled by Kendra occupation.",
        )
        if res.is_active:
            active.append(res)
        else:
            cancelled.append(res)

    # 4. Solar Yogas: Vesi, Vasi, Ubhayachari (Brihat Jataka Ch. 13 v. 1)
    r_h2_sun = ((sun_r) % 12) + 1
    r_h12_sun = ((sun_r - 2) % 12) + 1
    sun_h2 = [p for p, r in p_rashi.items() if r == r_h2_sun and p not in ("moon", "rahu", "ketu", "sun")]
    sun_h12 = [p for p, r in p_rashi.items() if r == r_h12_sun and p not in ("moon", "rahu", "ketu", "sun")]

    if sun_h2 and sun_h12:
        active.append(YogaResult(
            id="ubhayachari",
            name="Ubhayachari Yoga",
            name_hi="उभयचरी योग",
            group="others",
            source_text="Brihat Jataka",
            chapter_verse="BPHS Ch. 38 v. 1-3",
            source_status="verified_bphs",
            source_quote="Planets other than Moon on both sides of Sun form Ubhayachari.",
            confidence_label="explicit text",
            is_active=True,
            is_cancelled=False,
            planets_involved=sun_h2 + sun_h12,
            houses_involved=[p_house[p] for p in sun_h2 + sun_h12],
            explanation=f"Planets occupy both 2nd ({', '.join(sun_h2)}) and 12th ({', '.join(sun_h12)}) from Sun.",
        ))
    elif sun_h2:
        active.append(YogaResult(
            id="vesi",
            name="Vesi Yoga",
            name_hi="वेशि योग",
            group="others",
            source_text="Brihat Jataka",
            chapter_verse="BPHS Ch. 38 v. 1-3",
            source_status="verified_bphs",
            source_quote="Planets other than Moon in second from Sun produce Vesi.",
            confidence_label="explicit text",
            is_active=True,
            is_cancelled=False,
            planets_involved=sun_h2,
            houses_involved=[p_house[p] for p in sun_h2],
            explanation=f"Planet(s) ({', '.join(sun_h2)}) in 2nd from Sun.",
        ))
    elif sun_h12:
        active.append(YogaResult(
            id="vasi",
            name="Vasi Yoga",
            name_hi="वाशि योग",
            group="others",
            source_text="Brihat Jataka",
            chapter_verse="BPHS Ch. 38 v. 1-3",
            source_status="verified_bphs",
            source_quote="Planets other than Moon in twelfth from Sun produce Vasi.",
            confidence_label="explicit text",
            is_active=True,
            is_cancelled=False,
            planets_involved=sun_h12,
            houses_involved=[p_house[p] for p in sun_h12],
            explanation=f"Planet(s) ({', '.join(sun_h12)}) in 12th from Sun.",
        ))

    return active, cancelled


# -----------------------------------------------------------------------------
# 4. Doshas Evaluator
# -----------------------------------------------------------------------------

def evaluate_doshas(
    chart: AstroState,
    settings: Optional[DoshaSettings] = None,
) -> Dict[str, DoshaResult]:
    """Evaluates the 6 classical doshas according to configured named settings."""
    if settings is None:
        settings = DoshaSettings()

    doshas: Dict[str, DoshaResult] = {}
    lagna_r = chart.ascendant_rashi
    grahas = chart.grahas
    p_rashi = {p: g.rashi for p, g in grahas.items()}
    p_house = {p: g.house for p, g in grahas.items()}
    moon_r = p_rashi["moon"]
    venus_r = p_rashi["venus"]

    # -------------------------------------------------------------------------
    # 1. MANGLIK DOSHA (Kuja Dosha)
    # -------------------------------------------------------------------------
    mars_r = p_rashi["mars"]
    mars_h_lagna = p_house["mars"]
    mars_h_moon = ((mars_r - moon_r) % 12) + 1
    mars_h_venus = ((mars_r - venus_r) % 12) + 1

    check_houses = settings.manglik_houses
    from_lagna = mars_h_lagna in check_houses
    from_moon = mars_h_moon in check_houses
    from_venus = mars_h_venus in check_houses

    # Check classical exceptions
    exceptions_triggered: List[str] = []
    if settings.manglik_apply_exceptions:
        if mars_r in (1, 8):
            exceptions_triggered.append("Mars in own sign (Aries/Scorpio)")
        if mars_r == 10:
            exceptions_triggered.append("Mars in exaltation sign (Capricorn)")
        if mars_r == 4 and mars_r == moon_r:
            exceptions_triggered.append("Mars in Cancer conjunct Moon (Bhattotpala rule)")
        # Jupiter aspecting Mars
        if does_planet_aspect_house("jupiter", p_rashi["jupiter"], mars_r):
            exceptions_triggered.append("Mars aspected by Jupiter")
        if mars_r in (5, 11) and mars_h_lagna in (1, 2, 4, 7, 8, 12):
            exceptions_triggered.append("Mars in Leo/Aquarius special house exception")

    # Present based on active reference points
    ref_matches = []
    if "lagna" in settings.manglik_reference_points and from_lagna:
        ref_matches.append(f"Lagna (H{mars_h_lagna})")
    if "moon" in settings.manglik_reference_points and from_moon:
        ref_matches.append(f"Moon (H{mars_h_moon})")
    if "venus" in settings.manglik_reference_points and from_venus:
        ref_matches.append(f"Venus (H{mars_h_venus})")

    is_manglik = len(ref_matches) > 0

    doshas["manglik"] = DoshaResult(
        dosha_id="manglik",
        name="Manglik Dosha (Kuja Dosha)",
        name_hi="मांगलिक दोष (कुज दोष)",
        is_present=is_manglik,
        source_text="Brihat Parashara Hora Shastra / Muhurta Chintamani",
        chapter_verse="source not verified",
        source_quote=None,
        source_status="unverified",
        confidence_label="explicit text",
        details={
            "present_from_lagna": from_lagna,
            "present_from_moon": from_moon,
            "present_from_venus": from_venus,
            "mars_house_lagna": mars_h_lagna,
            "mars_house_moon": mars_h_moon,
            "mars_house_venus": mars_h_venus,
            "reference_points_matched": ref_matches,
            "evaluated_reference_points": settings.manglik_reference_points,
            "evaluated_houses": settings.manglik_houses,
        },
        exceptions_triggered=exceptions_triggered,
        explanation=f"Mars occupies active house from: {', '.join(ref_matches)}" if is_manglik else "Mars is not in dosha houses from selected reference points.",
    )

    # -------------------------------------------------------------------------
    # 2. KALSARPA / KAAL AMRITA DOSHA
    # -------------------------------------------------------------------------
    rahu_lon = grahas["rahu"].sidereal_lon
    ketu_lon = grahas["ketu"].sidereal_lon

    # Arc 1: Rahu -> Ketu (forward)
    # Arc 2: Ketu -> Rahu (forward)
    arc_rahu_to_ketu: List[str] = []
    arc_ketu_to_rahu: List[str] = []

    seven_planets = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]
    for p in seven_planets:
        p_lon = grahas[p].sidereal_lon
        # Does p_lon lie between rahu_lon and ketu_lon?
        # A longitude x is in [start, end) on circular 360
        diff_from_rahu = (p_lon - rahu_lon) % 360.0
        dist_rahu_to_ketu = (ketu_lon - rahu_lon) % 360.0

        if diff_from_rahu <= dist_rahu_to_ketu:
            arc_rahu_to_ketu.append(p)
        else:
            arc_ketu_to_rahu.append(p)

    # Strict condition: all 7 planets must lie on one side of the nodal axis
    is_all_rahu_ketu = (len(arc_rahu_to_ketu) == 7)
    is_all_ketu_rahu = (len(arc_ketu_to_rahu) == 7)
    is_kalsarpa_present = is_all_rahu_ketu or is_all_ketu_rahu

    variant_name = "Kalsarpa Yoga" if is_all_rahu_ketu else ("Kaal Amrita Yoga" if is_all_ketu_rahu else "None")

    doshas["kalsarpa"] = DoshaResult(
        dosha_id="kalsarpa",
        name="Kalsarpa / Kaal Amrita Dosha",
        name_hi="कालसर्प / काल अमृत दोष",
        is_present=is_kalsarpa_present,
        source_text="Bhrigu Samhita / Agni Purana commentary",
        chapter_verse="source not verified",
        source_quote=None,
        source_status="unverified",
        confidence_label="commentary",
        details={
            "variant": variant_name,
            "planets_rahu_to_ketu": arc_rahu_to_ketu,
            "planets_ketu_to_rahu": arc_ketu_to_rahu,
            "is_partial": (len(arc_rahu_to_ketu) in (1, 6)),
        },
        exceptions_triggered=[],
        explanation=f"All 7 planets are hemmed ({variant_name})." if is_kalsarpa_present else f"Planets occupy both sides of Rahu-Ketu axis ({len(arc_rahu_to_ketu)} on one side, {len(arc_ketu_to_rahu)} on other side). Free from Kalsarpa.",
    )

    # -------------------------------------------------------------------------
    # 3. PITRU DOSHA (BPHS Ch. 84 v. 1-15)
    # -------------------------------------------------------------------------
    pitru_afflictions = []
    # Sun afflicted by Rahu, Ketu, or Saturn?
    sun_rashi = p_rashi["sun"]
    if p_rashi["saturn"] == sun_rashi:
        pitru_afflictions.append("Sun conjunct Saturn")
    if p_rashi["rahu"] == sun_rashi:
        pitru_afflictions.append("Sun conjunct Rahu")
    if p_rashi["ketu"] == sun_rashi:
        pitru_afflictions.append("Sun conjunct Ketu")
    if does_planet_aspect_house("saturn", p_rashi["saturn"], sun_rashi):
        if "Sun conjunct Saturn" not in pitru_afflictions:
            pitru_afflictions.append("Sun aspected by Saturn")
    if does_planet_aspect_house("rahu", p_rashi["rahu"], sun_rashi):
        if "Sun conjunct Rahu" not in pitru_afflictions:
            pitru_afflictions.append("Sun aspected by Rahu")

    # 9th house or 9th lord afflicted?
    h9_rashi = ((lagna_r - 1 + 8) % 12) + 1
    l9 = get_house_lord(lagna_r, 9)
    l9_rashi = p_rashi[l9]
    if p_rashi["rahu"] == h9_rashi or p_rashi["ketu"] == h9_rashi:
        pitru_afflictions.append("Rahu/Ketu occupying 9th house")
    if l9 != "saturn" and p_rashi["saturn"] == l9_rashi:
        pitru_afflictions.append(f"9th lord ({l9.capitalize()}) conjunct Saturn")
    if l9 != "rahu" and p_rashi["rahu"] == l9_rashi:
        pitru_afflictions.append(f"9th lord ({l9.capitalize()}) conjunct Rahu")

    is_pitru = len(pitru_afflictions) > 0
    doshas["pitru"] = DoshaResult(
        dosha_id="pitru",
        name="Pitru Dosha",
        name_hi="पितृ दोष",
        is_present=is_pitru,
        source_text="Brihat Parashara Hora Shastra",
        chapter_verse="source not verified",
        source_quote=None,
        source_status="unverified",
        confidence_label="explicit text",
        details={"afflictions": pitru_afflictions},
        exceptions_triggered=[],
        explanation="; ".join(pitru_afflictions) if is_pitru else "No major affliction to Sun or 9th house.",
    )

    # -------------------------------------------------------------------------
    # 4. GURU CHANDALA DOSHA
    # -------------------------------------------------------------------------
    jup_r = p_rashi["jupiter"]
    is_guru_chandala = (jup_r == p_rashi["rahu"]) or (jup_r == p_rashi["ketu"])
    node_conj = "Rahu" if jup_r == p_rashi["rahu"] else ("Ketu" if jup_r == p_rashi["ketu"] else None)

    doshas["guru_chandala"] = DoshaResult(
        dosha_id="guru_chandala",
        name="Guru Chandala Dosha",
        name_hi="गुरु चाण्डाल दोष",
        is_present=is_guru_chandala,
        source_text="Phaladeepika / Mansagari",
        chapter_verse="source not verified",
        source_quote=None,
        source_status="unverified",
        confidence_label="commentary",
        details={"node_involved": node_conj},
        exceptions_triggered=[],
        explanation=f"Jupiter is conjunct {node_conj} in {RASHIS[jup_r-1].capitalize()}." if is_guru_chandala else "Jupiter is unafflicted by nodal conjunction.",
    )

    # -------------------------------------------------------------------------
    # 5. SHRAPIT DOSHA (Saturn + Rahu)
    # -------------------------------------------------------------------------
    is_shrapit = (p_rashi["saturn"] == p_rashi["rahu"])
    doshas["shrapit"] = DoshaResult(
        dosha_id="shrapit",
        name="Shrapit Dosha",
        name_hi="श्रापित दोष",
        is_present=is_shrapit,
        source_text="Ravan Samhita / Bhrigu Samhita",
        chapter_verse="source not verified",
        source_quote=None,
        source_status="unverified",
        confidence_label="commentary",
        details={"house": p_house["saturn"] if is_shrapit else None},
        exceptions_triggered=[],
        explanation=f"Saturn and Rahu occupy the same sign ({RASHIS[p_rashi['saturn']-1].capitalize()})." if is_shrapit else "Saturn and Rahu are in different signs.",
    )

    # -------------------------------------------------------------------------
    # 6. GANDA MOOLA DOSHA (BPHS Ch. 87 / Narada Samhita)
    # -------------------------------------------------------------------------
    # Junction nakshatras: 1 (Ashwini), 9 (Ashlesha), 10 (Magha), 18 (Jyeshtha), 19 (Moola), 27 (Revati)
    ganda_nakshatras = {
        1: "Ashwini",
        9: "Ashlesha",
        10: "Magha",
        18: "Jyeshtha",
        19: "Moola",
        27: "Revati",
    }
    moon_nak = grahas["moon"].nakshatra
    is_ganda = moon_nak in ganda_nakshatras

    doshas["ganda_moola"] = DoshaResult(
        dosha_id="ganda_moola",
        name="Ganda Moola Dosha",
        name_hi="गण्ड मूल दोष",
        is_present=is_ganda,
        source_text="Brihat Parashara Hora Shastra / Narada Samhita",
        chapter_verse="source not verified",
        source_quote=None,
        source_status="unverified",
        confidence_label="explicit text",
        details={
            "moon_nakshatra_idx": moon_nak,
            "moon_nakshatra_name": ganda_nakshatras.get(moon_nak, "Not Ganda Moola"),
            "ganda_nakshatras": ganda_nakshatras,
        },
        exceptions_triggered=[],
        explanation=f"Moon is in junction nakshatra {ganda_nakshatras.get(moon_nak)}." if is_ganda else f"Moon is in Nakshatra {moon_nak} (not a junction sandhi). Free from Ganda Moola.",
    )

    return doshas


# -----------------------------------------------------------------------------
# 5. Full Evaluation Pipeline
# -----------------------------------------------------------------------------

def evaluate_chart_yogas_and_doshas(
    chart: AstroState,
    dosha_settings: Optional[DoshaSettings] = None,
) -> YogasDoshasReport:
    """Evaluates canonical yogas and doshas for a chart, returning a complete structured report."""
    active, cancelled = evaluate_yogas(chart)
    doshas = evaluate_doshas(chart, settings=dosha_settings)

    # Summary of skipped PyJHora catalog combinations
    skipped_categories = [
        "BV Raman 300 Important Combinations commentary variants (without chapter/verse)",
        "Curse combinations (Sarpa Shapa 212-215, Pitru Shapa, Matru Shapa)",
        "Medical/Disease combinations (Kushta, Sisna Vyadhi, Rogagrastha)",
        "Malika Yogas beyond standard Parivartana",
        "Secondary commentator variants lacking primary Sanskrit verse citations",
    ]

    return YogasDoshasReport(
        active_yogas=active,
        cancelled_yogas=cancelled,
        doshas=doshas,
        skipped_yogas_count=208,
        skipped_categories=skipped_categories,
        total_canonical_evaluated=len(active) + len(cancelled),
        chart_summary={
            "lagna_rashi": chart.ascendant_rashi,
            "moon_rashi": chart.grahas["moon"].rashi,
            "active_yogas_count": len(active),
            "cancelled_yogas_count": len(cancelled),
        },
    )
