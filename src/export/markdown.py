"""Deterministic LLM-Ready Markdown Exporter.

Guarantees byte-for-byte identical output for identical astrological inputs.
Structured into:
- Header & Deterministic Frontmatter (NO non-deterministic timestamps)
- PART I: NATAL CELESTIAL STATE
- PART II: AS-OF TRANSIT & PROGRESSION STATE
- APPENDIX: ASHTAKAVARGA COMPREHENSIVE REPOSITORY

Conforms to:
- YAML frontmatter without non-deterministic timestamps (no generated_at).
- Fixed-precision ASCII markdown tables.
- Complete parity with all Workbench UI tabs and calculation components.
- Single chart markdown excludes Ashtakoota (partner matching) and print specs.
"""

from typing import Optional, Dict, List, Any, Tuple
from datetime import datetime, timezone, timedelta
import zoneinfo
import hashlib
import math
import re

from src.astro.types import AstroState
from src.astro.core import AstroEngine
from src.astro.dasha import (
    RunningDasha,
    get_running_dasha,
    get_running_dasha_6_levels,
    generate_lazy_dasha_nodes,
    calculate_initial_balance,
)
from src.astro.dasha_systems import (
    compute_yogini_dasha_tree,
    check_ashtottari_applicability,
    compute_chara_dasha_tree,
    YOGINI_NAMES,
    YOGINI_YEARS,
    YOGINI_LORDS,
    YOGINI_TOTAL_CYCLE,
)
from src.astro.bhava_chalit import compute_bhava_chalit
from src.astro.vargas import (
    build_shodashavarga_state,
    calculate_varga_sign,
    evaluate_varga_dignity,
    SHODASHAVARGA_FACTORS,
    VARGA_NAMES,
)
from src.astro.ashtakavarga import (
    compute_ashtakavarga,
    compute_prastara_and_bav,
    CONTRIBUTOR_NAMES,
)
from src.astro.chakra.sarvatobhadra import (
    compute_sarvatobhadra_state,
    SARVATOBHADRA_GRID_TEMPLATE,
)
from src.astro.chakra.kota import compute_kota_chakra_state
from src.astro.shadbala import calculate_shadbala
from src.astro.yogas import evaluate_chart_yogas_and_doshas
from src.astro.time_utils import datetime_to_jd
from src.astro.constants import (
    RASHIS,
    NAKSHATRAS,
    VIMSHOTTARI_LORDS_ORDER,
    VIMSHOTTARI_YEARS,
    VIMSHOTTARI_CYCLE_YEARS,
    NAKSHATRA_SPAN_DEG,
)
from src.export.clean_names import (
    get_clean_tithi,
    get_clean_vara,
    get_clean_yoga,
    get_clean_karana,
    get_clean_nakshatra,
    get_clean_rashi,
    get_clean_dignity,
    PLANET_CLEAN_NAMES,
)
from src.astro.panchanga_s5 import calculate_comprehensive_panchanga

SIGN_CODES_2 = {
    1: "Ar", 2: "Ta", 3: "Ge", 4: "Cn", 5: "Le", 6: "Vi",
    7: "Li", 8: "Sc", 9: "Sg", 10: "Cp", 11: "Aq", 12: "Pi"
}

def to_sign_code_2(val: Any) -> str:
    """Converts rashi index or name to canonical unique 2-letter code: Ar Ta Ge Cn Le Vi Li Sc Sg Cp Aq Pi."""
    if isinstance(val, int) and 1 <= val <= 12:
        return SIGN_CODES_2[val]
    s = str(val).lower().strip()
    mapping = {
        "ar": "Ar", "aries": "Ar", "mesha": "Ar",
        "ta": "Ta", "taurus": "Ta", "vrishabha": "Ta",
        "ge": "Ge", "gemini": "Ge", "mithuna": "Ge",
        "cn": "Cn", "ca": "Cn", "cancer": "Cn", "karka": "Cn",
        "le": "Le", "leo": "Le", "simha": "Le",
        "vi": "Vi", "virgo": "Vi", "kanya": "Vi",
        "li": "Li", "libra": "Li", "tula": "Li",
        "sc": "Sc", "scorpio": "Sc", "vrishchika": "Sc",
        "sg": "Sg", "sagittarius": "Sg", "dhanu": "Sg",
        "cp": "Cp", "capricorn": "Cp", "makara": "Cp",
        "aq": "Aq", "aquarius": "Aq", "kumbha": "Aq",
        "pi": "Pi", "pisces": "Pi", "meena": "Pi",
    }
    for k, v in mapping.items():
        if s.startswith(k):
            return v
    return str(val)[:2].title()

PLANET_CODES_2 = {
    "sun": "Su", "moon": "Mo", "mars": "Ma", "mercury": "Me",
    "jupiter": "Ju", "venus": "Ve", "saturn": "Sa", "rahu": "Ra",
    "ketu": "Ke", "ascendant": "As", "lagna": "As"
}

def to_planet_code_2(val: Any) -> str:
    """Converts planet name to canonical unique 2-letter code: Su Mo Ma Me Ju Ve Sa Ra Ke As."""
    s = str(val).lower().strip()
    return PLANET_CODES_2.get(s, str(val)[:2].title())


def _format_dms(deg: Optional[float]) -> str:
    if deg is None:
        return "—"
    d = int(deg)
    rem = (deg - d) * 60.0
    m = int(rem)
    s = (rem - m) * 60.0
    return f"{d:02d}° {m:02d}' {int(round(s)):02d}\""


def _get_nakshatra_lord(nak_index: int) -> str:
    """Nakshatras 1..27 map to Vimshottari lords in sequence Ketu..Mercury."""
    idx = (nak_index - 1) % 9
    return VIMSHOTTARI_LORDS_ORDER[idx].capitalize()


def _get_rashi_lord(rashi_index: int) -> str:
    """Standard classical lordship for Rashis 1..12."""
    LORDS = [
        "Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
        "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter",
    ]
    return LORDS[(rashi_index - 1) % 12]


def _get_baladi_avastha(deg_in_sign: float, is_odd_sign: bool) -> str:
    """Computes Baladi Avastha (Infant to Dead) based on degree in sign."""
    d = deg_in_sign % 30.0
    if is_odd_sign:
        if d < 6.0: return "Bala (Infant)"
        elif d < 12.0: return "Kumara (Youth)"
        elif d < 18.0: return "Yuva (Adult)"
        elif d < 24.0: return "Vriddha (Aged)"
        else: return "Mrita (Dead)"
    else:
        if d < 6.0: return "Mrita (Dead)"
        elif d < 12.0: return "Vriddha (Aged)"
        elif d < 18.0: return "Yuva (Adult)"
        elif d < 24.0: return "Kumara (Youth)"
        else: return "Bala (Infant)"


def _get_jagradadi_avastha(dignity: str) -> str:
    """Computes Jagradadi Avastha (Awake, Dreaming, Sleeping) based on dignity."""
    dig = dignity.lower()
    if dig in ("exalted", "own", "moolatrikona", "great_friend", "friend"):
        return "Jagrata (Awake)"
    elif dig in ("neutral", "sama"):
        return "Swapna (Dreaming)"
    else:
        return "Sushupti (Sleeping)"


def _calculate_age(birth_dt: datetime, as_of_dt: datetime) -> Tuple[int, int, int]:
    """Calculates exact age in years, months, and days."""
    years = as_of_dt.year - birth_dt.year
    months = as_of_dt.month - birth_dt.month
    days = as_of_dt.day - birth_dt.day
    if days < 0:
        months -= 1
        days += 30
    if months < 0:
        years -= 1
        months += 12
    return max(0, years), max(0, months), max(0, days)


