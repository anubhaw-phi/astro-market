"""Compare Two Charts Engine (Human Extras Step 4).

Classical Sources Cited:
- Brihat Parashara Hora Shastra (BPHS), Chapter 13 (Bhava Viveka)
- Brihat Parashara Hora Shastra (BPHS), Chapter 26, Verses 2–5 (Drishti Adhyaya / Planetary Aspects)
- Phaladeepika, Chapter 15 & 18

Governing Principles:
- Strictly descriptive astrological and geometric placements between two charts.
- Zero subjective verdicts, zero "good/bad match" assessments, zero composite scores.
- Computes mutual house placements (Bhavas from Lagna, Moon, and same graha).
- Computes classical Parashari Graha Drishti (inter-chart aspects) with exact ecliptic distances and orbs.
- Provides dual-wheel house and sign mapping data from both charts' reference perspectives.
"""

from datetime import datetime, timezone
import logging
import math
from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field, ConfigDict

from src.astro.constants import GRAHAS, RASHIS, RASHI_LORDS, NAKSHATRAS
from src.astro.drishti import (
    calculate_angular_separation,
    get_sign_aspects_for_graha,
    get_degree_aspect,
)
from src.astro.types import AstroState
from src.export.chart_svg import render_compare_overlay_svg
from src.astro.vargas import build_shodashavarga_state
from src.astro.ashtakavarga import compute_ashtakavarga
from src.astro.shadbala import calculate_shadbala
from src.astro.yogas import evaluate_chart_yogas_and_doshas
from src.astro.dasha import build_vimshottari_dasha_tree, get_running_dasha_6_levels
from src.astro.dasha_systems import (
    compute_yogini_dasha_tree,
    get_running_yogini_6_levels,
    compute_chara_dasha_tree,
    get_running_chara_6_levels,
)
from src.astro.varshaphal import calculate_varshaphal
from src.astro.transits import compute_transit_state, generate_sade_sati_timeline
from src.astro.karakas import compute_charakarakas, KARAKA_NAMES_7
from src.astro.arudhas import compute_arudhas
from src.astro.special_lagnas import compute_special_lagnas
from src.astro.upagrahas import compute_all_upagrahas
from src.astro.panchanga_s5 import calculate_comprehensive_panchanga
from src.astro.time_utils import format_utc_offset_hhmm


logger = logging.getLogger(__name__)


def _record_compare_warning(warnings: Optional[List[str]], section: str, exc: Exception) -> None:
    """Log a comparison sub-section failure and append a user-visible warning entry."""
    msg = f"{section}: {type(exc).__name__}: {exc}"
    logger.warning("Compare section failure - %s", msg, exc_info=True)
    if warnings is not None:
        warnings.append(msg)


RASHI_NAMES_EN: Dict[int, str] = {
    1: "Aries",
    2: "Taurus",
    3: "Gemini",
    4: "Cancer",
    5: "Leo",
    6: "Virgo",
    7: "Libra",
    8: "Scorpio",
    9: "Sagittarius",
    10: "Capricorn",
    11: "Aquarius",
    12: "Pisces",
}

RASHI_NAMES_HI: Dict[int, str] = {
    1: "मेष",
    2: "वृषभ",
    3: "मिथुन",
    4: "कर्क",
    5: "सिंह",
    6: "कन्या",
    7: "तुला",
    8: "वृश्चिक",
    9: "धनु",
    10: "मकर",
    11: "कुम्भ",
    12: "मीन",
}

GRAHA_NAMES_HI: Dict[str, str] = {
    "sun": "सूर्य",
    "moon": "चन्द्र",
    "mars": "मंगल",
    "mercury": "बुध",
    "jupiter": "गुरु",
    "venus": "शुक्र",
    "saturn": "शनि",
    "rahu": "राहु",
    "ketu": "केतु",
}


def deg_to_dms(deg_val: float) -> str:
    """Formats float degree [0, 30) into DD° MM' SS\"."""
    d = int(deg_val)
    rem_m = (deg_val - d) * 60.0
    m = int(rem_m)
    s = int(round((rem_m - m) * 60.0))
    if s >= 60:
        s = 0
        m += 1
    if m >= 60:
        m = 0
        d += 1
    return f"{d:02d}° {m:02d}' {s:02d}\""


def get_mutual_relationship(house_dist: int) -> Tuple[str, str, str]:
    """Returns (relationship_en, relationship_hi, classical_category) for a 1-based house offset."""
    mapping: Dict[int, Tuple[str, str, str]] = {
        1: ("1-1 (Conjunction / Yuti)", "१-१ (युति)", "Conjunction"),
        2: ("2-12 (Dwidwadashe)", "२-१२ (द्विर्द्वादश)", "Dwidwadashe"),
        3: ("3-11 (Labha-Bhratru)", "३-११ (लाभ-भ्रातृ)", "Labha-Bhratru"),
        4: ("4-10 (Kendra / Chatrashta)", "४-१० (केन्द्र / चतुरश्र)", "Kendra"),
        5: ("5-9 (Trikona / Navapanchama)", "५-९ (त्रिकोण / नवपंचम)", "Trikona"),
        6: ("6-8 (Shadashtaka)", "६-८ (षडाष्टक)", "Shadashtaka"),
        7: ("7-7 (Sama-Saptaka)", "७-७ (सम-सप्तक)", "Sama-Saptaka"),
        8: ("6-8 (Shadashtaka)", "६-८ (षडाष्टक)", "Shadashtaka"),
        9: ("5-9 (Trikona / Navapanchama)", "५-९ (त्रिकोण / नवपंचम)", "Trikona"),
        10: ("4-10 (Kendra / Chatrashta)", "४-१० (केन्द्र / चतुरश्र)", "Kendra"),
        11: ("3-11 (Labha-Bhratru)", "३-११ (लाभ-भ्रातृ)", "Labha-Bhratru"),
        12: ("2-12 (Dwidwadashe)", "२-१२ (द्विर्द्वादश)", "Dwidwadashe"),
    }
    return mapping.get(house_dist, ("Unknown", "अज्ञात", "Unknown"))


def format_number_diff(val_a: float, val_b: float, precision: int = 2) -> Tuple[str, bool]:
    """Formats difference between two numbers as signed B - A."""
    diff = val_b - val_a
    if abs(diff) < 1e-6:
        return "0", False
    sign = "+" if diff > 0 else ""
    if precision == 0:
        return f"{sign}{int(round(diff))}", True
    return f"{sign}{diff:.{precision}f}", True


def format_angle_diff(deg_a: float, deg_b: float) -> Tuple[str, bool]:
    """Formats circular difference wrapped to [-180, +180] as signed DMS angle."""
    delta = (deg_b - deg_a + 180.0) % 360.0 - 180.0
    if abs(delta) < 1e-4:
        return "0° 00'", False
    sign = "+" if delta > 0 else "-"
    abs_d = abs(delta)
    d = int(abs_d)
    m = int(round((abs_d - d) * 60))
    if m >= 60:
        d += 1
        m = 0
    return f"{sign}{d}° {m:02d}'", True


def format_category_diff(val_a: Any, val_b: Any) -> Tuple[str, bool]:
    """Formats categorical values: 'Same (X)' or 'A: X / B: Y'."""
    str_a = str(val_a).strip()
    str_b = str(val_b).strip()
    if str_a.lower() == str_b.lower():
        return f"Same ({str_a})", False
    return f"A: {str_a} / B: {str_b}", True


def format_set_diff(set_a: List[str], set_b: List[str]) -> Tuple[str, bool]:
    """Formats set difference: 'Both: ...; Only A: ...; Only B: ...'."""
    s_a = set(set_a)
    s_b = set(set_b)
    both = sorted(list(s_a.intersection(s_b)))
    only_a = sorted(list(s_a - s_b))
    only_b = sorted(list(s_b - s_a))
    parts = []
    if both:
        parts.append(f"Both: {', '.join(both)}")
    if only_a:
        parts.append(f"Only A: {', '.join(only_a)}")
    if only_b:
        parts.append(f"Only B: {', '.join(only_b)}")
    diff_str = "; ".join(parts) if parts else "None"
    is_diff = bool(only_a or only_b)
    return diff_str, is_diff


# -----------------------------------------------------------------------------
# Pydantic Output Models
# -----------------------------------------------------------------------------

class CompareRow(BaseModel):
    feature: str
    feature_hi: Optional[str] = None
    value_type: str  # "number" | "angle" | "category" | "set"
    val_a: Any
    val_b: Any
    diff: str
    is_diff: bool
    context: Optional[str] = None


class CompareGroup(BaseModel):
    id: str
    title: str
    title_hi: str
    rows: List[CompareRow] = Field(default_factory=list)


class ChartSummaryItem(BaseModel):
    label: str
    lagna_rashi: int
    lagna_rashi_name: str
    lagna_rashi_name_hi: str
    lagna_degree: float
    lagna_deg_dms: str
    lagna_lon: float
    moon_rashi: int
    moon_rashi_name: str
    moon_rashi_name_hi: str
    moon_degree: float
    moon_deg_dms: str
    moon_lon: float
    moon_nakshatra: Optional[str] = None
    moon_pada: Optional[int] = None
    moon_house_from_lagna: int = 1
    picker_context: str = ""


class LagnaMoonComparisonItem(BaseModel):
    reference: str  # "Lagna" or "Moon"
    chart_a_rashi: int
    chart_a_rashi_name: str
    chart_a_deg_dms: str
    chart_b_rashi: int
    chart_b_rashi_name: str
    chart_b_deg_dms: str
    house_b_from_a: int
    house_a_from_b: int
    mutual_relationship: str
    mutual_relationship_hi: str
    classical_category: str
    angular_separation_deg: float


class MutualHousePlacementItem(BaseModel):
    planet: str
    planet_hi: str
    chart_a_rashi: int
    chart_a_rashi_name: str
    chart_a_deg_dms: str
    chart_a_lon: float
    chart_b_rashi: int
    chart_b_rashi_name: str
    chart_b_deg_dms: str
    chart_b_lon: float
    house_a_own: int = 1
    house_b_own: int = 1
    house_b_from_a_lagna: int
    house_b_from_a_moon: int
    house_b_from_a_planet: int
    house_a_from_b_lagna: int
    house_a_from_b_moon: int
    house_a_from_b_planet: int
    mutual_relationship: str
    mutual_relationship_hi: str
    classical_category: str
    angular_separation_deg: float


class InterChartAspectItem(BaseModel):
    source_chart: str  # "A" or "B"
    aspecting_graha: str
    aspecting_graha_hi: str
    aspecting_rashi: int
    aspecting_deg_dms: str
    target_chart: str  # "B" or "A"
    target_type: str  # "graha" | "lagna"
    target_name: str
    target_name_hi: str
    target_rashi: int
    target_deg_dms: str
    house_offset: int
    aspect_rule: str
    angular_separation_deg: float
    degree_aspect: Optional[str] = None
    orb_deg: Optional[float] = None
    source_citation: str


class DualWheelHouseSlot(BaseModel):
    house_num: int
    rashi: int
    rashi_name: str
    rashi_name_hi: str
    chart_a_planets: List[str]
    chart_b_planets: List[str]


class CompareDashaLevel(BaseModel):
    level: str
    lord: str
    lord_hi: Optional[str] = None
    start_utc: str
    end_utc: str
    start_local: str
    end_local: str
    offset: str


class CompareNextMD(BaseModel):
    lord: str
    lord_hi: Optional[str] = None
    start_utc: str
    end_utc: str
    start_local: str
    end_local: str
    offset: str


class ChartDashaInfo(BaseModel):
    as_of_local: str
    offset: str
    lineage_str: str
    levels: List[CompareDashaLevel]
    next_mds: List[CompareNextMD]


class CompareDashaInfo(BaseModel):
    as_of_utc: str
    chart_a: ChartDashaInfo
    chart_b: ChartDashaInfo


class CompareAVHouseRow(BaseModel):
    house: int
    sign_a: int
    sign_a_name: str
    bindus_a: int
    sign_b: int
    sign_b_name: str
    bindus_b: int
    diff: int
    diff_str: str


class CompareAVItem(BaseModel):
    item: str
    item_label: str
    item_label_hi: str
    chart_a_bindus_by_sign: List[int]
    chart_a_bindus_by_house: List[int]
    chart_a_total: int
    chart_b_bindus_by_sign: List[int]
    chart_b_bindus_by_house: List[int]
    chart_b_total: int
    house_rows: List[CompareAVHouseRow]
    total_diff: int
    total_diff_str: str


