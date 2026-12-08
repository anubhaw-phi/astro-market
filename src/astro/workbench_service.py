"""Single-Glance Prediction Workbench Quantification & Falit Crux Service.

Builds the unified workbench payload combining:
1. Two-Layer House Quantification (Layer A: Natal Promise 0-100%, Layer B: Active Timing 0-100%)
   with transparent sub-score & point breakdowns across all 12 houses + Overview.
2. Deduplicated BPHS Favorable Fruits & Risk/Loss Warnings per house focus.
3. Master 9-Graha + Lagna Falit Crux rows (dignity badges, Panchadha Maitri,
   Baladi & Jagradadi Avasthas, full Nakshatra Lord condition, Shadbala/Ishta-Kashta,
   Natal BAV, and D2-D60 Varga dignity rollup).
4. 12-Bhava Crux rows (Bhava Bala rank & Rel.%, SAV bindus, Double Transit Ju+Sa,
   incoming Graha & Rashi Drishti, Arudha Padas AL/UL/A2-A11 & Special Lagnas HL/GL/SL).
5. Active Timing & Varshaphal Strip + chart payloads (D1, Chalit shifts, Shodashavarga D2-D60, Transits).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set, Tuple

from src.astro.arudhas import compute_arudhas
from src.astro.ashtakavarga import compute_ashtakavarga
from src.astro.bhava_chalit import compute_bhava_chalit
from src.astro.bphs_reference import (
    _get_rashi_drishti_sources,
    evaluate_active_dasha_insights,
    load_bhavas_bphs,
    load_grahas_bphs,
)
from src.astro.constants import (
    NAKSHATRAS,
    RASHIS,
    RASHI_LORDS,
    get_nakshatra_lord,
)
from src.astro.dignity import calculate_planet_dignity
from src.i18n.backend_hi import localize_term
from src.astro.drishti import get_sign_aspects_for_graha
from src.astro.karakas import compute_charakarakas
from src.astro.panchanga_s5 import WEEKDAY_LORDS, calculate_comprehensive_panchanga
from src.astro.shadbala import calculate_shadbala, _has_neecha_bhanga
from src.astro.special_lagnas import compute_special_lagnas
from src.astro.time_utils import datetime_to_jd, format_dms
from src.astro.transits import compute_transit_state
from src.astro.types import AstroState
from src.astro.vargas import build_shodashavarga_state
from src.astro.varshaphal import calculate_varshaphal
from src.astro.chakra.sarvatobhadra import compute_sarvatobhadra_state


PLANET_ORDER_9 = [
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"
]
NATURAL_BENEFICS = {"jupiter", "venus", "moon", "mercury"}
NATURAL_MALEFICS = {"sun", "mars", "saturn", "rahu", "ketu"}

# Primary domain Varga for each house (mapped to keys produced by build_shodashavarga_state)
HOUSE_DOMAIN_VARGA: Dict[int, str] = {
    1: "D1",
    2: "D2",
    3: "D3",
    4: "D4",
    5: "D7",
    6: "D30",
    7: "D9",
    8: "D60",
    9: "D20",
    10: "D10",
    11: "D2",
    12: "D20",
}

HOUSE_LIFE_AREA_LABELS: Dict[int, Dict[str, str]] = {
    1: {"short": "H1 Self/Health", "hi": "भाव १ · तनु/स्वास्थ्य", "varga": "D1/D9"},
    2: {"short": "H2 Liquid Wealth", "hi": "भाव २ · धन/वाक्", "varga": "D2"},
    3: {"short": "H3 Skills/Effort", "hi": "भाव ३ · पराक्रम/सहज", "varga": "D3"},
    4: {"short": "H4 Home/Assets", "hi": "भाव ४ · सुख/वाहन", "varga": "D4"},
    5: {"short": "H5 Intellect/Speculation", "hi": "भाव ५ · बुद्धि/संतान", "varga": "D7"},
    6: {"short": "H6 Debt/Service", "hi": "भाव ६ · रोग/ऋण/सेवा", "varga": "D30"},
    7: {"short": "H7 Marriage/Partners", "hi": "भाव ७ · विवाह/साझेदारी", "varga": "D9"},
    8: {"short": "H8 Sudden Events", "hi": "भाव ८ · रंध्र/गूढ़", "varga": "D60"},
    9: {"short": "H9 Luck/Dharma", "hi": "भाव ९ · भाग्य/धर्म", "varga": "D20"},
    10: {"short": "H10 Career", "hi": "भाव १० · कर्म/व्यवसाय", "varga": "D10"},
    11: {"short": "H11 Gains", "hi": "भाव ११ · लाभ/आय", "varga": "D2"},
    12: {"short": "H12 Expenses/Foreign", "hi": "भाव १२ · व्यय/विदेश", "varga": "D20"},
}

STHIRA_KARAKAS_BY_HOUSE: Dict[int, List[str]] = {
    1: ["sun"],
    2: ["jupiter"],
    3: ["mars"],
    4: ["moon", "venus"],
    5: ["jupiter"],
    6: ["mars", "saturn"],
    7: ["venus"],
    8: ["saturn"],
    9: ["jupiter", "sun"],
    10: ["mercury", "sun", "saturn"],
    11: ["jupiter"],
    12: ["saturn", "ketu"],
}

DIGNITY_SCORE_MAP: Dict[str, float] = {
    "exalted": 98.0,
    "moolatrikona": 90.0,
    "own_sign": 85.0,
    "own": 85.0,
    "adhi_mitra": 76.0,
    "great_friend": 76.0,
    "mitra": 68.0,
    "friend": 68.0,
    "sama": 54.0,
    "neutral": 54.0,
    "shatru": 38.0,
    "enemy": 38.0,
    "adhi_shatru": 28.0,
    "bitter_enemy": 28.0,
    "debilitated": 22.0,
}

PANCHADHA_LABELS: Dict[str, str] = {
    "adhi_mitra": "Adhi-Mitra",
    "great_friend": "Adhi-Mitra",
    "mitra": "Mitra",
    "friend": "Mitra",
    "sama": "Sama",
    "neutral": "Sama",
    "shatru": "Shatru",
    "enemy": "Shatru",
    "adhi_shatru": "Adhi-Shatru",
    "bitter_enemy": "Adhi-Shatru",
}

VARGAS_ROLLUP_ORDER = [
    "D2", "D3", "D4", "D7", "D9", "D10", "D12", "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60"
]


def _clamp(val: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, float(val)))


def _house_dist(from_rashi: int, to_rashi: int) -> int:
    return ((to_rashi - from_rashi) % 12) + 1


def _bhavat_bhavam_house(house: int) -> int:
    # BPHS Bhavat Bhavam: H-th from H = (H + H - 1) mod 12
    return ((house + house - 2) % 12) + 1


def _compute_baladi_avastha(rashi: int, degree_in_rashi: float) -> Tuple[str, str, float]:
    """BPHS Ch. 45 Baladi Avastha based on 6-degree slices and odd/even sign parity."""
    deg = degree_in_rashi % 30.0
    slice_idx = min(4, int(deg // 6.0))
    odd_sign = (rashi % 2) == 1
    if odd_sign:
        seq = [
            ("Bala", "Infant (25%)", 25.0),
            ("Kumara", "Adolescent (50%)", 50.0),
            ("Yuva", "Youthful (100%)", 100.0),
            ("Vriddha", "Aged (12.5%)", 12.5),
            ("Mrita", "Dormant (0%)", 0.0),
        ]
    else:
        seq = [
            ("Mrita", "Dormant (0%)", 0.0),
            ("Vriddha", "Aged (12.5%)", 12.5),
            ("Yuva", "Youthful (100%)", 100.0),
            ("Kumara", "Adolescent (50%)", 50.0),
            ("Bala", "Infant (25%)", 25.0),
        ]
    return seq[slice_idx]


def _compute_jagradadi_avastha(dignity_key: str) -> str:
    """BPHS Ch. 45 Jagradadi Avastha: Exalted/Own -> Jagrata, Friend/Neutral -> Swapna, Enemy/Debil -> Sushupta."""
    dk = (dignity_key or "sama").lower()
    if dk in ("exalted", "moolatrikona", "own_sign", "own"):
        return "Jagrata"
    if dk in ("adhi_mitra", "great_friend", "mitra", "friend", "sama", "neutral"):
        return "Swapna"
    return "Sushupta"


def _dignity_short_tag(dignity_key: str) -> str:
    dk = (dignity_key or "sama").lower()
    mapping = {
        "exalted": "Ex",
        "moolatrikona": "MT",
        "own_sign": "Own",
        "own": "Own",
        "adhi_mitra": "AdM",
        "great_friend": "AdM",
        "mitra": "Fr",
        "friend": "Fr",
        "sama": "Neu",
        "neutral": "Neu",
        "shatru": "En",
        "enemy": "En",
        "adhi_shatru": "AdE",
        "bitter_enemy": "AdE",
        "debilitated": "Deb",
    }
    return mapping.get(dk, dk[:3].title())


def _house_sign_and_lord(asc_rashi: int, house: int) -> Tuple[int, str]:
    rashi = ((asc_rashi - 1 + (house - 1)) % 12) + 1
    return rashi, RASHI_LORDS[rashi]


def _is_planet_connected_to_house(
    planet: str,
    target_house: int,
    target_sign: int,
    bhavesha: str,
    graha_rashis: Dict[str, int],
    graha_houses: Dict[str, int],
    owned_by_planet: Dict[str, List[int]],
    incoming_drishti_by_house: Dict[int, Set[str]],
) -> Tuple[bool, List[str]]:
    """Checks whether a planet connects to target house/lord via occupancy, lordship, aspect, or Bhavesha link."""
    reasons: List[str] = []
    if graha_houses.get(planet) == target_house:
        reasons.append(f"occupies H{target_house}")
    if target_house in owned_by_planet.get(planet, []):
        reasons.append(f"owns H{target_house}")
    if planet in incoming_drishti_by_house.get(target_house, set()):
        reasons.append(f"aspects H{target_house}")
    if planet == bhavesha:
        reasons.append(f"is H{target_house} lord")
    elif bhavesha in graha_rashis and planet in graha_rashis:
        if graha_rashis[planet] == graha_rashis[bhavesha]:
            reasons.append(f"conjunct H{target_house} lord {bhavesha.title()}")
        else:
            dist_to_lord = _house_dist(graha_rashis[planet], graha_rashis[bhavesha])
            if any(off == dist_to_lord for off, _ in get_sign_aspects_for_graha(planet, True)):
                reasons.append(f"aspects H{target_house} lord {bhavesha.title()}")
    # Rashi connection as fallback check
    if not reasons and graha_rashis.get(planet) == target_sign:
        reasons.append(f"in {RASHIS[target_sign - 1]}")
    return (len(reasons) > 0), reasons


def build_prediction_workbench(
    chart_state: AstroState,
    dt_utc: datetime,
    lat: float,
    lon: float,
    target_dt_utc: Optional[datetime] = None,
    active_tz: str = "Asia/Kolkata",
    ayanamsa_id: str = "lahiri_chitra_paksha",
    node_calc: str = "mean_node",
    engine: Optional[Any] = None,
    transit_lat: Optional[float] = None,
    transit_lon: Optional[float] = None,
    transit_tz: Optional[str] = None,
    lang: str = "en",
) -> Dict[str, Any]:
    """Computes the complete Single-Glance Prediction Workbench payload."""
    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)
    t_dt = target_dt_utc or datetime.now(timezone.utc)
    if t_dt.tzinfo is None:
        t_dt = t_dt.replace(tzinfo=timezone.utc)
    t_lat = transit_lat if transit_lat is not None else lat
    t_lon = transit_lon if transit_lon is not None else lon
    t_tz = transit_tz or active_tz

    asc_rashi = chart_state.ascendant_rashi
    grahas = chart_state.grahas
    graha_rashis = {p: g.rashi for p, g in grahas.items()}
    graha_houses = {p: g.house for p, g in grahas.items()}
    graha_lons = {p: g.sidereal_lon for p, g in grahas.items()}

    # House ownership lookup
    owned_by_planet: Dict[str, List[int]] = {p: [] for p in PLANET_ORDER_9}
    for h in range(1, 13):
        _, lord = _house_sign_and_lord(asc_rashi, h)
        owned_by_planet.setdefault(lord, []).append(h)

    # 1. Core Strength, Ashtakavarga, Chalit, Shodashavarga, Arudhas, Special Lagnas, Karakas
    shadbala = calculate_shadbala(
        chart_state=chart_state,
        dt_utc=dt_utc,
        lat=lat,
        lon=lon,
        ayanamsa_id=ayanamsa_id,
        lang=lang,
    )
    ashtakavarga = compute_ashtakavarga(
        ascendant_rashi=asc_rashi,
        graha_rashis=graha_rashis,
    )
    bhava_chalit = compute_bhava_chalit(
        jd_ut=datetime_to_jd(dt_utc),
        lat=lat,
        lon=lon,
        ayanamsa_val=chart_state.ayanamsa_value,
        graha_longitudes=graha_lons,
        graha_whole_sign_houses=graha_houses,
    )
    chalit_house_by_planet: Dict[str, int] = {
        sp.planet.lower(): sp.chalit_house for sp in bhava_chalit.shifted_planets
    }
    varga_state = build_shodashavarga_state(
        ascendant_sidereal=chart_state.ascendant_sidereal,
        graha_longitudes=graha_lons,
    )
    arudhas_res = compute_arudhas(ascendant_rashi=asc_rashi, graha_rashis=graha_rashis)
    special_lagnas_res = compute_special_lagnas(
        dt_utc=dt_utc,
        lat=lat,
        lon=lon,
        asc_sidereal=chart_state.ascendant_sidereal,
        moon_sidereal=grahas["moon"].sidereal_lon,
        sun_sidereal=grahas["sun"].sidereal_lon,
        ayanamsa_val=chart_state.ayanamsa_value,
    )
    karakas_res = compute_charakarakas(
        planet_degrees={
            p: (g.degree, g.deg_dms)
            for p, g in grahas.items()
            if p in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu")
        },
        karaka_scheme="7_karakas",
    )
    karaka_by_planet = {a.planet: a.symbol for a in karakas_res.assignments}

    # 2. Live Transits, Sarvatobhadra & Varshaphal for target_dt
    transit_state = compute_transit_state(
        transit_dt_utc=t_dt,
        natal_lagna_rashi=asc_rashi,
        natal_moon_rashi=grahas["moon"].rashi,
        natal_ashtakavarga=ashtakavarga,
        lat=t_lat,
        lon=t_lon,
        node_calc=node_calc,
    )
    raw_ss = transit_state.current_sade_sati_status
    sade_sati_label = (
        raw_ss.phase_name_en if hasattr(raw_ss, "phase_name_en") else (str(raw_ss) if raw_ss else "None")
    )
    varshaphal_report = calculate_varshaphal(
        natal_dt_utc=dt_utc,
        target_year=t_dt.year,
        lat=lat,
        lon=lon,
        active_tz=active_tz,
        engine=engine,
    )
    natal_pos_for_sbc = {p: g.sidereal_lon for p, g in grahas.items()}
    sbc_state = compute_sarvatobhadra_state(
        dt_utc=t_dt,
        natal_positions=natal_pos_for_sbc,
        ayanamsa_id=ayanamsa_id,
    )

    # 3. Multi-System Dasha Insights (Vimshottari, Yogini, Chara L3)
    chart_payload_for_dasha = {
        "state": chart_state.model_dump(),
        "shadbala": shadbala.model_dump(),
        "ashtakavarga": ashtakavarga.model_dump(),
        "bhava_chalit": bhava_chalit.model_dump(),
    }
    bhavas_json = load_bhavas_bphs()
    grahas_json = load_grahas_bphs()

    vim_insights = evaluate_active_dasha_insights(
        chart_data=chart_payload_for_dasha,
        bhavas_json=bhavas_json,
        grahas_json=grahas_json,
        system="vimshottari",
        max_level=3,
        target_dt_utc=t_dt,
        lang=lang,
    )
    yog_insights = evaluate_active_dasha_insights(
        chart_data=chart_payload_for_dasha,
        bhavas_json=bhavas_json,
        grahas_json=grahas_json,
        system="yogini",
        max_level=3,
        target_dt_utc=t_dt,
        lang=lang,
    )
    cha_insights = evaluate_active_dasha_insights(
        chart_data=chart_payload_for_dasha,
        bhavas_json=bhavas_json,
        grahas_json=grahas_json,
        system="chara",
        max_level=3,
        target_dt_utc=t_dt,
        lang=lang,
    )

    # 4. Precompute planet strength, dignity, Ishta/Kashta, BAV, and incoming house aspects
    shadbala_by_planet = shadbala.planets
    nodal_by_planet = shadbala.nodal_strengths
    planet_dignities: Dict[str, Any] = {}
    for p in PLANET_ORDER_9:
        g = grahas[p]
        planet_dignities[p] = calculate_planet_dignity(
            planet=p,
            rashi=g.rashi,
            degree=g.degree,
            graha_rashis=graha_rashis,
        )

    def _get_planet_strength_pct(p: str) -> float:
        if p in shadbala_by_planet:
            return float(shadbala_by_planet[p].strength_pct)
        if p in nodal_by_planet:
            return float(nodal_by_planet[p].composite_pct)
        return 50.0

    def _get_planet_ishta_kashta(p: str) -> Tuple[Optional[float], Optional[float]]:
        if p in shadbala_by_planet:
            sb = shadbala_by_planet[p]
            return float(sb.ishta_phala), float(sb.kashta_phala)
        # Chaya Grahas (Rahu/Ketu) do not have BPHS Ch. 28 Virupa Ishta/Kashta
        return None, None

    def _get_planet_natal_bav(p: str) -> Optional[int]:
        if p in ashtakavarga.planets:
            r_idx = grahas[p].rashi - 1
            return int(ashtakavarga.planets[p].bav[r_idx])
        return None

    # Precompute Graha Drishti incoming to each house
    incoming_graha_drishti: Dict[int, List[Dict[str, str]]] = {h: [] for h in range(1, 13)}
    incoming_graha_set: Dict[int, Set[str]] = {h: set() for h in range(1, 13)}
    for p in PLANET_ORDER_9:
        p_house = grahas[p].house
        for off, aspect_name in get_sign_aspects_for_graha(p, True):
            target_h = ((p_house - 1 + (off - 1)) % 12) + 1
            incoming_graha_drishti[target_h].append({
                "planet": p,
                "aspect": aspect_name,
                "is_benefic": p in NATURAL_BENEFICS,
            })
            incoming_graha_set[target_h].add(p)

    # Double Transit map from transit_state
    double_transit_by_house: Dict[int, Dict[str, Any]] = {
        dt.house_from_lagna: {
            "active": True,
            "jupiter_aspect": dt.jupiter_aspect_type,
            "saturn_aspect": dt.saturn_aspect_type,
        }
        for dt in transit_state.double_transits
    }

    # Bhava Bala map
    bhava_by_house = {b.bhava: b for b in shadbala.bhavas}
    max_bhava_bala = max((b.total_bhava_bala for b in shadbala.bhavas), default=1.0) or 1.0

    # Arudha & Special Lagna map by House (whole sign from Lagna)
    arudhas_by_house: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
    for _, item in arudhas_res.arudhas.items():
        arudhas_by_house[item.house_from_lagna].append(item.symbol)

    special_by_house: Dict[int, List[str]] = {h: [] for h in range(1, 13)}
    for _, sl_item in special_lagnas_res.items.items():
        sl_h = _house_dist(asc_rashi, sl_item.rashi)
        special_by_house[sl_h].append(sl_item.symbol)

    # Active Sarvatobhadra Vedha summary on natal Nakshatras
    sbc_special = sbc_state.get("special_nakshatras") or {}
    janma_afflicted = bool((sbc_special.get("janma") or {}).get("is_afflicted", False))
    karma_afflicted = bool((sbc_special.get("karma") or {}).get("is_afflicted", False))
    sbc_vedha_by_nak_id: Dict[int, Dict[str, int]] = {}
    for ray in sbc_state.get("active_vedha_rays") or []:
        tcell = ray.get("target_cell") or {}
        key = str(tcell.get("key") or "")
        if key.startswith("nak_"):
            try:
                nid = int(key.split("_")[1])
            except Exception:
                continue
            bucket = sbc_vedha_by_nak_id.setdefault(nid, {"malefic": 0, "benefic": 0})
            if ray.get("is_malefic"):
                bucket["malefic"] += 1
            else:
                bucket["benefic"] += 1

    # 5. Master 9-Graha + Lagna Falit Crux Table Rows
    graha_crux_rows: List[Dict[str, Any]] = []

    # Row 0: Lagna (Ascendant)
    asc_deg = chart_state.ascendant_degree
    asc_nak_idx = int((chart_state.ascendant_sidereal % 360.0) // (360.0 / 27.0))
    asc_nak_name = NAKSHATRAS[asc_nak_idx]
    asc_nak_pada = int(((chart_state.ascendant_sidereal % (360.0 / 27.0)) // (360.0 / 108.0))) + 1
    asc_nak_lord = get_nakshatra_lord(asc_nak_idx + 1).lower()
    asc_nak_lord_g = grahas[asc_nak_lord]
    asc_nak_lord_dig = planet_dignities[asc_nak_lord]
    asc_nak_lord_str = _get_planet_strength_pct(asc_nak_lord)
    asc_nak_lord_ish, asc_nak_lord_kas = _get_planet_ishta_kashta(asc_nak_lord)
    asc_vargas_summary: Dict[str, str] = {}
    for v_key in VARGAS_ROLLUP_ORDER:
        vc = varga_state.charts.get(v_key)
        if vc:
            asc_vargas_summary[v_key] = f"{RASHIS[vc.ascendant_rashi - 1][:3]}"

    graha_crux_rows.append({
        "id": "lagna",
        "name": "Lagna",
        "is_lagna": True,
        "rashi": asc_rashi,
        "rashi_name": RASHIS[asc_rashi - 1],
        "deg_in_sign": round(asc_deg, 2),
        "deg_dms": chart_state.ascendant_deg_dms,
        "speed": None,
        "d1_house": 1,
        "chalit_house": 1,
        "chalit_shifted": False,
        "owned_houses": [1],
        "badges": [],
        "karaka": "Lagna",
        "dignity_key": "lagna",
        "dignity_label": "Ascendant",
        "panchadha_maitri": "Lagna",
        "baladi_avastha": "Yuva",
        "baladi_desc": "Ascendant Reference",
        "jagradadi_avastha": "Jagrata",
        "nakshatra": asc_nak_name,
        "nakshatra_pada": asc_nak_pada,
        "nakshatra_lord": asc_nak_lord,
        "nakshatra_lord_condition": {
            "lord": asc_nak_lord,
            "house": asc_nak_lord_g.house,
            "dignity": asc_nak_lord_dig.dignity,
            "dignity_tag": _dignity_short_tag(asc_nak_lord_dig.dignity),
            "shadbala_pct": round(asc_nak_lord_str, 1),
            "ishta": round(asc_nak_lord_ish, 1) if asc_nak_lord_ish is not None else None,
            "kashta": round(asc_nak_lord_kas, 1) if asc_nak_lord_kas is not None else None,
        },
        "strength_pct": round(bhava_by_house[1].total_bhava_bala / max_bhava_bala * 100.0, 1) if 1 in bhava_by_house else 100.0,
        "ishta_phala": None,
        "kashta_phala": None,
        "natal_bav": ashtakavarga.sav[asc_rashi - 1],
        "varga_rollup": asc_vargas_summary,
        "strong_vargas_count": 0,
    })

    for p in PLANET_ORDER_9:
        g = grahas[p]
        dig = planet_dignities[p]
        ch_h = chalit_house_by_planet.get(p, g.house)
        shifted = ch_h != g.house
        s_pct = _get_planet_strength_pct(p)
        ish, kas = _get_planet_ishta_kashta(p)
        nb = _has_neecha_bhanga(p, chart_state, graha_rashis, asc_rashi) if dig.dignity == "debilitated" else False

        badges: List[str] = []
        if dig.dignity == "exalted":
            badges.append("↑")
        elif dig.dignity == "debilitated":
            badges.append("↓")
        if nb:
            badges.append("NB")
        if g.retrograde and p not in ("rahu", "ketu"):
            badges.append("R")
        if g.combust:
            badges.append("C")
        if g.vargottama:
            badges.append("V")

        bal_name, bal_desc, _ = _compute_baladi_avastha(g.rashi, g.degree)
        jag_name = _compute_jagradadi_avastha(dig.dignity)

        nl = g.nakshatra_lord.lower()
        nl_g = grahas.get(nl)
        nl_dig = planet_dignities.get(nl)
        nl_str = _get_planet_strength_pct(nl)
        nl_ish, nl_kas = _get_planet_ishta_kashta(nl)

        # Varga D2..D60 rollup
        varga_rollup: Dict[str, str] = {}
        strong_vargas = 0
        for v_key in VARGAS_ROLLUP_ORDER:
            vc = varga_state.charts.get(v_key)
            if not vc or p not in vc.planets:
                continue
            vp = vc.planets[p]
            vd = vp.dignity or "sama"
            varga_rollup[v_key] = _dignity_short_tag(vd)
            if vd.lower() in ("exalted", "moolatrikona", "own_sign", "own", "adhi_mitra", "mitra", "friend"):
                strong_vargas += 1

        graha_crux_rows.append({
            "id": p,
            "name": p.title(),
            "is_lagna": False,
            "rashi": g.rashi,
            "rashi_name": RASHIS[g.rashi - 1],
            "deg_in_sign": round(g.degree, 2),
            "deg_dms": g.deg_dms,
            "speed": round(g.speed, 2),
            "d1_house": g.house,
            "chalit_house": ch_h,
            "chalit_shifted": shifted,
            "owned_houses": owned_by_planet.get(p, []),
            "badges": badges,
            "karaka": karaka_by_planet.get(p, ""),
            "dignity_key": dig.dignity,
            "dignity_label": dig.dignity.replace("_", " ").title(),
            "panchadha_maitri": PANCHADHA_LABELS.get(dig.panchadha_relationship, dig.panchadha_relationship.title()),
            "baladi_avastha": bal_name,
            "baladi_desc": bal_desc,
            "jagradadi_avastha": jag_name,
            "nakshatra": NAKSHATRAS[g.nakshatra - 1],
            "nakshatra_pada": g.pada,
            "nakshatra_lord": nl,
            "nakshatra_lord_condition": {
                "lord": nl,
                "house": nl_g.house if nl_g else 1,
                "dignity": nl_dig.dignity if nl_dig else "sama",
                "dignity_tag": _dignity_short_tag(nl_dig.dignity if nl_dig else "sama"),
                "shadbala_pct": round(nl_str, 1),
                "ishta": round(nl_ish, 1) if nl_ish is not None else None,
                "kashta": round(nl_kas, 1) if nl_kas is not None else None,
            },
            "strength_pct": round(s_pct, 1),
            "ishta_phala": round(ish, 1) if ish is not None else None,
            "kashta_phala": round(kas, 1) if kas is not None else None,
            "natal_bav": _get_planet_natal_bav(p),
            "varga_rollup": varga_rollup,
            "strong_vargas_count": strong_vargas,
        })

    # 6. Precompute 12-Bhava Crux Table Rows + Layer A & Layer B Scores
    bhava_meta_by_num = {int(item["house"]): item for item in bhavas_json}
    house_crux_rows: List[Dict[str, Any]] = []
    life_area_scores: Dict[str, Dict[str, Any]] = {}

    # Active dasha chains for Layer B evaluation
    vim_chain = vim_insights.get("chain") or []
    yog_chain = yog_insights.get("chain") or []
    cha_chain = cha_insights.get("chain") or []

    # Active Varshaphal pointers
    varsha_lagna = varshaphal_report.varsha_lagna_rashi
    muntha_house_from_natal = _house_dist(asc_rashi, varshaphal_report.muntha_rashi)
    varsheshwara = (varshaphal_report.varsheshwara or "").lower()
    active_mudda_lord: Optional[str] = None
    for md in varshaphal_report.mudda_dashas:
        if md.start_utc <= t_dt <= md.end_utc:
            active_mudda_lord = md.lord.lower()
            break
    if not active_mudda_lord and varshaphal_report.mudda_dashas:
        active_mudda_lord = varshaphal_report.mudda_dashas[0].lord.lower()

    # Precompute Nadi ±3° close-proximity hits & global Gochar transit lines
    nadi_hits_by_house: Dict[int, List[Dict[str, Any]]] = {h: [] for h in range(1, 13)}
    nadi_hits_all: List[Dict[str, Any]] = []
    for tp, t_info in transit_state.planets.items():
        for np_id, ng in grahas.items():
            h_diff = (t_info.house_from_lagna - ng.house) % 12
            if h_diff in (0, 4, 8):
                orb = abs(t_info.degree_in_rashi - ng.degree)
                if orb <= 3.0:
                    asp_lbl = "Conj" if h_diff == 0 else ("5th Trine" if h_diff == 4 else "9th Trine")
                    is_ben_tr = tp in ("jupiter", "venus", "mercury", "moon")
                    delta_n = 1.0 if is_ben_tr else -0.75
                    hit_obj = {
                        "planet": tp,
                        "natal_planet": np_id,
                        "house": ng.house,
                        "orb": round(orb, 2),
                        "aspect": asp_lbl,
                        "delta": delta_n,
                        "label": (
                            f"Nadi ±3°: T·{tp.title()} ({t_info.degree_in_rashi:.1f}° H{t_info.house_from_lagna}) "
                            f"{asp_lbl} Natal {np_id.title()} ({ng.degree:.1f}° H{ng.house}) · orb {orb:.1f}°"
                        ),
                    }
                    nadi_hits_all.append(hit_obj)
                    nadi_hits_by_house[ng.house].append(hit_obj)

    md_planet_g = str(vim_chain[0].get("planet", "")).lower() if len(vim_chain) > 0 else ""
    ad_planet_g = str(vim_chain[1].get("planet", "")).lower() if len(vim_chain) > 1 else ""
    major_transit_list = ["jupiter", "saturn", "rahu", "ketu"]
    for dp in (md_planet_g, ad_planet_g):
        if dp and dp not in major_transit_list and dp in transit_state.planets:
            major_transit_list.append(dp)
    gochar_planet_lines: List[str] = []
    for tp in major_transit_list:
        t_info = transit_state.planets.get(tp)
        if not t_info:
            continue
        bav_str = f" · BAV {t_info.bav_bindus}/8" if tp not in ("rahu", "ketu") else ""
        retro_str = "(R)" if t_info.retrograde and tp not in ("rahu", "ketu") else ""
        h_pos = (
            f"H{t_info.house_from_lagna} (Lagna & Moon)"
            if t_info.house_from_lagna == t_info.house_from_moon
            else f"H{t_info.house_from_lagna} Lagna · H{t_info.house_from_moon} Moon"
        )
        gochar_planet_lines.append(f"T·{tp.title()}{retro_str} in {t_info.rashi_name} ({h_pos}){bav_str}")

    for h in range(1, 13):
        sign_r, lord = _house_sign_and_lord(asc_rashi, h)
        chalit_occ = [p for p in PLANET_ORDER_9 if chalit_house_by_planet.get(p, grahas[p].house) == h]
        d1_occ = [p for p in PLANET_ORDER_9 if grahas[p].house == h]
        b_item = bhava_by_house.get(h)
        bhava_bala_val = float(b_item.total_bhava_bala) if b_item else 400.0
        bhava_rel_pct = round(_clamp(bhava_bala_val / max_bhava_bala * 100.0), 1)
        bhava_rank = int(b_item.relative_rank) if b_item else h
        bhavdrishti_val = float(b_item.bhavdrishti_bala) if b_item else 0.0
        sav_bindus = int(ashtakavarga.sav[sign_r - 1])

        rashi_drishti_sources = _get_rashi_drishti_sources(sign_r)
        rashi_drishti_planets = [
            {"planet": p, "rashi": grahas[p].rashi, "house": grahas[p].house}
            for p in PLANET_ORDER_9
            if grahas[p].rashi in rashi_drishti_sources
        ]

        dt_info = double_transit_by_house.get(h) or {"active": False, "jupiter_aspect": None, "saturn_aspect": None}

        house_crux_rows.append({
            "house": h,
            "label_short": HOUSE_LIFE_AREA_LABELS[h]["short"],
            "label_hi": HOUSE_LIFE_AREA_LABELS[h]["hi"],
            "rashi": sign_r,
            "rashi_name": RASHIS[sign_r - 1],
            "lord": lord,
            "lord_shadbala_pct": round(_get_planet_strength_pct(lord), 1),
            "lord_house": grahas[lord].house,
            "d1_occupants": d1_occ,
            "chalit_occupants": chalit_occ,
            "bhava_bala": round(bhava_bala_val, 1),
            "bhava_rel_pct": bhava_rel_pct,
            "bhava_rank": bhava_rank,
            "sav_bindus": sav_bindus,
            "double_transit": dt_info,
            "graha_drishti": incoming_graha_drishti[h],
            "rashi_drishti": rashi_drishti_planets,
            "arudhas": arudhas_by_house[h],
            "special_lagnas": special_by_house[h],
        })

        # ---------------- LAYER A: NATAL PROMISE (25 + 25 + 20 + 15 + 15 = 100) ----------------
        # A1. Bhava Strength (25%)
        chalit_occ_set = set(chalit_occ)
        ben_occ = sum(1 for p in chalit_occ_set if p in NATURAL_BENEFICS)
        mal_occ = sum(1 for p in chalit_occ_set if p in NATURAL_MALEFICS and p != lord)
        occ_shift_adj = (ben_occ * 6.0) - (mal_occ * 5.0 if h not in (3, 6, 10, 11) else mal_occ * 1.5)
        drishti_adj = _clamp(bhavdrishti_val / 4.0, -15.0, 18.0)
        shifted_out = [p for p in d1_occ if p not in chalit_occ_set]
        shifted_in = [p for p in chalit_occ_set if p not in d1_occ]
        a1_sub = _clamp(bhava_rel_pct * 0.82 + 12.0 + drishti_adj + occ_shift_adj)
        a1_pts = round(a1_sub * 0.25, 2)
        if lang == "hi":
            occ_d1_hi = ", ".join(localize_term(p.title(), "hi") for p in d1_occ) or "खाली"
            occ_ch_hi = ", ".join(localize_term(p.title(), "hi") for p in chalit_occ) or "खाली"
            a1_reasons = [
                f"D1 में ग्रह: {occ_d1_hi} · चलित में: {occ_ch_hi} · भावत-भावम्: भाव {_bhavat_bhavam_house(h)}.",
                f"भाव बल #{bhava_rank} ({bhava_bala_val:.1f}v · {bhava_rel_pct:.1f}%), कुल भावदृष्टि {bhavdrishti_val:+.1f}.",
            ]
        else:
            a1_reasons = [
                f"D1 Occupants: {', '.join(p.title() for p in d1_occ) or 'Empty'} · Chalit: {', '.join(p.title() for p in chalit_occ) or 'Empty'} · Bhavat Bhavam: H{_bhavat_bhavam_house(h)}.",
                f"Bhava Bala #{bhava_rank} ({bhava_bala_val:.1f}v · {bhava_rel_pct:.1f}% rel.), net Bhavdrishti {bhavdrishti_val:+.1f}.",
            ]

        # A2. Bhavesha Strength (25%)
        lord_pct = min(_get_planet_strength_pct(lord), 100.0)
        lord_ish, lord_kas = _get_planet_ishta_kashta(lord)
        lord_ik_ratio = (lord_ish / max(1.0, lord_ish + lord_kas)) if (lord_ish is not None and lord_kas is not None) else 0.5
        lord_dig = planet_dignities[lord]
        lord_dig_score = DIGNITY_SCORE_MAP.get(lord_dig.dignity, 54.0)
        lord_h = grahas[lord].house
        # Kendra / Trikona vs Dusthana placement (with Vipareeta check)
        if lord_h in (1, 5, 9, 4, 7, 10):
            placement_bonus = 10.0
            placement_note = f"placed in auspicious Kendra/Trikona H{lord_h}"
        elif lord_h in (6, 8, 12):
            is_vipareeta = h in (6, 8, 12)
            placement_bonus = 6.0 if is_vipareeta else -14.0
            placement_note = (
                f"Vipareeta Raja placement (H{h} lord in H{lord_h})"
                if is_vipareeta
                else f"placed in Dusthana H{lord_h} (creates friction/delay)"
            )
        else:
            placement_bonus = 3.0
            placement_note = f"placed in H{lord_h}"
        a2_sub = _clamp(lord_pct * 0.48 + lord_dig_score * 0.30 + lord_ik_ratio * 22.0 + placement_bonus)
        a2_pts = round(a2_sub * 0.25, 2)
        lord_ik_str = f"I:{lord_ish:.1f}/K:{lord_kas:.1f}" if (lord_ish is not None and lord_kas is not None) else "I/K: —"
        if lang == "hi":
            if lord_h in (1, 5, 9, 4, 7, 10):
                p_note_hi = f"शुभ केंद्र/त्रिकोण भाव {lord_h} में स्थित"
            elif lord_h in (6, 8, 12):
                p_note_hi = (
                    f"विपरीत राजयोग स्थिति (भाव {h} का स्वामी भाव {lord_h} में)"
                    if is_vipareeta
                    else f"दुस्थान भाव {lord_h} में स्थित (संघर्ष या देरी)"
                )
            else:
                p_note_hi = f"भाव {lord_h} में स्थित"
            a2_reasons = [
                f"भावेश {localize_term(lord.title(), 'hi')} भाव {lord_h} में · {lord_pct:.0f}% षड्बल · {lord_ik_str} ({p_note_hi})."
            ]
        else:
            a2_reasons = [
                f"Bhavapati {lord.title()} in H{lord_h} · {lord_pct:.0f}% Shadbala · {lord_dig.dignity.replace('_', ' ').title()} ({PANCHADHA_LABELS.get(lord_dig.panchadha_relationship, '')}) · {lord_ik_str} ({placement_note})."
            ]

        # A3. Sthira Karaka Strength (20%)
        karakas = STHIRA_KARAKAS_BY_HOUSE[h]
        karaka_scores: List[float] = []
        karaka_notes: List[str] = []
        for kp in karakas:
            kp_pct = min(_get_planet_strength_pct(kp), 100.0)
            kp_ish, kp_kas = _get_planet_ishta_kashta(kp)
            kp_ik_ratio = (kp_ish / max(1.0, kp_ish + kp_kas)) if (kp_ish is not None and kp_kas is not None) else 0.5
            kp_dig = planet_dignities[kp].dignity
            kp_score = _clamp(kp_pct * 0.55 + DIGNITY_SCORE_MAP.get(kp_dig, 54.0) * 0.30 + kp_ik_ratio * 18.0)
            karaka_scores.append(kp_score)
            kp_ik_str = f" · I:{kp_ish:.1f}/K:{kp_kas:.1f}" if (kp_ish is not None and kp_kas is not None) else ""
            karaka_notes.append(f"{kp.title()} (H{grahas[kp].house} · {kp_pct:.0f}%{kp_ik_str})")
        a3_sub = _clamp(sum(karaka_scores) / max(1, len(karaka_scores)))
        a3_pts = round(a3_sub * 0.20, 2)
        if lang == "hi":
            k_hi = [
                f"{localize_term(kp.title(), 'hi')} (भाव {grahas[kp].house} · {min(_get_planet_strength_pct(kp), 100.0):.0f}%)"
                for kp in karakas
            ]
            a3_reasons = [f"स्थिर कारक: {'; '.join(k_hi)}."]
        else:
            a3_reasons = [f"Sthira Karaka(s): {'; '.join(karaka_notes)}."]

        # A4. Nakshatra Lord & Varga Confirmation (15%)
        lord_nak_lord = grahas[lord].nakshatra_lord.lower()
        nl_pct = min(_get_planet_strength_pct(lord_nak_lord), 100.0)
        nl_h = grahas[lord_nak_lord].house
        nl_place_adj = 8.0 if nl_h in (1, 4, 5, 7, 9, 10, 11) else (-8.0 if nl_h in (6, 8, 12) else 2.0)
        nl_score = _clamp(nl_pct * 0.78 + 12.0 + nl_place_adj)

        dom_varga = HOUSE_DOMAIN_VARGA[h]
        vc = varga_state.charts.get(dom_varga)
        varga_dig = vc.planets[lord].dignity if (vc and lord in vc.planets) else "sama"
        varga_score = DIGNITY_SCORE_MAP.get(varga_dig, 54.0)
        a4_sub = _clamp(nl_score * 0.50 + varga_score * 0.50)
        a4_pts = round(a4_sub * 0.15, 2)
        lord_nak_name = NAKSHATRAS[grahas[lord].nakshatra - 1]
        if lang == "hi":
            a4_reasons = [
                f"{localize_term(lord.title(), 'hi')} {lord_nak_name} नक्षत्र (चरण {grahas[lord].pada}) में → नक्षत्र स्वामी {localize_term(lord_nak_lord.title(), 'hi')} (भाव {nl_h} · {nl_pct:.0f}%); {dom_varga} स्थिति: {varga_dig.replace('_', ' ')}."
            ]
        else:
            a4_reasons = [
                f"{lord.title()} in {lord_nak_name} (P{grahas[lord].pada}) → Nak Lord {lord_nak_lord.title()} (H{nl_h} · {nl_pct:.0f}%); {dom_varga} dignity: {varga_dig.replace('_', ' ').title()}."
            ]

        # A5. Ashtakavarga Capacity (15%)
        if sav_bindus >= 30:
            sav_score = _clamp(78.0 + (sav_bindus - 30) * 2.5)
            sav_tier = "Strong"
        elif sav_bindus >= 25:
            sav_score = _clamp(56.0 + (sav_bindus - 25) * 4.2)
            sav_tier = "Moderate"
        else:
            sav_score = _clamp(25.0 + max(0, sav_bindus - 15) * 3.0)
            sav_tier = "Deficit"
        lord_bav = _get_planet_natal_bav(lord) or 4
        bav_score = _clamp(lord_bav * 12.5)
        a5_sub = _clamp(sav_score * 0.65 + bav_score * 0.35)
        a5_pts = round(a5_sub * 0.15, 2)
        karaka_bav_parts = [
            f"{kp.title()} {_get_planet_natal_bav(kp)}/8"
            for kp in karakas
            if _get_planet_natal_bav(kp) is not None
        ]
        karaka_bav_str = f" · Karaka BAV: {', '.join(karaka_bav_parts)}" if karaka_bav_parts else ""
        if lang == "hi":
            sav_tier_hi = localize_term(sav_tier, "hi")
            k_bav_hi = [
                f"{localize_term(kp.title(), 'hi')} {_get_planet_natal_bav(kp)}/8"
                for kp in karakas
                if _get_planet_natal_bav(kp) is not None
            ]
            k_bav_str_hi = f" · कारक BAV: {', '.join(k_bav_hi)}" if k_bav_hi else ""
            a5_reasons = [
                f"भाव {h} SAV = {sav_bindus} बिंदु ({sav_tier_hi}); भावेश {localize_term(lord.title(), 'hi')} BAV = {lord_bav}/8{k_bav_str_hi}."
            ]
        else:
            a5_reasons = [
                f"H{h} SAV = {sav_bindus} bindus ({sav_tier}); Bhavapati {lord.title()} BAV = {lord_bav}/8{karaka_bav_str}."
            ]

        natal_promise_pct = round(_clamp(a1_pts + a2_pts + a3_pts + a4_pts + a5_pts), 1)

        # ---------------- LAYER B: ACTIVE TIMING (45 + 15 + 25 + 15 = 100) ----------------
        # B1. Vimshottari MD > AD > PD (45%)
        level_weights_vim = {1: 0.50, 2: 0.35, 3: 0.15}
        b1_weighted = 0.0
        b1_weight_sum = 0.0
        b1_notes: List[str] = []
        for item in vim_chain[:3]:
            lvl = int(item.get("level", 1))
            lw = level_weights_vim.get(lvl, 0.15)
            lp = str(item.get("planet", "")).lower()
            if lp not in grahas:
                continue
            lp_pct = min(_get_planet_strength_pct(lp), 100.0)
            lp_ish, lp_kas = _get_planet_ishta_kashta(lp)
            connected, conn_why = _is_planet_connected_to_house(
                lp, h, sign_r, lord, graha_rashis, graha_houses, owned_by_planet, incoming_graha_set
            )
            lp_nl = grahas[lp].nakshatra_lord.lower()
            nl_connected, nl_why = _is_planet_connected_to_house(
                lp_nl, h, sign_r, lord, graha_rashis, graha_houses, owned_by_planet, incoming_graha_set
            )
            lp_ik_diff = (lp_ish - lp_kas) if (lp_ish is not None and lp_kas is not None) else 0.0
            base_vim = 48.0 + (lp_pct - 60.0) * 0.25 + lp_ik_diff * 0.25
            if connected:
                base_vim += 26.0
                b1_notes.append(f"{item.get('level_code', 'D')} {lp.title()} ({', '.join(conn_why[:2])})")
            elif nl_connected:
                base_vim += 16.0
                b1_notes.append(f"{item.get('level_code', 'D')} {lp.title()} via Nak Lord {lp_nl.title()} ({nl_why[0]})")
            # Dusthana penalty unless target itself is a Dusthana (6, 8, 12)
            if h not in (6, 8, 12) and (graha_houses[lp] in (6, 8, 12) or any(oh in (6, 8, 12) for oh in owned_by_planet.get(lp, []))):
                base_vim -= 12.0 if not connected else 6.0
            b1_weighted += _clamp(base_vim) * lw
            b1_weight_sum += lw
        b1_sub = _clamp(b1_weighted / b1_weight_sum) if b1_weight_sum > 0 else 50.0
        b1_pts = round(b1_sub * 0.45, 2)
        b1_reasons = [
            f"Vimshottari link to H{h}: {'; '.join(b1_notes) if b1_notes else 'indirect / neutral planetary activation'}."
        ]

        # B2. Secondary Dashas: Chara + Yogini (15%)
        chara_score = 45.0
        chara_notes: List[str] = []
        for idx, c_item in enumerate(cha_chain[:2]):
            c_sign = int(c_item.get("sign_index") or 0)
            c_lord = str(c_item.get("planet") or "").lower()
            w_scale = 1.0 if idx == 0 else 0.7
            if c_sign == sign_r:
                chara_score += 28.0 * w_scale
                chara_notes.append(f"Chara {c_item.get('level_code')} in H{h} sign")
            elif c_sign in rashi_drishti_sources:
                chara_score += 18.0 * w_scale
                chara_notes.append(f"Chara {c_item.get('level_code')} aspects H{h}")
            elif c_lord == lord:
                chara_score += 15.0 * w_scale
                chara_notes.append(f"Chara {c_item.get('level_code')} ruled by H{h} lord")
        yog_score = 45.0
        yog_notes: List[str] = []
        for idx, y_item in enumerate(yog_chain[:2]):
            y_lord = str(y_item.get("planet") or "").lower()
            w_scale = 1.0 if idx == 0 else 0.7
            y_conn, y_why = _is_planet_connected_to_house(
                y_lord, h, sign_r, lord, graha_rashis, graha_houses, owned_by_planet, incoming_graha_set
            )
            if y_conn:
                yog_score += 26.0 * w_scale
                yog_notes.append(f"Yogini {y_item.get('raw_name')} ({y_why[0]})")
        b2_sub = _clamp(chara_score * 0.50 + yog_score * 0.50)
        b2_pts = round(b2_sub * 0.15, 2)
        b2_reasons = [
            f"Chara/Yogini confirmation: {', '.join(chara_notes + yog_notes) or 'neutral background activation'}."
        ]

        # B3. Gochar & Transit BAV + Sarvatobhadra Vedha (25 pts)
        ad_planet = str(vim_chain[1].get("planet", "")).lower() if len(vim_chain) > 1 else ""
        transit_planets_check = ["jupiter", "saturn", "rahu", "ketu"]
        if ad_planet and ad_planet not in transit_planets_check and ad_planet in transit_state.planets:
            transit_planets_check.append(ad_planet)

        b3_audit: List[Dict[str, Any]] = [
            {"label": "Neutral Baseline", "detail": "Starting Gochar budget (50% of 25 pts)", "delta": 12.5},
        ]
        gochar_notes: List[str] = []

        # Sade Sati / Dhaiya impact
        ss_code = raw_ss.phase_code if hasattr(raw_ss, "phase_code") else ""
        if not raw_ss:
            b3_audit.append({"label": "Sade Sati / Dhaiya", "detail": "None active", "delta": 1.5})
        elif ss_code == "peak":
            b3_audit.append({"label": "Sade Sati / Dhaiya", "detail": sade_sati_label, "delta": -3.5})
            gochar_notes.append(sade_sati_label)
        elif ss_code in ("rising", "setting"):
            b3_audit.append({"label": "Sade Sati / Dhaiya", "detail": sade_sati_label, "delta": -2.5})
            gochar_notes.append(sade_sati_label)
        else:
            b3_audit.append({"label": "Sade Sati / Dhaiya", "detail": sade_sati_label, "delta": -2.0})
            gochar_notes.append(sade_sati_label)

        # Double Transit impact
        if dt_info["active"]:
            b3_audit.append({
                "label": f"Double Transit (H{h})",
                "detail": f"{dt_info['jupiter_aspect']} + {dt_info['saturn_aspect']}",
                "delta": 4.0,
            })
            gochar_notes.append(f"Double Transit active ({dt_info['jupiter_aspect']} + {dt_info['saturn_aspect']})")
        elif double_transit_by_house:
            dt_list = ", ".join(f"H{dh}" for dh in double_transit_by_house)
            b3_audit.append({
                "label": "Double Transit",
                "detail": f"Active on {dt_list}",
                "delta": 0.5,
            })
        else:
            b3_audit.append({"label": "Double Transit", "detail": "None active", "delta": 0.0})

        # Major Transits & BAV
        for tp in transit_planets_check:
            t_info = transit_state.planets.get(tp)
            if not t_info:
                continue
            t_bav = t_info.bav_bindus
            is_chaya = tp in ("rahu", "ketu")
            retro_str = "(R)" if t_info.retrograde and not is_chaya else ""
            h_pos = (
                f"H{t_info.house_from_lagna} (Lagna & Moon)"
                if t_info.house_from_lagna == t_info.house_from_moon
                else f"H{t_info.house_from_lagna} Lagna · H{t_info.house_from_moon} Moon"
            )
            p_delta = 0.0
            detail_parts = [h_pos]
            if not is_chaya:
                detail_parts.append(f"BAV {t_bav}/8")
                if tp in ("jupiter", "saturn", ad_planet):
                    if t_bav >= 5:
                        p_delta += 2.0 if tp == "jupiter" else 1.5
                    elif t_bav == 4:
                        p_delta += 0.5
                    elif t_bav <= 2:
                        p_delta -= 1.5
            else:
                detail_parts.append("BAV N/A (Chaya)")

            if t_info.house_from_lagna == h:
                if tp == "jupiter":
                    p_delta += 2.5
                    gochar_notes.append(f"T·Jupiter in H{h} (BAV {t_bav}/8)")
                elif tp == ad_planet:
                    p_delta += 1.5
                    gochar_notes.append(f"T·AD {tp.title()} in H{h}")
                elif tp in ("saturn", "rahu", "ketu"):
                    if h not in (3, 6, 10, 11):
                        p_delta -= 2.0
                        gochar_notes.append(f"T·{tp.title()} in H{h}")
                    else:
                        p_delta += 0.5

            b3_audit.append({
                "label": f"T·{tp.title()}{retro_str} in {t_info.rashi_name}",
                "detail": " · ".join(detail_parts),
                "delta": round(p_delta, 2),
            })

        # Nadi ±3° Close-Proximity Hits on this house
        h_nadi_hits = nadi_hits_by_house.get(h) or []
        for nh in h_nadi_hits[:3]:
            b3_audit.append({
                "label": f"Nadi ±3° ({nh['aspect']})",
                "detail": nh["label"].replace("Nadi ±3°: ", ""),
                "delta": nh["delta"],
            })

        # Sarvatobhadra Vedha check on Bhavesha Nakshatra
        lord_nak_id = int(grahas[lord].nakshatra)
        lord_vedha = sbc_vedha_by_nak_id.get(lord_nak_id, {"malefic": 0, "benefic": 0})
        if lord_vedha["benefic"] > lord_vedha["malefic"]:
            b3_audit.append({"label": "SBC Vedha", "detail": f"Benefic support on {lord.title()}'s Nakshatra", "delta": 1.0})
        elif lord_vedha["malefic"] > lord_vedha["benefic"] + 1:
            b3_audit.append({"label": "SBC Vedha", "detail": f"Malefic Vedha on {lord.title()}'s Nakshatra", "delta": -1.5})
            gochar_notes.append(f"SBC Vedha on {lord.title()}")

        if h == 1 and janma_afflicted:
            b3_audit.append({"label": "Janma Nakshatra", "detail": "Malefic Vedha on Janma Tara", "delta": -1.5})
        if h == 10 and karma_afflicted:
            b3_audit.append({"label": "Karma Nakshatra", "detail": "Malefic Vedha on Karma Tara", "delta": -1.5})

        b3_pts = round(max(0.0, min(25.0, sum(float(x["delta"]) for x in b3_audit))), 2)
        b3_sub = round(_clamp(b3_pts / 25.0 * 100.0), 1)
        b3_reasons = [
            f"Gochar & BAV ({sade_sati_label}): {'; '.join(gochar_notes) if gochar_notes else 'steady transits without major affliction'}."
        ]
        b3_score_reasons = [
            f"{x['label']}: {x['detail']} ({'+' if x['delta'] > 0 else ''}{x['delta']:.2f} pts)"
            for x in b3_audit
        ]

        # B4. Varshaphal Alignment (15 pts)
        v_lagna_lord = RASHI_LORDS[varsha_lagna]
        v_lord_pct = round(_get_planet_strength_pct(v_lagna_lord), 1)
        v_lord_h = graha_houses.get(v_lagna_lord, 1)
        v_lord_delta = 1.5 if v_lord_pct >= 100.0 else (-0.75 if v_lord_h in (6, 8, 12) else 0.25)

        m_vh = varshaphal_report.muntha_house_from_varsha_lagna
        if muntha_house_from_natal == h:
            muntha_delta = 3.0 if h not in (6, 8, 12) else -2.0
            muntha_det = f"Muntha {varshaphal_report.muntha_name} in H{h} (Natal) / H{m_vh} (Varsha)"
        elif m_vh in (1, 4, 5, 7, 9, 10, 11):
            muntha_delta = 1.75
            muntha_det = f"Muntha {varshaphal_report.muntha_name} in auspicious H{m_vh} (Varsha)"
        elif m_vh in (6, 8, 12):
            muntha_delta = -1.75
            muntha_det = f"Muntha {varshaphal_report.muntha_name} in Dusthana H{m_vh} (Varsha)"
        else:
            muntha_delta = 0.5
            muntha_det = f"Muntha {varshaphal_report.muntha_name} in H{m_vh} (Varsha)"

        varshesh_pct = round(_get_planet_strength_pct(varsheshwara), 1) if varsheshwara in grahas else 75.0
        v_conn, v_why = (False, [])
        if varsheshwara in grahas:
            v_conn, v_why = _is_planet_connected_to_house(
                varsheshwara, h, sign_r, lord, graha_rashis, graha_houses, owned_by_planet, incoming_graha_set
            )
        varshesh_delta = (1.5 if varshesh_pct >= 100.0 else 0.25) + (1.25 if v_conn else 0.0)
        varshesh_det = f"{varsheshwara.title()} ({varshesh_pct}% Shadbala)" + (f" · {v_why[0]}" if v_conn else "")

        mudda_delta = 0.0
        mudda_det = "None active"
        if active_mudda_lord and active_mudda_lord in grahas:
            m_conn, m_why = _is_planet_connected_to_house(
                active_mudda_lord, h, sign_r, lord, graha_rashis, graha_houses, owned_by_planet, incoming_graha_set
            )
            m_pct = round(_get_planet_strength_pct(active_mudda_lord), 1)
            mudda_delta = 1.5 if m_conn else (0.75 if m_pct >= 100.0 else 0.25)
            mudda_det = f"{active_mudda_lord.title()} ({m_pct}% Shadbala)" + (f" · {m_why[0]}" if m_conn else "")

        b4_audit: List[Dict[str, Any]] = [
            {"label": "Neutral Baseline", "detail": "Starting Varshaphal budget (50% of 15 pts)", "delta": 7.5},
            {"label": "Varsha Lagna & Lord", "detail": f"{RASHIS[varsha_lagna - 1]} · Lord {v_lagna_lord.title()} ({v_lord_pct}% Shadbala, H{v_lord_h})", "delta": round(v_lord_delta, 2)},
            {"label": "Muntha Placement", "detail": muntha_det, "delta": round(muntha_delta, 2)},
            {"label": "Varsheshwara (Year Lord)", "detail": varshesh_det, "delta": round(varshesh_delta, 2)},
            {"label": "Active Mudda Dasha", "detail": mudda_det, "delta": round(mudda_delta, 2)},
        ]
        b4_pts = round(max(0.0, min(15.0, sum(float(x["delta"]) for x in b4_audit))), 2)
        b4_sub = round(_clamp(b4_pts / 15.0 * 100.0), 1)
        b4_reasons = [
            f"Varshaphal ({t_dt.year}): Varsha Lagna {RASHIS[varsha_lagna - 1]}, Muntha {varshaphal_report.muntha_name} (H{m_vh}), Varsheshwara {varsheshwara.title()}."
        ]
        b4_score_reasons = [
            f"{x['label']}: {x['detail']} ({'+' if x['delta'] > 0 else ''}{x['delta']:.2f} pts)"
            for x in b4_audit
        ]

        timing_favorability_pct = round(_clamp(b1_pts + b2_pts + b3_pts + b4_pts), 1)
        timing_risk_pct = round(_clamp(100.0 - timing_favorability_pct), 1)

        # Pull deduplicated house insights from Vimshottari + Yogini + Chara
        fav_alerts: List[Dict[str, Any]] = []
        warn_alerts: List[Dict[str, Any]] = []
        seen_fav: Set[str] = set()
        seen_warn: Set[str] = set()
        for src_name, ins in [("Vimshottari", vim_insights), ("Yogini", yog_insights), ("Chara", cha_insights)]:
            for card in ins.get("favorable_fruits") or []:
                if int(card.get("house") or 0) == h or card.get("planet") == lord:
                    sig = f"{card.get('house')}:{card.get('rule_citation')}"
                    if sig not in seen_fav:
                        seen_fav.add(sig)
                        fav_alerts.append({**card, "dasha_system": src_name})
            for card in ins.get("caution_warnings") or []:
                if int(card.get("house") or 0) == h or card.get("planet") == lord:
                    sig = f"{card.get('house')}:{card.get('rule_citation')}"
                    if sig not in seen_warn:
                        seen_warn.add(sig)
                        warn_alerts.append({**card, "dasha_system": src_name})

        # Fallback BPHS baseline item if no active dasha hit this house
        bphs_entry = bhava_meta_by_num.get(h) or {}

        life_area_scores[str(h)] = {
            "house": h,
            "bhavat_bhavam_house": _bhavat_bhavam_house(h),
            "bhavesha": lord,
            "sthira_karakas": karakas,
            "domain_varga": dom_varga,
            "label": HOUSE_LIFE_AREA_LABELS[h]["short"],
            "label_hi": HOUSE_LIFE_AREA_LABELS[h]["hi"],
            "bphs_name": (bphs_entry.get("sanskrit_name_hi") or bphs_entry.get("sanskrit_name", f"भाव {h}")) if lang == "hi" else bphs_entry.get("sanskrit_name", f"Bhava {h}"),
            "bphs_citation": bphs_entry.get("bphs_chapters", "BPHS"),
            "natal_promise_pct": natal_promise_pct,
            "timing_favorability_pct": timing_favorability_pct,
            "timing_risk_pct": timing_risk_pct,
            "timing_status": localize_term(
                "Favorable Window" if timing_favorability_pct >= 65 else ("Mixed / Selective" if timing_favorability_pct >= 45 else "Caution / High Friction"),
                lang,
            ),
            "natal_breakdown": {
                "bhava_strength": {"weight": 25, "sub_score": round(a1_sub, 1), "points": a1_pts, "reasons": a1_reasons, "score_reasons": a1_reasons},
                "bhavesha_strength": {"weight": 25, "sub_score": round(a2_sub, 1), "points": a2_pts, "reasons": a2_reasons, "score_reasons": a2_reasons},
                "sthira_karaka_strength": {"weight": 20, "sub_score": round(a3_sub, 1), "points": a3_pts, "reasons": a3_reasons, "score_reasons": a3_reasons},
                "nakshatra_varga": {"weight": 15, "sub_score": round(a4_sub, 1), "points": a4_pts, "reasons": a4_reasons, "score_reasons": a4_reasons},
                "ashtakavarga_capacity": {"weight": 15, "sub_score": round(a5_sub, 1), "points": a5_pts, "reasons": a5_reasons, "score_reasons": a5_reasons},
            },
            "timing_breakdown": {
                "vimshottari_dasha": {"weight": 45, "sub_score": round(b1_sub, 1), "points": b1_pts, "reasons": b1_reasons, "score_reasons": b1_reasons + (b1_notes[:3] if b1_notes else [])},
                "secondary_dashas": {"weight": 15, "sub_score": round(b2_sub, 1), "points": b2_pts, "reasons": b2_reasons, "score_reasons": b2_reasons + chara_notes[:2] + yog_notes[:2]},
                "gochar_transit_bav": {"weight": 25, "sub_score": round(b3_sub, 1), "points": b3_pts, "reasons": b3_reasons, "score_reasons": b3_score_reasons, "audit_items": b3_audit},
                "varshaphal_alignment": {"weight": 15, "sub_score": round(b4_sub, 1), "points": b4_pts, "reasons": b4_reasons, "score_reasons": b4_score_reasons, "audit_items": b4_audit},
            },
            "favorable_alerts": fav_alerts[:4],
            "caution_alerts": warn_alerts[:4],
            "bphs_significations": ((bphs_entry.get("classical_significations_hi") or bphs_entry.get("classical_significations") or []) if lang == "hi" else (bphs_entry.get("classical_significations") or []))[:5],
        }

    # Overview executive aggregation across all 12 houses
    core_weights = {1: 1.3, 2: 1.2, 3: 0.9, 4: 1.1, 5: 1.15, 6: 0.8, 7: 1.15, 8: 0.75, 9: 1.25, 10: 1.35, 11: 1.2, 12: 0.8}
    w_total = sum(core_weights.values())
    ov_natal = round(sum(life_area_scores[str(h)]["natal_promise_pct"] * core_weights[h] for h in range(1, 13)) / w_total, 1)
    ov_timing = round(sum(life_area_scores[str(h)]["timing_favorability_pct"] * core_weights[h] for h in range(1, 13)) / w_total, 1)
    top_natal = sorted(range(1, 13), key=lambda x: life_area_scores[str(x)]["natal_promise_pct"], reverse=True)[:3]
    top_timing = sorted(range(1, 13), key=lambda x: life_area_scores[str(x)]["timing_favorability_pct"], reverse=True)[:3]
    caution_houses = sorted(range(1, 13), key=lambda x: life_area_scores[str(x)]["timing_favorability_pct"])[:2]

    top_sav_str = ", ".join(
        f"H{r['house']} ({r['sav_bindus']})"
        for r in sorted(house_crux_rows, key=lambda x: x["sav_bindus"], reverse=True)[:3]
    )

    # Overview Gochar + Varshaphal transparent point-by-point audit
    ov_b3_audit: List[Dict[str, Any]] = [
        {"label": "Neutral Baseline", "detail": "Starting Gochar budget (50% of 25 pts)", "delta": 12.5},
    ]
    ov_ss_code = raw_ss.phase_code if hasattr(raw_ss, "phase_code") else ""
    if not raw_ss:
        ov_b3_audit.append({"label": "Sade Sati / Dhaiya", "detail": "None active", "delta": 1.5})
    elif ov_ss_code == "peak":
        ov_b3_audit.append({"label": "Sade Sati / Dhaiya", "detail": sade_sati_label, "delta": -3.5})
    elif ov_ss_code in ("rising", "setting"):
        ov_b3_audit.append({"label": "Sade Sati / Dhaiya", "detail": sade_sati_label, "delta": -2.5})
    else:
        ov_b3_audit.append({"label": "Sade Sati / Dhaiya", "detail": sade_sati_label, "delta": -2.0})

    if double_transit_by_house:
        dt_str = ", ".join(f"H{dh}" for dh in double_transit_by_house)
        ov_b3_audit.append({
            "label": "Double Transit (Ju + Sa)",
            "detail": f"Active on {dt_str}",
            "delta": round(min(4.0, len(double_transit_by_house) * 2.0), 2),
        })
    else:
        ov_b3_audit.append({"label": "Double Transit (Ju + Sa)", "detail": "None active", "delta": 0.0})

    ov_tr_list = ["jupiter", "saturn", "rahu", "ketu"]
    if ad_planet_g and ad_planet_g not in ov_tr_list and ad_planet_g in transit_state.planets:
        ov_tr_list.append(ad_planet_g)
    for tp in ov_tr_list:
        t_info = transit_state.planets.get(tp)
        if not t_info:
            continue
        is_chaya = tp in ("rahu", "ketu")
        retro_str = "(R)" if t_info.retrograde and not is_chaya else ""
        h_pos = (
            f"H{t_info.house_from_lagna} (Lagna & Moon)"
            if t_info.house_from_lagna == t_info.house_from_moon
            else f"H{t_info.house_from_lagna} Lagna · H{t_info.house_from_moon} Moon"
        )
        p_delta = 0.0
        det_parts = [h_pos]
        if not is_chaya:
            det_parts.append(f"BAV {t_info.bav_bindus}/8")
            if tp in ("jupiter", "saturn", ad_planet_g):
                if t_info.bav_bindus >= 5:
                    p_delta += 2.0 if tp == "jupiter" else 1.5
                elif t_info.bav_bindus == 4:
                    p_delta += 0.5
                elif t_info.bav_bindus <= 2:
                    p_delta -= 1.5
        else:
            det_parts.append("BAV N/A (Chaya)")
        ov_b3_audit.append({
            "label": f"T·{tp.title()}{retro_str} in {t_info.rashi_name}",
            "detail": " · ".join(det_parts),
            "delta": round(p_delta, 2),
        })
    for nh in nadi_hits_all[:3]:
        ov_b3_audit.append({
            "label": f"Nadi ±3° ({nh['aspect']})",
            "detail": nh["label"].replace("Nadi ±3°: ", ""),
            "delta": nh["delta"],
        })
    ov_b3_pts = round(max(0.0, min(25.0, sum(float(x["delta"]) for x in ov_b3_audit))), 2)
    ov_b3_sub = round(_clamp(ov_b3_pts / 25.0 * 100.0), 1)

    ov_vl_lord = RASHI_LORDS[varsha_lagna]
    ov_vl_pct = round(_get_planet_strength_pct(ov_vl_lord), 1)
    ov_vl_h = graha_houses.get(ov_vl_lord, 1)
    ov_vl_delta = 1.5 if ov_vl_pct >= 100.0 else (-0.75 if ov_vl_h in (6, 8, 12) else 0.25)
    ov_m_vh = varshaphal_report.muntha_house_from_varsha_lagna
    ov_m_delta = 1.75 if ov_m_vh in (1, 4, 5, 7, 9, 10, 11) else (-1.75 if ov_m_vh in (6, 8, 12) else 0.5)
    ov_vs_pct = round(_get_planet_strength_pct(varsheshwara), 1) if varsheshwara in grahas else 75.0
    ov_vs_delta = 1.5 if ov_vs_pct >= 100.0 else 0.25
    ov_md_delta = 0.0
    ov_md_det = "None active"
    if active_mudda_lord and active_mudda_lord in grahas:
        ov_md_pct = round(_get_planet_strength_pct(active_mudda_lord), 1)
        ov_md_delta = 0.75 if ov_md_pct >= 100.0 else 0.25
        ov_md_det = f"{active_mudda_lord.title()} ({ov_md_pct}% Shadbala)"
    ov_b4_audit: List[Dict[str, Any]] = [
        {"label": "Neutral Baseline", "detail": "Starting Varshaphal budget (50% of 15 pts)", "delta": 7.5},
        {"label": "Varsha Lagna & Lord", "detail": f"{RASHIS[varsha_lagna - 1]} · Lord {ov_vl_lord.title()} ({ov_vl_pct}% Shadbala, H{ov_vl_h})", "delta": round(ov_vl_delta, 2)},
        {"label": "Muntha Placement", "detail": f"Muntha {varshaphal_report.muntha_name} in H{ov_m_vh} (Varsha)", "delta": round(ov_m_delta, 2)},
        {"label": "Varsheshwara (Year Lord)", "detail": f"{varsheshwara.title()} ({ov_vs_pct}% Shadbala)", "delta": round(ov_vs_delta, 2)},
        {"label": "Active Mudda Dasha", "detail": ov_md_det, "delta": round(ov_md_delta, 2)},
    ]
    ov_b4_pts = round(max(0.0, min(15.0, sum(float(x["delta"]) for x in ov_b4_audit))), 2)
    ov_b4_sub = round(_clamp(ov_b4_pts / 15.0 * 100.0), 1)
    overview_summary = {
        "house": 0,
        "bhavat_bhavam_house": 0,
        "bhavesha": RASHI_LORDS[asc_rashi],
        "sthira_karakas": ["sun", "jupiter"],
        "domain_varga": "D9",
        "label": "Overview",
        "label_hi": "समग्र विश्लेषण",
        "bphs_name": "Samagra Kundali Synthesis",
        "bphs_citation": "BPHS Synthesis (12 Bhavas · 5 Natal + 4 Timing Pillars)",
        "natal_promise_pct": ov_natal,
        "timing_favorability_pct": ov_timing,
        "timing_risk_pct": round(100.0 - ov_timing, 1),
        "timing_status": localize_term(
            "Favorable Window" if ov_timing >= 65 else ("Mixed / Selective" if ov_timing >= 45 else "Caution / High Friction"),
            lang,
        ),
        "natal_breakdown": {
            "bhava_strength": {
                "weight": 25,
                "sub_score": round(sum(life_area_scores[str(h)]["natal_breakdown"]["bhava_strength"]["sub_score"] for h in range(1, 13)) / 12.0, 1),
                "points": round(sum(life_area_scores[str(h)]["natal_breakdown"]["bhava_strength"]["points"] for h in range(1, 13)) / 12.0, 2),
                "reasons": [
                    f"सबसे मजबूत क्षेत्र: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['hi'] for h in top_natal)}."
                    if lang == "hi"
                    else f"Strongest promise pillars: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['short'] for h in top_natal)}."
                ],
                "score_reasons": [
                    f"Top Natal Bhavas: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['short'] for h in top_natal)}.",
                    f"Weighted average across 12 Bhavas based on Bhava Bala, Bhavdrishti, and Chalit occupancy.",
                ],
            },
            "bhavesha_strength": {
                "weight": 25,
                "sub_score": round(sum(life_area_scores[str(h)]["natal_breakdown"]["bhavesha_strength"]["sub_score"] for h in range(1, 13)) / 12.0, 1),
                "points": round(sum(life_area_scores[str(h)]["natal_breakdown"]["bhavesha_strength"]["points"] for h in range(1, 13)) / 12.0, 2),
                "reasons": [
                    f"लग्नेश {localize_term(RASHI_LORDS[asc_rashi].title(), 'hi')} का षड्बल {_get_planet_strength_pct(RASHI_LORDS[asc_rashi]):.0f}% (भाव {grahas[RASHI_LORDS[asc_rashi]].house} में)."
                    if lang == "hi"
                    else f"Lagna Lord {RASHI_LORDS[asc_rashi].title()} at {_get_planet_strength_pct(RASHI_LORDS[asc_rashi]):.0f}% Shadbala in H{grahas[RASHI_LORDS[asc_rashi]].house}."
                ],
                "score_reasons": [
                    f"Lagna Lord {RASHI_LORDS[asc_rashi].title()}: {_get_planet_strength_pct(RASHI_LORDS[asc_rashi]):.0f}% Shadbala in H{grahas[RASHI_LORDS[asc_rashi]].house}.",
                    "Combines Bhavapati Shadbala %, Panchadha Maitri dignity, and Ishta/Kashta Phala.",
                ],
            },
            "sthira_karaka_strength": {
                "weight": 20,
                "sub_score": round(sum(life_area_scores[str(h)]["natal_breakdown"]["sthira_karaka_strength"]["sub_score"] for h in range(1, 13)) / 12.0, 1),
                "points": round(sum(life_area_scores[str(h)]["natal_breakdown"]["sthira_karaka_strength"]["points"] for h in range(1, 13)) / 12.0, 2),
                "reasons": [
                    f"गुरु {_get_planet_strength_pct('jupiter'):.0f}% · शुक्र {_get_planet_strength_pct('venus'):.0f}% · सूर्य {_get_planet_strength_pct('sun'):.0f}%."
                    if lang == "hi"
                    else f"Jupiter {_get_planet_strength_pct('jupiter'):.0f}% · Venus {_get_planet_strength_pct('venus'):.0f}% · Sun {_get_planet_strength_pct('sun'):.0f}%."
                ],
                "score_reasons": [
                    f"Jupiter {_get_planet_strength_pct('jupiter'):.0f}% · Venus {_get_planet_strength_pct('venus'):.0f}% · Sun {_get_planet_strength_pct('sun'):.0f}%.",
                    f"Moon {_get_planet_strength_pct('moon'):.0f}% · Mars {_get_planet_strength_pct('mars'):.0f}% · Mercury {_get_planet_strength_pct('mercury'):.0f}% · Saturn {_get_planet_strength_pct('saturn'):.0f}%.",
                ],
            },
            "nakshatra_varga": {
                "weight": 15,
                "sub_score": round(sum(life_area_scores[str(h)]["natal_breakdown"]["nakshatra_varga"]["sub_score"] for h in range(1, 13)) / 12.0, 1),
                "points": round(sum(life_area_scores[str(h)]["natal_breakdown"]["nakshatra_varga"]["points"] for h in range(1, 13)) / 12.0, 2),
                "reasons": [
                    "नक्षत्र स्वामी और मुख्य वर्ग चार्ट (D2/D4/D7/D9/D10/D20) की जांच की गई।"
                    if lang == "hi"
                    else "Cross-checked Nakshatra dispositors & primary domain Vargas (D2/D4/D7/D9/D10/D20)."
                ],
                "score_reasons": ["Cross-checked each Bhavapati's Nakshatra dispositor & domain Varga dignity (D2, D4, D7, D9, D10, D20)."],
            },
            "ashtakavarga_capacity": {
                "weight": 15,
                "sub_score": round(sum(life_area_scores[str(h)]["natal_breakdown"]["ashtakavarga_capacity"]["sub_score"] for h in range(1, 13)) / 12.0, 1),
                "points": round(sum(life_area_scores[str(h)]["natal_breakdown"]["ashtakavarga_capacity"]["points"] for h in range(1, 13)) / 12.0, 2),
                "reasons": [
                    f"सबसे मजबूत SAV भाव: {top_sav_str.replace('H', 'भाव ')}."
                    if lang == "hi"
                    else f"Peak SAV houses: {top_sav_str}."
                ],
                "score_reasons": [f"Peak SAV houses: {top_sav_str}.", "Combines House SAV capacity (65%) + Bhavapati Natal BAV (35%)."],
            },
        },
        "timing_breakdown": {
            "vimshottari_dasha": {
                "weight": 45,
                "sub_score": round(sum(life_area_scores[str(h)]["timing_breakdown"]["vimshottari_dasha"]["sub_score"] for h in range(1, 13)) / 12.0, 1),
                "points": round(sum(life_area_scores[str(h)]["timing_breakdown"]["vimshottari_dasha"]["points"] for h in range(1, 13)) / 12.0, 2),
                "reasons": [f"Top active houses right now: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['short'] for h in top_timing)}."],
                "score_reasons": [
                    f"Active Chain: {' > '.join(str(c.get('planet', '')).title() for c in vim_chain[:3])}",
                    f"Top active houses: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['short'] for h in top_timing)}.",
                ],
            },
            "secondary_dashas": {
                "weight": 15,
                "sub_score": round(sum(life_area_scores[str(h)]["timing_breakdown"]["secondary_dashas"]["sub_score"] for h in range(1, 13)) / 12.0, 1),
                "points": round(sum(life_area_scores[str(h)]["timing_breakdown"]["secondary_dashas"]["points"] for h in range(1, 13)) / 12.0, 2),
                "reasons": [f"Chara: {' > '.join(c.get('raw_name', '') for c in cha_chain[:2])} · Yogini: {' > '.join(y.get('raw_name', '') for y in yog_chain[:2])}."],
                "score_reasons": [
                    f"Jaimini Chara: {' > '.join(c.get('raw_name', '') for c in cha_chain[:3])}",
                    f"Yogini Dasha: {' > '.join(y.get('raw_name', '') for y in yog_chain[:3])}",
                ],
            },
            "gochar_transit_bav": {
                "weight": 25,
                "sub_score": ov_b3_sub,
                "points": ov_b3_pts,
                "reasons": [
                    f"Sade Sati: {sade_sati_label}. Caution focus: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['short'] for h in caution_houses)}."
                ],
                "score_reasons": [
                    f"{x['label']}: {x['detail']} ({'+' if x['delta'] > 0 else ''}{x['delta']:.2f} pts)"
                    for x in ov_b3_audit
                ],
                "audit_items": ov_b3_audit,
            },
            "varshaphal_alignment": {
                "weight": 15,
                "sub_score": ov_b4_sub,
                "points": ov_b4_pts,
                "reasons": [
                    f"Varsha Lagna {RASHIS[varsha_lagna - 1]} · Muntha {varshaphal_report.muntha_name} (H{varshaphal_report.muntha_house_from_varsha_lagna}) · Varsheshwara {varsheshwara.title()}."
                ],
                "score_reasons": [
                    f"{x['label']}: {x['detail']} ({'+' if x['delta'] > 0 else ''}{x['delta']:.2f} pts)"
                    for x in ov_b4_audit
                ],
                "audit_items": ov_b4_audit,
            },
        },
        "favorable_alerts": (vim_insights.get("favorable_fruits") or [])[:4],
        "caution_alerts": (vim_insights.get("caution_warnings") or [])[:4],
        "bphs_significations": [
            (
                f"प्रमुख जन्म क्षेत्र: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['hi'] for h in top_natal)}"
                if lang == "hi"
                else f"Top Natal Areas: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['short'] for h in top_natal)}"
            ),
            (
                f"सर्वोत्तम गोचर/दशा क्षेत्र: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['hi'] for h in top_timing)}"
                if lang == "hi"
                else f"Peak Timing Areas: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['short'] for h in top_timing)}"
            ),
            (
                f"सावधानी क्षेत्र: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['hi'] for h in caution_houses)}"
                if lang == "hi"
                else f"Monitor Caution: {', '.join(HOUSE_LIFE_AREA_LABELS[h]['short'] for h in caution_houses)}"
            ),
        ],
    }
    overview_summary["natal_promise_pct"] = round(
        sum(float(p["points"]) for p in overview_summary["natal_breakdown"].values()),
        1,
    )
    overview_summary["timing_favorability_pct"] = round(
        sum(float(p["points"]) for p in overview_summary["timing_breakdown"].values()),
        1,
    )
    overview_summary["timing_risk_pct"] = round(100.0 - overview_summary["timing_favorability_pct"], 1)

    # 7. Timing & Varshaphal Strip
    timing_strip = {
        "target_datetime": t_dt.isoformat(),
        "vimshottari": {
            "system": "vimshottari",
            "chain": vim_chain[:4],
            "insights": vim_insights,
        },
        "chara": {
            "system": "chara",
            "chain": cha_chain[:3],
            "insights": cha_insights,
        },
        "yogini": {
            "system": "yogini",
            "chain": yog_chain[:3],
            "insights": yog_insights,
        },
        "varshaphal": {
            "target_year": t_dt.year,
            "varsha_lagna_rashi": varsha_lagna,
            "varsha_lagna_name": RASHIS[varsha_lagna - 1],
            "muntha_rashi": varshaphal_report.muntha_rashi,
            "muntha_name": varshaphal_report.muntha_name,
            "muntha_house": varshaphal_report.muntha_house_from_varsha_lagna,
            "varsheshwara": varsheshwara,
            "active_mudda_lord": active_mudda_lord,
            "top_tajika_yogas": [
                {"name": y.yoga_name, "planets": [y.planet1, y.planet2], "effect": f"{y.category}: {y.explanation}"}
                for y in varshaphal_report.tajika_yogas[:4]
            ],
        },
        "sade_sati_status": sade_sati_label,
        "double_transits": list(double_transit_by_house.keys()),
        "transit_location": {"lat": t_lat, "lon": t_lon, "tz": t_tz},
    }

    # 8. Birth Panchanga (5-Limb Birth DNA — BPHS Ch. 3)
    import zoneinfo
    birth_tz_obj = zoneinfo.ZoneInfo(active_tz or "Asia/Kolkata")
    birth_tz_abbr = dt_utc.astimezone(birth_tz_obj).tzname() or active_tz
    birth_panch = calculate_comprehensive_panchanga(
        dt_utc=dt_utc,
        lat=lat,
        lon=lon,
        tz_str=active_tz or "Asia/Kolkata",
        natal_moon_nakshatra=grahas["moon"].nakshatra,
        natal_moon_rashi=grahas["moon"].rashi,
    )
    tithi_idx = birth_panch.tithi.index
    tithi_lord_cycle = ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu"]
    if tithi_idx == 15:
        tithi_lord = "Moon"
    elif tithi_idx == 30:
        tithi_lord = "Rahu"
    else:
        tithi_lord = tithi_lord_cycle[(((tithi_idx - 1) % 15)) % 8]
    vara_lord = WEEKDAY_LORDS[birth_panch.vara.index].title()
    moon_g = grahas["moon"]

    birth_panchanga = {
        "tithi_name_en": birth_panch.tithi.name_en,
        "tithi_name_hi": birth_panch.tithi.name_hi,
        "tithi_lord": tithi_lord,
        "vara_name_en": birth_panch.vara.name_en,
        "vara_name_hi": birth_panch.vara.name_hi,
        "vara_lord": vara_lord,
        "nakshatra_name_en": birth_panch.nakshatra.name_en,
        "nakshatra_name_hi": birth_panch.nakshatra.name_hi,
        "nakshatra_pada": moon_g.pada,
        "nakshatra_lord": moon_g.nakshatra_lord.title(),
        "yoga_name_en": birth_panch.yoga.name_en,
        "yoga_name_hi": birth_panch.yoga.name_hi,
        "karana_name_en": birth_panch.karana.name_en,
        "karana_name_hi": birth_panch.karana.name_hi,
        "sunrise_local": birth_panch.solar_times.sunrise_local,
        "sunset_local": birth_panch.solar_times.sunset_local,
        "tz_abbr": birth_tz_abbr,
    }

    if lang == "hi":
        overview_summary["bphs_name"] = "समग्र द्वादश भाव एवं ग्रह समेकन"
        for area in [overview_summary] + list(life_area_scores.values()):
            for pill in (area.get("timing_breakdown") or {}).values():
                for it in pill.get("audit_items") or []:
                    if "label" in it:
                        it["label"] = localize_term(it["label"], "hi")

    return {
        "target_datetime": t_dt.isoformat(),
        "birth_panchanga": birth_panchanga,
        "overview": overview_summary,
        "life_areas": life_area_scores,
        "graha_crux": graha_crux_rows,
        "bhava_crux": house_crux_rows,
        "timing_strip": timing_strip,
        "charts": {
            "d1": chart_state.model_dump(),
            "chalit_houses": chalit_house_by_planet,
            "shifted_planets": [sp.planet for sp in bhava_chalit.shifted_planets if sp.shifted],
            "sav": ashtakavarga.sav,
            "bav_by_planet": {
                p: list(ashtakavarga.planets[p].bav)
                for p in ashtakavarga.planets
            },
            "shodashavarga": {
                k: v.model_dump() for k, v in varga_state.charts.items()
            },
            "transits": transit_state.model_dump(),
        },
    }