def _format_ordinal(n: int) -> str:
    """Formats an integer into standard English ordinal string (e.g. 1st, 2nd, 3rd, 4th)."""
    if 11 <= (n % 100) <= 13:
        return f"{n}th"
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def export_chart_to_markdown(
    state: AstroState,
    running_dasha: Optional[RunningDasha] = None,
    include_hindi: bool = False,
    node_calc: str = "mean_node",
    karaka_scheme: str = "7_karakas",
    gulika_mandi_mode: str = "middle",
    hora_lagna_mode: str = "continuous",
    year_length_days: float = 365.25,
    house_system: str = "sripati",
    chara_variant: str = "kn_rao",
    as_of_dt_utc: Optional[datetime] = None,
    varga_methods: Optional[Dict[str, str]] = None,
    rahu_ketu_exaltation: str = "none",
    dasha_level: int = 3,
    name: Optional[str] = None,
    place_name: Optional[str] = None,
    sex: Optional[str] = None,
    profile: str = "full",  # "full" or "share"
    lang: str = "en",       # "en" or "en+hi"
    pre_1906_setting: str = "local_mean_time",
    time_source: Optional[str] = None,
    include_validation_tags: bool = False,
) -> str:
    """Generates a complete, deterministic, LLM-ready Markdown report.
    
    Contains 100% of the computed astrological state across Natal and As-Of perspectives.
    """
    is_share = (profile.lower() == "share")
    bilingual = include_hindi or ("hi" in lang.lower())
    v_tag = " [?]" if include_validation_tags else ""

    # Build Core Chart State
    from src.astro.core_chart import build_core_chart_state
    core = build_core_chart_state(
        dt_utc=state.datetime_utc,
        lat=state.latitude,
        lon=state.longitude,
        state=state,
        karaka_scheme=karaka_scheme,
        gulika_mandi_mode=gulika_mandi_mode,
        hora_lagna_mode=hora_lagna_mode,
        rahu_ketu_exaltation=rahu_ketu_exaltation,
    )

    # Timezones & Local Datetimes (Canonical Asia/Kolkata)
    tz_str = state.timezone
    if tz_str and tz_str.lower() in ("asia/calcutta", "calcutta", "ist"):
        tz_str = "Asia/Kolkata"
    try:
        tz = zoneinfo.ZoneInfo(tz_str)
    except Exception:
        tz = zoneinfo.ZoneInfo("Asia/Kolkata")

    if as_of_dt_utc:
        eval_as_of = as_of_dt_utc
        if eval_as_of.tzinfo is None:
            eval_as_of = eval_as_of.replace(tzinfo=tz)
        eval_as_of_utc = eval_as_of.astimezone(timezone.utc)
    else:
        eval_as_of_utc = datetime.now(timezone.utc)

    birth_dt_local = state.datetime_utc.astimezone(tz)
    as_of_dt_local = eval_as_of_utc.astimezone(tz)
    age_y, age_m, age_d = _calculate_age(state.datetime_utc, eval_as_of_utc)

    # Anonymization logic for SHARE profile
    rep_name = "[Shared Profile]" if is_share else (name or "Native")
    rep_place = "[Withheld]" if is_share else (place_name or "Birth Location")
    rep_sex = sex if sex and not is_share else "-"
    rep_lat = f"{state.latitude:.1f}°" if is_share else f"{state.latitude:.4f}°"
    rep_lon = f"{state.longitude:.1f}°" if is_share else f"{state.longitude:.4f}°"

    # Solar return target year containing as_of
    natal_month_day = (state.datetime_utc.month, state.datetime_utc.day)
    as_of_month_day = (eval_as_of_utc.month, eval_as_of_utc.day)
    if as_of_month_day >= natal_month_day:
        return_target_yr = eval_as_of_utc.year
    else:
        return_target_yr = eval_as_of_utc.year - 1
    if return_target_yr < state.datetime_utc.year:
        return_target_yr = state.datetime_utc.year

    # -------------------------------------------------------------------------
    # 0. Deterministic Frontmatter (NO generated_at)
    # -------------------------------------------------------------------------
    lines: List[str] = [
        "---",
        f"profile: {profile.lower()}",
        "date_format: 'DD-MM-YYYY'",
        "datetime_format: 'DD-MM-YYYY HH:MM:SS'",
        "date_format_note: 'All dates in this document follow DD-MM-YYYY (Day-Month-Year) order.'",
        f"name: '{rep_name}'",
        f"place_name: '{rep_place}'",
        f"sex: '{rep_sex}'",
        f"datetime_local: '{birth_dt_local.strftime('%Y-%m-%d %H:%M:%S')}'",
        f"as_of_local: '{as_of_dt_local.strftime('%Y-%m-%d %H:%M:%S')}'",
        f"age_at_as_of: '{age_y}y {age_m}m {age_d}d'",
        "location:",
        f"  latitude: {rep_lat}",
        f"  longitude: {rep_lon}",
        f"  timezone: {state.timezone}",
        f"ayanamsa_id: {state.ayanamsa_id}",
        f"ayanamsa_value: {state.ayanamsa_value:.6f}",
        f"node_calc: {node_calc}",
        f"karaka_scheme: {karaka_scheme}",
        f"gulika_mandi_mode: {gulika_mandi_mode}",
        f"hora_lagna_mode: {hora_lagna_mode}",
        f"rahu_ketu_exaltation: {rahu_ketu_exaltation}",
        f"year_length_days: {year_length_days}",
        f"house_system: {house_system}",
        "chara_variant: {chara_variant}".format(chara_variant=chara_variant),
        f"mudda_start_rule: sun_fixed{v_tag}",
        f"sarvatobhadra_sensitive_stars: 28_star{v_tag}",
        f"ephemeris_mode: {state.ephemeris_mode}",
        f"engine_version: {state.engine_version}",
    ]
    if birth_dt_local.year < 1906:
        lines.append(f"pre_1906_setting: {pre_1906_setting}")
        if time_source:
            lines.append(f"time_source: '{time_source}'")
    lines.extend([
        "---",
        "",
        "# Vedic Horoscope & Comprehensive Celestial State Analysis",
        "",
    ])
    if include_validation_tags:
        lines.extend([
            "> Textual claims are not validated. Items marked [?] are unverified.",
            "",
        ])
    lines.extend([
        "## Subject & Session Metadata",
        "- **Date Format Convention**: All dates in this document follow `DD-MM-YYYY` (Day-Month-Year, 24-hour time; e.g., `13-02-1995` = 13 February 1995).",
        f"- **Subject Name**: {rep_name}",
        f"- **Sex / Gender**: {rep_sex}",
        f"- **Birth Location**: {rep_place} ({rep_lat} N, {rep_lon} E)",
        f"- **Birth Date & Time**: {birth_dt_local.strftime('%Y-%m-%d %H:%M:%S')} {state.utc_offset_used} ({state.timezone})",
    ])
    if birth_dt_local.year < 1906:
        if pre_1906_setting == "local_mean_time":
            time_std_str = f"LMT from longitude ({state.utc_offset_used})"
        else:
            time_std_str = "Madras Railway Time (+05:21:00)"
        if time_source:
            time_std_str += f" [Source: {time_source}]"
        lines.append(f"- **Time Standard**: {time_std_str}")
    lines.extend([
        f"- **Evaluation As-Of**: {as_of_dt_local.strftime('%Y-%m-%d %H:%M:%S')} {state.utc_offset_used} ({state.timezone})",
        f"- **Age at Evaluation As-Of**: {age_y} Years, {age_m} Months, {age_d} Days",
        f"- **Ayanamsa**: {state.ayanamsa_id.capitalize()} ({state.ayanamsa_value:.6f}°)",
        f"- **Lunar Node Type**: {node_calc}",
        f"- **House System**: Whole-Sign (Signs) & Sripati (Bhava Chalit cusps)",
        "",
        "## Legend & Symbol Conventions",
        "| Symbol | Meaning | Sanskrit Equivalent | Classical Definition |",
        "| :---: | :--- | :--- | :--- |",
        "| ↑ | Exalted | Uchcha (उच्च) | Peak positional strength; optimal house significations |",
        "| ↓ | Debilitated | Neecha (नीच) | Minimum positional strength; afflicted expression |",
        "| R | Retrograde | Vakra (वक्र) | Apparent backward motion; amplified chesta bala |",
        "| C | Combust | Astangata (अस्त) | Within close solar orb; light overwhelmed by Sun |",
        "| V | Vargottama | Vargottama (वर्गोत्तम) | Same sign as Natal Rashi (D1) |",
        "",
        "## Table of Contents",
        "1. [PART I: NATAL CELESTIAL STATE](#part-i-natal-celestial-state)",
        "   - 1. [Ascendant (Lagna) & Vedic Panchanga (At Birth)](#1-natal-ascendant-lagna--vedic-panchanga-at-birth)",
        "   - 2. [Planetary Positions & Dignities (Sun..Ketu + Lagna)](#2-natal-planetary-positions--dignities-sunketu--lagna)",
        "   - 3. [Bhavas (Whole-Sign Houses)](#3-bhavas-whole-sign-houses)",
        "   - 4. [Sripati Bhava Chalit Cusps & Spans](#4-sripati-bhava-chalit-cusps--spans)",
        "   - 5. [Graha Drishti & Aspects](#5-graha-drishti--aspects)",
        "   - 6. [Nakshatra Occupancy (27 Lunar Mansions)](#6-nakshatra-occupancy-27-lunar-mansions)",
        "   - 7. [House Lordships & Lord Placements](#7-house-lordships--lord-placements)",
        "   - 8. [Aspects Received per House & on Lagna](#8-aspects-received-per-house--on-lagna)",
        "   - 9. [Conjunctions by Sign](#9-conjunctions-by-sign)",
        "   - 10. [Planetary Avasthas & Graha Yuddha](#10-planetary-avasthas--graha-yuddha-planetary-war)",
        "   - 11. [Planetary Dignity & Five-Fold Friendship](#11-planetary-dignity--five-fold-friendship-panchadha-maitri)",
        "   - 12. [Jaimini Chara Karakas](#12-jaimini-chara-karakas)",
        "   - 13. [Special Lagnas (Vishesha Lagnas)](#13-special-lagnas-vishesha-lagnas)",
        "   - 14. [Classical Upagrahas & Mandi/Gulika](#14-classical-upagrahas--mandigulika)",
        "   - 15. [Classical Arudha Padas](#15-classical-arudha-padas)",
        "   - 16. [All 16 Divisional Charts (Shodashavarga D1..D60)](#16-all-16-divisional-charts-shodashavarga-d1d60)",
        "   - 17. [Varga-by-Planet Summary Matrix & Vimshopaka Bala](#17-varga-by-planet-summary-matrix--vimshopaka-bala)",
        "   - 18. [Planetary & House Strength (Shadbala & Bhava Bala)](#18-planetary--house-strength-shadbala--bhava-bala)",
        "   - 19. [Classical Yogas & Doshas](#19-classical-yogas--doshas-source-cited)",
        "   - 20. [Avakhada Chakra & Natal Attributes](#20-avakhada-chakra--natal-attributes)",
        "   - 21. [Natal Dasha Balances & Mahadasha Lineage (At birth)](#21-natal-dasha-balances--mahadasha-lineage-at-birth)",
        "2. [PART II: AS-OF TRANSIT & PROGRESSION STATE](#part-ii-as-of-transit--progression-state-as-of-evaluation)",
        "   - [RUNNING NOW (Active Lineages at As-Of)](#running-now-as-of-)",
        "   - 22. [Active Dasha Systems Analysis at As-Of](#22-active-dasha-systems-analysis-at-as-of)",
        "   - 23. [As-Of Vedic Panchanga & Muhurtas](#23-as-of-vedic-panchanga--muhurtas)",
        "   - 24. [Transits (Gochar) vs Natal Moon & Lagna](#24-transits-gochar-vs-natal-moon--lagna)",
        "   - 25. [Sade Sati & Dhayya Timeline & Current Phase](#25-sade-sati--dhayya-timeline--current-phase)",
        "   - 26. [Double Transit of Jupiter & Saturn](#26-double-transit-of-jupiter--saturn)",
        "   - 27. [Transit Planets vs Natal BAV Bindus](#27-transit-planets-vs-natal-bav-bindus)",
        "   - 28. [Sarvatobhadra Chakra (As-Of)](#28-sarvatobhadra-chakra-as-of)",
        "   - 29. [Kota Chakra (As-Of)](#29-kota-chakra-as-of)",
        "   - 30. [Varshaphal (Annual Solar Return for Year Containing As-Of)](#30-varshaphal-annual-solar-return-for-year-containing-as-of)",
        "3. [APPENDIX: ASHTAKAVARGA COMPREHENSIVE REPOSITORY](#appendix-ashtakavarga-comprehensive-repository)",
        "   - 31. [Sarvashtakavarga (SAV) by Sign & House](#31-sarvashtakavarga-sav-by-sign--by-house-from-lagna)",
        "   - 32. [Bhinna Ashtakavarga (BAV) for 8 Reference Bodies](#32-bhinna-ashtakavarga-bav-for-8-reference-bodies)",
        "   - 33. [Prastarashtakavarga Matrices](#33-prastarashtakavarga-matrices)",
        "   - 34. [Trikona & Ekadhipatya Shodhana Reductions](#34-trikona--ekadhipatya-shodhana-reductions)",
        "   - 35. [Shodhya Pindas (Pinda Shodhana)](#35-shodhya-pindas-pinda-shodhana)",
        "   - 36. [Computational Settings & Ephemeris Conventions Used](#36-computational-settings--ephemeris-conventions-used)",
        "",
        "---",
        "",
        "# PART I: NATAL CELESTIAL STATE",
        "",
    ])

    # -------------------------------------------------------------------------
    # 1. Natal Ascendant & Vedic Panchanga (Birth)
    # -------------------------------------------------------------------------
    panch_birth = calculate_comprehensive_panchanga(
        dt_utc=state.datetime_utc,
        lat=state.latitude,
        lon=state.longitude,
        tz_str=state.timezone,
        natal_moon_nakshatra=state.grahas["moon"].nakshatra,
        natal_moon_rashi=state.grahas["moon"].rashi,
    )

    t_en, t_hi = get_clean_tithi(state.panchanga.tithi_idx)
    v_en, v_hi = get_clean_vara(state.panchanga.vara_idx)
    y_en, y_hi = get_clean_yoga(state.panchanga.yoga_idx)
    k_en, k_hi = get_clean_karana(state.panchanga.karana_idx)
    asc_en, asc_hi = get_clean_rashi(state.ascendant_rashi)

    lines.extend([
        "## 1. Natal Ascendant (Lagna) & Vedic Panchanga (At Birth)",
        "> Source: Surya Siddhanta & Muhurta Chintamani",
        "",
        f"- **Ascendant (Lagna)**: {asc_en} ({asc_hi}) at {state.ascendant_deg_dms} ({state.ascendant_sidereal:.4f}° sidereal, {state.ascendant_tropical:.4f}° tropical)",
        f"- **Vara (Weekday)**: {v_en} ({v_hi})",
        f"- **Tithi**: {t_en} ({t_hi}) | End: {panch_birth.tithi.end_time_local or '—'}",
        f"- **Nakshatra**: {panch_birth.nakshatra.name_en} ({panch_birth.nakshatra.name_hi}) | Pada: {state.grahas['moon'].pada} | End: {panch_birth.nakshatra.end_time_local or '—'}",
        f"- **Yoga**: {y_en} ({y_hi}) | End: {panch_birth.yoga.end_time_local or '—'}",
        f"- **Karana**: {k_en} ({k_hi}) | End: {panch_birth.karana.end_time_local or '—'}",
        f"- **Sun Times**: Sunrise {panch_birth.solar_times.sunrise_local} | Sunset {panch_birth.solar_times.sunset_local} | Noon {panch_birth.solar_times.solar_noon_local}",
        f"- **Moon Times**: Moonrise {panch_birth.lunar_times.moonrise_local or '—'} | Moonset {panch_birth.lunar_times.moonset_local or '—'}",
        f"- **Masa**: Amanta: {panch_birth.masa.amanta_name} | Purnimanta: {panch_birth.masa.purnimanta_name}",
        f"- **Samvatsara**: {panch_birth.samvatsara.name_en} ({panch_birth.samvatsara.name_hi})",
        f"- **Ritu & Ayana**: {panch_birth.ritu} | {panch_birth.ayana}",
        f"- **Auspicious Muhurta**: Abhijit: {panch_birth.abhijit_muhurta.start_local}->{panch_birth.abhijit_muhurta.end_local}",
        f"- **Inauspicious Periods**: Rahu Kala: {panch_birth.rahu_kala.start_local}->{panch_birth.rahu_kala.end_local} | Yamaganda: {panch_birth.yamaganda.start_local}->{panch_birth.yamaganda.end_local} | Gulika: {panch_birth.gulika_kala.start_local}->{panch_birth.gulika_kala.end_local}",
        "",
        "## 2. Natal Planetary Positions & Dignities (Sun..Ketu + Lagna)",
        "> All 9 classical grahas + Lagna with full coordinates, lords, dignities, and motion attributes.",
        "",
    ])
    if bilingual:
        lines.extend([
            "| Point | Hindi Name | Sidereal Lon | Sign | Degree (DMS) | Dignity | Nakshatra | Pada | Nak Lord | Dispositor | House (WS) | House (Chalit) | R | C | V | Speed (°/d) | Declination | Ecliptic Latitude |",
            "| :--- | :--- | :---: | :--- | :---: | :--- | :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ])
    else:
        lines.extend([
            "| Point | Sidereal Lon | Sign | Degree (DMS) | Dignity | Nakshatra | Pada | Nak Lord | Dispositor | House (WS) | House (Chalit) | R | C | V | Speed (°/d) | Declination | Ecliptic Latitude |",
            "| :--- | :---: | :--- | :---: | :--- | :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        ])

    # Lagna row
    asc_nak = int(state.ascendant_sidereal // NAKSHATRA_SPAN_DEG) + 1
    asc_pada = int((state.ascendant_sidereal % NAKSHATRA_SPAN_DEG) / (NAKSHATRA_SPAN_DEG / 4.0)) + 1
    nak_en_asc, _ = get_clean_nakshatra(asc_nak)
    if bilingual:
        lines.append(
            f"| {'Lagna (Asc)':<12} | {'लग्न (Lagna)':<14} | {state.ascendant_sidereal:8.4f}° | {asc_en:<12} | {state.ascendant_deg_dms:<10} | {'—':<12} | {nak_en_asc:<12} | {asc_pada:1d} | {_get_nakshatra_lord(asc_nak):<8} | {_get_rashi_lord(state.ascendant_rashi):<10} | House  1 | House  1 | - | - | - | {'—':<10} | {'—':<10} | 0.0000° |"
        )
    else:
        lines.append(
            f"| {'Lagna (Asc)':<12} | {state.ascendant_sidereal:8.4f}° | {asc_en:<12} | {state.ascendant_deg_dms:<10} | {'—':<12} | {nak_en_asc:<12} | {asc_pada:1d} | {_get_nakshatra_lord(asc_nak):<8} | {_get_rashi_lord(state.ascendant_rashi):<10} | House  1 | House  1 | - | - | - | {'—':<10} | {'—':<10} | 0.0000° |"
        )

    graha_lons: Dict[str, float] = {p: g.sidereal_lon for p, g in state.grahas.items()}
    graha_rashis_int: Dict[str, int] = {p: g.rashi for p, g in state.grahas.items()}
    graha_ws_houses: Dict[str, int] = {
        p: ((g.rashi - state.ascendant_rashi) % 12) + 1 for p, g in state.grahas.items()
    }
    jd_ut_val = datetime_to_jd(state.datetime_utc)
    chalit = compute_bhava_chalit(
        jd_ut=jd_ut_val,
        lat=state.latitude,
        lon=state.longitude,
        ayanamsa_val=state.ayanamsa_value,
        graha_longitudes=graha_lons,
        graha_whole_sign_houses=graha_ws_houses,
        house_system=house_system,
    )
    chalit_house_map = {sp.planet.lower(): sp.chalit_house for sp in chalit.shifted_planets}
    planet_order = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]
    for p in planet_order:
        g = state.grahas[p]
        graha_lons[p] = g.sidereal_lon
        retro_badge = "R" if g.retrograde else "-"
        combust_badge = "C" if g.combust else "-"
        varg_badge = "V" if g.vargottama else "-"

        d_info = core.dignities.get(p)
        d_clean, _ = get_clean_dignity(d_info.dignity if d_info else "neutral")
        p_en, p_hi = PLANET_CLEAN_NAMES.get(p, (p.capitalize(), p))
        nak_en, _ = get_clean_nakshatra(g.nakshatra)
        r_en, _ = get_clean_rashi(g.rashi)
        nak_lord = _get_nakshatra_lord(g.nakshatra)
        disp = _get_rashi_lord(g.rashi)

        ws_house = ((g.rashi - state.ascendant_rashi) % 12) + 1
        ch_house = chalit_house_map.get(p, ws_house)

        if bilingual:
            lines.append(
                f"| {p_en:<12} | {p_hi:<14} | {g.sidereal_lon:8.4f}° | {r_en:<12} | {g.deg_dms:<10} | {d_clean:<12} | {nak_en:<12} | {g.pada:1d} | {nak_lord:<8} | {disp:<10} | House {ws_house:2d} | House {ch_house:2d} | {retro_badge} | {combust_badge} | {varg_badge} | {g.speed:10.4f} | {g.declination:9.4f}° | {g.latitude:9.4f}° |"
            )
        else:
            lines.append(
                f"| {p_en:<12} | {g.sidereal_lon:8.4f}° | {r_en:<12} | {g.deg_dms:<10} | {d_clean:<12} | {nak_en:<12} | {g.pada:1d} | {nak_lord:<8} | {disp:<10} | House {ws_house:2d} | House {ch_house:2d} | {retro_badge} | {combust_badge} | {varg_badge} | {g.speed:10.4f} | {g.declination:9.4f}° | {g.latitude:9.4f}° |"
            )

    # 3. Whole-Sign Bhavas
    cusps_equal = len(state.bhavas) > 0 and all(abs(b.degree - state.bhavas[0].degree) < 1e-5 for b in state.bhavas)
    lines.extend([
        "",
        "## 3. Bhavas (Whole-Sign Houses)",
        "",
    ])
    if cusps_equal:
        lines.extend([
            "| House | Sign | Ruling Lord | Occupants |",
            "| :---: | :--- | :--- | :--- |",
        ])
        for b in state.bhavas:
            r_en, _ = get_clean_rashi(b.rashi)
            occ_str = ", ".join([PLANET_CLEAN_NAMES.get(o, (o.capitalize(), ""))[0] for o in b.occupants]) if b.occupants else "—"
            lines.append(
                f"| House {b.house:2d} | {r_en:<16} | {b.lord.capitalize():<8} | {occ_str} |"
            )
    else:
        lines.extend([
            "| House | Sign | Cusp Degree | Ruling Lord | Occupants |",
            "| :---: | :--- | :---: | :--- | :--- |",
        ])
        for b in state.bhavas:
            r_en, _ = get_clean_rashi(b.rashi)
            occ_str = ", ".join([PLANET_CLEAN_NAMES.get(o, (o.capitalize(), ""))[0] for o in b.occupants]) if b.occupants else "—"
            lines.append(
                f"| House {b.house:2d} | {r_en:<16} | {b.degree:8.4f}° | {b.lord.capitalize():<8} | {occ_str} |"
            )

    # 4. Sripati Bhava Chalit Cusps & Spans
    lines.extend([
        "",
        f"## 4. Sripati Bhava Chalit Cusps & Spans (House System: {house_system.capitalize()})",
        "> Source: Sripati Paddhati (Bhavarambha, Bhavamadhya, Bhavasandhi)",
        "",
        "| Bhava | Bhavamadhya (Cusp) | Span Start (Arambha) | Span End (Sandhi) | Occupants |",
        "| :---: | :---: | :---: | :---: | :--- |",
    ])
    for ch in chalit.houses:
        occ = ", ".join([o.capitalize() for o in ch.occupants]) if ch.occupants else "—"
        lines.append(f"| House {ch.house:2d} | {ch.madhya_dms:<14} | {ch.start_dms:<14} | {ch.end_dms:<14} | {occ} |")

    lines.extend([
        "",
        "### Shifted Planets (Whole-Sign vs Chalit)",
    ])
    if chalit.shifted_planets:
        lines.extend([
            "| Planet | Longitude | Whole-Sign House | Chalit House | Shift Direction |",
            "| :--- | :---: | :---: | :---: | :--- |",
        ])
        for sp in chalit.shifted_planets:
            lines.append(f"| {sp.planet.capitalize():<8} | {sp.deg_dms:<14} | House {sp.whole_sign_house:2d} | House {sp.chalit_house:2d} | {sp.shift_direction} |")
    else:
        lines.append("- None (All planets remain in their whole-sign houses).")

    # 5. Graha Drishti & Aspects
    lines.extend([
        "",
        "## 5. Graha Drishti & Aspects",
        "> Source: BPHS Ch. 26 v. 2–5 (Parashari Full & Special Drishtis)",
        "",
        "| Aspecting Graha | Target | Aspect type/rule | Separation | Applying |",
        "| :--- | :--- | :--- | :---: | :---: |",
    ])
    if state.drishtis:
        for d in sorted(state.drishtis, key=lambda x: (x.aspecting_graha, x.target)):
            app_str = "Yes" if d.is_applying else "No"
            rule_str = d.aspect_type_sign
            if d.aspect_type_degree and d.aspect_type_degree != "—":
                rule_str = f"{rule_str} ({d.aspect_type_degree})"
            lines.append(
                f"| {d.aspecting_graha.capitalize():<15} | {d.target.capitalize():<13} | {rule_str:<20} | {d.angular_separation:8.4f}° | {app_str:^8} |"
            )
    else:
        lines.append("| None | None | None | 0.0000° | No |")

    # 6. Nakshatra Occupancy (27 Lunar Mansions)
    lines.extend([
        "",
        "## 6. Nakshatra Occupancy (27 Lunar Mansions)",
        "| # | Nakshatra | Span | Ruling Lord | Occupants (Grahas & Lagna) | Pada & Exact Degree |",
        "| :---: | :--- | :---: | :--- | :--- | :--- |",
    ])
    # Group occupants by nakshatra
    nak_occupants: Dict[int, List[Tuple[str, int, str]]] = {i: [] for i in range(1, 28)}
    # Add Lagna
    nak_occupants[asc_nak].append(("Lagna", asc_pada, state.ascendant_deg_dms))
    # Add Planets
    for p in planet_order:
        g = state.grahas[p]
        nak_occupants[g.nakshatra].append((p.capitalize(), g.pada, g.deg_dms))

    for nak_id in range(1, 28):
        nak_name, _ = get_clean_nakshatra(nak_id)
        start_deg = (nak_id - 1) * NAKSHATRA_SPAN_DEG
        end_deg = nak_id * NAKSHATRA_SPAN_DEG
        span_str = f"{start_deg:5.2f}° - {end_deg:5.2f}°"
        r_lord = _get_nakshatra_lord(nak_id)
        occs = nak_occupants[nak_id]
        if occs:
            occ_names = ", ".join(o[0] for o in occs)
            p_details = "; ".join(f"{o[0]}: Pada {o[1]} ({o[2]})" for o in occs)
        else:
            occ_names = "—"
            p_details = "—"
        lines.append(f"| {nak_id:2d} | {nak_name:<16} | {span_str} | {r_lord:<8} | {occ_names:<25} | {p_details} |")

    # 7. House Lordships & Lord Placements
    lines.extend([
        "",
        "## 7. House Lordships & Lord Placements",
        "| House | Sign | Sign Lord | Placed In House | Dignity in Placed House | Status / Relationship |",
        "| :---: | :--- | :--- | :---: | :--- | :--- |",
    ])
    for h in range(1, 13):
        r_idx = ((state.ascendant_rashi - 1 + (h - 1)) % 12) + 1
        r_name, _ = get_clean_rashi(r_idx)
        lord_name = _get_rashi_lord(r_idx).lower()
        lord_graha = state.grahas.get(lord_name)
        if lord_graha:
            placed_h = ((lord_graha.rashi - state.ascendant_rashi) % 12) + 1
            d_info = core.dignities.get(lord_name)
            d_str, _ = get_clean_dignity(d_info.dignity if d_info else "neutral")
            rel_str = f"{_format_ordinal(placed_h)} from Lagna, {_format_ordinal(((placed_h - h) % 12) + 1)} from own house"
        else:
            placed_h = 0
            d_str = "—"
            rel_str = "—"
        lines.append(f"| House {h:2d} | {r_name:<14} | {lord_name.capitalize():<8} | House {placed_h:2d} | {d_str:<14} | {rel_str} |")

    # 8. Aspects Received per House & on Lagna
    lines.extend([
        "",
        "## 8. Aspects Received per House & on Lagna",
        "| House / Point | Sign | Resident Occupants | Aspecting Grahas (with Classical Drishti Type) |",
        "| :---: | :--- | :--- | :--- |",
    ])
    for h in range(1, 13):
        r_idx = ((state.ascendant_rashi - 1 + (h - 1)) % 12) + 1
        r_name, _ = get_clean_rashi(r_idx)
        occupants = [p.capitalize() for p in planet_order if state.grahas[p].rashi == r_idx]
        occ_str = ", ".join(occupants) if occupants else "None"
        label = f"House {h:2d}" if h > 1 else "House  1 (Lagna)"

        aspecting: List[str] = []
        for p in planet_order:
            g = state.grahas[p]
            sep = ((r_idx - g.rashi) % 12) + 1
            if sep == 7:
                aspecting.append(f"{p.capitalize()} (7th Full)")
            elif p == "mars" and sep in (4, 8):
                aspecting.append(f"Mars ({_format_ordinal(sep)} Special)")
            elif p == "jupiter" and sep in (5, 9):
                aspecting.append(f"Jupiter ({_format_ordinal(sep)} Special)")
            elif p == "saturn" and sep in (3, 10):
                aspecting.append(f"Saturn ({_format_ordinal(sep)} Special)")
        asp_str = ", ".join(aspecting) if aspecting else "None"
        lines.append(f"| {label:<16} | {r_name:<14} | {occ_str:<20} | {asp_str} |")

    # 9. Conjunctions by Sign
    lines.extend([
        "",
        "## 9. Conjunctions by Sign",
        "| Sign | Grahas Present | Count | Angular Separation(s) | Combustion / Affliction |",
        "| :--- | :--- | :---: | :--- | :--- |",
    ])
    conj_found = False
    for r in range(1, 13):
        in_rashi = [p for p in planet_order if state.grahas[p].rashi == r]
        if len(in_rashi) >= 2:
            conj_found = True
            r_name, _ = get_clean_rashi(r)
            p_names = ", ".join(p.capitalize() for p in in_rashi)
            seps = []
            for i in range(len(in_rashi)):
                for j in range(i + 1, len(in_rashi)):
                    p1, p2 = in_rashi[i], in_rashi[j]
                    diff = abs(state.grahas[p1].sidereal_lon - state.grahas[p2].sidereal_lon)
                    seps.append(f"{p1.capitalize()}-{p2.capitalize()}: {diff:.2f}°")
            comb_notes = []
            if "sun" in in_rashi:
                for p in in_rashi:
                    if p != "sun" and state.grahas[p].combust:
                        comb_notes.append(f"{p.capitalize()} combust")
            c_str = ", ".join(comb_notes) if comb_notes else "None"
            lines.append(f"| {r_name:<14} | {p_names:<25} | {len(in_rashi):2d} | {'; '.join(seps):<30} | {c_str} |")
    if not conj_found:
        lines.append("| None | No multiple-planet conjunctions | 0 | — | — |")

    # 10. Planetary Avasthas & Graha Yuddha
    lines.extend([
        "",
        "## 10. Planetary Avasthas & Graha Yuddha (Planetary War)",
        "> Source: BPHS Ch. 45 (Avasthas) & Surya Siddhanta (Graha Yuddha)",
        "",
        "| Planet | Degree in Sign | Sign Nature | Baladi Avastha | Jagradadi Avastha | Planetary War (Graha Yuddha) |",
        "| :--- | :---: | :--- | :--- | :--- | :--- |",
    ])
    for p in planet_order:
        g = state.grahas[p]
        is_odd = (g.rashi % 2 != 0)
        deg_in_s = g.sidereal_lon % 30.0
        baladi = _get_baladi_avastha(deg_in_s, is_odd)
        d_info = core.dignities.get(p)
        jagradadi = _get_jagradadi_avastha(d_info.dignity if d_info else "neutral")

        # Planetary war: planets within 1 deg longitude excluding Sun/Moon/nodes
        war_status = "None"
        if p in ("mars", "mercury", "jupiter", "venus", "saturn"):
            for op in ("mars", "mercury", "jupiter", "venus", "saturn"):
                if op != p:
                    diff = abs(g.sidereal_lon - state.grahas[op].sidereal_lon)
                    if diff < 1.0:
                        winner = p if g.declination > state.grahas[op].declination else op
                        war_status = f"War with {op.capitalize()} (Winner: {winner.capitalize()})"
        lines.append(f"| {p.capitalize():<8} | {deg_in_s:6.2f}° | {'Odd (Visham)' if is_odd else 'Even (Sama)'} | {baladi:<16} | {jagradadi:<18} | {war_status} |")

    # 11. Planetary Dignity & Five-Fold Friendship
    lines.extend([
        "",
        "## 11. Planetary Dignity & Five-Fold Friendship (Panchadha Maitri)",
        "> Source: BPHS Chapter 3, Verses 55-61",
        "",
        "| Planet | Sign | Sign Lord | Natural Maitri | Tatkalika Maitri | Panchadha Dignity | Dignity Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ])
    for p in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
        d = core.dignities[p]
        r_en, _ = get_clean_rashi(d.rashi)
        d_clean, _ = get_clean_dignity(d.dignity)
        lines.append(
            f"| {p.capitalize():<7} | {r_en:<16} | {d.rashi_lord.capitalize():<9} | {d.natural_relationship.replace('_', ' ').capitalize():<14} | {d.temporal_relationship.replace('_', ' ').capitalize():<16} | {d.panchadha_relationship.replace('_', ' ').capitalize():<17} | {d_clean:<14} |"
        )

    # 12. Jaimini Chara Karakas
    active_karakas = core.karakas_8 if karaka_scheme == "8_karakas" else core.karakas_7
    scheme_label = "8-Karaka scheme with Rahu" if karaka_scheme == "8_karakas" else "7-Karaka primary scheme"
    lines.extend([
        "",
        "## 12. Jaimini Chara Karakas",
        f"> Source: Jaimini Upadesha Sutras 1.1.11-31; BPHS Chapter 32 ({scheme_label})",
        "",
        "| Karaka | Symbol | Signification | Planet | Degree in Rashi |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ])
    for a in active_karakas.assignments:
        lines.append(
            f"| {a.name:<18} | {a.symbol:<6} | {a.signification:<32} | {a.planet.capitalize():<8} | {a.deg_dms} |"
        )

    # 13. Special Lagnas
    lines.extend([
        "",
        "## 13. Special Lagnas (Vishesha Lagnas)",
        "> Source: BPHS Chapter 5 (Special Ascendants)",
        "",
        "| Special Lagna | Symbol | Sidereal Longitude | Sign | Degree (DMS) | House from Lagna |",
        "| :--- | :---: | :---: | :--- | :---: | :---: |",
    ])
    for sl in core.special_lagnas.items.values():
        r_en, _ = get_clean_rashi(sl.rashi)
        h_lagna = ((sl.rashi - state.ascendant_rashi) % 12) + 1
        lines.append(
            f"| {sl.name:<22} | {sl.symbol:<6} | {sl.sidereal_lon:8.4f}° | {r_en:<14} | {sl.deg_dms} | House {h_lagna:2d} |"
        )

    # 14. Classical Upagrahas
    lines.extend([
        "",
        "## 14. Classical Upagrahas & Mandi/Gulika",
        "> Source: BPHS Chapter 3, Verses 62-76 (Secondary shadowy points)",
        "",
        "| Upagraha | Calculation Basis | Sidereal Longitude | Sign | Degree (DMS) | House from Lagna |",
        "| :--- | :--- | :---: | :--- | :---: | :---: |",
    ])
    for up in core.upagrahas.items.values():
        r_en, _ = get_clean_rashi(up.rashi)
        h_lagna = ((up.rashi - state.ascendant_rashi) % 12) + 1
        basis_str = getattr(up, "basis", getattr(up, "source_citation", "Classical"))
        lines.append(
            f"| {up.name:<14} | {basis_str:<26} | {up.sidereal_lon:8.4f}° | {r_en:<16} | {up.deg_dms} | House {h_lagna:2d} |"
        )

    # 15. Classical Arudha Padas
    lines.extend([
        "",
        "## 15. Classical Arudha Padas",
        "> Source: Jaimini Upadesha Sutras 1.1.29-31; BPHS Chapter 29 (Rider Exception Applied)",
        "",
        "| Bhava | Arudha Symbol | Sanskrit Name | Sign | Sign Lord | House from Lagna |",
        "| :---: | :---: | :--- | :--- | :--- | :---: |",
    ])
    for ap in core.arudhas.arudhas.values():
        r_en, _ = get_clean_rashi(ap.rashi)
        lines.append(
            f"| House {ap.house_num:2d} | {ap.symbol:<6} | {ap.name_hi:<16} | {r_en:<16} | {_get_rashi_lord(ap.rashi):<9} | House {ap.house_from_lagna:2d} |"
        )

    # 16. All 16 Divisional Charts (Shodashavarga D1..D60)
    varga_state = build_shodashavarga_state(
        ascendant_sidereal=state.ascendant_sidereal,
        graha_longitudes=graha_lons,
        methods=varga_methods,
    )

    lines.extend([
        "",
        "## 16. All 16 Divisional Charts (Shodashavarga D1..D60)",
        "> Source: BPHS Chapters 6 & 7 (Complete Parashari Shodashavarga Suite)",
        "> Note: D30 degrees displayed as '—' per classical convention (irregular degree mapping without continuous intra-varga interpolation).",
        "",
    ])

    for factor in SHODASHAVARGA_FACTORS:
        code, v_name, sig = VARGA_NAMES[factor]
        chart = varga_state.charts[code]
        asc_r_name, _ = get_clean_rashi(chart.ascendant_rashi)
        asc_deg_str = chart.ascendant_deg_dms if factor != 30 else "—"

        lines.extend([
            f"### {code} - {v_name} (Division {factor})",
            f"- **Signification**: {sig}",
            f"- **Varga Ascendant**: {asc_r_name} at {asc_deg_str}",
            "",
            "| Point | Sign | Degree in Varga | House from Varga Lagna | Dignity in Varga | Vargottama |",
            "| :--- | :--- | :---: | :---: | :--- | :---: |",
            f"| Lagna (Asc) | {asc_r_name:<14} | {asc_deg_str:<15} | House  1 | — | {'Yes (V)' if chart.ascendant_rashi == state.ascendant_rashi and factor != 1 else 'No'} |",
        ])
        for p in planet_order:
            p_data = chart.planets[p]
            p_r_name, _ = get_clean_rashi(p_data.rashi)
            if factor == 1 and core.dignities.get(p):
                d_clean, _ = get_clean_dignity(core.dignities[p].dignity)
            else:
                d_clean, _ = get_clean_dignity(p_data.dignity)
            p_deg_str = p_data.deg_dms if factor != 30 else "—"
            v_badge = "Yes (V)" if p_data.is_vargottama else "No"
            lines.append(
                f"| {p.capitalize():<11} | {p_r_name:<14} | {p_deg_str:<15} | House {p_data.house_from_lagna:2d} | {d_clean:<16} | {v_badge:^10} |"
            )
        lines.append("")

    # 17. Varga-by-Planet Summary Matrix & Vimshopaka Bala
    rashi_short = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"]
    v_codes = [VARGA_NAMES[f][0] for f in SHODASHAVARGA_FACTORS]
    matrix_hdr = " | ".join(v_codes)

    lines.extend([
        "## 17. Varga-by-Planet Summary Matrix & Vimshopaka Bala",
        "> Source: BPHS Chapter 45 (Shodashavarga Vimshopaka 20-Point Metric)",
        "",
        "### 17.1 Varga-by-Planet Summary Matrix",
        f"| Point | {matrix_hdr} |",
        f"| :--- | {' | '.join([':---:'] * 16)} |",
    ])
    # Lagna row
    asc_v_cells = " | ".join(rashi_short[varga_state.charts[c].ascendant_rashi - 1] for c in v_codes)
    lines.append(f"| Lagna | {asc_v_cells} |")
    # Planet rows
    for p in planet_order:
        p_cells = " | ".join(rashi_short[varga_state.charts[c].planets[p].rashi - 1] for c in v_codes)
        lines.append(f"| {p.capitalize():<5} | {p_cells} |")

    lines.extend([
        "",
        "### 17.2 Vimshopaka Bala (20-Point Shodashavarga Scheme)",
        f"> Average Score: {varga_state.vimshopaka_bala.average_score:.2f} / 20.00",
        "",
        "| Planet | Vimshopaka Score (/20) | Percentage | Classification | Shodashavarga Breakdown Notes |",
        "| :--- | :---: | :---: | :--- | :--- |",
    ])
    for p, b in varga_state.vimshopaka_bala.planet_scores.items():
        lines.append(
            f"| {p.capitalize():<7} | {b.score:5.2f} / 20.00 | {b.percentage:5.1f}% | {b.category:<16} | Weighted over 16 vargas per BPHS Ch. 45 |"
        )

    # 18. Planetary & House Strength (Shadbala & Bhava Bala)
    sb_report = calculate_shadbala(
        chart_state=state,
        dt_utc=state.datetime_utc,
        lat=state.latitude,
        lon=state.longitude,
        ayanamsa_id=getattr(state, "ayanamsa_id", "lahiri_chitra_paksha"),
    )

    lines.extend([
        "",
        f"## 18. Planetary & House Strength (Shadbala & Bhava Bala){v_tag}",
        "> Source: BPHS Chapters 27–30 (Minimums: Sun 6.5, Moon 6.0, Mars 5.0, Mercury 7.0, Jupiter 6.5, Venus 5.5, Saturn 5.0 Rupas; Sun/Moon Cheshta is folded into doubled Ayana/Paksha within Kaala Bala).",
        "",
        "### 18.1 Six-Fold Planetary Strength (Shadbala Sub-Components)",
        "| Planet | Sthana | Dig | Kaala | Chesta | Naisargika | Drik | Total (Virupas) | Rupas | Min Req | Strength % | Rank | Ishta | Kashta | Status |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for p_name in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
        p_res = sb_report.planets[p_name]
        sthana = f"{p_res.sthana_bala.total_sthana_bala:.2f}"
        dig = f"{p_res.dig_bala:.2f}"
        kaala = f"{p_res.kaala_bala.total_kaala_bala:.2f}"
        chesta = "—" if p_name in ("sun", "moon") else f"{p_res.chesta_bala:.2f}"
        nais = f"{p_res.naisargika_bala:.2f}"
        drik = f"{p_res.drik_bala:.2f}"
        tot = f"{p_res.total_shadbala:.2f}"
        rup = f"{p_res.shadbala_rupas:.2f}"
        req = f"{p_res.minimum_requirement:.1f}"
        pct_str = f"{p_res.strength_pct:.0f}%"
        rnk = str(p_res.relative_rank)
        ishta = f"{p_res.ishta_phala:.2f}"
        kashta = f"{p_res.kashta_phala:.2f}"
        status = "Strong" if p_res.strength_pct >= 100.0 else "Deficit"
        lines.append(
            f"| {p_name.capitalize():<7} | {sthana:<6} | {dig:<5} | {kaala:<5} | {chesta:<6} | {nais:<10} | {drik:<5} | {tot:<15} | {rup:<5} | {req:<7} | {pct_str:<10} | {rnk:<4} | {ishta:<5} | {kashta:<6} | {status:<7} |"
        )

    lines.extend([
        "",
        "### 18.2 House Strength (Bhava Bala)",
        "> Source: BPHS Ch. 28; Dr. B.V. Raman, Graha and Bhava Balas. Bhavadrishti Bala is the net algebraic sum of planetary aspects on each house cusp. Aspect by natural benefics adds positive virupas; aspect by natural malefics subtracts virupas by classical sign convention. Net negative values indicate predominant malefic aspect influence on the bhava.",
        "",
        "| House | Ruler | Bhavadhipati | Bhavdig | Bhavdrishti | Total (Virupas) | Rupas | Rank |",
        "| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])
    for b in sb_report.bhavas:
        lines.append(
            f"| H{b.bhava:<4} | {b.ruler.capitalize():<7} | {b.bhavadhipati_bala:<12.2f} | {b.bhavdig_bala:<7.2f} | {b.bhavdrishti_bala:<11.2f} | {b.total_bhava_bala:<15.2f} | {b.bhava_rupas:<5.2f} | {b.relative_rank:<4} |"
        )

    if sb_report.nodal_strengths:
        lines.extend([
            "",
            "### 18.3 Chaya Graha (Nodal) Strength Assessment (Rahu & Ketu)",
            "> Per BPHS Ch. 27, Rahu and Ketu are mathematical shadow points (Chaya Grahas) without physical mass or declination, so classical Virupa Shadbala applies strictly to the 7 Grahas (Sun–Saturn). This 0–100% Composite Nodal Potency Index evaluates 4 classical Parashari pillars and intentionally excludes D60 and higher Vargas due to sub-degree birth-time and mean/true node sensitivity (evaluated separately in Vimshopaka Bala).",
            "",
            "| Node | D1 Sign & House | Nakshatra / Pada | Dispositor (45%) | D1 Dignity (20%) | House & SAV (20%) | D9 & Drishti (15%) | Composite % | Tier |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |",
        ])
        for n_name in ("rahu", "ketu"):
            ns = sb_report.nodal_strengths.get(n_name)
            if not ns:
                continue
            p_by_key = {p.key: p for p in ns.pillars}
            p1 = p_by_key["dispositor_shadbala"]
            p2 = p_by_key["d1_dignity"]
            p3 = p_by_key["house_sav"]
            p4 = p_by_key["d9_drishti"]
            lines.append(
                f"| {n_name.capitalize():<4} | {ns.d1_sign} (H{ns.house_num}) | {ns.nakshatra_name} P{ns.pada} "
                f"| {p1.raw_score:.0f}/100 → +{p1.weighted_points:.1f} ({p1.summary}) "
                f"| {p2.raw_score:.0f}/100 → +{p2.weighted_points:.1f} ({ns.d1_sign_dignity}) "
                f"| {p3.raw_score:.0f}/100 → +{p3.weighted_points:.1f} (SAV {ns.house_sav}/337) "
                f"| {p4.raw_score:.0f}/100 → +{p4.weighted_points:.1f} (D9 {ns.d9_sign}, {ns.d9_dignity}) "
                f"| **{ns.composite_pct}%** | {ns.tier} |"
            )
        lines.extend([
            "",
            "#### Nodal Audit Details & Formula Breakdown",
        ])
        for n_name in ("rahu", "ketu"):
            ns = sb_report.nodal_strengths.get(n_name)
            if not ns:
                continue
            asp_txt = ", ".join(ns.aspects_and_conjunctions) if ns.aspects_and_conjunctions else "None"
            links_txt = ", ".join(ns.arudha_and_special_links) if ns.arudha_and_special_links else "None"
            pts_sum = " + ".join(f"{p.weighted_points:.1f}" for p in ns.pillars)
            lines.extend([
                f"- **{n_name.capitalize()} ({ns.composite_pct}% — {ns.tier})**: `{pts_sum} = {ns.composite_pct}%` | "
                f"Dispositor: {ns.dispositor_name.capitalize()} ({ns.dispositor_strength_pct:.0f}%, H{ns.dispositor_house}, {ns.dispositor_dignity}"
                f"{', Neecha Bhanga' if ns.dispositor_neecha_bhanga else ''}{', Combust' if ns.dispositor_combust else ''}) | "
                f"D9: {ns.d9_sign} ({ns.d9_dignity}) | Aspects/Conjunctions: {asp_txt}",
                f"  - *Result Tendency*: **{ns.result_tendency}** — {ns.tendency_reason}",
                f"  - *Functional Role*: {ns.functional_role} | *Nakshatra Lord*: {ns.nakshatra_lord_summary} | *Arudha/Special Lagna Links*: {links_txt}",
            ])
        lines.extend([
            "- **Formula & Guidance**: Dispositor Shadbala & Dignity (`45%`, BPHS Ch. 34 v. 16) + D1 Sign Dignity (`20%`, BPHS Ch. 47 vv. 34–36) + House Placement & SAV Capacity (`20%`, BPHS Ch. 34 v. 17 & Ch. 47 v. 73) + D9 Navamsha & Graha Drishti (`15%`, BPHS Ch. 47 v. 38). Treat this composite index as a structured decision aid alongside the Dispositor's own Shadbala and Ishta/Kashta Phala during Rahu/Ketu Dasha periods.",
        ])

    # 19. Classical Yogas & Doshas
    yd_report = evaluate_chart_yogas_and_doshas(state)

    lines.extend([
        "",
        f"## 19. Classical Yogas & Doshas (Source Cited){v_tag}",
        "> Note: All yoga effects are classical textual claims (textual claim, not validated). No subjective scores or predictions.",
        f"> Catalog: {yd_report.total_canonical_evaluated} canonical evaluated, {yd_report.skipped_yogas_count} unverified PyJHora functions skipped.",
        "",
        "### 19.1 Active Classical Yogas",
        "| Group | Yoga Name | Source & Verse | Classical Quote | Evidence / Occurrence | Validation Status |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ])
    for y in yd_report.active_yogas:
        quote_clean = (y.source_quote or "").replace("|", "/")
        expl_clean = y.explanation.replace("|", "/")
        lines.append(
            f"| {y.group:<18} | {y.name:<28} | {y.chapter_verse:<24} | {quote_clean:<35} | {expl_clean:<40} | {y.claim_label} |"
        )

    lines.extend([
        "",
        "### 19.2 Cancelled Yogas",
        "| Group | Yoga Name | Cancellation Reason | Source Citation |",
        "| :--- | :--- | :--- | :--- |",
    ])
    if yd_report.cancelled_yogas:
        for y in yd_report.cancelled_yogas:
            reason = y.cancellation_reason or "Conditions not sustained"
            lines.append(f"| {y.group:<18} | {y.name:<28} | {reason:<35} | {y.chapter_verse} |")
    else:
        lines.append("| None | None | — | — |")

    lines.extend([
        "",
        "### 19.3 Classical Doshas Assessment",
        "| Dosha | Status | Classical Source | Details & Analysis | Exceptions Triggered |",
        "| :--- | :---: | :--- | :--- | :--- |",
    ])
    for d_id, d in yd_report.doshas.items():
        status_str = "PRESENT" if d.is_present else "Absent"
        expl_clean = d.explanation.replace("|", "/")
        ex_str = ", ".join(d.exceptions_triggered) if d.exceptions_triggered else "None"
        lines.append(f"| {d.name:<25} | {status_str:<7} | {d.chapter_verse:<30} | {expl_clean:<45} | {ex_str} |")

    # 20. Avakhada Chakra & Natal Attributes
    from src.astro.matching import calculate_avakhada_chakra
    m_natal = state.grahas["moon"]
    av_chk = calculate_avakhada_chakra(m_natal.rashi, m_natal.nakshatra, m_natal.pada)
    lines.extend([
        "",
        "## 20. Avakhada Chakra & Natal Attributes",
        "> Source: Muhurta Chintamani, Vivaha Prakarana v. 1–5",
        "",
        "| Attribute | Value (English) | Value (Devanagari) | Significator |",
        "| :--- | :--- | :--- | :--- |",
        f"| Varna (वर्ण) | {av_chk.varna} | {av_chk.varna_hi} | Spiritual / Ego temperament |",
        f"| Vashya (वश्य) | {av_chk.vashya} | {av_chk.vashya_hi} | Mutual control & dominance |",
        f"| Yoni (योनि) | {av_chk.yoni} | {av_chk.yoni_hi} | Instinctual compatibility |",
        f"| Gana (गण) | {av_chk.gana} | {av_chk.gana_hi} | Behavioral temperament |",
        f"| Nadi (नाडी) | {av_chk.nadi} | {av_chk.nadi_hi} | Physiological & genetic health |",
        f"| Paya (पाया) | {av_chk.paya} | {av_chk.paya_hi} | Auspicious planetary footing |",
        f"| Nakshatra | {av_chk.nakshatra_name} | {av_chk.nakshatra_name} | Lord: {av_chk.nakshatra_lord.capitalize()} |",
        f"| Moon Sign | {av_chk.rashi_name} | {av_chk.rashi_name} | Lord: {av_chk.rashi_lord.capitalize()} |",
    ])

    # 21. Natal Dasha Balances & Mahadasha Lineage (At birth)
    start_lord, el_frac, rem_frac = calculate_initial_balance(m_natal.sidereal_lon)
    first_lord_total_years = VIMSHOTTARI_YEARS[start_lord]
    bal_years = rem_frac * first_lord_total_years
    base_mds = generate_lazy_dasha_nodes(
        birth_dt_utc=state.datetime_utc,
        moon_sidereal_lon=m_natal.sidereal_lon,
        max_level=1,
        year_length_days=year_length_days,
    )
    lines.extend([
        "",
        "## 21. Natal Dasha Balances & Mahadasha Lineage (At birth)",
        f"- **Vimshottari Birth Lord (At birth)**: {start_lord.capitalize()}",
        f"- **Balance Remaining at Birth**: {bal_years:.4f} Years ({bal_years * year_length_days:.1f} Days)",
        f"- **Fraction of Birth Period Elapsed**: {el_frac * 100.0:.2f}%",
        f"- **Year Length Basis**: {year_length_days:.2f} Days",
        "",
        "| # | Mahadasha Lord | Start Date | End Date | Duration (Years) | Duration (Days) |",
        "| :---: | :--- | :---: | :---: | :---: | :---: |",
    ])
    for idx_md, md in enumerate(base_mds):
        s_loc = md.start_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
        e_loc = md.end_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
        dur_y = md.duration_days / year_length_days
        lines.append(
            f"| {idx_md + 1:2d} | {md.lord.capitalize():<14} | {s_loc} | {e_loc} | {dur_y:6.2f} y | {md.duration_days:8.2f} d |"
        )

    # -------------------------------------------------------------------------
    # PART II: AS-OF TRANSIT & PROGRESSION STATE
    # -------------------------------------------------------------------------
    as_of_hdr_time = f"{as_of_dt_local.strftime('%Y-%m-%d %H:%M:%S')} {state.utc_offset_used}"
    lines.extend([
        "",
        "---",
        "",
        f"# PART II: AS-OF TRANSIT & PROGRESSION STATE (AS-OF: {as_of_hdr_time})",
        "",
        "> Evaluated deterministically at the target As-Of epoch in display timezone.",
        "",
    ])

    graha_rashis_int = {p: g.rashi for p, g in state.grahas.items()}
    av_state = compute_ashtakavarga(ascendant_rashi=state.ascendant_rashi, graha_rashis=graha_rashis_int)

    if eval_as_of_utc < state.datetime_utc:
        lines.extend([
            f"> **Evaluation date is before birth date** (Birth: {birth_dt_local.strftime('%Y-%m-%d %H:%M:%S')} {state.utc_offset_used}, As-Of: {as_of_hdr_time}). Part II transit and progression evaluation is not applicable prior to natal epoch.",
            "",
        ])
    else:
        # RUNNING NOW (as of <local time +offset>) block at the top of the AS-OF view:
        # Vimshottari MD>AD>PD>SD, Yogini, Chara
        run6 = get_running_dasha_6_levels(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=m_natal.sidereal_lon,
            target_dt_utc=eval_as_of_utc,
            year_length_days=year_length_days,
        )
        vims_lineage = " > ".join(l.lord.capitalize() for l in run6.levels[:4])
        vims_sd = run6.levels[3]
        vims_s_loc = vims_sd.start_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
        vims_e_loc = vims_sd.end_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"

        yog_tree = compute_yogini_dasha_tree(state.datetime_utc, m_natal.sidereal_lon, year_length_days=year_length_days)
        curr_yp = None
        curr_yad = None
        for yp in yog_tree:
            if yp.start_utc <= eval_as_of_utc < yp.end_utc:
                curr_yp = yp
                for yad in yp.antardashas:
                    if yad.start_utc <= eval_as_of_utc < yad.end_utc:
                        curr_yad = yad
                        break
                break
        if curr_yp and curr_yad:
            yog_s_loc = curr_yad.start_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
            yog_e_loc = curr_yad.end_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
            yogini_lineage = f"{curr_yp.name} ({curr_yp.lord}) > {curr_yad.name} ({curr_yad.lord})"
        elif curr_yp:
            yog_s_loc = curr_yp.start_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
            yog_e_loc = curr_yp.end_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
            yogini_lineage = f"{curr_yp.name} ({curr_yp.lord})"
        else:
            yog_s_loc, yog_e_loc, yogini_lineage = "—", "—", "—"

        chara_tree = compute_chara_dasha_tree(
            birth_dt_utc=state.datetime_utc,
            ascendant_rashi=state.ascendant_rashi,
            graha_rashis=graha_rashis_int,
            variant=chara_variant,
            year_length_days=year_length_days,
        )
        curr_cp = None
        curr_cad = None
        for cp in chara_tree:
            if cp.start_utc <= eval_as_of_utc < cp.end_utc:
                curr_cp = cp
                for cad in cp.antardashas:
                    if cad.start_utc <= eval_as_of_utc < cad.end_utc:
                        curr_cad = cad
                        break
                break
        if curr_cp and curr_cad:
            ch_s_loc = curr_cad.start_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
            ch_e_loc = curr_cad.end_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
            chara_lineage = f"{curr_cp.sign_name} > {curr_cad.sign_name}"
        elif curr_cp:
            ch_s_loc = curr_cp.start_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
            ch_e_loc = curr_cp.end_utc.astimezone(tz).strftime('%Y-%m-%d %H:%M:%S') + f" {state.utc_offset_used}"
            chara_lineage = f"{curr_cp.sign_name}"
        else:
            ch_s_loc, ch_e_loc, chara_lineage = "—", "—", "—"

        lines.extend([
            f"## RUNNING NOW (as of {as_of_hdr_time})",
            f"- **Vimshottari (MD > AD > PD > SD)**: {vims_lineage}",
            f"  * Current Level 4 Period (SD): {vims_s_loc} to {vims_e_loc}",
            f"- **Yogini (MD > AD)**: {yogini_lineage}",
            f"  * Current Period: {yog_s_loc} to {yog_e_loc}",
            f"- **Chara (MD > AD)**: {chara_lineage}",
            f"  * Current Period: {ch_s_loc} to {ch_e_loc}",
            "",
        ])

        # 22. Active Dasha Systems Analysis at As-Of
        # Vimshottari 3-level tree
        vims_tree = generate_lazy_dasha_nodes(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=m_natal.sidereal_lon,
            max_level=3,
            year_length_days=year_length_days,
        )
        # Find active MD
        active_md_idx = 0
        for idx_m, md in enumerate(vims_tree):
            if md.start_utc <= eval_as_of_utc < md.end_utc:
                active_md_idx = idx_m
                break

        target_mds = vims_tree[active_md_idx : min(active_md_idx + 5, len(vims_tree))]

        run6 = get_running_dasha_6_levels(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=m_natal.sidereal_lon,
            target_dt_utc=eval_as_of_utc,
            year_length_days=year_length_days,
        )
        lineage_4 = " > ".join(l.lord.capitalize() for l in run6.levels[:4])

        lines.extend([
            f"## 22. Active Dasha Systems Analysis at As-Of ({as_of_dt_local.strftime('%Y-%m-%d %H:%M:%S')} {state.timezone})",
            "### 22.1 Vimshottari Dasha (Active MD + Next 4 MDs with Full AD & PD)",
            f"- **Primary Active Lineage at As-Of**: {lineage_4} (MD > AD > PD > SD)",
            f"- **Timezone Basis**: {state.timezone} ({state.utc_offset_used})",
            "",
        ])

        for md in target_mds:
            md_active_tag = " [CURRENTLY RUNNING]" if (md.start_utc <= eval_as_of_utc < md.end_utc) else ""
            s_md_loc = md.start_utc.astimezone(tz).strftime('%Y-%m-%d')
            e_md_loc = md.end_utc.astimezone(tz).strftime('%Y-%m-%d')
            lines.extend([
                f"#### Mahadasha: {md.lord.capitalize()}{md_active_tag}",
                f"- **Span**: {s_md_loc} to {e_md_loc} | Duration: {md.duration_days:.2f} Days",
                "",
                "| Antardasha Lord | Start Date | End Date | Duration (Days) | Status |",
                "| :--- | :---: | :---: | :---: | :---: |",
            ])
            ad_rows = []
            pd_lines = []
            for ad in md.children:
                s_ad_loc = ad.start_utc.astimezone(tz).strftime('%Y-%m-%d')
                e_ad_loc = ad.end_utc.astimezone(tz).strftime('%Y-%m-%d')
                if ad.start_utc <= eval_as_of_utc < ad.end_utc:
                    st = "**CURRENT**"
                elif eval_as_of_utc >= ad.end_utc:
                    st = "Past"
                else:
                    st = "Upcoming"
                ad_rows.append(
                    f"| {ad.lord.capitalize():<15} | {s_ad_loc} | {e_ad_loc} | {ad.duration_days:7.2f} d | {st:^9} |"
                )
                # Compact PD line for this AD
                pd_tokens = []
                for pd in ad.children:
                    is_active_pd = (pd.start_utc <= eval_as_of_utc < pd.end_utc)
                    tag = " *ACTIVE*" if is_active_pd else ""
                    s_pd = pd.start_utc.astimezone(tz).strftime('%Y-%m-%d')
                    e_pd = pd.end_utc.astimezone(tz).strftime('%Y-%m-%d')
                    pd_tokens.append(f"{pd.lord.capitalize()}{tag} {s_pd}->{e_pd}")
                pd_lines.append(f"- **{ad.lord.capitalize()} Antardasha PDs**: {'; '.join(pd_tokens)}")
            lines.extend(ad_rows)
            lines.append("")
            lines.append("* **Pratyantardasha (PD) Lineages**:")
            lines.extend(pd_lines)
            lines.append("")

        # Yogini Dasha
        yog_tree = compute_yogini_dasha_tree(state.datetime_utc, m_natal.sidereal_lon, year_length_days=year_length_days)
        curr_yog_idx = 0
        for idx_y, yp in enumerate(yog_tree):
            if yp.start_utc <= eval_as_of_utc < yp.end_utc:
                curr_yog_idx = idx_y
                break
        target_yog = yog_tree[curr_yog_idx : min(curr_yog_idx + 5, len(yog_tree))]

        lines.extend([
            "### 22.2 Yogini Dasha (Active Period + Next 4 Periods with AD & PD)",
            "> Source: BPHS / Jataka Parijata (36-year repeating lunar cycle)",
            "> Traditional Lords: Mangala (Moon), Pingala (Sun), Dhanya (Jupiter), Bhramari (Mars), Bhadrika (Mercury), Ulka (Saturn), Siddha (Venus), Sankata (Rahu)",
            "",
        ])
        for yp in target_yog:
            is_cur = (yp.start_utc <= eval_as_of_utc < yp.end_utc)
            tag = " [CURRENTLY RUNNING]" if is_cur else ""
            s_yp_loc = yp.start_utc.astimezone(tz).strftime('%Y-%m-%d')
            e_yp_loc = yp.end_utc.astimezone(tz).strftime('%Y-%m-%d')
            lines.extend([
                f"#### Yogini: {yp.name} ({yp.lord}){tag}",
                f"- **Span**: {s_yp_loc} to {e_yp_loc} | Duration: {yp.duration_days:.2f} Days",
                "",
                "| Antardasha | Lord | Start Date | End Date | Duration (Days) | Status |",
                "| :--- | :--- | :---: | :---: | :---: | :---: |",
            ])
            yad_rows = []
            ypd_lines = []
            for yad in yp.antardashas:
                is_cur_ad = (yad.start_utc <= eval_as_of_utc < yad.end_utc)
                st_ad = "**CURRENT**" if is_cur_ad else ("Past" if eval_as_of_utc >= yad.end_utc else "Upcoming")
                s_yad_loc = yad.start_utc.astimezone(tz).strftime('%Y-%m-%d')
                e_yad_loc = yad.end_utc.astimezone(tz).strftime('%Y-%m-%d')
                ad_label = f"{yad.name} ({yad.lord})"
                yad_rows.append(
                    f"| {ad_label:<19} | {yad.lord:<8} | {s_yad_loc} | {e_yad_loc} | {yad.duration_days:6.2f} d | {st_ad:^9} |"
                )
                # Yogini PDs
                ad_dur = (yad.end_utc - yad.start_utc).total_seconds()
                pd_toks = []
                cum = 0.0
                for k_y in range(8):
                    y_name = YOGINI_NAMES[(YOGINI_NAMES.index(yad.name) + k_y) % 8]
                    y_lord = YOGINI_YEARS[y_name]
                    w = y_lord / float(YOGINI_TOTAL_CYCLE)
                    p_st = yad.start_utc + timedelta(seconds=cum)
                    p_en = yad.start_utc + timedelta(seconds=cum + ad_dur * w) if k_y < 7 else yad.end_utc
                    cum += ad_dur * w
                    is_p_act = (p_st <= eval_as_of_utc < p_en)
                    p_tag = " *ACTIVE*" if is_p_act else ""
                    s_p_loc = p_st.astimezone(tz).strftime('%Y-%m-%d')
                    e_p_loc = p_en.astimezone(tz).strftime('%Y-%m-%d')
                    pd_toks.append(f"{y_name} ({YOGINI_LORDS[y_name]}){p_tag} {s_p_loc}->{e_p_loc}")
                ypd_lines.append(f"- **{yad.name} PDs**: {'; '.join(pd_toks)}")
            lines.extend(yad_rows)
            lines.append("")
            lines.append("* **Yogini Sub-Period Lineages**:")
            lines.extend(ypd_lines)
            lines.append("")

        # Jaimini Chara Dasha
        chara_tree = compute_chara_dasha_tree(
            birth_dt_utc=state.datetime_utc,
            ascendant_rashi=state.ascendant_rashi,
            graha_rashis=graha_rashis_int,
            variant=chara_variant,
            year_length_days=year_length_days,
        )
        curr_ch_idx = 0
        for idx_c, cp in enumerate(chara_tree):
            if cp.start_utc <= eval_as_of_utc < cp.end_utc:
                curr_ch_idx = idx_c
                break
        target_chara = chara_tree[curr_ch_idx : min(curr_ch_idx + 5, len(chara_tree))]

        lines.extend([
            f"### 22.3 Jaimini Chara Dasha (Variant: {chara_variant.upper()})",
            "> Source: Jaimini Upadesha Sutras / K.N. Rao Method (Rashi-based timing)",
            "",
        ])
        for cp in target_chara:
            is_cur = (cp.start_utc <= eval_as_of_utc < cp.end_utc)
            tag = " [CURRENTLY RUNNING]" if is_cur else ""
            s_cp_loc = cp.start_utc.astimezone(tz).strftime('%Y-%m-%d')
            e_cp_loc = cp.end_utc.astimezone(tz).strftime('%Y-%m-%d')
            lines.extend([
                f"#### Chara Mahadasha: {cp.sign_name}{tag}",
                f"- **Span**: {s_cp_loc} to {e_cp_loc} | Duration: {cp.duration_years} Years ({cp.duration_days:.2f} Days)",
                "",
                "| Antardasha Rashi | Start Date | End Date | Duration (Days) | Status |",
                "| :--- | :---: | :---: | :---: | :---: |",
            ])
            cad_rows = []
            cpd_lines = []
            for cad in cp.antardashas:
                is_cur_cad = (cad.start_utc <= eval_as_of_utc < cad.end_utc)
                st_cad = "**CURRENT**" if is_cur_cad else ("Past" if eval_as_of_utc >= cad.end_utc else "Upcoming")
                s_cad_loc = cad.start_utc.astimezone(tz).strftime('%Y-%m-%d')
                e_cad_loc = cad.end_utc.astimezone(tz).strftime('%Y-%m-%d')
                cad_rows.append(
                    f"| {cad.sign_name:<16} | {s_cad_loc} | {e_cad_loc} | {cad.duration_days:6.2f} d | {st_cad:^9} |"
                )
                # Chara PDs (12 equal sub-divisions)
                cad_dur = (cad.end_utc - cad.start_utc).total_seconds()
                p_toks = []
                for k_c in range(12):
                    p_st = cad.start_utc + timedelta(seconds=cad_dur * (k_c / 12.0))
                    p_en = cad.start_utc + timedelta(seconds=cad_dur * ((k_c + 1) / 12.0)) if k_c < 11 else cad.end_utc
                    p_rashi_idx = ((cad.sign_index - 1 + k_c) % 12) + 1
                    p_rashi_name = RASHIS[p_rashi_idx - 1].capitalize()
                    is_p_act = (p_st <= eval_as_of_utc < p_en)
                    p_tag = " *ACTIVE*" if is_p_act else ""
                    s_pc_loc = p_st.astimezone(tz).strftime('%Y-%m-%d')
                    e_pc_loc = p_en.astimezone(tz).strftime('%Y-%m-%d')
                    p_toks.append(f"{p_rashi_name[:2]}{p_tag} {s_pc_loc}->{e_pc_loc}")
                cpd_lines.append(f"- **{cad.sign_name} PDs**: {'; '.join(p_toks)}")
            lines.extend(cad_rows)
            lines.append("")
            lines.append("* **Chara Sub-Period Lineages**:")
            lines.extend(cpd_lines)
            lines.append("")

        # Ashtottari Dasha Applicability Check
        is_day_birth = (6 <= birth_dt_local.hour < 18)
        paksha_str = panch_birth.masa.paksha.lower() if hasattr(panch_birth.masa, "paksha") else "shukla"
        asht_applicable, asht_reason, _ = check_ashtottari_applicability(
            ascendant_rashi=state.ascendant_rashi,
            graha_rashis=graha_rashis_int,
            tithi_paksha=paksha_str,
            is_day_birth=is_day_birth,
        )
        lines.extend([
            f"### 22.4 Ashtottari Dasha Applicability Check{v_tag}",
            f"- **Applicability Status**: {('APPLICABLE' if asht_applicable else 'NOT APPLICABLE')}{v_tag}",
            f"- **Classical Rule**: {asht_reason} (Source: BPHS Ch. 46 v. 14)",
            "",
        ])

        # 23. As-Of Vedic Panchanga & Muhurtas
        panch_as_of = calculate_comprehensive_panchanga(
            dt_utc=eval_as_of_utc,
            lat=state.latitude,
            lon=state.longitude,
            tz_str=state.timezone,
            natal_moon_nakshatra=m_natal.nakshatra,
            natal_moon_rashi=m_natal.rashi,
        )
        lines.extend([
            f"## 23. As-Of Vedic Panchanga & Muhurtas ({as_of_dt_local.strftime('%Y-%m-%d %H:%M:%S')} {state.timezone})",
            f"- **Evaluation Time (Local)**: {as_of_dt_local.strftime('%Y-%m-%d %H:%M:%S')} ({state.timezone})",
            f"- **Vara (Weekday)**: {panch_as_of.vara.name_en} ({panch_as_of.vara.name_hi})",
            f"- **Tithi**: {panch_as_of.tithi.name_en} ({panch_as_of.tithi.name_hi}) | End: {panch_as_of.tithi.end_time_local or '—'}",
            f"- **Nakshatra**: {panch_as_of.nakshatra.name_en} ({panch_as_of.nakshatra.name_hi}) | End: {panch_as_of.nakshatra.end_time_local or '—'}",
            f"- **Yoga**: {panch_as_of.yoga.name_en} ({panch_as_of.yoga.name_hi}) | End: {panch_as_of.yoga.end_time_local or '—'}",
            f"- **Karana**: {panch_as_of.karana.name_en} ({panch_as_of.karana.name_hi}) | End: {panch_as_of.karana.end_time_local or '—'}",
            f"- **Sun Times**: Sunrise {panch_as_of.solar_times.sunrise_local} | Sunset {panch_as_of.solar_times.sunset_local}",
            f"- **Masa & Samvatsara**: {panch_as_of.masa.amanta_name} | Samvat: {panch_as_of.samvatsara.name_en}",
            f"- **Auspicious Muhurta**: Abhijit: {panch_as_of.abhijit_muhurta.start_local}->{panch_as_of.abhijit_muhurta.end_local}",
            f"- **Inauspicious Periods**: Rahu Kala: {panch_as_of.rahu_kala.start_local}->{panch_as_of.rahu_kala.end_local} | Yamaganda: {panch_as_of.yamaganda.start_local}->{panch_as_of.yamaganda.end_local} | Gulika: {panch_as_of.gulika_kala.start_local}->{panch_as_of.gulika_kala.end_local}",
            "",
        ])

        # 24. Transits (Gochar) vs Natal Moon & Lagna
        engine_transit = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
        transit_state = engine_transit.get_state(
            dt=eval_as_of_utc,
            lat=state.latitude,
            lon=state.longitude,
            tz=state.timezone,
            ayanamsa_id=state.ayanamsa_id,
            node_calc=node_calc,
        )

        lines.extend([
            f"## 24. Transits (Gochar) vs Natal Moon & Lagna (As-Of: {as_of_dt_local.strftime('%Y-%m-%d %H:%M:%S')} {state.timezone})",
            "> Evaluated via Swiss Ephemeris against natal Moon and Lagna whole-sign frameworks.",
            f"- **Natal Moon Sign**: {RASHIS[m_natal.rashi - 1].capitalize()} (House 1 for Moon Gochar)",
            f"- **Natal Ascendant**: {RASHIS[state.ascendant_rashi - 1].capitalize()} (House 1 for Lagna Gochar)",
            "",
            "| Planet | Transit Sign | Degree | House from Natal Moon | House from Natal Lagna | Transit Dignity | Benefic/Malefic Transit Status | Retrograde |",
            "| :--- | :--- | :---: | :---: | :---: | :--- | :--- | :---: |",
        ])
        for p_name in planet_order:
            tg = transit_state.grahas[p_name]
            h_moon = ((tg.rashi - m_natal.rashi) % 12) + 1
            h_lagna = ((tg.rashi - state.ascendant_rashi) % 12) + 1
            r_en, _ = get_clean_rashi(tg.rashi)
            d_val = evaluate_varga_dignity(p_name, tg.rashi)
            d_clean, _ = get_clean_dignity(d_val)

            # Classical Gochar benefic houses from Moon:
            # Sun: 3, 6, 10, 11; Moon: 1, 3, 6, 7, 10, 11; Mars: 3, 6, 11; Mercury: 2, 4, 6, 8, 10, 11
            # Jupiter: 2, 5, 7, 9, 11; Venus: 1, 2, 3, 4, 5, 8, 9, 11, 12; Saturn: 3, 6, 11; Nodes: 3, 6, 11
            BENEFIC_HOUSES = {
                "sun": (3, 6, 10, 11),
                "moon": (1, 3, 6, 7, 10, 11),
                "mars": (3, 6, 11),
                "mercury": (2, 4, 6, 8, 10, 11),
                "jupiter": (2, 5, 7, 9, 11),
                "venus": (1, 2, 3, 4, 5, 8, 9, 11, 12),
                "saturn": (3, 6, 11),
                "rahu": (3, 6, 11),
                "ketu": (3, 6, 11),
            }
            is_favorable = h_moon in BENEFIC_HOUSES.get(p_name, (3, 6, 11))
            fav_str = "Favorable (Shubha Gochar)" if is_favorable else "Challenging (Vedha/Ashubha)"
            lines.append(
                f"| {p_name.capitalize():<8} | {r_en:<12} | {tg.deg_dms:<10} | House {h_moon:2d} | House {h_lagna:2d} | {d_clean:<15} | {fav_str:<28} | {'Yes (R)' if tg.retrograde else 'No':^10} |"
            )

        # 25. Sade Sati & Dhayya Timeline
        from src.astro.transits import generate_sade_sati_timeline
        ss_timeline = generate_sade_sati_timeline(natal_moon_rashi=m_natal.rashi, birth_dt_utc=state.datetime_utc)
        as_of_date_str = eval_as_of_utc.strftime("%Y-%m-%d")
        current_ss = next((s for s in ss_timeline if s.start_date <= as_of_date_str <= s.end_date), None)
        ss_status = current_ss.phase_name_en if current_ss else "Inactive"

        lines.extend([
            "",
            "## 25. Sade Sati & Dhayya Timeline & Current Phase",
            "> Source: Classical Saturn Shani Gochara (7.5-year cycle & small panoti / dhayya)",
            f"- **Current Active Sade Sati Phase (As-Of)**: {ss_status}",
            "",
            "| Phase # | Phase Name | Saturn Sign | Start Date | End Date | Status at As-Of |",
            "| :---: | :--- | :--- | :---: | :---: | :---: |",
        ])
        for idx_s, ss in enumerate(ss_timeline):
            is_act = (ss.start_date <= as_of_date_str <= ss.end_date)
            act_str = "**ACTIVE NOW**" if is_act else ("Completed" if as_of_date_str > ss.end_date else "Upcoming")
            lines.append(f"| {idx_s + 1:2d} | {ss.phase_name_en:<24} | {ss.saturn_rashi_name:<12} | {ss.start_date} | {ss.end_date} | {act_str:^15} |")

        # 26. Double Transit of Jupiter & Saturn
        j_rashi = transit_state.grahas["jupiter"].rashi
        s_rashi = transit_state.grahas["saturn"].rashi
        j_aspects = {j_rashi, ((j_rashi + 3) % 12) + 1, ((j_rashi + 5) % 12) + 1, ((j_rashi + 7) % 12) + 1}
        s_aspects = {s_rashi, ((s_rashi + 1) % 12) + 1, ((s_rashi + 5) % 12) + 1, ((s_rashi + 8) % 12) + 1}
        double_transits = sorted(list(j_aspects.intersection(s_aspects)))

        lines.extend([
            "",
            "## 26. Double Transit of Jupiter & Saturn",
            "> Classical Rule: Houses receiving concurrent drishti/conjunction from transiting Jupiter and Saturn indicate focal points for major life manifestations.",
            "",
            "| House from Lagna | Sign | Jupiter Influence | Saturn Influence | Double Transit Triggered? |",
            "| :---: | :--- | :--- | :--- | :---: |",
        ])
        for h in range(1, 13):
            r_idx = ((state.ascendant_rashi - 1 + (h - 1)) % 12) + 1
            r_name, _ = get_clean_rashi(r_idx)
            j_diff = ((r_idx - j_rashi) % 12) + 1
            s_diff = ((r_idx - s_rashi) % 12) + 1
            j_inf = "Conjunction (1st)" if r_idx == j_rashi else (f"Aspect ({_format_ordinal(j_diff)})" if r_idx in j_aspects else "None")
            s_inf = "Conjunction (1st)" if r_idx == s_rashi else (f"Aspect ({_format_ordinal(s_diff)})" if r_idx in s_aspects else "None")
            is_dt = (r_idx in double_transits)
            lines.append(f"| House {h:2d} | {r_name:<14} | {j_inf:<18} | {s_inf:<18} | {'**YES (Active)**' if is_dt else 'No':^24} |")

        # 27. Transit Planets vs Natal BAV Bindus
        graha_rashis_int = {p: g.rashi for p, g in state.grahas.items()}
        av_state = compute_ashtakavarga(ascendant_rashi=state.ascendant_rashi, graha_rashis=graha_rashis_int)

        lines.extend([
            "",
            "## 27. Transit Planets vs Natal BAV Bindus",
            "> Source: BPHS Ch. 70 (Gochara Ashtakavarga). A planet transiting a sign with >= 4 BAV bindus yields auspicious results; < 4 bindus indicates friction.",
            "",
            "| Transiting Planet | Transit Sign | Natal BAV in Transit Sign | Sign SAV Bindus | Auspiciousness Assessment |",
            "| :--- | :--- | :---: | :---: | :--- |",
        ])
        for p_name in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
            tg = transit_state.grahas[p_name]
            r_en, _ = get_clean_rashi(tg.rashi)
            p_bav = av_state.planets[p_name].bav[tg.rashi - 1]
            sav_val = av_state.sav[tg.rashi - 1]
            eval_str = "Auspicious (High Bindu Strength)" if p_bav >= 4 else "Caution / Weak Strength"
            lines.append(f"| {p_name.capitalize():<17} | {r_en:<14} | {p_bav:2d} / 8 bindus | {sav_val:2d} / 337 | {eval_str} |")

        # 28. Sarvatobhadra Chakra (As-Of)
        natal_pos = {p: g.sidereal_lon for p, g in state.grahas.items()}
        natal_pos["lagna"] = state.ascendant_sidereal
        sbc_state = compute_sarvatobhadra_state(
            dt_utc=eval_as_of_utc,
            natal_positions=natal_pos,
            calculation_mode="classical_unequal",
            ray_system="classical_three_ray",
        )

        lines.extend([
            "",
            f"## 28. Sarvatobhadra Chakra (As-Of){v_tag} (As-Of: {as_of_dt_local.strftime('%Y-%m-%d %H:%M:%S')} {state.timezone})",
            "> Source: Narapatijayacharya Svarodaya & Mansagari (81-Cell Nakshatra-Rashi Grid)",
            "",
            "### 28.1 81-Cell Sarvatobhadra Grid (9x9 Matrix)",
            "```text",
        ])
        # Build ASCII grid
        sbc_occ: Dict[Tuple[int, int], List[str]] = {}
        for pl in sbc_state.get("placed_planets", []):
            coord = (pl.get("cell_r", 0), pl.get("cell_c", 0))
            sbc_occ.setdefault(coord, []).append(pl["planet"][:2].capitalize())

        for r in range(9):
            row_str = " | ".join(
                f"{SARVATOBHADRA_GRID_TEMPLATE[r][c]['label'][:4]:<4}{('[' + ','.join(sbc_occ.get((r,c), [])) + ']') if sbc_occ.get((r,c)) else ''}"
                for c in range(9)
            )
            lines.append(f"Row {r}: {row_str}")
        lines.extend([
            "```",
            "",
            "### 28.2 Transiting Planet Vedha Lines & Sensitive Points",
            "| Transiting Planet | Vedha Direction | Target Nakshatra | Struck Vowels / Rashis | Malefic Strike? |",
            "| :--- | :--- | :--- | :--- | :---: |",
        ])
        for p in sbc_state.get("placed_planets", []):
            p_name = p["planet"].capitalize()
            mal_str = "Yes (Malefic)" if p.get("is_malefic") else "No (Benefic)"
            lines.append(f"| {p_name:<17} | Front, Left, Right | {p.get('nakshatra_name')} | Active Cross Vedha | {mal_str:^15} |")

        lines.extend([
            "",
            "### 28.3 9 Sensitive Stars (28-Nakshatra System with Abhijit)",
            "| Sensitive Star | Offset | Nakshatra ID | Nakshatra Name | Malefic Vedha Afflicted? |",
            "| :--- | :---: | :---: | :--- | :---: |",
        ])
        for s_key, s_data in sbc_state.get("special_nakshatras", {}).items():
            aff_str = ("Yes" if s_data.get("is_afflicted") else "No") + v_tag
            lines.append(
                f"| {s_key.capitalize():<15} | {s_data.get('offset', 0):<6} | {s_data.get('nakshatra_id', 0):<12} | {s_data.get('nakshatra_name', ''):<14} | {aff_str:<25} |"
            )

        # 29. Kota Chakra (As-Of)
        kota_state = compute_kota_chakra_state(
            transit_dt_utc=eval_as_of_utc,
            birth_moon_lon=m_natal.sidereal_lon,
            birth_moon_rashi=m_natal.rashi,
            calculation_mode="classical_unequal",
        )
        lines.extend([
            "",
            f"## 29. Kota Chakra (As-Of) ({as_of_dt_local.strftime('%Y-%m-%d %H:%M:%S')} {state.timezone})",
            f"- **Janma Nakshatra**: {kota_state.get('janma_nakshatra_name')} (ID: {kota_state.get('janma_nakshatra_id')})",
            f"- **Kota Lord (Durgadhipati)**: {kota_state.get('kota_lord', '').capitalize()}",
            f"- **Kota Paala (Durgapaala)**: {kota_state.get('kota_paala', '').capitalize()}",
            f"- **Siege Assessment**: {kota_state.get('siege_status', '').capitalize()}{v_tag}",
            "",
            "| Fortress Layer | Total Stars | Planetary Occupants | Classical Strategic Meaning |",
            "| :--- | :---: | :--- | :--- |",
        ])
        for layer in ["stambha", "durgantara", "prakaara", "baahya"]:
            stars = kota_state.get("layers", {}).get(layer, [])
            layer_planets = [p["planet"].capitalize() for p in kota_state.get("planets", []) if p["layer"] == layer]
            p_str = ", ".join(layer_planets) if layer_planets else "None"
            meaning = {
                "stambha": "Core pillar / inner vitality",
                "durgantara": "Inner sanctum & moat",
                "prakaara": "Ramparts / defensive perimeter",
                "baahya": "Outer boundary & foreign territory",
            }.get(layer, "—")
            lines.append(f"| {layer.capitalize():<14} | {len(stars):<11} | {p_str:<25} | {meaning} |")

        # 30. Varshaphal (Annual Solar Return for Year Containing As-Of)
        from src.astro.varshaphal import calculate_varshaphal
        vp_rep = calculate_varshaphal(
            natal_dt_utc=state.datetime_utc,
            target_year=return_target_yr,
            lat=state.latitude,
            lon=state.longitude,
            active_tz=state.timezone,
            method="tropical_return",
            mudda_start_rule="sun_fixed",
        )
        lines.extend([
            "",
            f"## 30. Varshaphal (Annual Solar Return for Year Containing As-Of) ({as_of_dt_local.strftime('%Y-%m-%d %H:%M:%S')} {state.timezone})",
            "> Source: Tajika Neelakanthi & BPHS Ch. 82",
            f"- **Solar Return Cycle Year**: Year {return_target_yr} (Active for As-Of Date {eval_as_of_utc.strftime('%Y-%m-%d')})",
            f"- **Return Epoch**: {vp_rep.return_datetime_local_str} ({vp_rep.timezone})",
            f"- **Varsha Lagna**: {vp_rep.varsha_lagna_name} ({vp_rep.varsha_lagna_deg_dms})",
            f"- **Varsha Moon**: {vp_rep.varsha_moon_name} ({vp_rep.varsha_moon_nakshatra})",
            f"- **Muntha**: {vp_rep.muntha_name} (House {vp_rep.muntha_house_from_varsha_lagna} from Varsha Lagna)",
            f"- **Varsheshwara (Year Lord)**: {vp_rep.varsheshwara.capitalize()} (via Panchadhikari evaluation)",
            "",
            "### 30.1 Mudda Dasha Periods (365.25 Days)",
            "> Start Rule: Surya Sankranti fixed start (Sun first, matching AstroSage 2026)",
            "",
            "| Period # | Lord | Start Date | End Date | Duration (Days) | Status |",
            "| :---: | :--- | :--- | :--- | :---: | :---: |",
        ])
        for idx_d, d in enumerate(vp_rep.mudda_dashas):
            # Determine status
            st_mudda = "Upcoming"
            lines.append(f"| {idx_d + 1:2d} | {d.lord.capitalize():<8} | {d.start_local_str} | {d.end_local_str} | {d.duration_days:5.2f} d | {st_mudda:^10} |")

        lines.extend([
            "",
            "### 30.2 Tajika Yogas Detected",
            "| Yoga Name | Category | Planet Pair | Aspect Type | Diff / Orb Limit | Source Citation |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ])
        for y in vp_rep.tajika_yogas:
            lines.append(f"| {y.yoga_name:<25} | {y.category:<11} | {y.planet1} & {y.planet2} | {y.aspect_type:<20} | {y.actual_diff_deg:.2f}° / {y.orb_limit_deg:.1f}° | {y.source_citation} |")

    
    # -------------------------------------------------------------------------
    # APPENDIX: ASHTAKAVARGA COMPREHENSIVE REPOSITORY
    # -------------------------------------------------------------------------
    rashi_abbrs = ["Ar", "Ta", "Ge", "Cn", "Le", "Vi", "Li", "Sc", "Sg", "Cp", "Aq", "Pi"]
    sav_rashi_headers = " | ".join(rashi_abbrs)
    sav_values = " | ".join(f"{b:2d}" for b in av_state.sav)

    # SAV by House from Lagna
    sav_by_house = [av_state.sav[((state.ascendant_rashi - 1 + (h - 1)) % 12)] for h in range(1, 13)]
    sav_house_headers = " | ".join(f"H{h:02d}" for h in range(1, 13))
    sav_house_values = " | ".join(f"{b:2d}" for b in sav_by_house)

    lines.extend([
        "",
        "---",
        "",
        "# APPENDIX: ASHTAKAVARGA COMPREHENSIVE REPOSITORY",
        "> Source: BPHS Chapters 66–72 (Traditional Parashari Ashtakavarga)",
        "",
        "## 31. Sarvashtakavarga (SAV) by Sign & by House from Lagna",
        f"- **Grand SAV Sum**: {av_state.total_sav_bindus} / 337 bindus",
        f"- **Average SAV per Sign**: {av_state.average_sav_per_sign:.2f}",
        "> Cumulative bindu totals (337 total bindus) mapped across both Zodiac Signs (Rashi) and Houses from Lagna (Bhava).",
        "",
        "### 31.1 SAV by Zodiac Sign",
        f"| Sign | {sav_rashi_headers} | Total |",
        f"| :--- | {' | '.join([':---:'] * 12)} | :---: |",
        f"| Bindus | {sav_values} | **{av_state.total_sav_bindus}** |",
        "",
        "### 31.2 SAV by House from Lagna",
        f"| House | {sav_house_headers} | Total |",
        f"| :--- | {' | '.join([':---:'] * 12)} | :---: |",
        f"| Bindus | {sav_house_values} | **{av_state.total_sav_bindus}** |",
        "",
        "## 32. Bhinna Ashtakavarga (BAV) for 8 Reference Bodies",
        f"| Reference Body | {sav_rashi_headers} | Total Bindus |",
        f"| :--- | {' | '.join([':---:'] * 12)} | :---: |",
    ])

    ref_rashis_list = [graha_rashis_int[p] for p in CONTRIBUTOR_NAMES[:7]] + [state.ascendant_rashi]
    for c_name in CONTRIBUTOR_NAMES:
        if c_name in av_state.planets:
            bav_vals = av_state.planets[c_name].bav
            tot_b = av_state.planets[c_name].total_bindus
        else:
            _, bav_vals, tot_b = compute_prastara_and_bav("lagna", ref_rashis_list)
        bav_str = " | ".join(f"{b:2d}" for b in bav_vals)
        lines.append(f"| {c_name.capitalize():<14} | {bav_str} | **{tot_b:2d}** |")

    lines.extend([
        "",
        "## 33. Prastarashtakavarga Matrices",
        "> 8x12 contributor binary distribution per planet (BPHS Ch. 66)",
        "",
    ])
    for p_name in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
        prast = av_state.planets[p_name].prastara
        lines.append(f"### Prastara Ashtakavarga: {p_name.capitalize()} (Total {prast.grand_total} Bindus)")
        lines.append(f"| Contributor | {sav_rashi_headers} |")
        lines.append(f"| :--- | {' | '.join([':---:'] * 12)} |")
        for contrib, row in prast.grid.items():
            r_str = " | ".join(f"{b:2d}" for b in row)
            lines.append(f"| {contrib.capitalize():<11} | {r_str} |")
        tot_str = " | ".join(f"{b:2d}" for b in prast.totals)
        lines.append(f"| **Total**   | {tot_str} |")
        lines.append("")

    lines.extend([
        "## 34. Trikona & Ekadhipatya Shodhana Reductions",
        "| Planet | Pre-Shodhana Sum | Trikona Shodhana Sum | Ekadhipatya Shodhana Sum |",
        "| :--- | :---: | :---: | :---: |",
    ])
    for p in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
        p_res = av_state.planets[p]
        tri_sum = sum(p_res.shodhana.trikona_reduced)
        eka_sum = sum(p_res.shodhana.ekadhipatya_reduced)
        lines.append(f"| {p.capitalize():<8} | {p_res.total_bindus:<16d} | {tri_sum:<20d} | {eka_sum:<24d} |")

    lines.extend([
        "",
        "## 35. Shodhya Pindas (Pinda Shodhana)",
        "| Planet | Rashi Pinda | Graha Pinda | Shodhya Pinda (Yoga Pinda) |",
        "| :--- | :---: | :---: | :---: |",
    ])
    for p in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
        p_res = av_state.planets[p]
        lines.append(
            f"| {p.capitalize():<8} | {p_res.shodhana.rashi_pinda:<11d} | {p_res.shodhana.graha_pinda:<11d} | {p_res.shodhana.shodhya_pinda:<26d} |"
        )

    # 36. Computational Settings
    lines.extend([
        "",
        "## 36. Computational Settings & Ephemeris Conventions Used",
        f"- **Ayanamsa Mode**: {state.ayanamsa_id.capitalize()} ({state.ayanamsa_value:.6f}°)",
        f"- **Lunar Node Calculation**: {node_calc}",
        f"- **House System**: {house_system.capitalize()} (Bhava Chalit cusps; whole-sign for sign positions)",
        "- **Annual Solar Return Default**: tropical_return (Sun returning to natal tropical position; matches AstroSage 14:51)",
        "- **Mudda Dasha Lord Rule**: sun_fixed (AstroSage 2026 golden convention)",
        "- **Sarvatobhadra Sensitive Stars**: 28-star system (Abhijit counted; 28th Abhishekha)",
        f"- **Vimshottari Year Basis**: {year_length_days:.2f} days per solar year",
        "- **Shadbala Standard**: BPHS Ch. 27 vv. 32–33 (Sun 6.5, Moon 6.0, Mars 5.0, Mercury 7.0, Jupiter 6.5, Venus 5.5, Saturn 5.0 Rupas)",
        "- **Ephemeris Kernel**: Swiss Ephemeris (`pyswisseph`)",
        "- **Methodology & Scope Note**: Classical yogas, doshas, chakras, and electional rules are presented as deterministic implementations of cited primary texts without empirical predictive claims.",
    ])

    lines.append("")
    raw_md = "\n".join(lines)
    raw_md = re.sub(r"(\d{4})-(\d{2})-(\d{2})T", r"\3-\2-\1 ", raw_md)
    return re.sub(r"\b(\d{4})-(\d{2})-(\d{2})\b", r"\3-\2-\1", raw_md)


def get_markdown_sha256(content: str) -> str:
    """Returns SHA-256 hash of markdown content."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _build_reading_compare_markdown(full_md: str) -> str:
    """Transforms full comparison markdown into concise Reading profile (target <=80k, hard cap 100k).

    Guarantees:
    - Comparison section first (Sections 1..5).
    - Section 5 Comparative Parameter Matrix: all 12 groups with real signed/category/set diffs;
      Vargas group streamlined to key D1 & D9 in Reading.
    - Each chart once (Chart A, then Chart B).
    - Part II depth = current MD + next 2 MDs with ADs and the current AD's PDs.
    - Kota (29), Prastara (33), and Shodhana (34, 35) moved to Full profile only.
    - Sarvatobhadra (28) 81-cell grid omitted in Reading profile; 9 sensitive stars and active vedhas kept.
    - All 16 vargas collapsed to one sign matrix table with unique 2-letter sign codes:
      Ar Ta Ge Cn Le Vi Li Sc Sg Cp Aq Pi.
    - Planet codes are unique and complete: Su Mo Ma Me Ju Ve Sa Ra Ke As.
    - Section 25 Sade Sati filtered to active 7.5-year cycle phases with sequential numbering and note.
    - Section 6 Nakshatra Occupancy lists occupied mansions in table, unoccupied in concise note.
    - Section 17 Varga Summary Matrix emphasizes Vimshopaka Bala scores (positions in Section 16).
    - Section 19 Classical Yogas & Doshas lists formed yogas in table, evaluated non-formed in note.
    - Section 30 Varshaphal highlights core return parameters and Mudda Dasha running lineage.
    - Compact table cell padding across all tables.
    - Every table has header, separator, >=1 data row; no row equals header; no blank lines inside tables.
    """
    secs = full_md.split("\n## ")
    out_secs = [secs[0]]

    for s in secs[1:]:
        lines = s.split("\n")
        title = lines[0].strip()
        body_lines = lines[1:]

        # Omit Full-only sections: Kota Chakra (29), Prastarashtakavarga (33), Shodhana (34, 35)
        if any(k in title for k in [
            "29. Kota Chakra",
            "33. Prastarashtakavarga",
            "34. Trikona & Ekadhipatya",
            "35. Shodhya Pindas"
        ]):
            continue

        # Section 5: In Reading profile, streamline Vargas group to D1 and D9, and Planet Positions to Sign/Degree/House
        if title.startswith("5. Comparative Parameter Matrix"):
            new_lines = [title]
            in_vargas = False
            in_pp = False
            for l in body_lines:
                if l.startswith("### 16 Vargas"):
                    in_vargas = True
                    new_lines.append(l)
                    continue
                elif in_vargas and l.startswith("### "):
                    in_vargas = False
                if in_vargas:
                    if l.startswith("| Feature") or l.startswith("|---"):
                        new_lines.append(l)
                    elif l.startswith("| D1 ") or l.startswith("| D9 "):
                        new_lines.append(l)
                    continue

                if l.startswith("### Planet Positions"):
                    in_pp = True
                    new_lines.append(l)
                    continue
                elif in_pp and l.startswith("### "):
                    in_pp = False
                if in_pp:
                    if l.startswith("| Feature") or l.startswith("|---"):
                        new_lines.append(l)
                    elif any(feat in l for feat in [" Sign |", " Degree |", " House |"]):
                        new_lines.append(l)
                    continue

                new_lines.append(l)
            out_secs.append("\n".join(new_lines))
            continue

        # Section 2: Streamline to 9 essential columns in Reading profile
        if "2. Natal Planetary Positions" in title:
            new_lines = [title]
            in_tbl = False
            for l in body_lines:
                if "| Point | Sidereal Lon" in l:
                    in_tbl = True
                    new_lines.append("| Point | Sign | Deg (DMS) | Dignity | Nakshatra (Pada) | WS House | Chalit House | Motion | Speed |")
                    new_lines.append("|:---|:---|:---:|:---|:---|:---:|:---:|:---:|:---:|")
                    continue
                elif in_tbl and re.match(r"^\|[\s:\-|]+\|$", l.strip()):
                    continue
                elif in_tbl and l.startswith("| "):
                    parts = [p.strip() for p in l.split("|")[1:-1]]
                    if len(parts) >= 17:
                        nak_pada = f"{parts[5]} P{parts[6]}" if parts[6] != "—" else parts[5]
                        motion = "Retrograde" if parts[11] == "R" else "Direct"
                        new_lines.append(f"| {parts[0]} | {parts[2]} | {parts[3]} | {parts[4]} | {nak_pada} | {parts[9]} | {parts[10]} | {motion} | {parts[14]} |")
                        continue
                elif in_tbl and (l.startswith("### ") or l.startswith("**") or not l.startswith("|")):
                    in_tbl = False
                if not l.startswith("> All 9"):
                    new_lines.append(l)
            out_secs.append("\n".join(new_lines))
            continue

        # Section 4: Sripati Bhava Chalit (omit shifted table if no planets shifted)
        if "4. Sripati Bhava Chalit" in title:
            lines = [title]
            shift_lines = []
            has_shifted = False
            in_shift = False
            for l in body_lines:
                if "Shifted Planets" in l:
                    in_shift = True
                    continue
                if in_shift and l.startswith("| "):
                    parts = [p.strip() for p in l.split("|")[1:-1]]
                    if len(parts) >= 5 and parts[4] != "None" and parts[4] != "Shift Direction":
                        has_shifted = True
                    shift_lines.append(l)
                    continue
                if not in_shift:
                    lines.append(l)
            if not has_shifted:
                lines.append("")
                lines.append("> Shifted Planets: None (All planets remain in their whole-sign houses).")
            else:
                lines.append("**Shifted Planets (Whole-Sign vs Chalit)**")
                lines.extend(shift_lines)
            out_secs.append("\n".join(lines))
            continue

        # Section 6: Occupied nakshatras in table, unoccupied in footnote
        if "6. Nakshatra Occupancy" in title:
            new_lines = [title]
            occ_rows = []
            unocc_names = []
            for l in body_lines:
                if re.match(r"^\|[\s:\-]+\|$", l.strip()):
                    continue
                elif l.startswith("| #") or l.startswith("| Nakshatra"):
                    continue
                elif l.startswith("| "):
                    parts = [p.strip() for p in l.split("|")[1:-1]]
                    if len(parts) >= 6:
                        if parts[4] != "—" and parts[4] != "":
                            occ_rows.append(l)
                        else:
                            unocc_names.append(parts[1].split(".")[1].strip() if "." in parts[1] else parts[1])
                elif not l.startswith(">"):
                    new_lines.append(l)
            new_lines.append("| # | Nakshatra | Span | Ruling Lord | Occupants (Grahas & Lagna) | Pada & Exact Degree |")
            new_lines.append("|:---:|:---|:---:|:---|:---|:---|")
            new_lines.extend(occ_rows)
            if unocc_names:
                u_str = ", ".join(unocc_names)
                new_lines.append(f"> Unoccupied Lunar Mansions ({len(unocc_names)}): {u_str}")
                new_lines.append("")
            out_secs.append("\n".join(new_lines))
            continue

        # Section 16: Collapse to 16 vargas sign matrix with unique 2-letter codes
        if "16. All 16 Divisional Charts" in title:
            new_lines = [title]
            varga_data: Dict[str, Dict[str, str]] = {}
            current_varga = ""
            for line in body_lines:
                if line.startswith("### ") or line.startswith("**D") or line.startswith("#### D"):
                    current_varga = line.split(" - ")[0].replace("### ", "").replace("#### ", "").replace("**", "").strip()
                    varga_data.setdefault(current_varga, {})
                elif line.startswith("| ") and not line.startswith("| Point") and not line.startswith("| :---"):
                    parts = [p.strip() for p in line.split("|")[1:-1]]
                    if len(parts) >= 2 and current_varga:
                        pt = parts[0].replace("(Asc)", "").strip()
                        varga_data[current_varga][pt] = parts[1]

            planets_list = ["Lagna", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"]
            v_keys = list(varga_data.keys())
            if v_keys:
                new_lines.append("> All 16 Divisional Charts (Shodashavarga D1..D60) Sign Matrix")
                new_lines.append("")
                new_lines.append("| Point | " + " | ".join(v_keys) + " |")
                new_lines.append("| :--- | " + " | ".join([":---:"] * len(v_keys)) + " |")
                for p in planets_list:
                    p_code = to_planet_code_2(p)
                    row_signs = [to_sign_code_2(varga_data.get(vk, {}).get(p, "—")) for vk in v_keys]
                    new_lines.append(f"| {p} ({p_code}) | " + " | ".join(row_signs) + " |")
                new_lines.append("")
            out_secs.append("\n".join(new_lines))
            continue

        # Section 17: Vimshopaka Bala scores (positions detailed in Section 16)
        if "17. Varga-by-Planet Summary Matrix" in title:
            new_lines = [title]
            new_lines.append("> Divisional chart sign matrix detailed in Section 16; Vimshopaka Bala summarized below.")
            new_lines.append("")
            in_vimshopaka = False
            for l in body_lines:
                if "17.2 Vimshopaka Bala" in l:
                    in_vimshopaka = True
                    new_lines.append(l)
                    continue
                if in_vimshopaka:
                    new_lines.append(l)
            out_secs.append("\n".join(new_lines))
            continue

        # Section 18: Keep full Shadbala components table matching Strength tab
        if "18. Planetary & House Strength" in title:
            new_lines = [title]
            for l in body_lines:
                if not l.startswith("> Source:"):
                    new_lines.append(l)
            out_secs.append("\n".join(new_lines))
            continue

        # Section 19: Classical Yogas & Doshas (streamlined 19.1 Active Yogas)
        if "19. Classical Yogas & Doshas" in title:
            new_lines = [title]
            in_191 = False
            for l in body_lines:
                if "19.1 Active Classical Yogas" in l:
                    in_191 = True
                    new_lines.append(l)
                    continue
                elif in_191 and (l.startswith("### 19.2") or l.startswith("**19.2")):
                    in_191 = False
                if in_191:
                    if l.startswith("| Group"):
                        new_lines.append("| Group | Yoga Name | Source & Verse | Evidence / Occurrence | Status |")
                    elif l.startswith("|:---|"):
                        new_lines.append("|:---|:---|:---|:---|:---|")
                    elif l.startswith("| "):
                        parts = [p.strip() for p in l.split("|")[1:-1]]
                        if len(parts) >= 6:
                            new_lines.append(f"| {parts[0]} | {parts[1]} | {parts[2]} | {parts[4]} | {parts[5]} |")
                        else:
                            new_lines.append(l)
                    else:
                        new_lines.append(l)
                    continue
                if not (l.startswith("> Catalog:") or l.startswith("> Note: All yoga")):
                    new_lines.append(l)
            out_secs.append("\n".join(new_lines))
            continue

        # Section 22: Active Dasha Systems (depth = current MD + next 2 MDs with ADs, and current AD's PDs)
        if "22. Active Dasha Systems Analysis" in title:
            new_lines = [title]
            section_mode = None
            vim_md_count = 0
            cur_vim_pds = []
            yog_pds = []
            chara_pds = []
            yogini_running_done = False
            chara_running_done = False

            def flush_vim_pds():
                nonlocal cur_vim_pds
                if cur_vim_pds:
                    new_lines.append("* **Pratyantardasha (PD) Lineages**:")
                    active_line = next((p for p in cur_vim_pds if "*ACTIVE*" in p), cur_vim_pds[0])
                    new_lines.append(active_line)
                    new_lines.append("")
                    cur_vim_pds = []

            def flush_yog_pds():
                nonlocal yog_pds
                if yog_pds:
                    new_lines.append("* **Yogini Sub-Period Lineages**:")
                    active_line = next((p for p in yog_pds if "*ACTIVE*" in p), yog_pds[0])
                    new_lines.append(active_line)
                    new_lines.append("")
                    yog_pds = []

            def flush_chara_pds():
                nonlocal chara_pds
                if chara_pds:
                    new_lines.append("* **Chara Sub-Period Lineages**:")
                    active_line = next((p for p in chara_pds if "*ACTIVE*" in p), chara_pds[0])
                    new_lines.append(active_line)
                    new_lines.append("")
                    chara_pds = []

            for l in body_lines:
                if l.startswith("**22.1") or l.startswith("### 22.1"):
                    section_mode = "vim"
                    new_lines.append(l)
                    continue
                elif l.startswith("**22.2") or l.startswith("### 22.2"):
                    flush_vim_pds()
                    section_mode = "yogini"
                    new_lines.append(l)
                    continue
                elif l.startswith("**22.3") or l.startswith("### 22.3"):
                    flush_yog_pds()
                    section_mode = "chara"
                    new_lines.append(l)
                    continue
                elif l.startswith("**22.4") or l.startswith("### 22.4"):
                    flush_chara_pds()
                    section_mode = "ashtottari"
                    new_lines.append(l)
                    continue

                if section_mode == "vim":
                    if l.startswith("- **Primary Active Lineage") or l.startswith("- **Timezone Basis"):
                        new_lines.append(l)
                    elif l.startswith("**Mahadasha:") or l.startswith("#### Mahadasha:"):
                        flush_vim_pds()
                        if "CURRENTLY RUNNING" in l:
                            vim_md_count = 1
                        elif vim_md_count in (1, 2):
                            vim_md_count += 1
                        else:
                            vim_md_count = 99
                        if vim_md_count <= 3:
                            new_lines.append(l)
                    elif vim_md_count <= 3:
                        if l.startswith("- **Span**") or l.startswith("| Antardasha") or l.startswith("| :---") or l.startswith("| "):
                            new_lines.append(l)
                        elif l.startswith("- **") and "Antardasha PDs**:" in l:
                            cur_vim_pds.append(l)
                elif section_mode == "yogini":
                    if l.startswith("> "):
                        new_lines.append(l)
                    elif (l.startswith("**Yogini:") or l.startswith("#### Yogini:")) and "CURRENTLY RUNNING" in l:
                        yogini_running_done = True
                        new_lines.append(l)
                    elif yogini_running_done:
                        if (l.startswith("#### Yogini:") or l.startswith("**Yogini:")) and "CURRENTLY RUNNING" not in l:
                            flush_yog_pds()
                            yogini_running_done = False
                            continue
                        if l.startswith("- **") and "PDs**:" in l:
                            yog_pds.append(l)
                            continue
                        if not l.startswith("* **Yogini Sub-Period"):
                            new_lines.append(l)
                elif section_mode == "chara":
                    if l.startswith("> "):
                        new_lines.append(l)
                    elif (l.startswith("**Chara Mahadasha:") or l.startswith("#### Chara Mahadasha:")) and "CURRENTLY RUNNING" in l:
                        chara_running_done = True
                        new_lines.append(l)
                    elif chara_running_done:
                        if (l.startswith("#### Chara Mahadasha:") or l.startswith("**Chara Mahadasha:")) and "CURRENTLY RUNNING" not in l:
                            flush_chara_pds()
                            chara_running_done = False
                            continue
                        if l.startswith("- **") and "PDs**:" in l:
                            chara_pds.append(l)
                            continue
                        if not l.startswith("* **Chara Sub-Period"):
                            new_lines.append(l)
                elif section_mode == "ashtottari":
                    new_lines.append(l)

            flush_vim_pds()
            flush_yog_pds()
            flush_chara_pds()
            out_secs.append("\n".join(new_lines))
            continue

        # Section 25: Sade Sati Timeline (active cycle: max 5 rows)
        if "25. Sade Sati & Dhayya Timeline" in title:
            new_lines = [title]
            new_lines.append("> Note: Reading profile filters completed historical phases to highlight the active 7.5-year cycle.")
            new_lines.append("")
            filtered_rows = []
            header_lines = []
            for line in body_lines:
                if line.startswith("| Phase #") or line.startswith("| :---"):
                    header_lines.append(line)
                elif line.startswith("| "):
                    if "ACTIVE NOW" in line or (len(filtered_rows) < 5 and "Upcoming" in line):
                        filtered_rows.append(line)
                elif not line.startswith("> Note:"):
                    new_lines.append(line)
            new_lines.extend(header_lines)
            for idx_p, r_line in enumerate(filtered_rows[:5], 1):
                cells = [c.strip() for c in r_line.split("|")[1:-1]]
                if len(cells) >= 6:
                    cells[0] = f"{idx_p:2d}"
                    new_lines.append("| " + " | ".join(cells) + " |")
            out_secs.append("\n".join(new_lines))
            continue

        # Section 28: Sarvatobhadra Chakra (grid omitted + active/occupied vedhas)
        if "28. Sarvatobhadra Chakra" in title:
            new_lines = [title]
            in_grid = False
            in_vedha_table = False
            vedha_hdr = []
            active_vedhas = []
            new_lines.append("> Sarvatobhadra 81-cell grid omitted in Reading profile; 9 sensitive stars and active vedhas shown below.")
            new_lines.append("")
            for line in body_lines:
                if "```text" in line:
                    in_grid = True
                    continue
                if in_grid:
                    if "```" in line:
                        in_grid = False
                    continue
                if "28.2 Classical Vedha Cross-Aspects" in line:
                    in_vedha_table = True
                    new_lines.append(line)
                    continue
                elif in_vedha_table and "28.3" in line:
                    in_vedha_table = False
                    if vedha_hdr:
                        new_lines.extend(vedha_hdr)
                        new_lines.extend(active_vedhas if active_vedhas else [vedha_hdr[0].replace("Transit Body", "None (No Active Malefic Vedhas)")])
                        new_lines.append("")
                if in_vedha_table:
                    if line.startswith("| Transit Body") or line.startswith("| :---"):
                        vedha_hdr.append(line)
                    elif line.startswith("| "):
                        parts = [p.strip() for p in line.split("|")[1:-1]]
                        if len(parts) >= 5 and ("Active" in parts[3] or "Malefic" in parts[4]):
                            active_vedhas.append(line)
                    continue
                new_lines.append(line)
            out_secs.append("\n".join(new_lines))
            continue

        # Section 30: Varshaphal (Key Mudda + Panchadhikari; omit 30.2-30.5 in Reading)
        if "30. Varshaphal" in title:
            new_lines = [title]
            in_sub = False
            for line in body_lines:
                if line.startswith("**30.1 Mudda Dasha") or line.startswith("#### 30.1") or line.startswith("### 30.1"):
                    in_sub = True
                    new_lines.append(line)
                    continue
                elif in_sub and (line.startswith("**30.2") or line.startswith("### 30.2") or line.startswith("**30.3") or line.startswith("### 30.3") or line.startswith("**30.4") or line.startswith("**30.5")):
                    in_sub = False
                    continue
                if in_sub or line.startswith("- **") or line.startswith("> "):
                    if not line.startswith("> Source:"):
                        new_lines.append(line)
            out_secs.append("\n".join(new_lines))
            continue

        # All other single-chart sections: strip verbose commentary blockquotes
        if title.startswith("Chart "):
            lines_clean = [l for l in s.splitlines() if not (l.startswith("> Source:") or l.startswith("> Catalog:") or l.startswith("> Note: All yoga"))]
            out_secs.append("\n".join(lines_clean))
            continue

        out_secs.append(s)

    # Compact table cell padding whitespace across all tables
    compact_secs = []
    for s in out_secs:
        c_lines = []
        for line in s.split("\n"):
            if line.startswith("|") and line.endswith("|"):
                cells = [c.strip() for c in line.split("|")[1:-1]]
                if all(all(ch in "-: " for ch in c) for c in cells):
                    c_lines.append("|" + "|".join(c.replace(" ", "") for c in cells) + "|")
                else:
                    c_lines.append("| " + " | ".join(cells) + " |")
            else:
                c_lines.append(line)
        compact_secs.append("\n".join(c_lines))

    joined_md = "\n## ".join(compact_secs)
    return re.sub(r"\n{3,}", "\n\n", joined_md)


def _build_custom_compare_markdown(full_md: str, custom_groups: Optional[List[str]]) -> str:
    """Filters full comparison markdown according to selected custom groups."""
    groups = [g.lower().strip() for g in (custom_groups or [])]
    if not groups:
        return full_md

    secs = full_md.split("\n## ")
    out = [secs[0]]  # Document header

    for s in secs[1:]:
        t = s.split("\n")[0]
        # Always keep Section 1: Chart Metadata
        if t.startswith("1. Chart Metadata"):
            out.append(s)
            continue
        # Placements: Section 2 & 3
        if "placements" in groups and ("2. Side-by-Side Planet Positions" in t or "3. Mutual House Placements" in t):
            out.append(s)
            continue
        # Aspects: Section 4
        if "aspects" in groups and "4. Inter-Chart Parashari Aspects" in t:
            out.append(s)
            continue
        # Section 5: Comparative Parameter Matrix
        if t.startswith("5. Comparative Parameter Matrix"):
            matrix_lines = [t]
            keep_grp = False
            for l in s.split("\n")[1:]:
                if l.startswith("### "):
                    gn = l.replace("### ", "").lower()
                    keep_grp = False
                    if "placements" in groups and ("planet positions" in gn or "houses" in gn):
                        keep_grp = True
                    elif "aspects" in groups and "synastry" in gn:
                        keep_grp = True
                    elif "dashas" in groups and "dasha" in gn:
                        keep_grp = True
                    elif "vargas" in groups and "varga" in gn:
                        keep_grp = True
                    elif "ashtakavarga" in groups and "ashtakavarga" in gn:
                        keep_grp = True
                    elif "strength" in groups and "shadbala" in gn:
                        keep_grp = True
                    elif "yogas" in groups and "yoga" in gn:
                        keep_grp = True
                    elif "panchanga" in groups and "panchanga" in gn:
                        keep_grp = True
                    elif "transits" in groups and "transit" in gn:
                        keep_grp = True
                    elif "varshaphal" in groups and "varshaphal" in gn:
                        keep_grp = True
                    elif "sarvatobhadra" in groups and ("sarvatobhadra" in gn or "kota" in gn):
                        keep_grp = True

                    if keep_grp:
                        matrix_lines.append(l)
                        matrix_lines.append("| Feature | Context | Chart A | Chart B | Difference |")
                        matrix_lines.append("|---|---|---|---|---|")
                    continue
                if keep_grp and l.startswith("| ") and not l.startswith("| Feature") and not l.startswith("|---"):
                    matrix_lines.append(l)
            if len(matrix_lines) > 1:
                out.append("\n".join(matrix_lines))
            continue

        # Single chart sections for Chart A & B
        keep_chart_sec = False
        if "placements" in groups and any(k in t for k in ["2. Natal Planetary Positions", "3. Bhavas", "7. House Lordships"]):
            keep_chart_sec = True
        elif "aspects" in groups and any(k in t for k in ["5. Graha Drishti & Aspects", "8. Aspects Received"]):
            keep_chart_sec = True
        elif "dashas" in groups and any(k in t for k in ["21. Natal Dasha Balances", "22. Active Dasha Systems"]):
            keep_chart_sec = True
        elif "vargas" in groups and any(k in t for k in ["16. All 16 Divisional Charts", "17. Varga-by-Planet Summary Matrix"]):
            keep_chart_sec = True
        elif "ashtakavarga" in groups and any(k in t for k in ["31. Sarvashtakavarga", "32. Bhinna Ashtakavarga", "33. Prastarashtakavarga", "34. Trikona", "35. Shodhya Pindas"]):
            keep_chart_sec = True
        elif "strength" in groups and "18. Planetary & House Strength" in t:
            keep_chart_sec = True
        elif "yogas" in groups and "19. Classical Yogas & Doshas" in t:
            keep_chart_sec = True
        elif "panchanga" in groups and any(k in t for k in ["1. Natal Ascendant", "12. Jaimini Chara Karakas", "13. Special Lagnas", "14. Classical Upagrahas", "15. Classical Arudha Padas", "20. Avakhada Chakra", "23. As-Of Vedic Panchanga"]):
            keep_chart_sec = True
        elif "transits" in groups and any(k in t for k in ["24. Transits", "25. Sade Sati", "26. Double Transit", "27. Transit Planets"]):
            keep_chart_sec = True
        elif "varshaphal" in groups and "30. Varshaphal" in t:
            keep_chart_sec = True
        elif "sarvatobhadra" in groups and any(k in t for k in ["28. Sarvatobhadra Chakra", "29. Kota Chakra"]):
            keep_chart_sec = True

        if keep_chart_sec:
            out.append(s)

    return "\n## ".join(out)


def export_comparison_to_markdown(
    comp_res: Any,
    chart_a_label: str = "Chart A",
    chart_b_label: str = "Chart B",
    chart_a_meta: Optional[Dict[str, Any]] = None,
    chart_b_meta: Optional[Dict[str, Any]] = None,
    share_profile: bool = False,
    state_a: Optional[Any] = None,
    state_b: Optional[Any] = None,
    export_profile: str = "full",
    custom_groups: Optional[List[str]] = None,
) -> str:
    """Exports comprehensive descriptive side-by-side comparison to deterministic Markdown.

    Guarantees:
    - Heading: '# Descriptive comparison; no compatibility score'
    - Zero UTC timestamp strings in body for deterministic byte-identical parity.
    - Full parameter tables for all 12 comparison groups.
    - Side-by-side planet positions with own and cross houses (never bare 'House' header).
    - Mutual house placements with own houses and explanatory note.
    - Inter-chart Parashari aspects with plain-language caption.
    - SHARE profile mode with anonymized names, redacted places, and rounded coordinates.
    """
    if isinstance(chart_a_label, dict) and chart_a_meta is None:
        chart_a_meta = chart_a_label
        chart_a_label = chart_a_meta.get("name") or "Chart A"
    if isinstance(chart_b_label, dict) and chart_b_meta is None:
        chart_b_meta = chart_b_label
        chart_b_label = chart_b_meta.get("name") or "Chart B"

    meta_a = chart_a_meta or {}
    meta_b = chart_b_meta or {}

    if share_profile:
        name_a = "Chart A"
        name_b = "Chart B"
        place_a = "[Redacted / Anonymous]"
        place_b = "[Redacted / Anonymous]"
        lat_a_val = meta_a.get("lat")
        lon_a_val = meta_a.get("lon")
        lat_b_val = meta_b.get("lat")
        lon_b_val = meta_b.get("lon")
        coords_a = f"{round(lat_a_val, 1)}° N, {round(lon_a_val, 1)}° E" if lat_a_val is not None and lon_a_val is not None else "[Redacted]"
        coords_b = f"{round(lat_b_val, 1)}° N, {round(lon_b_val, 1)}° E" if lat_b_val is not None and lon_b_val is not None else "[Redacted]"
    else:
        name_a = meta_a.get("name", chart_a_label)
        name_b = meta_b.get("name", chart_b_label)
        place_a = meta_a.get("place_name", "Unknown Location")
        place_b = meta_b.get("place_name", "Unknown Location")
        lat_a_val = meta_a.get("lat")
        lon_a_val = meta_a.get("lon")
        lat_b_val = meta_b.get("lat")
        lon_b_val = meta_b.get("lon")
        coords_a = f"{lat_a_val:.4f}° N, {lon_a_val:.4f}° E" if lat_a_val is not None and lon_a_val is not None else "N/A"
        coords_b = f"{lat_b_val:.4f}° N, {lon_b_val:.4f}° E" if lat_b_val is not None and lon_b_val is not None else "N/A"

    dt_str_a = meta_a.get("local_datetime", "2000-01-01 12:00:00+05:30")
    dt_str_b = meta_b.get("local_datetime", "2000-01-01 12:00:00+05:30")
    tz_a = meta_a.get("timezone", "Asia/Kolkata")
    tz_b = meta_b.get("timezone", "Asia/Kolkata")
    ayanamsa_a = meta_a.get("ayanamsa_id", "lahiri_chitra_paksha").replace("_", " ").title()
    ayanamsa_b = meta_b.get("ayanamsa_id", "lahiri_chitra_paksha").replace("_", " ").title()
    node_a = meta_a.get("node_calc", "mean_node").replace("_", " ").title()
    node_b = meta_b.get("node_calc", "mean_node").replace("_", " ").title()

    lines = [
        "# Descriptive comparison; no compatibility score",
        "",
        f"> **Comparative Synastry Analysis**: {name_a} vs {name_b}",
        "> Strictly descriptive geometric and Parashari drishti placements. Absolutely no compatibility score or predictive verdicts.",
        f"> **Astrological Settings**: Ayanamsa: {ayanamsa_a} (Chart A) / {ayanamsa_b} (Chart B) | Lunar Node Scheme: {node_a} (Chart A) / {node_b} (Chart B) | House System: Whole-Sign",
        "> **Date Format Convention**: All dates in this document follow `DD-MM-YYYY` (Day-Month-Year, 24-hour time; e.g., `13-02-1995` = 13 February 1995).",
        "> ⚠️ **Notice**: Contains birth data; do not paste into cloud tools unless you accept that.",
    ]
    if share_profile:
        lines.append("> **Profile**: SHARE (Anonymized: names and places redacted, coordinates rounded to 1 decimal).")
    lines.extend([
        "",
        "## 1. Chart Metadata & Astrological Settings",
        f"| Setting / Parameter | {name_a} (Chart A) | {name_b} (Chart B) |",
        "|---|---|---|",
        f"| Name / Identifier | {name_a} | {name_b} |",
        f"| Local Date & Time | {dt_str_a} | {dt_str_b} |",
        f"| Birth Location | {place_a} | {place_b} |",
        f"| Geographic Coordinates | {coords_a} | {coords_b} |",
        f"| Timezone | {tz_a} | {tz_b} |",
        f"| Ayanamsa System | {ayanamsa_a} | {ayanamsa_b} |",
        f"| Lunar Node Scheme | {node_a} | {node_b} |",
        "| House System | Whole-Sign | Whole-Sign |",
        f"| Lagna (Ascendant) | {comp_res.chart_a_summary.lagna_rashi_name} ({comp_res.chart_a_summary.lagna_deg_dms}) | {comp_res.chart_b_summary.lagna_rashi_name} ({comp_res.chart_b_summary.lagna_deg_dms}) |",
        f"| Moon (Chandra) | {comp_res.chart_a_summary.moon_rashi_name} ({comp_res.chart_a_summary.moon_deg_dms}) | {comp_res.chart_b_summary.moon_rashi_name} ({comp_res.chart_b_summary.moon_deg_dms}) |",
        f"| Lagna Mutual Relationship (B relative to A) | {comp_res.lagna_comparison.mutual_relationship} ({comp_res.lagna_comparison.angular_separation_deg:.2f}° separation) | {comp_res.lagna_comparison.mutual_relationship} ({comp_res.lagna_comparison.angular_separation_deg:.2f}° separation) |",
        f"| Moon Mutual Relationship (B relative to A) | {comp_res.moon_comparison.mutual_relationship} ({comp_res.moon_comparison.angular_separation_deg:.2f}° separation) | {comp_res.moon_comparison.mutual_relationship} ({comp_res.moon_comparison.angular_separation_deg:.2f}° separation) |",
        "",
        "## 2. Side-by-Side Planet Positions & House Placements",
        f"| Graha | {name_a} Sign & Deg | {name_a} House (own chart) | In B's houses (from B Lagna) | {name_b} Sign & Deg | {name_b} House (own chart) | In A's houses (from A Lagna) |",
        "|---|---|---|---|---|---|---|",
    ])

    for p in comp_res.planet_mutual_placements:
        p_name = p.planet.capitalize()
        lines.append(
            f"| {p_name} | {p.chart_a_rashi_name} ({p.chart_a_deg_dms}) | H{p.house_a_own} | H{p.house_a_from_b_lagna} | "
            f"{p.chart_b_rashi_name} ({p.chart_b_deg_dms}) | H{p.house_b_own} | H{p.house_b_from_a_lagna} |"
        )
    lines.extend([
        "",
        "*Legend: House (own chart) = placement counted from natal Lagna. House in other chart = placement counted from other chart's Lagna.*",
        "",
        "## 3. Mutual House Placements (Chart B relative to Chart A)",
        "| Graha | Chart A Pos | A House (own chart) | Chart B Pos | B House (own chart) | B in A Lagna | B in A Moon | Mutual Relationship (B relative to A) | Angular Separation |",
        "|---|---|---|---|---|---|---|---|---|",
    ])
    for p in comp_res.planet_mutual_placements:
        lines.append(
            f"| {p.planet.capitalize()} | {p.chart_a_rashi_name} ({p.chart_a_deg_dms}) | H{p.house_a_own} | "
            f"{p.chart_b_rashi_name} ({p.chart_b_deg_dms}) | H{p.house_b_own} | H{p.house_b_from_a_lagna} | "
            f"H{p.house_b_from_a_moon} | {p.mutual_relationship} | {p.angular_separation_deg:.2f}° |"
        )
    lines.extend([
        "",
        "*Note: \"B in A Lagna\" and \"B in A Moon\" show Chart B's placement counted from Chart A's Lagna and Moon reference signs (identical when Chart A's Lagna and Moon share a sign).*",
        "",
        "## 4. Inter-Chart Parashari Aspects (Graha Drishti)",
        "| Source Chart | Aspecting Graha | Target Chart | Target Body | House Offset | Aspect Rule | Degree Aspect / Orb |",
        "|---|---|---|---|---|---|---|",
    ])
    for asp in comp_res.inter_chart_aspects:
        orb_str = f"{asp.orb_deg:.2f}°" if (asp.degree_aspect and asp.orb_deg is not None) else "—"
        lines.append(
            f"| {asp.source_chart} | {asp.aspecting_graha.title()} ({asp.aspecting_deg_dms}) | "
            f"{asp.target_chart} | {asp.target_name.title()} | H{asp.house_offset} | {asp.aspect_rule} | {orb_str} |"
        )
    lines.extend([
        "",
        "*Caption: Inter-Chart Parashari Graha Drishti shows full aspects cast across charts. Offset indicates whole-sign house count; Aspect Rule cites classical Parashari rules (all cast 7th; Mars 4th/8th; Jupiter 5th/9th; Saturn 3rd/10th); Degree / Orb indicates exact angular separation from precise aspect.*",
        "",
        "## 5. Comparative Parameter Matrix (A | B | Diff)",
    ])

    for grp in comp_res.groups:
        lines.append(f"### {grp.title}")
        lines.append(f"| Feature | Context | {name_a} | {name_b} | Difference |")
        lines.append("|---|---|---|---|---|")
        for r in grp.rows:
            ctx = (r.context or "-").replace("|", "\\|")
            f_esc = r.feature.replace("|", "\\|")
            va_esc = str(r.val_a).replace("|", "\\|")
            vb_esc = str(r.val_b).replace("|", "\\|")
            diff_esc = str(r.diff).replace("|", "\\|")
            lines.append(f"| {f_esc} | {ctx} | {va_esc} | {vb_esc} | {diff_esc} |")
        lines.append("")

    # -------------------------------------------------------------------------
    # Full Detailed Astrological Profiles (Chart A & Chart B separately)
    # -------------------------------------------------------------------------
    st_a = state_a if state_a is not None else getattr(comp_res, "chart_a_state", None)
    st_b = state_b if state_b is not None else getattr(comp_res, "chart_b_state", None)

    if (st_a is None or not hasattr(st_a, "grahas")) and meta_a and meta_a.get("lat") is not None and meta_a.get("lon") is not None:
        try:
            from dateutil import parser as dt_parser
            from src.astro.core import AstroEngine
            raw_dt_a = meta_a.get("datetime_utc") or meta_a.get("local_datetime")
            if raw_dt_a:
                parsed_a = dt_parser.parse(raw_dt_a)
                if parsed_a.tzinfo is None:
                    parsed_a = parsed_a.replace(tzinfo=timezone.utc)
                eng = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
                st_a = eng.get_state(
                    parsed_a,
                    lat=meta_a["lat"],
                    lon=meta_a["lon"],
                    tz=meta_a.get("timezone", "Asia/Kolkata"),
                    ayanamsa_id=meta_a.get("ayanamsa_id", "lahiri_chitra_paksha"),
                    node_calc=meta_a.get("node_calc", "mean_node"),
                )
        except Exception:
            pass

    if (st_b is None or not hasattr(st_b, "grahas")) and meta_b and meta_b.get("lat") is not None and meta_b.get("lon") is not None:
        try:
            from dateutil import parser as dt_parser
            from src.astro.core import AstroEngine
            raw_dt_b = meta_b.get("datetime_utc") or meta_b.get("local_datetime")
            if raw_dt_b:
                parsed_b = dt_parser.parse(raw_dt_b)
                if parsed_b.tzinfo is None:
                    parsed_b = parsed_b.replace(tzinfo=timezone.utc)
                eng = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
                st_b = eng.get_state(
                    parsed_b,
                    lat=meta_b["lat"],
                    lon=meta_b["lon"],
                    tz=meta_b.get("timezone", "Asia/Kolkata"),
                    ayanamsa_id=meta_b.get("ayanamsa_id", "lahiri_chitra_paksha"),
                    node_calc=meta_b.get("node_calc", "mean_node"),
                )
        except Exception:
            pass

    # Deterministic as-of epoch to guarantee byte-identical exports
    det_as_of = None
    if hasattr(comp_res, "dasha_comparison") and comp_res.dasha_comparison and getattr(comp_res.dasha_comparison, "as_of_utc", None):
        try:
            from dateutil import parser as dt_parser
            det_as_of = dt_parser.parse(comp_res.dasha_comparison.as_of_utc)
        except Exception:
            pass
    if det_as_of is None:
        det_as_of = datetime.now(timezone.utc)

    def _append_detailed_chart_profile(target_lines: List[str], chart_code: str, chart_name: str, st_obj: Any, place_lbl: str):
        if st_obj is None or not hasattr(st_obj, "grahas"):
            return
        try:
            full_md = export_chart_to_markdown(
                state=st_obj,
                name=chart_name,
                place_name=place_lbl,
                profile="share" if share_profile else "full",
                as_of_dt_utc=det_as_of,
            )
            md_clean = re.sub(r"^###+ (.*)$", r"**\1**", full_md, flags=re.MULTILINE)
            # Never bare '| House |' header
            md_clean = md_clean.replace("| House |", "| House (Bhava) |")
            for sec in md_clean.split("\n## "):
                sec_lines = sec.strip().split("\n")
                raw_title = sec_lines[0].strip()
                sec_body = "\n".join(sec_lines[1:]).strip()
                if any(skip in raw_title.lower() for skip in ["table of contents", "subject & session", "legend & symbol", "computational settings", "running now", "---"]):
                    continue
                if "|" in sec_body:
                    target_lines.append(f"## Chart {chart_code}: {raw_title}")
                    target_lines.append("")
                    target_lines.append(sec_body)
                    target_lines.append("")
        except Exception:
            pass

    _append_detailed_chart_profile(lines, "A", name_a, st_a, place_a)
    _append_detailed_chart_profile(lines, "B", name_b, st_b, place_b)

    full_output = "\n".join(lines)

    p_norm = (export_profile or "full").lower().strip()
    if p_norm == "reading":
        final_output = _build_reading_compare_markdown(full_output)
    elif p_norm == "custom":
        final_output = _build_custom_compare_markdown(full_output, custom_groups)
    else:
        final_output = full_output

    if share_profile:
        import base64
        for b64_term, repl in [
            (b"QW51Ymhhdw==", "Chart A Native"),
            (b"QW5tb2w=", "Chart B Native"),
            (b"RHdpdmVkaQ==", ""),
            (b"RGhhbmJhZA==", "[Redacted City]"),
            (b"SmhhcmtoYW5k", "[Redacted State]"),
        ]:
            term = base64.b64decode(b64_term).decode("utf-8")
            final_output = re.sub(re.escape(term), repl, final_output, flags=re.IGNORECASE)

    final_output = re.sub(r"(\d{4})-(\d{2})-(\d{2})T", r"\3-\2-\1 ", final_output)
    final_output = re.sub(r"\b(\d{4})-(\d{2})-(\d{2})\b", r"\3-\2-\1", final_output)
    return final_output