class CompareAshtakavargaInfo(BaseModel):
    chart_a_lagna_rashi: int
    chart_b_lagna_rashi: int
    items: Dict[str, CompareAVItem]


class ComparePlanetStrength(BaseModel):
    planet: str
    planet_label: str
    planet_label_hi: str
    val_a_rupas: float
    val_a_virupas: float
    val_a_req_rupas: float
    val_a_ratio: float
    val_a_pct: float = 0.0
    val_a_rank: int
    val_b_rupas: float
    val_b_virupas: float
    val_b_req_rupas: float
    val_b_ratio: float
    val_b_pct: float = 0.0
    val_b_rank: int
    diff_rupas: float
    diff_virupas: float


class CompareBhavaStrength(BaseModel):
    house: int
    house_label: str
    house_label_hi: str
    ruler_a: str
    val_a_rupas: float
    val_a_virupas: float
    val_a_rank: int
    ruler_b: str
    val_b_rupas: float
    val_b_virupas: float
    val_b_rank: int
    diff_rupas: float
    diff_virupas: float


class CompareStrengthInfo(BaseModel):
    planets: List[ComparePlanetStrength]
    bhavas: List[CompareBhavaStrength]
    disclaimer: str = "BPHS Ch. 27–30 Shadbala & Bhava Bala calculations"


class ChartCompareResult(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    chart_a_summary: ChartSummaryItem
    chart_b_summary: ChartSummaryItem
    lagna_comparison: LagnaMoonComparisonItem
    moon_comparison: LagnaMoonComparisonItem
    planet_mutual_placements: List[MutualHousePlacementItem]
    inter_chart_aspects: List[InterChartAspectItem]
    dual_wheel_from_a: List[DualWheelHouseSlot]
    dual_wheel_from_b: List[DualWheelHouseSlot]
    chart_facts: List[str]
    info_panel: Dict[str, str]
    groups: List[CompareGroup] = Field(default_factory=list)
    overlay_wheel_svg_north: Optional[str] = None
    overlay_wheel_svg_south: Optional[str] = None
    markdown_full: Optional[str] = None
    markdown_share: Optional[str] = None
    markdown_reading: Optional[str] = None
    markdown_reading_share: Optional[str] = None
    dasha_comparison: Optional[CompareDashaInfo] = None
    ashtakavarga_comparison: Optional[CompareAshtakavargaInfo] = None
    strength_comparison: Optional[CompareStrengthInfo] = None
    chart_a_state: Optional[Any] = None
    chart_b_state: Optional[Any] = None
    warnings: List[str] = Field(default_factory=list)
    confidence_note: str = (
        "Descriptive geometric and Parashari drishti placements only. "
        "Strictly zero compatibility scores, quality ratings, or predictive claims."
    )


# -----------------------------------------------------------------------------
# Parameter Groups Generator
# -----------------------------------------------------------------------------

def build_compare_parameter_groups(
    chart_a: Any,
    chart_b: Any,
    chart_a_label: str,
    chart_b_label: str,
    lagna_a_rashi: int,
    lagna_b_rashi: int,
    grahas_a: Dict[str, Any],
    grahas_b: Dict[str, Any],
    dt_a_utc: Optional[datetime] = None,
    dt_b_utc: Optional[datetime] = None,
    lat_a: Optional[float] = None,
    lon_a: Optional[float] = None,
    lat_b: Optional[float] = None,
    lon_b: Optional[float] = None,
    tz_a: str = "Asia/Kolkata",
    tz_b: str = "Asia/Kolkata",
    as_of: Optional[str] = None,
    varsha_year: Optional[int] = None,
    warnings: Optional[List[str]] = None,
) -> List[CompareGroup]:
    """Generates all 12 side-by-side parameter comparison groups reusing core astro engine functions."""
    groups: List[CompareGroup] = []
    geo_lat_a = lat_a if lat_a is not None else getattr(chart_a, "latitude", None)
    geo_lon_a = lon_a if lon_a is not None else getattr(chart_a, "longitude", None)
    geo_lat_b = lat_b if lat_b is not None else getattr(chart_b, "latitude", None)
    geo_lon_b = lon_b if lon_b is not None else getattr(chart_b, "longitude", None)

    def _unpack_g(g_val: Any) -> Tuple[int, float, str, float, bool, int, int]:
        if isinstance(g_val, dict):
            r = int(g_val.get("rashi", 1))
            d = float(g_val.get("degree", 0.0))
            dms = g_val.get("deg_dms", deg_to_dms(d))
            lon = float(g_val.get("sidereal_lon", (r - 1) * 30.0 + d))
            retro = bool(g_val.get("retrograde", g_val.get("is_retrograde", False)))
            nak = int(g_val.get("nakshatra", 1))
            pada = int(g_val.get("pada", 1))
            return r, d, dms, lon, retro, nak, pada
        r = getattr(g_val, "rashi", 1)
        d = getattr(g_val, "degree", 0.0)
        dms = getattr(g_val, "deg_dms", deg_to_dms(d))
        lon = getattr(g_val, "sidereal_lon", (r - 1) * 30.0 + d)
        retro = bool(getattr(g_val, "retrograde", getattr(g_val, "is_retrograde", False)))
        nak = getattr(g_val, "nakshatra", 1)
        pada = getattr(g_val, "pada", 1)
        return r, d, dms, lon, retro, nak, pada

    # Helper zoneinfo
    try:
        import zoneinfo
        disp_tz_a = zoneinfo.ZoneInfo(tz_a)
        disp_tz_b = zoneinfo.ZoneInfo(tz_b)
    except Exception as exc:
        _record_compare_warning(warnings, "timezone", exc)
        disp_tz_a = timezone.utc
        disp_tz_b = timezone.utc

    # 1. Planets Group
    planet_rows: List[CompareRow] = []
    for p in GRAHAS:
        if p not in grahas_a or p not in grahas_b:
            continue
        p_cap = p.capitalize()
        r_a, d_a, dms_a, p_lon_a, retro_a, nak_a, pada_a = _unpack_g(grahas_a[p])
        r_b, d_b, dms_b, p_lon_b, retro_b, nak_b, pada_b = _unpack_g(grahas_b[p])

        # Sign
        diff_str, is_diff = format_category_diff(RASHIS[r_a - 1].capitalize(), RASHIS[r_b - 1].capitalize())
        planet_rows.append(CompareRow(
            feature=f"{p_cap} Sign",
            feature_hi=f"{GRAHA_NAMES_HI.get(p, p_cap)} राशि",
            value_type="category",
            val_a=RASHIS[r_a - 1].capitalize(),
            val_b=RASHIS[r_b - 1].capitalize(),
            diff=diff_str,
            is_diff=is_diff,
        ))

        # Degree
        diff_str, is_diff = format_angle_diff(d_a, d_b)
        planet_rows.append(CompareRow(
            feature=f"{p_cap} Degree",
            feature_hi=f"{GRAHA_NAMES_HI.get(p, p_cap)} अंश",
            value_type="angle",
            val_a=dms_a,
            val_b=dms_b,
            diff=diff_str,
            is_diff=is_diff,
        ))

        # Nakshatra
        nak_name_a = NAKSHATRAS[nak_a - 1].capitalize() if 1 <= nak_a <= 27 else f"Nak {nak_a}"
        nak_name_b = NAKSHATRAS[nak_b - 1].capitalize() if 1 <= nak_b <= 27 else f"Nak {nak_b}"
        diff_str, is_diff = format_category_diff(f"{nak_name_a} P{pada_a}", f"{nak_name_b} P{pada_b}")
        planet_rows.append(CompareRow(
            feature=f"{p_cap} Nakshatra",
            feature_hi=f"{GRAHA_NAMES_HI.get(p, p_cap)} नक्षत्र",
            value_type="category",
            val_a=f"{nak_name_a} P{pada_a}",
            val_b=f"{nak_name_b} P{pada_b}",
            diff=diff_str,
            is_diff=is_diff,
        ))

        # House
        h_a = ((r_a - lagna_a_rashi) % 12) + 1
        h_b = ((r_b - lagna_b_rashi) % 12) + 1
        diff_str, is_diff = format_number_diff(h_a, h_b, precision=0)
        planet_rows.append(CompareRow(
            feature=f"{p_cap} House",
            feature_hi=f"{GRAHA_NAMES_HI.get(p, p_cap)} भाव",
            value_type="number",
            val_a=h_a,
            val_b=h_b,
            diff=diff_str,
            is_diff=is_diff,
        ))

        # Motion
        mot_a = "Retrograde" if retro_a else "Direct"
        mot_b = "Retrograde" if retro_b else "Direct"
        diff_str, is_diff = format_category_diff(mot_a, mot_b)
        planet_rows.append(CompareRow(
            feature=f"{p_cap} Motion",
            feature_hi=f"{GRAHA_NAMES_HI.get(p, p_cap)} गति",
            value_type="category",
            val_a=mot_a,
            val_b=mot_b,
            diff=diff_str,
            is_diff=is_diff,
        ))

    groups.append(CompareGroup(id="planets", title="Planet Positions", title_hi="ग्रह स्थितियाँ", rows=planet_rows))

    # 2. Houses Group
    house_rows: List[CompareGroup] = []
    for h in range(1, 13):
        r_h_a = ((lagna_a_rashi + h - 2) % 12) + 1
        r_h_b = ((lagna_b_rashi + h - 2) % 12) + 1

        # Sign
        diff_str, is_diff = format_category_diff(RASHIS[r_h_a - 1].capitalize(), RASHIS[r_h_b - 1].capitalize())
        house_rows.append(CompareRow(
            feature=f"House {h} Sign",
            feature_hi=f"भाव {h} राशि",
            value_type="category",
            val_a=RASHIS[r_h_a - 1].capitalize(),
            val_b=RASHIS[r_h_b - 1].capitalize(),
            diff=diff_str,
            is_diff=is_diff,
        ))

        # Lord
        lord_a = RASHI_LORDS[r_h_a].capitalize()
        lord_b = RASHI_LORDS[r_h_b].capitalize()
        diff_str, is_diff = format_category_diff(lord_a, lord_b)
        house_rows.append(CompareRow(
            feature=f"House {h} Lord",
            feature_hi=f"भाव {h} स्वामी",
            value_type="category",
            val_a=lord_a,
            val_b=lord_b,
            diff=diff_str,
            is_diff=is_diff,
        ))

        # Occupants
        occ_a = [p.capitalize() for p in GRAHAS if p in grahas_a and _unpack_g(grahas_a[p])[0] == r_h_a]
        occ_b = [p.capitalize() for p in GRAHAS if p in grahas_b and _unpack_g(grahas_b[p])[0] == r_h_b]
        diff_str, is_diff = format_set_diff(occ_a, occ_b)
        house_rows.append(CompareRow(
            feature=f"House {h} Occupants",
            feature_hi=f"भाव {h} स्थित ग्रह",
            value_type="set",
            val_a=", ".join(occ_a) if occ_a else "Empty",
            val_b=", ".join(occ_b) if occ_b else "Empty",
            diff=diff_str,
            is_diff=is_diff,
        ))

    groups.append(CompareGroup(id="houses", title="Houses & Lordships", title_hi="भाव व भावेश", rows=house_rows))

    # 3. Vargas Group (16 divisional charts)
    varga_rows: List[CompareRow] = []
    varga_codes = ["D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12", "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60"]
    try:
        asc_lon_a = getattr(chart_a, "ascendant_sidereal", None)
        if asc_lon_a is None:
            asc_deg_rel_a = getattr(chart_a, "ascendant_degree", chart_a.get("ascendant_degree", 15.0) if isinstance(chart_a, dict) else 15.0)
            asc_lon_a = (lagna_a_rashi - 1) * 30.0 + float(asc_deg_rel_a)

        asc_lon_b = getattr(chart_b, "ascendant_sidereal", None)
        if asc_lon_b is None:
            asc_deg_rel_b = getattr(chart_b, "ascendant_degree", chart_b.get("ascendant_degree", 15.0) if isinstance(chart_b, dict) else 15.0)
            asc_lon_b = (lagna_b_rashi - 1) * 30.0 + float(asc_deg_rel_b)

        lons_a = {p: _unpack_g(grahas_a[p])[3] for p in GRAHAS if p in grahas_a}
        lons_b = {p: _unpack_g(grahas_b[p])[3] for p in GRAHAS if p in grahas_b}

        va = build_shodashavarga_state(asc_lon_a, lons_a)
        vb = build_shodashavarga_state(asc_lon_b, lons_b)

        for vc in varga_codes:
            ca = va.charts.get(vc)
            cb = vb.charts.get(vc)
            if not ca or not cb:
                continue

            # Lagna sign in varga
            s_a = RASHIS[ca.ascendant_rashi - 1].capitalize()
            s_b = RASHIS[cb.ascendant_rashi - 1].capitalize()
            diff_str, is_diff = format_category_diff(s_a, s_b)
            varga_rows.append(CompareRow(
                feature=f"{vc} Lagna Sign",
                value_type="category",
                val_a=s_a,
                val_b=s_b,
                diff=diff_str,
                is_diff=is_diff,
            ))

            # 9 planets in varga
            for p in GRAHAS:
                pa_pos = ca.planets.get(p)
                pb_pos = cb.planets.get(p)
                if pa_pos and pb_pos:
                    sign_a_name = RASHIS[pa_pos.rashi - 1].capitalize()
                    sign_b_name = RASHIS[pb_pos.rashi - 1].capitalize()
                    diff_str, is_diff = format_category_diff(sign_a_name, sign_b_name)
                    varga_rows.append(CompareRow(
                        feature=f"{vc} {p.capitalize()} Sign",
                        value_type="category",
                        val_a=sign_a_name,
                        val_b=sign_b_name,
                        diff=diff_str,
                        is_diff=is_diff,
                    ))
    except Exception as exc:
        _record_compare_warning(warnings, "vargas", exc)
        # Fallback rows if full state not available
        for vc in ["D1", "D9"]:
            varga_rows.append(CompareRow(
                feature=f"{vc} Ascendant Sign",
                value_type="category",
                val_a=RASHIS[lagna_a_rashi - 1].capitalize(),
                val_b=RASHIS[lagna_b_rashi - 1].capitalize(),
                diff=format_category_diff(RASHIS[lagna_a_rashi - 1].capitalize(), RASHIS[lagna_b_rashi - 1].capitalize())[0],
                is_diff=(lagna_a_rashi != lagna_b_rashi),
            ))
    groups.append(CompareGroup(id="vargas", title="16 Vargas (Divisional Charts)", title_hi="षोडशवर्ग", rows=varga_rows))

    # 4. Ashtakavarga Group (SAV & BAV)
    av_rows: List[CompareRow] = []
    try:
        g_rashis_a = {p: _unpack_g(grahas_a[p])[0] for p in GRAHAS if p in grahas_a}
        g_rashis_b = {p: _unpack_g(grahas_b[p])[0] for p in GRAHAS if p in grahas_b}
        av_a = compute_ashtakavarga(lagna_a_rashi, g_rashis_a)
        av_b = compute_ashtakavarga(lagna_b_rashi, g_rashis_b)

        # SAV per sign (1..12)
        for r in range(1, 13):
            sign_name = RASHIS[r - 1].capitalize()
            b_a = av_a.sav[r - 1]
            b_b = av_b.sav[r - 1]
            diff_str, is_diff = format_number_diff(b_a, b_b, precision=0)
            av_rows.append(CompareRow(
                feature=f"SAV Sign {sign_name}",
                feature_hi=f"सर्वाष्टकवर्ग {RASHI_NAMES_HI.get(r, sign_name)}",
                value_type="number",
                val_a=b_a,
                val_b=b_b,
                diff=diff_str,
                is_diff=is_diff,
            ))

        # SAV per house (1..12)
        for h in range(1, 13):
            b_a = av_a.sav_by_house[h - 1]
            b_b = av_b.sav_by_house[h - 1]
            diff_str, is_diff = format_number_diff(b_a, b_b, precision=0)
            av_rows.append(CompareRow(
                feature=f"SAV House {h}",
                feature_hi=f"सर्वाष्टकवर्ग भाव {h}",
                value_type="number",
                val_a=b_a,
                val_b=b_b,
                diff=diff_str,
                is_diff=is_diff,
            ))

        # Invariant BAV totals removed per synastry audit to prevent static constant diffs
    except Exception as exc:
        _record_compare_warning(warnings, "ashtakavarga", exc)
    groups.append(CompareGroup(id="ashtakavarga", title="Ashtakavarga (SAV & BAV)", title_hi="अष्टकवर्ग", rows=av_rows))

    # 5. Dashas Group
    dasha_rows: List[CompareRow] = []
    from dateutil import parser as dt_parser
    if as_of:
        try:
            eval_dt = dt_parser.parse(as_of)
            if eval_dt.tzinfo is None:
                eval_dt = eval_dt.replace(tzinfo=timezone.utc)
        except Exception as exc:
            _record_compare_warning(warnings, "as_of", exc)
            eval_dt = datetime.now(timezone.utc)
    else:
        eval_dt = datetime.now(timezone.utc)

    try:
        moon_lon_a = _unpack_g(grahas_a["moon"])[3]
        moon_lon_b = _unpack_g(grahas_b["moon"])[3]
        b_dt_a = dt_a_utc or datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        b_dt_b = dt_b_utc or datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        if b_dt_a.tzinfo is None:
            b_dt_a = b_dt_a.replace(tzinfo=timezone.utc)
        if b_dt_b.tzinfo is None:
            b_dt_b = b_dt_b.replace(tzinfo=timezone.utc)

        target_a = eval_dt if eval_dt >= b_dt_a else b_dt_a
        target_b = eval_dt if eval_dt >= b_dt_b else b_dt_b

        r_a = get_running_dasha_6_levels(b_dt_a, moon_lon_a, target_a)
        r_b = get_running_dasha_6_levels(b_dt_b, moon_lon_b, target_b)
        diff_str, is_diff = format_category_diff(r_a.summary_path, r_b.summary_path)
        dasha_rows.append(CompareRow(
            feature="Vimshottari Running Dasha (as-of)",
            feature_hi="विंशोत्तरी वर्तमान दशा",
            value_type="category",
            val_a=r_a.summary_path,
            val_b=r_b.summary_path,
            diff=diff_str,
            is_diff=is_diff,
        ))

        # Yogini running
        ry_a = get_running_yogini_6_levels(b_dt_a, moon_lon_a, target_a)
        ry_b = get_running_yogini_6_levels(b_dt_b, moon_lon_b, target_b)
        path_ya = ry_a.get("summary_path", "Running")
        path_yb = ry_b.get("summary_path", "Running")
        diff_str, is_diff = format_category_diff(path_ya, path_yb)
        dasha_rows.append(CompareRow(
            feature="Yogini Running Dasha (as-of)",
            feature_hi="योगिनी वर्तमान दशा",
            value_type="category",
            val_a=path_ya,
            val_b=path_yb,
            diff=diff_str,
            is_diff=is_diff,
        ))

        # Chara running
        gr_a = {p: _unpack_g(grahas_a[p])[0] for p in GRAHAS if p in grahas_a}
        gr_b = {p: _unpack_g(grahas_b[p])[0] for p in GRAHAS if p in grahas_b}
        rc_a = get_running_chara_6_levels(b_dt_a, lagna_a_rashi, gr_a, target_a)
        rc_b = get_running_chara_6_levels(b_dt_b, lagna_b_rashi, gr_b, target_b)
        path_ca = rc_a.get("summary_path", "Running")
        path_cb = rc_b.get("summary_path", "Running")
        diff_str, is_diff = format_category_diff(path_ca, path_cb)
        dasha_rows.append(CompareRow(
            feature="Chara Running Dasha (as-of)",
            feature_hi="चर वर्तमान दशा",
            value_type="category",
            val_a=path_ca,
            val_b=path_cb,
            diff=diff_str,
            is_diff=is_diff,
        ))

        # Dasha Timeline with local times and offsets
        tree_a_nodes = build_vimshottari_dasha_tree(b_dt_a, moon_lon_a, include_pratyantardasha=False)
        tree_b_nodes = build_vimshottari_dasha_tree(b_dt_b, moon_lon_b, include_pratyantardasha=False)
        tl_a = ", ".join([f"{m.lord.capitalize()} ({m.start_utc.astimezone(disp_tz_a).strftime('%Y-%m-%d %z')})" for m in tree_a_nodes[:9]])
        tl_b = ", ".join([f"{m.lord.capitalize()} ({m.start_utc.astimezone(disp_tz_b).strftime('%Y-%m-%d %z')})" for m in tree_b_nodes[:9]])
        is_tl_diff = (tl_a != tl_b)
        tl_diff = "Same" if not is_tl_diff else "n/a"
        dasha_rows.append(CompareRow(
            feature="Mahadasha Timeline (Local Dates with Offsets)",
            feature_hi="महादशा समयरेखा",
            value_type="category",
            val_a=tl_a,
            val_b=tl_b,
            diff=tl_diff,
            is_diff=is_tl_diff,
        ))
    except Exception as exc:
        _record_compare_warning(warnings, "dashas", exc)
        dasha_rows.append(CompareRow(feature="Vimshottari Dasha System", value_type="category", val_a="120 Years Cycle", val_b="120 Years Cycle", diff="Same", is_diff=False))
    groups.append(CompareGroup(id="dashas", title="Dashas (Vimshottari, Yogini, Chara)", title_hi="दशा प्रणालियाँ", rows=dasha_rows))

    # 6. Shadbala & Bhava Bala Group
    shadbala_rows: List[CompareRow] = []
    try:
        if hasattr(chart_a, "grahas") and hasattr(chart_b, "grahas") and dt_a_utc and dt_b_utc:
            if geo_lat_a is None or geo_lon_a is None or geo_lat_b is None or geo_lon_b is None:
                raise ValueError("Missing location coordinates: latitude and longitude are required for comparison calculations; silent default coordinates are prohibited.")
            sb_a = calculate_shadbala(chart_a, dt_utc=dt_a_utc, lat=geo_lat_a, lon=geo_lon_a)
            sb_b = calculate_shadbala(chart_b, dt_utc=dt_b_utc, lat=geo_lat_b, lon=geo_lon_b)

            for p in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
                p_cap = p.capitalize()
                v_a = sb_a.planets[p].total_shadbala
                v_b = sb_b.planets[p].total_shadbala
                diff_str, is_diff = format_number_diff(v_a, v_b, precision=2)
                shadbala_rows.append(CompareRow(
                    feature=f"{p_cap} Total Shadbala (virupas)",
                    value_type="number",
                    val_a=round(v_a, 2),
                    val_b=round(v_b, 2),
                    diff=diff_str,
                    is_diff=is_diff,
                ))

                pct_a_val = sb_a.planets[p].strength_pct
                pct_b_val = sb_b.planets[p].strength_pct
                diff_str, is_diff = format_number_diff(pct_a_val, pct_b_val, precision=1)
                shadbala_rows.append(CompareRow(
                    feature=f"{p_cap} Shadbala Strength (%)",
                    value_type="number",
                    val_a=round(pct_a_val, 1),
                    val_b=round(pct_b_val, 1),
                    diff=diff_str,
                    is_diff=is_diff,
                ))

                rk_a = sb_a.planets[p].relative_rank
                rk_b = sb_b.planets[p].relative_rank
                diff_str, is_diff = format_number_diff(rk_a, rk_b, precision=0)
                shadbala_rows.append(CompareRow(
                    feature=f"{p_cap} Shadbala Rank",
                    value_type="number",
                    val_a=rk_a,
                    val_b=rk_b,
                    diff=diff_str,
                    is_diff=is_diff,
                ))

            for h in range(1, 13):
                bb_a = sb_a.bhavas[h - 1].total_bhava_bala
                bb_b = sb_b.bhavas[h - 1].total_bhava_bala
                diff_str, is_diff = format_number_diff(bb_a, bb_b, precision=2)
                shadbala_rows.append(CompareRow(
                    feature=f"House {h} Bhava Bala",
                    value_type="number",
                    val_a=round(bb_a, 2),
                    val_b=round(bb_b, 2),
                    diff=diff_str,
                    is_diff=is_diff,
                ))
    except Exception as exc:
        _record_compare_warning(warnings, "shadbala", exc)
    if not shadbala_rows:
        shadbala_rows.append(CompareRow(feature="Shadbala Calculation", value_type="category", val_a="Computed per natal time", val_b="Computed per natal time", diff="Same", is_diff=False))
    groups.append(CompareGroup(id="shadbala", title="Shadbala & Bhava Bala", title_hi="षड्बल एवं भाव बल", rows=shadbala_rows))

    # 7. Yogas & Doshas Group
    yoga_rows: List[CompareRow] = []
    try:
        if hasattr(chart_a, "grahas") and hasattr(chart_b, "grahas"):
            yd_a = evaluate_chart_yogas_and_doshas(chart_a)
            yd_b = evaluate_chart_yogas_and_doshas(chart_b)

            yogas_a = [y.name for y in yd_a.active_yogas]
            yogas_b = [y.name for y in yd_b.active_yogas]
            diff_str, is_diff = format_set_diff(yogas_a, yogas_b)
            yoga_rows.append(CompareRow(
                feature="Formed Classical Yogas",
                value_type="set",
                val_a=", ".join(yogas_a) if yogas_a else "None",
                val_b=", ".join(yogas_b) if yogas_b else "None",
                diff=diff_str,
                is_diff=is_diff,
            ))

            doshas_a = [d.name for d in yd_a.doshas.values() if d.is_present]
            doshas_b = [d.name for d in yd_b.doshas.values() if d.is_present]
            diff_str, is_diff = format_set_diff(doshas_a, doshas_b)
            yoga_rows.append(CompareRow(
                feature="Formed Classical Doshas",
                value_type="set",
                val_a=", ".join(doshas_a) if doshas_a else "None",
                val_b=", ".join(doshas_b) if doshas_b else "None",
                diff=diff_str,
                is_diff=is_diff,
            ))
    except Exception as exc:
        _record_compare_warning(warnings, "yogas_doshas", exc)
    if not yoga_rows:
        yoga_rows.append(CompareRow(feature="Yogas Evaluation", value_type="set", val_a="Classical BPHS Yogas", val_b="Classical BPHS Yogas", diff="Same", is_diff=False))
    groups.append(CompareGroup(id="yogas_doshas", title="Yogas & Doshas", title_hi="योग एवं दोष", rows=yoga_rows))

    # 8. Panchanga & Special Factors Group
    panch_rows: List[CompareRow] = []
    try:
        if dt_a_utc and dt_b_utc:
            pan_a = calculate_comprehensive_panchanga(dt_a_utc, geo_lat_a, geo_lon_a, tz_a)
            pan_b = calculate_comprehensive_panchanga(dt_b_utc, geo_lat_b, geo_lon_b, tz_b)

            for feat, a_v, b_v in [
                ("Birth Tithi", pan_a.tithi.name_en, pan_b.tithi.name_en),
                ("Birth Vara (Day)", pan_a.vara.name_en, pan_b.vara.name_en),
                ("Birth Nakshatra", pan_a.nakshatra.name_en, pan_b.nakshatra.name_en),
                ("Birth Yoga", pan_a.yoga.name_en, pan_b.yoga.name_en),
                ("Birth Karana", pan_a.karana.name_en, pan_b.karana.name_en),
            ]:
                diff_str, is_diff = format_category_diff(a_v, b_v)
                panch_rows.append(CompareRow(
                    feature=feat,
                    value_type="category",
                    val_a=a_v,
                    val_b=b_v,
                    diff=diff_str,
                    is_diff=is_diff,
                ))

        # Special Lagnas (Hora Lagna, Ghati Lagna, Sree Lagna)
        if dt_a_utc and dt_b_utc and "moon" in grahas_a and "sun" in grahas_a and "moon" in grahas_b and "sun" in grahas_b:
            sl_a = compute_special_lagnas(
                dt_a_utc, geo_lat_a, geo_lon_a,
                getattr(chart_a, "ascendant_sidereal", (lagna_a_rashi - 1) * 30.0),
                _unpack_g(grahas_a["moon"])[3], _unpack_g(grahas_a["sun"])[3],
                getattr(chart_a, "ayanamsa_value", 23.85)
            )
            sl_b = compute_special_lagnas(
                dt_b_utc, geo_lat_b, geo_lon_b,
                getattr(chart_b, "ascendant_sidereal", (lagna_b_rashi - 1) * 30.0),
                _unpack_g(grahas_b["moon"])[3], _unpack_g(grahas_b["sun"])[3],
                getattr(chart_b, "ayanamsa_value", 23.85)
            )
            for code, lbl in [("hora_lagna", "Hora Lagna (HL)"), ("ghati_lagna", "Ghati Lagna (GL)"), ("sri_lagna", "Sri Lagna (SL)")]:
                if code in sl_a.items and code in sl_b.items:
                    sa = RASHIS[sl_a.items[code].rashi - 1].capitalize()
                    sb = RASHIS[sl_b.items[code].rashi - 1].capitalize()
                    diff_str, is_diff = format_category_diff(sa, sb)
                    panch_rows.append(CompareRow(
                        feature=f"{lbl} Sign",
                        value_type="category",
                        val_a=sa,
                        val_b=sb,
                        diff=diff_str,
                        is_diff=is_diff,
                    ))

        # Upagrahas (Gulika & Mandi)
        if dt_a_utc and dt_b_utc and "sun" in grahas_a and "sun" in grahas_b:
            up_a = compute_all_upagrahas(
                dt_a_utc, geo_lat_a, geo_lon_a,
                _unpack_g(grahas_a["sun"])[3], getattr(chart_a, "ayanamsa_value", 23.85)
            )
            up_b = compute_all_upagrahas(
                dt_b_utc, geo_lat_b, geo_lon_b,
                _unpack_g(grahas_b["sun"])[3], getattr(chart_b, "ayanamsa_value", 23.85)
            )
            for ucode, ulbl in [("gulika", "Gulika"), ("mandi", "Mandi")]:
                if ucode in up_a.items and ucode in up_b.items:
                    sa = RASHIS[up_a.items[ucode].rashi - 1].capitalize()
                    sb = RASHIS[up_b.items[ucode].rashi - 1].capitalize()
                    diff_str, is_diff = format_category_diff(sa, sb)
                    panch_rows.append(CompareRow(
                        feature=f"{ulbl} Sign",
                        value_type="category",
                        val_a=sa,
                        val_b=sb,
                        diff=diff_str,
                        is_diff=is_diff,
                    ))

        # Chara Karakas
        g_degs_a = {
            p: (_unpack_g(grahas_a[p])[1], _unpack_g(grahas_a[p])[2])
            for p in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]
            if p in grahas_a
        }
        g_degs_b = {
            p: (_unpack_g(grahas_b[p])[1], _unpack_g(grahas_b[p])[2])
            for p in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]
            if p in grahas_b
        }
        if g_degs_a and g_degs_b:
            kar_a = compute_charakarakas(g_degs_a)
            kar_b = compute_charakarakas(g_degs_b)
            kar_map_a = {a.symbol: a.planet for a in kar_a.assignments}
            kar_map_b = {a.symbol: a.planet for a in kar_b.assignments}
            for code, name, _ in KARAKA_NAMES_7:
                p_a = kar_map_a.get(code, "").capitalize()
                p_b = kar_map_b.get(code, "").capitalize()
                diff_str, is_diff = format_category_diff(p_a, p_b)
                panch_rows.append(CompareRow(
                    feature=f"Chara Karaka {name} ({code})",
                    value_type="category",
                    val_a=p_a,
                    val_b=p_b,
                    diff=diff_str,
                    is_diff=is_diff,
                ))

        # Arudha Padas
        g_rashis_a = {p: _unpack_g(grahas_a[p])[0] for p in GRAHAS if p in grahas_a}
        g_rashis_b = {p: _unpack_g(grahas_b[p])[0] for p in GRAHAS if p in grahas_b}
        aru_a = compute_arudhas(lagna_a_rashi, g_rashis_a)
        aru_b = compute_arudhas(lagna_b_rashi, g_rashis_b)
        for h, label in [(1, "Arudha Lagna (AL)"), (7, "Darapada (A7)"), (12, "Upapada Lagna (UL)")]:
            sa = RASHIS[aru_a.arudhas[h].rashi - 1].capitalize()
            sb = RASHIS[aru_b.arudhas[h].rashi - 1].capitalize()
            diff_str, is_diff = format_category_diff(sa, sb)
            panch_rows.append(CompareRow(
                feature=f"{label} Sign",
                value_type="category",
                val_a=sa,
                val_b=sb,
                diff=diff_str,
                is_diff=is_diff,
            ))
    except Exception as exc:
        _record_compare_warning(warnings, "panchanga_special", exc)
    if not panch_rows:
        panch_rows.append(CompareRow(feature="Panchanga Calendar System", value_type="category", val_a="Amanta/Purnimanta", val_b="Amanta/Purnimanta", diff="Same", is_diff=False))
    groups.append(CompareGroup(id="panchanga_special", title="Panchanga & Special Factors", title_hi="पञ्चाङ्ग व विशेष कारक", rows=panch_rows))

    # 9. Transits Group
    transit_rows: List[CompareRow] = []
    try:
        tr_a = compute_transit_state(
            transit_dt_utc=eval_dt,
            natal_lagna_rashi=lagna_a_rashi,
            natal_moon_rashi=_unpack_g(grahas_a["moon"])[0],
            natal_ashtakavarga=av_a,
            lat=geo_lat_a,
            lon=geo_lon_a,
        )
        tr_b = compute_transit_state(
            transit_dt_utc=eval_dt,
            natal_lagna_rashi=lagna_b_rashi,
            natal_moon_rashi=_unpack_g(grahas_b["moon"])[0],
            natal_ashtakavarga=av_b,
            lat=geo_lat_b,
            lon=geo_lon_b,
        )

        phase_a = tr_a.current_sade_sati_status.phase_name_en if tr_a.current_sade_sati_status else "Not Active"
        phase_b = tr_b.current_sade_sati_status.phase_name_en if tr_b.current_sade_sati_status else "Not Active"
        diff_str, is_diff = format_category_diff(phase_a, phase_b)
        transit_rows.append(CompareRow(
            feature="Sade Sati Status (as-of)",
            value_type="category",
            val_a=phase_a,
            val_b=phase_b,
            diff=diff_str,
            is_diff=is_diff,
        ))

        for p in ["saturn", "jupiter", "rahu"]:
            p_cap = p.capitalize()
            if p in tr_a.planets and p in tr_b.planets:
                h_m_a = tr_a.planets[p].house_from_moon
                h_m_b = tr_b.planets[p].house_from_moon
                diff_str, is_diff = format_number_diff(h_m_a, h_m_b, precision=0)
                transit_rows.append(CompareRow(
                    feature=f"Transit {p_cap} House from Moon",
                    value_type="number",
                    val_a=h_m_a,
                    val_b=h_m_b,
                    diff=diff_str,
                    is_diff=is_diff,
                ))
                h_l_a = tr_a.planets[p].house_from_lagna
                h_l_b = tr_b.planets[p].house_from_lagna
                diff_str, is_diff = format_number_diff(h_l_a, h_l_b, precision=0)
                transit_rows.append(CompareRow(
                    feature=f"Transit {p_cap} House from Lagna",
                    value_type="number",
                    val_a=h_l_a,
                    val_b=h_l_b,
                    diff=diff_str,
                    is_diff=is_diff,
                ))
    except Exception as exc:
        _record_compare_warning(warnings, "transits", exc)
    if not transit_rows:
        transit_rows.append(CompareRow(feature="Gochar Transits", value_type="category", val_a="Ephemeris Gochar", val_b="Ephemeris Gochar", diff="Same", is_diff=False))
    groups.append(CompareGroup(id="transits", title="Transits (Gochar) & Sade Sati", title_hi="गोचर एवं साढ़े साती", rows=transit_rows))

    # 10. Varshaphal Group
    vp_rows: List[CompareRow] = []
    try:
        v_year = varsha_year or eval_dt.year
        if dt_a_utc and dt_b_utc:
            vp_a = calculate_varshaphal(dt_a_utc, target_year=v_year, lat=geo_lat_a, lon=geo_lon_a, active_tz=tz_a)
            vp_b = calculate_varshaphal(dt_b_utc, target_year=v_year, lat=geo_lat_b, lon=geo_lon_b, active_tz=tz_b)

            diff_str, is_diff = format_category_diff(vp_a.varsha_lagna_name, vp_b.varsha_lagna_name)
            vp_rows.append(CompareRow(
                feature=f"Varshaphal {v_year} Varsha Lagna",
                value_type="category",
                val_a=vp_a.varsha_lagna_name,
                val_b=vp_b.varsha_lagna_name,
                diff=diff_str,
                is_diff=is_diff,
            ))

            diff_str, is_diff = format_category_diff(vp_a.varsha_moon_name, vp_b.varsha_moon_name)
            vp_rows.append(CompareRow(
                feature=f"Varshaphal {v_year} Varsha Moon",
                value_type="category",
                val_a=vp_a.varsha_moon_name,
                val_b=vp_b.varsha_moon_name,
                diff=diff_str,
                is_diff=is_diff,
            ))

            diff_str, is_diff = format_category_diff(vp_a.muntha_name, vp_b.muntha_name)
            vp_rows.append(CompareRow(
                feature=f"Varshaphal {v_year} Muntha Sign",
                value_type="category",
                val_a=vp_a.muntha_name,
                val_b=vp_b.muntha_name,
                diff=diff_str,
                is_diff=is_diff,
            ))

            diff_str, is_diff = format_number_diff(vp_a.muntha_house_from_varsha_lagna, vp_b.muntha_house_from_varsha_lagna, precision=0)
            vp_rows.append(CompareRow(
                feature=f"Varshaphal {v_year} Muntha House",
                value_type="number",
                val_a=vp_a.muntha_house_from_varsha_lagna,
                val_b=vp_b.muntha_house_from_varsha_lagna,
                diff=diff_str,
                is_diff=is_diff,
            ))

            diff_str, is_diff = format_category_diff(vp_a.varsheshwara.capitalize(), vp_b.varsheshwara.capitalize())
            vp_rows.append(CompareRow(
                feature=f"Varshaphal {v_year} Varsheshwara",
                value_type="category",
                val_a=vp_a.varsheshwara.capitalize(),
                val_b=vp_b.varsheshwara.capitalize(),
                diff=diff_str,
                is_diff=is_diff,
            ))
    except Exception as exc:
        _record_compare_warning(warnings, "varshaphal", exc)
    if not vp_rows:
        vp_rows.append(CompareRow(feature="Varshaphal Method", value_type="category", val_a="Tropical Sun Return", val_b="Tropical Sun Return", diff="Same", is_diff=False))
    groups.append(CompareGroup(id="varshaphal", title="Varshaphal (Annual Return)", title_hi="वर्षफल", rows=vp_rows))

    # 11. Sarvatobhadra & Kota Chakra Group
    chakra_rows: List[CompareRow] = []
    try:
        moon_nak_a = _unpack_g(grahas_a["moon"])[5]
        moon_nak_b = _unpack_g(grahas_b["moon"])[5]
        nak_name_a = NAKSHATRAS[moon_nak_a - 1].capitalize() if 1 <= moon_nak_a <= 27 else f"Star {moon_nak_a}"
        nak_name_b = NAKSHATRAS[moon_nak_b - 1].capitalize() if 1 <= moon_nak_b <= 27 else f"Star {moon_nak_b}"
        diff_str, is_diff = format_category_diff(nak_name_a, nak_name_b)
        chakra_rows.append(CompareRow(
            feature="Sarvatobhadra Janma Nakshatra",
            value_type="category",
            val_a=nak_name_a,
            val_b=nak_name_b,
            diff=diff_str,
            is_diff=is_diff,
        ))

        # Kota quadrants (matches Section 29)
        from src.astro.chakra.kota import compute_kota_chakra_state
        eval_dt = dt_a_utc if dt_a_utc is not None else datetime(2000, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        if eval_dt.tzinfo is None:
            eval_dt = eval_dt.replace(tzinfo=timezone.utc)
        if as_of:
            try:
                from dateutil import parser as dt_parser
                as_of_parsed = dt_parser.parse(as_of)
                if as_of_parsed.tzinfo is None:
                    as_of_parsed = as_of_parsed.replace(tzinfo=timezone.utc)
                eval_dt = as_of_parsed
            except Exception as exc:
                _record_compare_warning(warnings, "sarvatobhadra_kota_as_of", exc)

        m_lon_a, m_rashi_a = _unpack_g(grahas_a["moon"])[3], _unpack_g(grahas_a["moon"])[0]
        m_lon_b, m_rashi_b = _unpack_g(grahas_b["moon"])[3], _unpack_g(grahas_b["moon"])[0]

        kota_a = compute_kota_chakra_state(
            transit_dt_utc=eval_dt,
            birth_moon_lon=m_lon_a,
            birth_moon_rashi=m_rashi_a,
            calculation_mode="classical_unequal",
        )
        kota_b = compute_kota_chakra_state(
            transit_dt_utc=eval_dt,
            birth_moon_lon=m_lon_b,
            birth_moon_rashi=m_rashi_b,
            calculation_mode="classical_unequal",
        )
        stambha_a = sorted([p["planet"].capitalize() for p in kota_a.get("planets", []) if p["layer"] == "stambha"])
        stambha_b = sorted([p["planet"].capitalize() for p in kota_b.get("planets", []) if p["layer"] == "stambha"])
        diff_str, is_diff = format_set_diff(stambha_a, stambha_b)
        chakra_rows.append(CompareRow(
            feature="Kota Kendra Occupants (Stambha)",
            value_type="set",
            val_a=", ".join(stambha_a) if stambha_a else "None",
            val_b=", ".join(stambha_b) if stambha_b else "None",
            diff=diff_str,
            is_diff=is_diff,
        ))
    except Exception as exc:
        _record_compare_warning(warnings, "sarvatobhadra_kota", exc)
    if not chakra_rows:
        chakra_rows.append(CompareRow(feature="Chakra Grid Basis", value_type="category", val_a="81-cell SBC Grid", val_b="81-cell SBC Grid", diff="Same", is_diff=False))
    groups.append(CompareGroup(id="sarvatobhadra_kota", title="Sarvatobhadra & Kota Chakra", title_hi="सर्वतोभद्र एवं कोटा चक्र", rows=chakra_rows))

    # 12. Synastry Group (Mutual Placements & Aspects Summary)
    syn_rows: List[CompareRow] = []
    house_b_from_a_lagna = ((lagna_b_rashi - lagna_a_rashi) % 12) + 1
    rel_lagna_en, _, _ = get_mutual_relationship(house_b_from_a_lagna)
    syn_rows.append(CompareRow(
        feature="Lagna-to-Lagna Relationship (B relative to A)",
        feature_hi="लग्न संबंध (A के सापेक्ष B)",
        value_type="category",
        val_a=RASHIS[lagna_a_rashi - 1].capitalize(),
        val_b=RASHIS[lagna_b_rashi - 1].capitalize(),
        diff=rel_lagna_en,
        is_diff=(house_b_from_a_lagna != 1),
    ))

    moon_r_a = _unpack_g(grahas_a["moon"])[0] if "moon" in grahas_a else 1
    moon_r_b = _unpack_g(grahas_b["moon"])[0] if "moon" in grahas_b else 1
    house_b_from_a_moon = ((moon_r_b - moon_r_a) % 12) + 1
    rel_moon_en, _, _ = get_mutual_relationship(house_b_from_a_moon)
    syn_rows.append(CompareRow(
        feature="Moon-to-Moon Relationship (B relative to A)",
        feature_hi="चन्द्र संबंध (A के सापेक्ष B)",
        value_type="category",
        val_a=RASHIS[moon_r_a - 1].capitalize(),
        val_b=RASHIS[moon_r_b - 1].capitalize(),
        diff=rel_moon_en,
        is_diff=(house_b_from_a_moon != 1),
    ))

    for p in GRAHAS:
        if p in grahas_a and p in grahas_b:
            r_a = _unpack_g(grahas_a[p])[0]
            r_b = _unpack_g(grahas_b[p])[0]
            h_b_a = ((r_b - r_a) % 12) + 1
            rel_p_en, _, _ = get_mutual_relationship(h_b_a)
            syn_rows.append(CompareRow(
                feature=f"{p.capitalize()} Mutual Placement",
                feature_hi=f"{GRAHA_NAMES_HI.get(p, p.capitalize())} परस्पर भाव",
                value_type="category",
                val_a=RASHIS[r_a - 1].capitalize(),
                val_b=RASHIS[r_b - 1].capitalize(),
                diff=rel_p_en,
                is_diff=(h_b_a != 1),
            ))

    groups.append(CompareGroup(id="synastry", title="Inter-Chart Aspects & Placements", title_hi="पारस्परिक संबंध", rows=syn_rows))

    return groups


# -----------------------------------------------------------------------------
# Core Comparison Logic
# -----------------------------------------------------------------------------

def compare_two_charts(
    chart_a: Any,
    chart_b: Any,
    chart_a_label: str = "Chart A",
    chart_b_label: str = "Chart B",
    rahu_ketu_drishti: bool = False,
    orb: float = 3.2,
    dt_a_utc: Optional[datetime] = None,
    dt_b_utc: Optional[datetime] = None,
    lat_a: Optional[float] = None,
    lon_a: Optional[float] = None,
    lat_b: Optional[float] = None,
    lon_b: Optional[float] = None,
    tz_a: str = "Asia/Kolkata",
    tz_b: str = "Asia/Kolkata",
    as_of: Optional[str] = None,
    varsha_year: Optional[int] = None,
) -> ChartCompareResult:
    """Computes full descriptive comparative analysis between Chart A and Chart B.
    
    Accepts AstroState instances or duck-typed chart dictionaries/objects.
    """
    geo_lat_a = lat_a if lat_a is not None else getattr(chart_a, "latitude", None)
    geo_lon_a = lon_a if lon_a is not None else getattr(chart_a, "longitude", None)
    geo_lat_b = lat_b if lat_b is not None else getattr(chart_b, "latitude", None)
    geo_lon_b = lon_b if lon_b is not None else getattr(chart_b, "longitude", None)

    if dt_a_utc and dt_b_utc:
        if geo_lat_a is None or geo_lon_a is None or geo_lat_b is None or geo_lon_b is None:
            raise ValueError("Missing location coordinates: latitude and longitude are required for comparison calculations; silent default coordinates are prohibited.")

    # 1. Extract Lagna & Moon for Chart A
    if hasattr(chart_a, "ascendant_rashi"):
        lagna_a_rashi = chart_a.ascendant_rashi
        lagna_a_deg = chart_a.ascendant_degree
        lagna_a_dms = chart_a.ascendant_deg_dms
        lagna_a_lon = (lagna_a_rashi - 1) * 30.0 + lagna_a_deg
        moon_a = chart_a.grahas["moon"]
        moon_a_rashi = moon_a.rashi
        moon_a_deg = moon_a.degree
        moon_a_dms = moon_a.deg_dms
        moon_a_lon = moon_a.sidereal_lon
        moon_a_nak = str(moon_a.nakshatra)
        moon_a_pada = moon_a.pada
        grahas_a = chart_a.grahas
    else:
        lagna_a_rashi = int(chart_a["ascendant_rashi"])
        lagna_a_deg = float(chart_a.get("ascendant_degree", 0.0))
        lagna_a_dms = chart_a.get("ascendant_deg_dms", deg_to_dms(lagna_a_deg))
        lagna_a_lon = (lagna_a_rashi - 1) * 30.0 + lagna_a_deg
        grahas_a = chart_a["grahas"]
        moon_a_raw = grahas_a["moon"]
        moon_a_rashi = int(moon_a_raw.get("rashi") if isinstance(moon_a_raw, dict) else moon_a_raw.rashi)
        moon_a_deg = float(moon_a_raw.get("degree", 0.0) if isinstance(moon_a_raw, dict) else moon_a_raw.degree)
        moon_a_dms = (moon_a_raw.get("deg_dms", deg_to_dms(moon_a_deg)) if isinstance(moon_a_raw, dict) else moon_a_raw.deg_dms)
        moon_a_lon = (moon_a_rashi - 1) * 30.0 + moon_a_deg
        moon_a_nak = None
        moon_a_pada = None

    # 2. Extract Lagna & Moon for Chart B
    if hasattr(chart_b, "ascendant_rashi"):
        lagna_b_rashi = chart_b.ascendant_rashi
        lagna_b_deg = chart_b.ascendant_degree
        lagna_b_dms = chart_b.ascendant_deg_dms
        lagna_b_lon = (lagna_b_rashi - 1) * 30.0 + lagna_b_deg
        moon_b = chart_b.grahas["moon"]
        moon_b_rashi = moon_b.rashi
        moon_b_deg = moon_b.degree
        moon_b_dms = moon_b.deg_dms
        moon_b_lon = moon_b.sidereal_lon
        moon_b_nak = str(moon_b.nakshatra)
        moon_b_pada = moon_b.pada
        grahas_b = chart_b.grahas
    else:
        lagna_b_rashi = int(chart_b["ascendant_rashi"])
        lagna_b_deg = float(chart_b.get("ascendant_degree", 0.0))
        lagna_b_dms = chart_b.get("ascendant_deg_dms", deg_to_dms(lagna_b_deg))
        lagna_b_lon = (lagna_b_rashi - 1) * 30.0 + lagna_b_deg
        grahas_b = chart_b["grahas"]
        moon_b_raw = grahas_b["moon"]
        moon_b_rashi = int(moon_b_raw.get("rashi") if isinstance(moon_b_raw, dict) else moon_b_raw.rashi)
        moon_b_deg = float(moon_b_raw.get("degree", 0.0) if isinstance(moon_b_raw, dict) else moon_b_raw.degree)
        moon_b_dms = (moon_b_raw.get("deg_dms", deg_to_dms(moon_b_deg)) if isinstance(moon_b_raw, dict) else moon_b_raw.deg_dms)
        moon_b_lon = (moon_b_rashi - 1) * 30.0 + moon_b_deg
        moon_b_nak = None
        moon_b_pada = None

    moon_h_a = ((moon_a_rashi - lagna_a_rashi) % 12) + 1
    picker_context_a = f"Moon ({RASHI_NAMES_EN[moon_a_rashi]}, H{moon_h_a})"

    chart_a_summary = ChartSummaryItem(
        label=chart_a_label,
        lagna_rashi=lagna_a_rashi,
        lagna_rashi_name=RASHI_NAMES_EN[lagna_a_rashi],
        lagna_rashi_name_hi=RASHI_NAMES_HI[lagna_a_rashi],
        lagna_degree=lagna_a_deg,
        lagna_deg_dms=lagna_a_dms,
        lagna_lon=lagna_a_lon,
        moon_rashi=moon_a_rashi,
        moon_rashi_name=RASHI_NAMES_EN[moon_a_rashi],
        moon_rashi_name_hi=RASHI_NAMES_HI[moon_a_rashi],
        moon_degree=moon_a_deg,
        moon_deg_dms=moon_a_dms,
        moon_lon=moon_a_lon,
        moon_nakshatra=moon_a_nak,
        moon_pada=moon_a_pada,
        moon_house_from_lagna=moon_h_a,
        picker_context=picker_context_a,
    )

    moon_h_b = ((moon_b_rashi - lagna_b_rashi) % 12) + 1
    picker_context_b = f"Moon ({RASHI_NAMES_EN[moon_b_rashi]}, H{moon_h_b})"

    chart_b_summary = ChartSummaryItem(
        label=chart_b_label,
        lagna_rashi=lagna_b_rashi,
        lagna_rashi_name=RASHI_NAMES_EN[lagna_b_rashi],
        lagna_rashi_name_hi=RASHI_NAMES_HI[lagna_b_rashi],
        lagna_degree=lagna_b_deg,
        lagna_deg_dms=lagna_b_dms,
        lagna_lon=lagna_b_lon,
        moon_rashi=moon_b_rashi,
        moon_rashi_name=RASHI_NAMES_EN[moon_b_rashi],
        moon_rashi_name_hi=RASHI_NAMES_HI[moon_b_rashi],
        moon_degree=moon_b_deg,
        moon_deg_dms=moon_b_dms,
        moon_lon=moon_b_lon,
        moon_nakshatra=moon_b_nak,
        moon_pada=moon_b_pada,
        moon_house_from_lagna=moon_h_b,
        picker_context=picker_context_b,
    )

    # 3. Lagna Comparison
    house_b_from_a_lagna = ((lagna_b_rashi - lagna_a_rashi) % 12) + 1
    house_a_from_b_lagna = ((lagna_a_rashi - lagna_b_rashi) % 12) + 1
    rel_lagna_en, rel_lagna_hi, cat_lagna = get_mutual_relationship(house_b_from_a_lagna)
    lagna_sep = calculate_angular_separation(lagna_a_lon, lagna_b_lon)

    lagna_comparison = LagnaMoonComparisonItem(
        reference="Lagna",
        chart_a_rashi=lagna_a_rashi,
        chart_a_rashi_name=RASHI_NAMES_EN[lagna_a_rashi],
        chart_a_deg_dms=lagna_a_dms,
        chart_b_rashi=lagna_b_rashi,
        chart_b_rashi_name=RASHI_NAMES_EN[lagna_b_rashi],
        chart_b_deg_dms=lagna_b_dms,
        house_b_from_a=house_b_from_a_lagna,
        house_a_from_b=house_a_from_b_lagna,
        mutual_relationship=rel_lagna_en,
        mutual_relationship_hi=rel_lagna_hi,
        classical_category=cat_lagna,
        angular_separation_deg=round(lagna_sep, 4),
    )

    # 4. Moon Comparison
    house_b_from_a_moon = ((moon_b_rashi - moon_a_rashi) % 12) + 1
    house_a_from_b_moon = ((moon_a_rashi - moon_b_rashi) % 12) + 1
    rel_moon_en, rel_moon_hi, cat_moon = get_mutual_relationship(house_b_from_a_moon)
    moon_sep = calculate_angular_separation(moon_a_lon, moon_b_lon)

    moon_comparison = LagnaMoonComparisonItem(
        reference="Moon",
        chart_a_rashi=moon_a_rashi,
        chart_a_rashi_name=RASHI_NAMES_EN[moon_a_rashi],
        chart_a_deg_dms=moon_a_dms,
        chart_b_rashi=moon_b_rashi,
        chart_b_rashi_name=RASHI_NAMES_EN[moon_b_rashi],
        chart_b_deg_dms=moon_b_dms,
        house_b_from_a=house_b_from_a_moon,
        house_a_from_b=house_a_from_b_moon,
        mutual_relationship=rel_moon_en,
        mutual_relationship_hi=rel_moon_hi,
        classical_category=cat_moon,
        angular_separation_deg=round(moon_sep, 4),
    )

    # 5. Planetary Mutual Placements (Sun .. Ketu)
    planet_placements: List[MutualHousePlacementItem] = []
    category_counts: Dict[str, int] = {
        "Conjunction": 0,
        "Dwidwadashe": 0,
        "Labha-Bhratru": 0,
        "Kendra": 0,
        "Trikona": 0,
        "Shadashtaka": 0,
        "Sama-Saptaka": 0,
    }

    # Helper to unpack graha data
    def unpack_graha(g_dict_or_obj: Any) -> Tuple[int, float, str, float]:
        if isinstance(g_dict_or_obj, dict):
            r = int(g_dict_or_obj["rashi"])
            d = float(g_dict_or_obj.get("degree", 0.0))
            dms = g_dict_or_obj.get("deg_dms", deg_to_dms(d))
            lon = float(g_dict_or_obj.get("sidereal_lon", (r - 1) * 30.0 + d))
            return r, d, dms, lon
        else:
            r = g_dict_or_obj.rashi
            d = g_dict_or_obj.degree
            dms = g_dict_or_obj.deg_dms
            lon = g_dict_or_obj.sidereal_lon
            return r, d, dms, lon

    for p in GRAHAS:
        if p not in grahas_a or p not in grahas_b:
            continue
        r_a, d_a, dms_a, p_lon_a = unpack_graha(grahas_a[p])
        r_b, d_b, dms_b, p_lon_b = unpack_graha(grahas_b[p])

        # Own house in A and B
        h_a_own = ((r_a - lagna_a_rashi) % 12) + 1
        h_b_own = ((r_b - lagna_b_rashi) % 12) + 1

        # B in A's reference
        h_b_lagna_a = ((r_b - lagna_a_rashi) % 12) + 1
        h_b_moon_a = ((r_b - moon_a_rashi) % 12) + 1
        h_b_planet_a = ((r_b - r_a) % 12) + 1

        # A in B's reference
        h_a_lagna_b = ((r_a - lagna_b_rashi) % 12) + 1
        h_a_moon_b = ((r_a - moon_b_rashi) % 12) + 1
        h_a_planet_b = ((r_a - r_b) % 12) + 1

        rel_p_en, rel_p_hi, cat_p = get_mutual_relationship(h_b_planet_a)
        if cat_p in category_counts:
            category_counts[cat_p] += 1

        sep_deg = calculate_angular_separation(p_lon_a, p_lon_b)

        planet_placements.append(
            MutualHousePlacementItem(
                planet=p,
                planet_hi=GRAHA_NAMES_HI.get(p, p),
                chart_a_rashi=r_a,
                chart_a_rashi_name=RASHI_NAMES_EN[r_a],
                chart_a_deg_dms=dms_a,
                chart_a_lon=round(p_lon_a, 4),
                chart_b_rashi=r_b,
                chart_b_rashi_name=RASHI_NAMES_EN[r_b],
                chart_b_deg_dms=dms_b,
                chart_b_lon=round(p_lon_b, 4),
                house_a_own=h_a_own,
                house_b_own=h_b_own,
                house_b_from_a_lagna=h_b_lagna_a,
                house_b_from_a_moon=h_b_moon_a,
                house_b_from_a_planet=h_b_planet_a,
                house_a_from_b_lagna=h_a_lagna_b,
                house_a_from_b_moon=h_a_moon_b,
                house_a_from_b_planet=h_a_planet_b,
                mutual_relationship=rel_p_en,
                mutual_relationship_hi=rel_p_hi,
                classical_category=cat_p,
                angular_separation_deg=round(sep_deg, 4),
            )
        )

    # 6. Inter-Chart Aspects (Graha Drishti according to BPHS Ch. 26 v. 2-5)
    inter_aspects: List[InterChartAspectItem] = []

    def evaluate_inter_aspects(
        src_chart_label: str,
        tgt_chart_label: str,
        src_grahas: Dict[str, Any],
        tgt_grahas: Dict[str, Any],
        tgt_lagna_rashi: int,
        tgt_lagna_lon: float,
        tgt_lagna_dms: str,
    ):
        for p_src, g_src_val in src_grahas.items():
            r_src, d_src, dms_src, lon_src = unpack_graha(g_src_val)
            rules = get_sign_aspects_for_graha(p_src, rahu_ketu_enabled=rahu_ketu_drishti)

            # Check aspect onto target Lagna
            h_dist_lagna = ((tgt_lagna_rashi - r_src) % 12) + 1
            for offset, rule_name in rules:
                if h_dist_lagna == offset:
                    sep = calculate_angular_separation(lon_src, tgt_lagna_lon)
                    deg_name, deg_diff = get_degree_aspect(sep, orb)
                    forward_dist = (tgt_lagna_lon - lon_src) % 360.0
                    nominal_angle = (offset - 1) * 30.0
                    actual_dev = abs((forward_dist - nominal_angle + 180.0) % 360.0 - 180.0)
                    inter_aspects.append(
                        InterChartAspectItem(
                            source_chart=src_chart_label,
                            aspecting_graha=p_src,
                            aspecting_graha_hi=GRAHA_NAMES_HI.get(p_src, p_src),
                            aspecting_rashi=r_src,
                            aspecting_deg_dms=dms_src,
                            target_chart=tgt_chart_label,
                            target_type="lagna",
                            target_name="Lagna",
                            target_name_hi="लग्न",
                            target_rashi=tgt_lagna_rashi,
                            target_deg_dms=tgt_lagna_dms,
                            house_offset=h_dist_lagna,
                            aspect_rule=rule_name,
                            angular_separation_deg=round(sep, 4),
                            degree_aspect=deg_name if deg_name else None,
                            orb_deg=round(deg_diff if deg_name else actual_dev, 4),
                            source_citation="BPHS Ch. 26 v. 2-5",
                        )
                    )
                    break

            # Check aspect onto each graha in target chart
            for p_tgt, g_tgt_val in tgt_grahas.items():
                r_tgt, d_tgt, dms_tgt, lon_tgt = unpack_graha(g_tgt_val)
                h_dist_tgt = ((r_tgt - r_src) % 12) + 1
                for offset, rule_name in rules:
                    if h_dist_tgt == offset:
                        sep = calculate_angular_separation(lon_src, lon_tgt)
                        deg_name, deg_diff = get_degree_aspect(sep, orb)
                        forward_dist = (lon_tgt - lon_src) % 360.0
                        nominal_angle = (offset - 1) * 30.0
                        actual_dev = abs((forward_dist - nominal_angle + 180.0) % 360.0 - 180.0)
                        inter_aspects.append(
                            InterChartAspectItem(
                                source_chart=src_chart_label,
                                aspecting_graha=p_src,
                                aspecting_graha_hi=GRAHA_NAMES_HI.get(p_src, p_src),
                                aspecting_rashi=r_src,
                                aspecting_deg_dms=dms_src,
                                target_chart=tgt_chart_label,
                                target_type="graha",
                                target_name=p_tgt,
                                target_name_hi=GRAHA_NAMES_HI.get(p_tgt, p_tgt),
                                target_rashi=r_tgt,
                                target_deg_dms=dms_tgt,
                                house_offset=h_dist_tgt,
                                aspect_rule=rule_name,
                                angular_separation_deg=round(sep, 4),
                                degree_aspect=deg_name if deg_name else None,
                                orb_deg=round(deg_diff if deg_name else actual_dev, 4),
                                source_citation="BPHS Ch. 26 v. 2-5",
                            )
                        )
                        break

    # Aspects A -> B
    evaluate_inter_aspects("A", "B", grahas_a, grahas_b, lagna_b_rashi, lagna_b_lon, lagna_b_dms)
    # Aspects B -> A
    evaluate_inter_aspects("B", "A", grahas_b, grahas_a, lagna_a_rashi, lagna_a_lon, lagna_a_dms)

    # 7. Dual Wheel Data
    # Dual Wheel from A's perspective (House 1 = Lagna A)
    dual_wheel_from_a: List[DualWheelHouseSlot] = []
    for h in range(1, 13):
        r_h = ((lagna_a_rashi + h - 2) % 12) + 1
        p_in_a = [p for p in GRAHAS if p in grahas_a and unpack_graha(grahas_a[p])[0] == r_h]
        p_in_b = [p for p in GRAHAS if p in grahas_b and unpack_graha(grahas_b[p])[0] == r_h]
        dual_wheel_from_a.append(
            DualWheelHouseSlot(
                house_num=h,
                rashi=r_h,
                rashi_name=RASHI_NAMES_EN[r_h],
                rashi_name_hi=RASHI_NAMES_HI[r_h],
                chart_a_planets=p_in_a,
                chart_b_planets=p_in_b,
            )
        )

    # Dual Wheel from B's perspective (House 1 = Lagna B)
    dual_wheel_from_b: List[DualWheelHouseSlot] = []
    for h in range(1, 13):
        r_h = ((lagna_b_rashi + h - 2) % 12) + 1
        p_in_b = [p for p in GRAHAS if p in grahas_b and unpack_graha(grahas_b[p])[0] == r_h]
        p_in_a = [p for p in GRAHAS if p in grahas_a and unpack_graha(grahas_a[p])[0] == r_h]
        dual_wheel_from_b.append(
            DualWheelHouseSlot(
                house_num=h,
                rashi=r_h,
                rashi_name=RASHI_NAMES_EN[r_h],
                rashi_name_hi=RASHI_NAMES_HI[r_h],
                chart_a_planets=p_in_a,
                chart_b_planets=p_in_b,
            )
        )

    # 8. Chart Facts
    aspects_a_to_b = [asp for asp in inter_aspects if asp.source_chart == "A"]
    aspects_b_to_a = [asp for asp in inter_aspects if asp.source_chart == "B"]
    exact_aspects = [asp for asp in inter_aspects if asp.degree_aspect is not None]

    chart_facts = [
        f"Lagna A ({chart_a_summary.lagna_rashi_name} {chart_a_summary.lagna_deg_dms}) and Lagna B ({chart_b_summary.lagna_rashi_name} {chart_b_summary.lagna_deg_dms}) occupy a {rel_lagna_en} relationship (angular separation: {round(lagna_sep, 2)}°).",
        f"Moon A ({chart_a_summary.moon_rashi_name} {chart_a_summary.moon_deg_dms}) and Moon B ({chart_b_summary.moon_rashi_name} {chart_b_summary.moon_deg_dms}) occupy a {rel_moon_en} relationship (angular separation: {round(moon_sep, 2)}°).",
        f"Mutual planetary relationship categories: {category_counts['Kendra']} Kendra (4/10), {category_counts['Trikona']} Trikona (5/9), {category_counts['Shadashtaka']} Shadashtaka (6/8), {category_counts['Dwidwadashe']} Dwidwadashe (2/12), {category_counts['Sama-Saptaka']} Sama-Saptaka (1/7), {category_counts['Labha-Bhratru']} Labha-Bhratru (3/11), {category_counts['Conjunction']} Conjunction (1/1).",
        f"Inter-chart Parashari aspects: {len(aspects_a_to_b)} full drishtis cast from {chart_a_label} to {chart_b_label}; {len(aspects_b_to_a)} full drishtis cast from {chart_b_label} to {chart_a_label} (BPHS Ch. 26 v. 2–5).",
    ]
    if exact_aspects:
        samples = [
            f"{asp.aspecting_graha.title()} ({asp.source_chart}) {asp.degree_aspect} {asp.target_name.title()} ({asp.target_chart}) [orb {asp.orb_deg:.2f}°]"
            for asp in exact_aspects[:5]
        ]
        chart_facts.append(f"Close degree-based aspects (within {orb}° orb): {'; '.join(samples)}.")
    chart_facts.append(
        "Strictly descriptive geometric and Parashari drishti placements. "
        "Absolutely no compatibility score, quality rating, or predictive claims are made."
    )

    # 9. Bilingual Info Panel
    info_panel = {
        "en": (
            "The Chart Comparison engine computes the geometric, house-level, and Parashari Graha Drishti "
            "relationships between two charts. Following classical principles from Brihat Parashara Hora Shastra "
            "(BPHS Ch. 13 & 26), each body in Chart B is evaluated relative to Chart A's Ascendant, Moon, and natal "
            "planets (and vice versa). All full Parashari aspects (7th aspect for all grahas, plus Mars 4th/8th, "
            "Jupiter 5th/9th, and Saturn 3rd/10th) are calculated with exact ecliptic separations and orbs. "
            "In strict accordance with research principles, all outputs are factual and descriptive; "
            "no composite scoring, auspiciousness verdicts, or marriage predictions are generated."
        ),
        "hi": (
            "कुण्डली तुलना इंजन दो कुण्डलियों के मध्य ज्यामितीय, भाविक तथा शास्त्रीय पराशरी दृष्टि संबंधों का विश्लेषण प्रस्तुत करता है। "
            "बृहत्पाराशर होराशास्त्र (अध्याय १३ एवं २६) के नियमों के अनुसार, दोनों कुण्डलियों के ग्रहों की परस्पर भाव स्थिति "
            "(लग्न, चन्द्र एवं सम्मुख ग्रहों से) तथा पूर्ण दृष्टियां (सप्तम दृष्टि, मंगल की चतुर्थ/अष्टम, गुरु की पंचम/नवम, शनि की तृतीय/दशम) "
            "सूक्ष्म भोगांश अंतर सहित प्रदर्शित की जाती हैं। वस्तुपरक एवं शास्त्रीय नियमों के तहत, यह विश्लेषण केवल तथ्यात्मक है; "
            "इसमें कोई मनमाना अंक (Score), 'शुभ/अशुभ' निर्णय अथवा वैवाहिक भविष्यवाणी शामिल नहीं है।"
        ),
    }

    # 10. Overlay Wheel Vectors (North & South)
    overlay_svg_north = render_compare_overlay_svg(chart_a, chart_b, chart_a_label, chart_b_label, style="north")
    overlay_svg_south = render_compare_overlay_svg(chart_a, chart_b, chart_a_label, chart_b_label, style="south")

    warnings: List[str] = []

    # 11. Parameter Comparison Groups
    groups = build_compare_parameter_groups(
        chart_a=chart_a,
        chart_b=chart_b,
        chart_a_label=chart_a_label,
        chart_b_label=chart_b_label,
        lagna_a_rashi=lagna_a_rashi,
        lagna_b_rashi=lagna_b_rashi,
        grahas_a=grahas_a,
        grahas_b=grahas_b,
        dt_a_utc=dt_a_utc,
        dt_b_utc=dt_b_utc,
        lat_a=lat_a,
        lon_a=lon_a,
        lat_b=lat_b,
        lon_b=lon_b,
        tz_a=tz_a,
        tz_b=tz_b,
        as_of=as_of,
        varsha_year=varsha_year,
        warnings=warnings,
    )

    # 12. Dasha Lineage & Timeline for 4-View Compare
    dasha_comp: Optional[CompareDashaInfo] = None
    try:
        import zoneinfo
        disp_tz_a = zoneinfo.ZoneInfo(tz_a)
        disp_tz_b = zoneinfo.ZoneInfo(tz_b)
    except Exception as exc:
        _record_compare_warning(warnings, "dasha_comparison_timezone", exc)
        disp_tz_a = timezone.utc
        disp_tz_b = timezone.utc

    if dt_a_utc and dt_b_utc:
        try:
            b_dt_a = dt_a_utc if dt_a_utc.tzinfo else dt_a_utc.replace(tzinfo=timezone.utc)
            b_dt_b = dt_b_utc if dt_b_utc.tzinfo else dt_b_utc.replace(tzinfo=timezone.utc)

            if as_of:
                from dateutil import parser as dt_parser
                eval_dt = dt_parser.parse(as_of)
                if eval_dt.tzinfo is None:
                    eval_dt = eval_dt.replace(tzinfo=timezone.utc)
            else:
                eval_dt = datetime.now(timezone.utc)

            is_before_a = (eval_dt < b_dt_a)
            is_before_b = (eval_dt < b_dt_b)

            if is_before_a:
                lineage_a = "Evaluation date is before birth date"
                levels_a = []
                next_mds_a = []
            else:
                target_a = eval_dt
                r_a = get_running_dasha_6_levels(b_dt_a, moon_a_lon, target_a)
                levels_a = []
                for lvl in r_a.levels[:4]:
                    sl = lvl.start_utc.astimezone(disp_tz_a)
                    el = lvl.end_utc.astimezone(disp_tz_a)
                    levels_a.append(CompareDashaLevel(
                        level=lvl.level_name,
                        lord=lvl.lord.capitalize(),
                        lord_hi=GRAHA_NAMES_HI.get(lvl.lord.lower(), lvl.lord),
                        start_utc=lvl.start_utc.isoformat(),
                        end_utc=lvl.end_utc.isoformat(),
                        start_local=format_utc_offset_hhmm(sl, "%Y-%m-%d %H:%M:%S"),
                        end_local=format_utc_offset_hhmm(el, "%Y-%m-%d %H:%M:%S"),
                        offset=format_utc_offset_hhmm(sl),
                    ))

                tree_a = build_vimshottari_dasha_tree(b_dt_a, moon_a_lon, include_pratyantardasha=False)
                curr_idx_a = -1
                for i, m in enumerate(tree_a):
                    if m.start_utc <= target_a <= m.end_utc:
                        curr_idx_a = i
                        break
                next_mds_a = []
                if curr_idx_a >= 0:
                    for m in tree_a[curr_idx_a + 1: curr_idx_a + 3]:
                        sl = m.start_utc.astimezone(disp_tz_a)
                        el = m.end_utc.astimezone(disp_tz_a)
                        next_mds_a.append(CompareNextMD(
                            lord=m.lord.capitalize(),
                            lord_hi=GRAHA_NAMES_HI.get(m.lord.lower(), m.lord),
                            start_utc=m.start_utc.isoformat(),
                            end_utc=m.end_utc.isoformat(),
                            start_local=format_utc_offset_hhmm(sl, "%Y-%m-%d"),
                            end_local=format_utc_offset_hhmm(el, "%Y-%m-%d"),
                            offset=format_utc_offset_hhmm(sl),
                        ))
                lineage_a = " > ".join([lvl.lord.capitalize() for lvl in r_a.levels[:4]])

            if is_before_b:
                lineage_b = "Evaluation date is before birth date"
                levels_b = []
                next_mds_b = []
            else:
                target_b = eval_dt
                r_b = get_running_dasha_6_levels(b_dt_b, moon_b_lon, target_b)
                levels_b = []
                for lvl in r_b.levels[:4]:
                    sl = lvl.start_utc.astimezone(disp_tz_b)
                    el = lvl.end_utc.astimezone(disp_tz_b)
                    levels_b.append(CompareDashaLevel(
                        level=lvl.level_name,
                        lord=lvl.lord.capitalize(),
                        lord_hi=GRAHA_NAMES_HI.get(lvl.lord.lower(), lvl.lord),
                        start_utc=lvl.start_utc.isoformat(),
                        end_utc=lvl.end_utc.isoformat(),
                        start_local=format_utc_offset_hhmm(sl, "%Y-%m-%d %H:%M:%S"),
                        end_local=format_utc_offset_hhmm(el, "%Y-%m-%d %H:%M:%S"),
                        offset=format_utc_offset_hhmm(sl),
                    ))

                tree_b = build_vimshottari_dasha_tree(b_dt_b, moon_b_lon, include_pratyantardasha=False)
                curr_idx_b = -1
                for i, m in enumerate(tree_b):
                    if m.start_utc <= target_b <= m.end_utc:
                        curr_idx_b = i
                        break
                next_mds_b = []
                if curr_idx_b >= 0:
                    for m in tree_b[curr_idx_b + 1: curr_idx_b + 3]:
                        sl = m.start_utc.astimezone(disp_tz_b)
                        el = m.end_utc.astimezone(disp_tz_b)
                        next_mds_b.append(CompareNextMD(
                            lord=m.lord.capitalize(),
                            lord_hi=GRAHA_NAMES_HI.get(m.lord.lower(), m.lord),
                            start_utc=m.start_utc.isoformat(),
                            end_utc=m.end_utc.isoformat(),
                            start_local=format_utc_offset_hhmm(sl, "%Y-%m-%d"),
                            end_local=format_utc_offset_hhmm(el, "%Y-%m-%d"),
                            offset=format_utc_offset_hhmm(sl),
                        ))
                lineage_b = " > ".join([lvl.lord.capitalize() for lvl in r_b.levels[:4]])

            as_of_dt_a = eval_dt.astimezone(disp_tz_a)
            as_of_dt_b = eval_dt.astimezone(disp_tz_b)
            as_of_loc_a = format_utc_offset_hhmm(as_of_dt_a, "%Y-%m-%d %H:%M:%S")
            as_of_loc_b = format_utc_offset_hhmm(as_of_dt_b, "%Y-%m-%d %H:%M:%S")

            dasha_comp = CompareDashaInfo(
                as_of_utc=eval_dt.isoformat(),
                chart_a=ChartDashaInfo(
                    as_of_local=as_of_loc_a,
                    offset=format_utc_offset_hhmm(as_of_dt_a),
                    lineage_str=lineage_a,
                    levels=levels_a,
                    next_mds=next_mds_a,
                ),
                chart_b=ChartDashaInfo(
                    as_of_local=as_of_loc_b,
                    offset=format_utc_offset_hhmm(as_of_dt_b),
                    lineage_str=lineage_b,
                    levels=levels_b,
                    next_mds=next_mds_b,
                ),
            )
        except Exception as exc:
            _record_compare_warning(warnings, "dasha_comparison", exc)

    # 13. Ashtakavarga Comparison (SAV & BAV in each chart's own Lagna frame + Differences)
    av_comp: Optional[CompareAshtakavargaInfo] = None
    try:
        def _get_rashi_num(g: Any) -> int:
            if isinstance(g, dict):
                return int(g.get("rashi", 1))
            return int(getattr(g, "rashi", 1))

        gr_rashis_a = {p: _get_rashi_num(grahas_a[p]) for p in GRAHAS if p in grahas_a}
        gr_rashis_b = {p: _get_rashi_num(grahas_b[p]) for p in GRAHAS if p in grahas_b}

        if len(gr_rashis_a) >= 7 and len(gr_rashis_b) >= 7:
            av_state_a = compute_ashtakavarga(lagna_a_rashi, gr_rashis_a)
            av_state_b = compute_ashtakavarga(lagna_b_rashi, gr_rashis_b)

            items_dict = {}
            selector_keys = [
                ("sav", "Sarvashtakavarga (SAV)", "सर्वाष्टकवर्ग (SAV)"),
                ("sun", "Sun BAV", "सूर्य भिन्नाष्टकवर्ग"),
                ("moon", "Moon BAV", "चन्द्र भिन्नाष्टकवर्ग"),
                ("mars", "Mars BAV", "मंगल भिन्नाष्टकवर्ग"),
                ("mercury", "Mercury BAV", "बुध भिन्नाष्टकवर्ग"),
                ("jupiter", "Jupiter BAV", "गुरु भिन्नाष्टकवर्ग"),
                ("venus", "Venus BAV", "शुक्र भिन्नाष्टकवर्ग"),
                ("saturn", "Saturn BAV", "शनि भिन्नाष्टकवर्ग"),
                ("lagna", "Lagna BAV", "लग्न भिन्नाष्टकवर्ग"),
            ]
            for key, lbl_en, lbl_hi in selector_keys:
                if key == "sav":
                    b_sign_a = av_state_a.sav
                    b_sign_b = av_state_b.sav
                    tot_a = av_state_a.total_sav_bindus
                    tot_b = av_state_b.total_sav_bindus
                else:
                    p_res_a = av_state_a.planets[key]
                    p_res_b = av_state_b.planets[key]
                    b_sign_a = p_res_a.bav
                    b_sign_b = p_res_b.bav
                    tot_a = p_res_a.total_bindus
                    tot_b = p_res_b.total_bindus

                b_house_a = [b_sign_a[(lagna_a_rashi - 1 + (h - 1)) % 12] for h in range(1, 13)]
                b_house_b = [b_sign_b[(lagna_b_rashi - 1 + (h - 1)) % 12] for h in range(1, 13)]

                h_rows = []
                for h in range(1, 13):
                    s_a = ((lagna_a_rashi - 1 + (h - 1)) % 12) + 1
                    s_b = ((lagna_b_rashi - 1 + (h - 1)) % 12) + 1
                    val_a = b_house_a[h - 1]
                    val_b = b_house_b[h - 1]
                    d_val = val_b - val_a
                    d_str = f"+{d_val}" if d_val > 0 else str(d_val)
                    h_rows.append(CompareAVHouseRow(
                        house=h,
                        sign_a=s_a,
                        sign_a_name=RASHIS[s_a - 1].capitalize(),
                        bindus_a=val_a,
                        sign_b=s_b,
                        sign_b_name=RASHIS[s_b - 1].capitalize(),
                        bindus_b=val_b,
                        diff=d_val,
                        diff_str=d_str,
                    ))

                t_diff = tot_b - tot_a
                t_diff_str = f"+{t_diff}" if t_diff > 0 else str(t_diff)

                items_dict[key] = CompareAVItem(
                    item=key,
                    item_label=lbl_en,
                    item_label_hi=lbl_hi,
                    chart_a_bindus_by_sign=b_sign_a,
                    chart_a_bindus_by_house=b_house_a,
                    chart_a_total=tot_a,
                    chart_b_bindus_by_sign=b_sign_b,
                    chart_b_bindus_by_house=b_house_b,
                    chart_b_total=tot_b,
                    house_rows=h_rows,
                    total_diff=t_diff,
                    total_diff_str=t_diff_str,
                )

            av_comp = CompareAshtakavargaInfo(
                chart_a_lagna_rashi=lagna_a_rashi,
                chart_b_lagna_rashi=lagna_b_rashi,
                items=items_dict,
            )
    except Exception as exc:
        _record_compare_warning(warnings, "ashtakavarga_comparison", exc)

    # 14. Strength Comparison (Shadbala & Bhava Bala Side by Side)
    strength_comp: Optional[CompareStrengthInfo] = None
    try:
        if hasattr(chart_a, "grahas") and hasattr(chart_b, "grahas") and dt_a_utc and dt_b_utc:
            sb_a = calculate_shadbala(chart_a, dt_utc=dt_a_utc, lat=geo_lat_a, lon=geo_lon_a)
            sb_b = calculate_shadbala(chart_b, dt_utc=dt_b_utc, lat=geo_lat_b, lon=geo_lon_b)

            planet_strengths = []
            classical_planets = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]
            for p in classical_planets:
                p_a = sb_a.planets[p]
                p_b = sb_b.planets[p]
                planet_strengths.append(ComparePlanetStrength(
                    planet=p,
                    planet_label=p.capitalize(),
                    planet_label_hi=GRAHA_NAMES_HI.get(p, p),
                    val_a_rupas=round(p_a.shadbala_rupas, 2),
                    val_a_virupas=round(p_a.total_shadbala, 2),
                    val_a_req_rupas=round(p_a.minimum_requirement, 2),
                    val_a_ratio=round(p_a.ratio, 2),
                    val_a_pct=p_a.strength_pct,
                    val_a_rank=p_a.relative_rank,
                    val_b_rupas=round(p_b.shadbala_rupas, 2),
                    val_b_virupas=round(p_b.total_shadbala, 2),
                    val_b_req_rupas=round(p_b.minimum_requirement, 2),
                    val_b_ratio=round(p_b.ratio, 2),
                    val_b_pct=p_b.strength_pct,
                    val_b_rank=p_b.relative_rank,
                    diff_rupas=round(p_b.shadbala_rupas - p_a.shadbala_rupas, 2),
                    diff_virupas=round(p_b.total_shadbala - p_a.total_shadbala, 2),
                ))

            BHAVA_NAMES = [
                "Tanu (1)", "Dhana (2)", "Sahaja (3)", "Sukha (4)",
                "Putra (5)", "Ari (6)", "Yuvati (7)", "Randhra (8)",
                "Dharma (9)", "Karma (10)", "Labha (11)", "Vyaya (12)"
            ]
            BHAVA_NAMES_HI = [
                "तनु भाव (१)", "धन भाव (२)", "सहज भाव (३)", "सुख भाव (४)",
                "पुत्र भाव (५)", "अरि भाव (६)", "युवति भाव (७)", "रन्ध्र भाव (८)",
                "धर्म भाव (९)", "कर्म भाव (१०)", "लाभ भाव (११)", "व्यय भाव (१२)"
            ]

            bhava_strengths = []
            for h in range(1, 13):
                bh_a = sb_a.bhavas[h - 1]
                bh_b = sb_b.bhavas[h - 1]
                bhava_strengths.append(CompareBhavaStrength(
                    house=h,
                    house_label=f"House {h} ({BHAVA_NAMES[h - 1]})",
                    house_label_hi=f"भाव {h} ({BHAVA_NAMES_HI[h - 1]})",
                    ruler_a=bh_a.ruler.capitalize(),
                    val_a_rupas=round(bh_a.bhava_rupas, 2),
                    val_a_virupas=round(bh_a.total_bhava_bala, 2),
                    val_a_rank=bh_a.relative_rank,
                    ruler_b=bh_b.ruler.capitalize(),
                    val_b_rupas=round(bh_b.bhava_rupas, 2),
                    val_b_virupas=round(bh_b.total_bhava_bala, 2),
                    val_b_rank=bh_b.relative_rank,
                    diff_rupas=round(bh_b.bhava_rupas - bh_a.bhava_rupas, 2),
                    diff_virupas=round(bh_b.total_bhava_bala - bh_a.total_bhava_bala, 2),
                ))

            strength_comp = CompareStrengthInfo(
                planets=planet_strengths,
                bhavas=bhava_strengths,
                disclaimer="BPHS Ch. 27–30 Shadbala & Bhava Bala calculations",
            )
    except Exception as exc:
        _record_compare_warning(warnings, "strength_comparison", exc)

    return ChartCompareResult(
        chart_a_summary=chart_a_summary,
        chart_b_summary=chart_b_summary,
        lagna_comparison=lagna_comparison,
        moon_comparison=moon_comparison,
        planet_mutual_placements=planet_placements,
        inter_chart_aspects=inter_aspects,
        dual_wheel_from_a=dual_wheel_from_a,
        dual_wheel_from_b=dual_wheel_from_b,
        chart_facts=chart_facts,
        info_panel=info_panel,
        groups=groups,
        overlay_wheel_svg_north=overlay_svg_north,
        overlay_wheel_svg_south=overlay_svg_south,
        dasha_comparison=dasha_comp,
        ashtakavarga_comparison=av_comp,
        strength_comparison=strength_comp,
        chart_a_state=chart_a,
        chart_b_state=chart_b,
        warnings=warnings,
    )

