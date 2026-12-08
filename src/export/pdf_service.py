"""Server-Side Paginated Print & PDF Generator using Playwright (Headless Chromium).

Implements:
- 3 Presets: BASIC (~3-5 pages), CUSTOM (modular checklist), and ALL (exhaustive default).
- Flat paginated document layout with CSS @page (A4), page-break rules, repeating headers and footers.
- Non-overlapping vector charts (North/South Indian SVG) for D1, D9, and all 16 divisional charts.
- Parity with all Workbench UI tabs: Panchang, Bhavas, Chalit, Vargas, Vimshopaka, Dashas (Vimshottari/Yogini/Chara/Ashtottari),
  Ashtakavarga (SAV, BAV per planet incl. Lagna, Prastara, Shodhana, Shodhya Pinda, SAV/BAV North charts),
  Strength (Shadbala, Bhava Bala, Ishta/Kashta), Yogas & Doshas, Special Chakras (Sarvatobhadra 9x9, Kota),
  Transits (9 planets at as-of date), Sade Sati, Avakhada, Matching, and Varshaphal (Mudda Dasha sun_fixed).
- Names without raw codes, underscores, or '4 (4)'.
- PDF generated via Playwright headless Chromium page.pdf() with media="print" and font loading.
- Standalone HTML styling with max-width: 210mm, >=16mm padding, and screen background.
- Row-count safeguard: refuses PDF with >5,000 dasha rows and directs to CSV.
"""

import os
import math
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Tuple
from dateutil import parser as dt_parser
import fitz  # PyMuPDF
from playwright.sync_api import sync_playwright
import zoneinfo

from src.astro.core import AstroEngine
from src.astro.constants import RASHIS, NAKSHATRAS

CHROMIUM_MISSING_MESSAGE = (
    "PDF export needs Chromium. Run: uv run playwright install chromium. "
    "On a restricted network, install it on an unrestricted machine, or use "
    "the HTML export and print to PDF from the browser."
)


class ChromiumMissingError(RuntimeError):
    """Raised when Playwright Chromium (and any fallback browser) is unavailable."""

    def __init__(self, message: str = CHROMIUM_MISSING_MESSAGE) -> None:
        super().__init__(message)


def _fmt_dmy(text: Optional[str]) -> str:
    """Formats any ISO YYYY-MM-DD[T| ]... date token as DD-MM-YYYY."""
    if not text:
        return ""
    s = re.sub(r"(\d{4})-(\d{2})-(\d{2})T", r"\3-\2-\1 ", str(text))
    return re.sub(r"\b(\d{4})-(\d{2})-(\d{2})\b", r"\3-\2-\1", s)


def wrap_long_tokens(text: str, max_token_len: int = 24) -> str:
    """Wraps any unbroken word/token exceeding max_token_len with zero-width spaces (&#8203;)."""
    if not text or len(text) <= max_token_len:
        return text

    def _break_word(m):
        w = m.group(0)
        if len(w) <= max_token_len:
            return w
        chunks = [w[i:i + max_token_len] for i in range(0, len(w), max_token_len)]
        return "&#8203;".join(chunks)

    # Don't break HTML tags or existing entities
    parts = re.split(r"(<[^>]+>|&[a-zA-Z0-9#]+;)", text)
    result = []
    for part in parts:
        if part.startswith("<") or part.startswith("&"):
            result.append(part)
        else:
            result.append(re.sub(r"[^\s<>]{25,}", _break_word, part))
    return "".join(result)
from src.astro.dasha import (
    get_running_dasha,
    get_running_dasha_6_levels,
    generate_lazy_dasha_nodes,
    DashaNode,
)
from src.astro.dasha_systems import (
    compute_yogini_dasha_tree,
    check_ashtottari_applicability,
    compute_chara_dasha_tree,
)
from src.astro.vargas import build_shodashavarga_state, VARGA_NAMES
from src.astro.ashtakavarga import (
    compute_ashtakavarga,
    compute_prastara_and_bav,
    CONTRIBUTOR_NAMES,
)
from src.astro.dignity import calculate_planet_dignity
from src.astro.shadbala import calculate_shadbala
from src.astro.yogas import evaluate_yogas, evaluate_doshas
from src.astro.matching import calculate_avakhada_chakra, calculate_ashtakoota_matching
from src.astro.bhava_chalit import compute_bhava_chalit
from src.astro.transits import generate_sade_sati_timeline
from src.astro.varshaphal import calculate_varshaphal
from src.astro.chakra.sarvatobhadra import compute_sarvatobhadra_state
from src.astro.chakra.kota import compute_kota_chakra_state
from src.astro.core_chart import build_core_chart_state
from src.export.chart_svg import (
    render_north_indian_svg,
    render_south_indian_svg,
    render_ashtakavarga_north_svg,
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


def _format_dms(deg_float: float) -> str:
    d = int(deg_float)
    rem_m = abs(deg_float - d) * 60
    m = int(rem_m)
    s = int((rem_m - m) * 60)
    return f"{d}°{m:02d}'{s:02d}\""


def build_print_document_html(
    kundali_data: Dict[str, Any],
    preset: str = "basic",
    sections: Optional[List[str]] = None,
    chart_style: str = "north_indian",
    lang: str = "en",
    active_tz: str = "Asia/Kolkata",
    dasha_system: str = "vimshottari",
    dasha_depth: int = 2,
    dasha_from: Optional[str] = None,
    dasha_to: Optional[str] = None,
    vargas_requested: Optional[List[str]] = None,
    varga_methods: Optional[Dict[str, str]] = None,
    as_of_date: Optional[str] = None,
    partner_kundali_data: Optional[Dict[str, Any]] = None,
    engine: Optional[AstroEngine] = None,
) -> str:
    """Builds a complete, flat, paginated HTML document ready for Playwright A4 PDF export."""
    if engine is None:
        engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)

    dt_utc = dt_parser.parse(kundali_data["datetime_utc"])
    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)

    lat = float(kundali_data["lat"])
    lon = float(kundali_data["lon"])
    ayanamsa_id = kundali_data.get("ayanamsa_id", "lahiri")
    node_calc = kundali_data.get("node_calc", "mean_node")

    state = engine.get_state(
        dt=dt_utc,
        lat=lat,
        lon=lon,
        tz=active_tz,
        ayanamsa_id=ayanamsa_id,
        node_calc=node_calc,
    )

    graha_rashis = {p: g.rashi for p, g in state.grahas.items()}

    core = build_core_chart_state(
        dt_utc=state.datetime_utc,
        lat=lat,
        lon=lon,
        state=state,
    )

    # Resolve As-Of Date / Time (Canonical Asia/Kolkata)
    if active_tz and active_tz.lower() in ("asia/calcutta", "calcutta", "ist"):
        active_tz = "Asia/Kolkata"
    tz_obj = zoneinfo.ZoneInfo(active_tz)

    if as_of_date:
        eval_as_of = dt_parser.parse(as_of_date)
        if eval_as_of.tzinfo is None:
            eval_as_of = eval_as_of.replace(tzinfo=tz_obj)
        eval_as_of_utc = eval_as_of.astimezone(timezone.utc)
    else:
        eval_as_of_utc = datetime.now(timezone.utc)
        eval_as_of = eval_as_of_utc.astimezone(tz_obj)

    as_of_local_str = eval_as_of.strftime("%d-%m-%Y %H:%M:%S")
    as_of_header_str = f"{as_of_local_str} {active_tz} ({eval_as_of.strftime('%z')})"

    is_hi = (lang == "hi")
    native_name = kundali_data.get("name", "Native")
    birth_tz = kundali_data.get("timezone", active_tz)
    if birth_tz and birth_tz.lower() in ("asia/calcutta", "calcutta", "ist"):
        birth_tz = "Asia/Kolkata"

    def _t(en_text: str, hi_text: str) -> str:
        return hi_text if is_hi else en_text

    def _p_label(planet_key: str, short_hi: bool = False) -> str:
        key = planet_key.lower()
        en_n, hi_n = PLANET_CLEAN_NAMES.get(key, (planet_key.capitalize(), planet_key.capitalize()))
        if not is_hi:
            return planet_key.capitalize() if key != "lagna" else "Lagna"
        return hi_n.split(" (")[0] if short_hi else hi_n

    def _r_label(rashi_num: int) -> str:
        en_r, hi_r = get_clean_rashi(rashi_num)
        return hi_r if is_hi else en_r

    # Determine sections & vargas based on preset
    if preset == "basic":
        active_sections = {
            "header", "panchang", "charts", "planet_table",
            "yogas_doshas", "ashtakavarga", "strength", "dashas", "legend"
        }
        active_vargas = ["D1", "D9"]
        eff_dasha_depth = 4 if dasha_depth <= 2 else min(6, dasha_depth)
    elif preset == "all":
        active_sections = {
            "header", "panchang", "charts", "planet_table", "core_facts", "chalit", "vargas",
            "dashas", "ashtakavarga", "strength", "yogas_doshas", "chakras",
            "transits", "avakhada", "matching", "varshaphal", "legend"
        }
        active_vargas = [VARGA_NAMES[k][0] for k in sorted(VARGA_NAMES.keys())]
        eff_dasha_depth = 4 if dasha_depth <= 2 else dasha_depth
    else:  # custom
        active_sections = set(sections) if sections else {"header", "charts", "planet_table"}
        active_sections.add("header")
        active_vargas = vargas_requested if vargas_requested else ["D1", "D9"]
        eff_dasha_depth = dasha_depth

    # Sync default varga methods with live workbench & /api/v1/kundalis/{id}/vargas (Parashari D2)
    eff_methods = {
        "d2": "parashari",
        "d3": "parashari",
        "d4": "parashari",
        "d4_school": "parashari_kendra",
        "d7_school": "parashari_standard",
        "d30": "parashari",
        "d60": "parashari",
        **(varga_methods or {}),
    }

    # Precompute Shodashavarga
    shod_state = build_shodashavarga_state(
        state.ascendant_sidereal,
        {p: g.sidereal_lon for p, g in state.grahas.items()},
        methods=eff_methods,
    )

    def _render_varga_svg(v_code: str, title: str) -> str:
        chart_obj = shod_state.charts.get(v_code)
        if not chart_obj:
            return ""
        v_asc = chart_obj.ascendant_rashi
        by_h: Dict[int, List[Dict[str, Any]]] = {}
        by_r: Dict[int, List[Dict[str, Any]]] = {}
        for p_name, g_v in chart_obj.planets.items():
            r = g_v.rashi
            h = ((r - v_asc) % 12) + 1
            is_ret = state.grahas[p_name].retrograde if p_name in state.grahas else False
            p_obj = {"planet": p_name, "is_retrograde": is_ret, "degree": g_v.deg_in_varga}
            by_h.setdefault(h, []).append(p_obj)
            by_r.setdefault(r, []).append(p_obj)

        if chart_style == "south_indian":
            return render_south_indian_svg(v_asc, by_r, lang=lang, chart_title=title)
        else:
            return render_north_indian_svg(v_asc, by_h, lang=lang, chart_title=title)

    d1_svg = _render_varga_svg("D1", "D1 Rashi (जन्म कुण्डली)" if is_hi else "D1 Rashi Chart")
    d9_svg = _render_varga_svg("D9", "D9 Navamsha (नवांश कुण्डली)" if is_hi else "D9 Navamsha Chart")

    settings_line = (
        f"Ayanamsa: {state.ayanamsa_id.capitalize()} ({_format_dms(state.ayanamsa_value)}) | "
        f"Node: {node_calc.replace('_', ' ').capitalize()} | "
        f"Year Basis: 365.25d | Houses: Whole-Sign / Sripati"
    )

    html_parts = [
        "<!DOCTYPE html>",
        f"<html lang='{lang}'>",
        "<head>",
        "<meta charset='utf-8'/>",
        f"<title>Kundali Report - {native_name}</title>",
        "<style>",
        """
        @page {
            size: A4 portrait;
            margin: 15mm 15mm 15mm 15mm;
        }
        * {
            box-sizing: border-box;
            -webkit-print-color-adjust: exact !important;
            print-color-adjust: exact !important;
        }
        html, body {
            height: auto !important;
            overflow: visible !important;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans Devanagari", sans-serif;
            font-size: 8.5pt;
            line-height: 1.35;
            color: #000000;
            margin: 0;
            padding: 0;
        }
        @media screen {
            html {
                background: #e5e7eb;
            }
            body {
                background: #e5e7eb;
                padding: 24px 16px;
                display: flex;
                justify-content: center;
            }
            .document-container {
                max-width: 210mm;
                width: 100%;
                background: #ffffff;
                padding: 15mm;
                box-shadow: 0 4px 18px rgba(0, 0, 0, 0.15);
                border-radius: 4px;
                box-sizing: border-box;
                margin: 0 auto;
            }
        }
        @media print {
            body {
                background: #ffffff;
                padding: 0;
                margin: 0;
                width: 180mm !important;
                max-width: 180mm !important;
            }
            .document-container {
                max-width: 180mm !important;
                width: 180mm !important;
                padding: 0 !important;
                margin: 0 auto !important;
                box-shadow: none;
            }
        }
        h1, h2, h3, h4, .section-header, .doc-header {
            page-break-after: avoid !important;
            break-after: avoid !important;
        }
        .page-break {
            page-break-before: always;
            break-before: page;
        }
        .avoid-break {
            page-break-inside: avoid;
            break-inside: avoid;
        }
        .doc-header {
            border-bottom: 2px solid #000000;
            padding-bottom: 6px;
            margin-bottom: 10px;
            display: flex;
            justify-content: space-between;
            align-items: flex-end;
        }
        .doc-title {
            font-size: 15pt;
            font-weight: 800;
            letter-spacing: -0.5px;
            margin: 0;
        }
        .doc-subtitle {
            font-size: 8pt;
            color: #444444;
            margin: 2px 0 0 0;
        }
        .header-meta {
            text-align: right;
            font-size: 7.8pt;
            color: #333333;
        }
        .section-box {
            margin-bottom: 14px;
        }
        .section-header {
            font-size: 10pt;
            font-weight: 700;
            border-bottom: 1px solid #000000;
            padding-bottom: 2px;
            margin-bottom: 6px;
            letter-spacing: 0.3px;
            display: flex;
            justify-content: space-between;
        }
        .section-footer {
            font-size: 7.2pt;
            color: #555555;
            margin-top: 3px;
            border-top: 1px dotted #cccccc;
            padding-top: 2px;
            font-style: italic;
        }
        table.data-table {
            width: 100% !important;
            max-width: 100% !important;
            table-layout: auto !important;
            border-collapse: collapse;
            font-size: 8.5pt;
            overflow-wrap: anywhere;
            word-break: normal;
            hyphens: none;
            margin-bottom: 6px;
        }
        table.data-table.wide-table {
            font-size: 8pt !important;
        }
        table.data-table thead {
            display: table-header-group !important;
        }
        table.data-table thead tr {
            page-break-inside: avoid !important;
            break-inside: avoid !important;
        }
        table.data-table tr {
            page-break-inside: avoid !important;
            break-inside: avoid !important;
        }
        table.data-table th {
            background-color: #f2f2f2;
            color: #000000;
            font-weight: 700;
            text-align: left;
            padding: 2.5px 3.5px;
            border: 1px solid #333333;
            overflow-wrap: anywhere !important;
            word-break: break-word !important;
            max-width: 100% !important;
            hyphens: none;
        }
        .cell, table.data-table td {
            padding: 2.5px 3.5px;
            border: 1px solid #333333;
            color: #000000;
            overflow-wrap: anywhere !important;
            word-break: break-word !important;
            max-width: 100% !important;
            hyphens: none;
        }
        table.data-table th:first-child,
        table.data-table td:first-child {
            min-width: 50px;
        }
        .charts-row {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
            margin-bottom: 8px;
            max-width: 100% !important;
        }
        .chart-card {
            border: 1px solid #000000;
            padding: 6px;
            background: #ffffff;
            text-align: center;
            page-break-inside: avoid;
            break-inside: avoid;
            max-width: 100% !important;
            box-sizing: border-box !important;
        }
        .chart-card svg, svg {
            max-width: 100% !important;
            height: auto !important;
            display: block;
            margin: 0 auto;
        }
        .chart-caption {
            font-size: 8.5pt;
            font-weight: 700;
            margin-bottom: 3px;
        }
        .badge {
            display: inline-block;
            padding: 1px 4px;
            font-size: 7pt;
            font-weight: 700;
            border: 1px solid #000000;
            border-radius: 3px;
            white-space: nowrap !important;
        }
        .badge-status-active,
        .badge-status-present {
            background-color: #d4edda;
            color: #0f5132;
            border-color: #a3cfbb;
        }
        .badge-status-absent {
            background-color: #f8d7da;
            color: #721c24;
            border-color: #f1aeb5;
        }
        .badge-status-cancelled {
            background-color: #e2e3e5;
            color: #383d41;
            border-color: #c6c8ca;
        }
        table.data-table.yoga-dosha-table {
            table-layout: fixed !important;
            width: 100% !important;
        }
        table.data-table.yoga-dosha-table th.status-cell,
        table.data-table.yoga-dosha-table td.status-cell {
            white-space: nowrap !important;
            word-break: normal !important;
            overflow-wrap: normal !important;
            text-align: center !important;
        }
        .settings-bar {
            background: #f7f7f7;
            border: 1px solid #cccccc;
            padding: 4px 6px;
            font-size: 7.2pt;
            color: #333333;
            margin-bottom: 10px;
            display: flex;
            justify-content: space-between;
            flex-wrap: wrap;
        }
        """,
        "</style>",
        "</head>",
        "<body>",
        "<div class='document-container'>",
    ]

    # SECTION 1: HEADER
    if "header" in active_sections:
        b_dt_str = _fmt_dmy(kundali_data.get("local_datetime", str(state.datetime_local)))
        lat_str = f"{abs(lat):.4f}° {'N' if lat >= 0 else 'S'}"
        lon_str = f"{abs(lon):.4f}° {'E' if lon >= 0 else 'W'}"
        pre_1906_setting = kundali_data.get("pre_1906_setting", "local_mean_time")
        time_source = kundali_data.get("time_source")

        pre_rule_div = ""
        if dt_utc.year < 1906:
            if pre_1906_setting == "railway_time":
                pre_rule_str = "Madras Railway Time (+05:21:00)"
            else:
                pre_rule_str = f"LMT from longitude ({state.utc_offset_used})"
            if time_source:
                pre_rule_str += f" [Source: {time_source}]"
            pre_rule_div = f"    <div><strong>Time Standard:</strong> {pre_rule_str}</div>"

        settings_line_display = (
            f"अयनांश: {state.ayanamsa_id.capitalize()} ({_format_dms(state.ayanamsa_value)}) | "
            f"राहु/केतु: {'स्पष्ट' if node_calc == 'true_node' else 'मध्यम'} | "
            f"वर्ष आधार: 365.25 दिन | भाव: पूर्ण राशि / श्रीपति"
        ) if is_hi else settings_line

        html_parts.extend([
            "<header class='doc-header avoid-break'>",
            "  <div>",
            f"    <h1 class='doc-title'>{native_name}</h1>",
            f"    <p class='doc-subtitle'>{_t('Vedic Horoscopic Comprehensive Report', 'वैदिक कुण्डली विवरण')}</p>",
            "  </div>",
            "  <div class='header-meta'>",
            f"    <div><strong>{_t('Birth Time:', 'जन्म समय:')}</strong> {b_dt_str} {state.utc_offset_used} ({birth_tz})</div>",
            f"    <div><strong>{_t('Location:', 'स्थान:')}</strong> {lat_str}, {lon_str}</div>",
            f"{pre_rule_div}" if pre_rule_div else "",
            f"    <div><strong>{_t('Report As-Of:', 'रिपोर्ट दिनांक:')}</strong> {as_of_header_str}</div>",
            "  </div>",
            "</header>",
            f"<div class='settings-bar'><span>{settings_line_display}</span><span><strong>{_t('Display Timezone:', 'प्रदर्शित समयक्षेत्र:')}</strong> {active_tz}</span></div>",
        ])

    footer_line = (
        f"अयनांश: {state.ayanamsa_id.capitalize()} ({_format_dms(state.ayanamsa_value)}) | "
        f"राहु/केतु: {'स्पष्ट' if node_calc == 'true_node' else 'मध्यम'} | वर्ष आधार: 365.25 दिन"
    ) if is_hi else settings_line

    # SECTION 2: PANCHANGA (Clean human names, English + Hindi)
    if "panchang" in active_sections:
        p = state.panchanga
        m = state.grahas["moon"]
        t_en, t_hi = get_clean_tithi(p.tithi_idx)
        v_en, v_hi = get_clean_vara(p.vara_idx)
        y_en, y_hi = get_clean_yoga(p.yoga_idx)
        k_en, k_hi = get_clean_karana(p.karana_idx)
        nak_en, nak_hi = get_clean_nakshatra(m.nakshatra)
        paksha_str = _t(f"{p.tithi_paksha.capitalize()} Paksha", "शुक्ल पक्ष" if p.tithi_paksha.lower() == "shukla" else "कृष्ण पक्ष")

        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Vedic Panchanga (At birth)', 'वैदिक पंचांग (जन्म कालीन)')}</span></div>",
            "  <table class='data-table'>",
            "    <colgroup><col style='width: 25%;'><col style='width: 35%;'><col style='width: 40%;'></colgroup>",
            f"    <thead><tr><th>{_t('Limb', 'अंग')}</th><th>{_t('Name', 'नाम')}</th><th>{_t('Details', 'विवरण')}</th></tr></thead>",
            "    <tbody>",
            f"      <tr><td><strong>{_t('Tithi (तिथि)', 'तिथि')}</strong></td><td>{t_hi if is_hi else f'{t_en} ({t_hi})'}</td><td>{p.tithi_fraction * 100:.1f}% {_t('elapsed', 'व्यतीत')} ({paksha_str})</td></tr>",
            f"      <tr><td><strong>{_t('Vara (वार)', 'वार')}</strong></td><td>{v_hi if is_hi else f'{v_en} ({v_hi})'}</td><td>{_t('Day Lord:', 'दिन स्वामी:')} {_p_label(p.vara_name, short_hi=True)}</td></tr>",
            f"      <tr><td><strong>{_t('Nakshatra (नक्षत्र)', 'नक्षत्र')}</strong></td><td>{nak_hi if is_hi else f'{nak_en} ({nak_hi})'}</td><td>{_t('Lord:', 'स्वामी:')} {_p_label(m.nakshatra_lord, short_hi=True)} ({_t('Pada', 'पद')} {m.pada})</td></tr>",
            f"      <tr><td><strong>{_t('Yoga (योग)', 'योग')}</strong></td><td>{y_hi if is_hi else f'{y_en} ({y_hi})'}</td><td>{_t('Index', 'क्रम')} #{p.yoga_idx}</td></tr>",
            f"      <tr><td><strong>{_t('Karana (करण)', 'करण')}</strong></td><td>{k_hi if is_hi else f'{k_en} ({k_hi})'}</td><td>{_t('Half-tithi', 'अर्ध-तिथि')} #{p.karana_idx}</td></tr>",
            f"      <tr><td><strong>{_t('Ayanamsa', 'अयनांश')}</strong></td><td>{state.ayanamsa_id.capitalize()}</td><td>{_format_dms(state.ayanamsa_value)}</td></tr>",
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 3: CORE CHARTS (D1 & D9)
    if "charts" in active_sections:
        asc_r = _r_label(state.ascendant_rashi)
        d9_asc_r = _r_label(shod_state.charts["D9"].ascendant_rashi) if "D9" in shod_state.charts else ""
        style_display = _t(
            chart_style.replace("_", " ").capitalize(),
            "उत्तर भारतीय" if chart_style == "north_indian" else "दक्षिण भारतीय",
        )
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Core Divisional Charts', 'प्रमुख कुण्डली चक्र (D1 एवं D9)')}</span><span>{_t('Style:', 'शैली:')} {style_display}</span></div>",
            "  <div class='charts-row'>",
            "    <div class='chart-card'>",
            f"      <div class='chart-caption'>{_t(f'D1 Rashi ({asc_r} Lagna)', f'D1 लग्न कुण्डली ({asc_r} लग्न)')}</div>",
            f"      {d1_svg}",
            "    </div>",
            "    <div class='chart-card'>",
            f"      <div class='chart-caption'>{_t(f'D9 Navamsha ({d9_asc_r} Lagna)', f'D9 नवांश कुण्डली ({d9_asc_r} लग्न)')}</div>",
            f"      {d9_svg}",
            "    </div>",
            "  </div>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 4: PLANETARY POSITIONS TABLE (Clean Dignity names)
    if "planet_table" in active_sections:
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Planetary Positions & Dignity', 'ग्रह स्थिति एवं बल विवरण')}</span></div>",
            "  <table class='data-table wide-table' style='table-layout: fixed;'>",
            "    <colgroup><col style='width: 14%;'><col style='width: 13%;'><col style='width: 12%;'><col style='width: 11%;'><col style='width: 15%;'><col style='width: 6%;'><col style='width: 11%;'><col style='width: 12%;'><col style='width: 6%;'></colgroup>",
            f"    <thead><tr><th>{_t('Planet', 'ग्रह')}</th><th>{_t('Sign', 'राशि')}</th><th>{_t('Longitude', 'रेखांश')}</th><th>{_t('Deg in Sign', 'राशि अंश')}</th><th>{_t('Nakshatra', 'नक्षत्र')}</th><th>{_t('Pada', 'पद')}</th><th>{_t('Speed', 'गति')}</th><th>{_t('Dignity', 'बल / अवस्था')}</th><th>{_t('Flags', 'संकेत')}</th></tr></thead>",
            "    <tbody>",
        ])

        asc_r_name = _r_label(state.ascendant_rashi)
        html_parts.append(
            f"<tr><td><strong>{_t('Ascendant', 'लग्न (Ascendant)')}</strong></td>"
            f"<td>{wrap_long_tokens(asc_r_name)}</td><td>{_format_dms(state.ascendant_sidereal)}</td><td>{state.ascendant_deg_dms}</td>"
            f"<td>—</td><td>—</td><td>—</td><td>—</td><td><span class='badge'>H1</span></td></tr>"
        )

        for p_name in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]:
            g = state.grahas[p_name]
            p_en, p_hi = PLANET_CLEAN_NAMES.get(p_name, (p_name.capitalize(), ""))
            p_label = p_hi.split(" (")[0] if is_hi else p_en
            r_label = _r_label(g.rashi)
            d_info = core.dignities.get(p_name)
            d_en, d_hi = get_clean_dignity(d_info.dignity if d_info else "neutral")
            d_clean = d_hi if is_hi else d_en
            nak_en, nak_hi = get_clean_nakshatra(g.nakshatra)
            nak_label = nak_hi if is_hi else nak_en
            flags = []
            if g.retrograde: flags.append("R")
            if g.combust: flags.append("C")
            if g.vargottama: flags.append("V")
            flag_str = f"<span class='badge'>{' '.join(flags)}</span>" if flags else "—"

            html_parts.append(
                f"<tr><td><strong>{wrap_long_tokens(p_label)}</strong></td><td>{wrap_long_tokens(r_label)}</td>"
                f"<td>{_format_dms(g.sidereal_lon)}</td><td>{g.deg_dms}</td>"
                f"<td>{wrap_long_tokens(nak_label)}</td><td>{g.pada}</td>"
                f"<td>{g.speed:+.3f}°/d</td><td>{wrap_long_tokens(d_clean)}</td>"
                f"<td>{flag_str}</td></tr>"
            )

        html_parts.extend([
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 5: CORE CHART FACTS (Special Lagnas, Upagrahas, Karakas, Arudhas)
    if "core_facts" in active_sections:
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Special Lagnas, Upagrahas, Karakas & Arudha Padas', 'विशेष लग्न, उपग्रह, चरकारक एवं आरूढ़ पद')}</span></div>",
            "  <table class='data-table wide-table' style='table-layout: fixed;'>",
            "    <colgroup><col style='width: 14%;'><col style='width: 18%;'><col style='width: 8%;'><col style='width: 17%;'><col style='width: 13%;'><col style='width: 30%;'></colgroup>",
            f"    <thead><tr><th>{_t('Category', 'वर्ग')}</th><th>{_t('Point Name', 'बिन्दु')}</th><th>{_t('Symbol', 'संकेत')}</th><th>{_t('Sign', 'राशि')}</th><th>{_t('Degree', 'अंश')}</th><th>{_t('Lord / Signification', 'स्वामी / कारकत्व')}</th></tr></thead>",
            "    <tbody>",
        ])

        # Special Lagnas
        for item in list(core.special_lagnas.items.values())[:4]:
            r_str = _r_label(item.rashi)
            html_parts.append(f"<tr><td>{_t('Special Lagna', 'विशेष लग्न')}</td><td>{wrap_long_tokens(item.name)}</td><td><strong>{item.symbol}</strong></td><td>{wrap_long_tokens(r_str)}</td><td>{item.deg_dms}</td><td>{wrap_long_tokens(_p_label(item.rashi_lord, short_hi=True))}</td></tr>")

        # Upagrahas
        for item in list(core.upagrahas.items.values())[:4]:
            r_str = _r_label(item.rashi)
            html_parts.append(f"<tr><td>{_t('Upagraha', 'उपग्रह')}</td><td>{wrap_long_tokens(item.name)}</td><td><strong>{item.symbol}</strong></td><td>{wrap_long_tokens(r_str)}</td><td>{item.deg_dms}</td><td>{wrap_long_tokens(_p_label(item.rashi_lord, short_hi=True))}</td></tr>")

        # Jaimini Karakas
        active_k = core.karakas_7.assignments[:4]
        for k in active_k:
            html_parts.append(f"<tr><td>{_t('Jaimini Karaka', 'जैमिनी कारक')}</td><td>{wrap_long_tokens(k.name)}</td><td><strong>{k.symbol}</strong></td><td>{_p_label(k.planet, short_hi=True)}</td><td>{k.deg_dms}</td><td>{wrap_long_tokens(k.signification)}</td></tr>")

        # Arudha Padas (AL, UL, A2, A7)
        for h_num in [1, 12, 2, 7]:
            ar = core.arudhas.arudhas[h_num]
            r_str = _r_label(ar.rashi)
            html_parts.append(f"<tr><td>{_t('Arudha Pada', 'आरूढ़ पद')}</td><td>{wrap_long_tokens(ar.name)}</td><td><strong>{ar.symbol}</strong></td><td>{wrap_long_tokens(r_str)}</td><td>H{ar.house_from_lagna}</td><td>{wrap_long_tokens(ar.signification)}</td></tr>")

        html_parts.extend([
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 6: BHAVA CHALIT
    if "chalit" in active_sections:
        graha_lons = {p: g.sidereal_lon for p, g in state.grahas.items()}
        graha_ws = {p: ((g.rashi - state.ascendant_rashi) % 12) + 1 for p, g in state.grahas.items()}
        from src.astro.time_utils import datetime_to_jd
        jd_val = datetime_to_jd(dt_utc)
        chalit = compute_bhava_chalit(
            jd_ut=jd_val,
            lat=lat,
            lon=lon,
            ayanamsa_val=state.ayanamsa_value,
            graha_longitudes=graha_lons,
            graha_whole_sign_houses=graha_ws,
        )
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Sripati Bhava Chalit Cusps & Spans', 'भाव चलित चक्र (श्रीपति भाव स्पष्ट)')}</span></div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('House', 'भाव')}</th><th>{_t('Starting Degree', 'आरम्भ अंश')}</th><th>{_t('Madhya (Cusp)', 'भाव मध्य')}</th><th>{_t('Ending Degree', 'अन्त अंश')}</th><th>{_t('Planets in Chalit', 'चलित स्थिति ग्रह')}</th></tr></thead>",
            "    <tbody>",
        ])
        for ch in chalit.houses:
            occ_list = ", ".join(_p_label(p, short_hi=True) for p in ch.occupants) if ch.occupants else "—"
            html_parts.append(
                f"<tr><td><strong>{_t(f'House {ch.house}', f'भाव {ch.house}')}</strong></td>"
                f"<td>{ch.start_dms}</td>"
                f"<td><strong>{ch.madhya_dms}</strong></td>"
                f"<td>{ch.end_dms}</td>"
                f"<td>{occ_list}</td></tr>"
            )
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 7: DIVISIONAL CHARTS (VARGAS D1..D60) & VIMSHOPAKA BALA
    if "vargas" in active_sections and len(active_vargas) > 0:
        html_parts.extend([
            "<div class='section-box page-break'>",
            f"  <div class='section-header'><span>{_t('Divisional Charts (Shodashavarga)', 'षोडशवर्ग कुण्डलियाँ (Shodashavarga)')}</span><span>{_t('Total Charts:', 'कुल कुण्डलियाँ:')} {len(active_vargas)}</span></div>",
            "  <div class='charts-row'>",
        ])
        for v_code in active_vargas:
            v_desc = f"{v_code} Chart"
            for f_key, (code_str, v_n, v_sig) in VARGA_NAMES.items():
                if code_str == v_code:
                    v_desc = f"{v_code} {v_n} ({v_sig})"
                    break
            v_svg = _render_varga_svg(v_code, v_desc)
            if v_svg:
                c_asc = shod_state.charts[v_code].ascendant_rashi
                asc_name = _r_label(c_asc)
                html_parts.extend([
                    "    <div class='chart-card avoid-break'>",
                    f"      <div class='chart-caption'>{v_desc} ({_t('Asc', 'लग्न')}: {asc_name})</div>",
                    f"      {v_svg}",
                    "    </div>",
                ])
        html_parts.extend([
            "  </div>",
            "",
            f"  <div class='section-header' style='margin-top:10px;'><span>{_t('Vimshopaka Bala (20-Point Shodashavarga Strength)', 'विंशोपक बल (षोडशवर्ग 20-अंक बल)')}</span><span>{_t('Average:', 'औसत:')} " + f"{shod_state.vimshopaka_bala.average_score:.2f} / 20</span></div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('Planet', 'ग्रह')}</th><th>{_t('Score (/20)', 'अंक (/20)')}</th><th>{_t('Percentage', 'प्रतिशत')}</th><th>{_t('Classification', 'वर्गीकरण')}</th></tr></thead>",
            "    <tbody>",
        ])
        for p, b in shod_state.vimshopaka_bala.planet_scores.items():
            html_parts.append(f"<tr><td><strong>{_p_label(p, short_hi=True)}</strong></td><td>{b.score:.2f} / 20.00</td><td>{b.percentage:.1f}%</td><td>{b.category}</td></tr>")
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 8: DASHAS (Level 1..6, Row count safeguard >5,000, Multi-Calendar)
    if "dashas" in active_sections:
        m = state.grahas["moon"]
        parsed_from = dt_parser.parse(dasha_from) if dasha_from else None
        if parsed_from and parsed_from.tzinfo is None: parsed_from = parsed_from.replace(tzinfo=timezone.utc)
        parsed_to = dt_parser.parse(dasha_to) if dasha_to else None
        if parsed_to and parsed_to.tzinfo is None: parsed_to = parsed_to.replace(tzinfo=timezone.utc)

        # Estimate rows down to eff_dasha_depth
        total_span_years = 120.0
        if parsed_from and parsed_to:
            span_days = max(1.0, (parsed_to - parsed_from).total_seconds() / 86400.0)
            fraction = min(1.0, span_days / (120.0 * 365.25))
        else:
            fraction = 1.0
        est_dasha_rows = max(1, int(math.ceil((9 ** eff_dasha_depth) * fraction)))

        # Only check >5000 row safeguard if full tree expansion is explicitly requested with deep levels
        if (dasha_from or dasha_to) and est_dasha_rows > 5000:
            raise ValueError(
                f"Estimated row count ({est_dasha_rows:,}) exceeds the 5,000 row safety threshold for PDF export. "
                "Please choose CSV format or narrow your date range filter."
            )

        run6 = get_running_dasha_6_levels(
            birth_dt_utc=state.datetime_utc,
            moon_sidereal_lon=m.sidereal_lon,
            target_dt_utc=eval_as_of_utc,
            year_length_days=365.25,
        )
        lineage_str = " > ".join(_p_label(l.lord, short_hi=True) for l in run6.levels[:4])

        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span style='white-space: nowrap;'>{_t('Vimshottari Dasha Periods', 'विंशोत्तरी दशा (Vimshottari Dasha)')}</span><span style='font-size: 7.5pt; font-weight: 500;'>{_t(f'Active As-Of ({as_of_local_str}): {lineage_str}', f'सक्रिय दशा ({as_of_local_str}): {lineage_str}')}</span></div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('Level', 'स्तर')}</th><th>{_t('Lord', 'स्वामी')}</th><th>{_t(f'Start ({active_tz})', f'प्रारम्भ ({active_tz})')}</th><th>{_t(f'End ({active_tz})', f'समाप्ति ({active_tz})')}</th><th>{_t('Duration', 'अवधि')}</th><th>{_t('Elapsed', 'व्यतीत')}</th><th>{_t('Remaining', 'शेष')}</th></tr></thead>",
            "    <tbody>",
        ])
        for lvl in run6.levels[:eff_dasha_depth]:
            rem_sec = lvl.remaining_seconds
            rem_str = f"{rem_sec/86400.0:.2f}d" if rem_sec >= 86400 else f"{rem_sec/3600.0:.1f}h"
            s_loc = lvl.start_utc.astimezone(tz_obj).strftime("%d-%m-%Y %H:%M")
            e_loc = lvl.end_utc.astimezone(tz_obj).strftime("%d-%m-%Y %H:%M")
            html_parts.append(
                f"<tr><td>L{lvl.level} ({lvl.level_code})</td><td><strong>{_p_label(lvl.lord, short_hi=True)}</strong></td>"
                f"<td>{s_loc}</td><td>{e_loc}</td><td>{lvl.duration_days:.1f}d</td>"
                f"<td>{100.0*lvl.fraction_elapsed:.1f}%</td><td><strong>{rem_str}</strong></td></tr>"
            )
        html_parts.extend([
            "    </tbody>",
            "  </table>",
        ])
        if preset == "all":
            html_parts.append(
                f"  <div style='font-size: 8.5pt; color: #555; margin-top: 4px; font-style: italic; font-weight: 500;'>{_t('Showing active L1-L4 only; full tree via CSV', 'केवल सक्रिय L1-L4 दर्शित; पूर्ण तालिका CSV द्वारा प्राप्त करें')}</div>"
            )
        html_parts.extend([
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

        # Yogini & Chara summary (in full/custom if dashas included; keep compact for basic too or include as before)
        y_tree = compute_yogini_dasha_tree(state.datetime_utc, m.sidereal_lon, 365.25)
        cur_y_md = next((md for md in y_tree if md.start_utc <= eval_as_of_utc < md.end_utc), None)
        cur_y_ad = next((ad for ad in cur_y_md.antardashas if ad.start_utc <= eval_as_of_utc < ad.end_utc), None) if cur_y_md else None

        c_tree = compute_chara_dasha_tree(state.datetime_utc, state.ascendant_rashi, {p: g.rashi for p, g in state.grahas.items()}, "kn_rao", 365.25)
        cur_c_md = next((md for md in c_tree if md.start_utc <= eval_as_of_utc < md.end_utc), None)
        cur_c_ad = next((ad for ad in cur_c_md.antardashas if ad.start_utc <= eval_as_of_utc < ad.end_utc), None) if cur_c_md else None

        # Ashtottari applicability
        is_day_birth = 6.0 <= dt_utc.hour + dt_utc.minute / 60.0 <= 18.0
        asht_app, asht_reason, _ = check_ashtottari_applicability(
            ascendant_rashi=state.ascendant_rashi,
            graha_rashis=graha_rashis,
            tithi_paksha=state.panchanga.tithi_paksha,
            is_day_birth=is_day_birth,
        )
        asht_status = _t("Applicable" if asht_app else "Not Applicable", "लागू" if asht_app else "लागू नहीं")

        y_span_str = f"{cur_y_md.start_utc.strftime('%d-%m-%Y')} to {cur_y_md.end_utc.strftime('%d-%m-%Y')}" if cur_y_md else "—"
        c_span_str = f"{cur_c_md.start_utc.strftime('%d-%m-%Y')} to {cur_c_md.end_utc.strftime('%d-%m-%Y')}" if cur_c_md else "—"
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Multi-Calendar Dasha Systems (Yogini, Chara & Ashtottari)', 'अन्य दशा पद्धतियाँ (योगिनी, चर एवं अष्टोत्तरी)')}</span></div>",
            "  <table class='data-table wide-table' style='table-layout: fixed;'>",
            "    <colgroup><col style='width: 15%;'><col style='width: 17%;'><col style='width: 36%;'><col style='width: 18%;'><col style='width: 14%;'></colgroup>",
            f"    <thead><tr><th>{_t('System', 'पद्धति')}</th><th>{_t('Mahadasha', 'महादशा')}</th><th>{_t('Antardasha / Details', 'अन्तर्दशा / विवरण')}</th><th>{_t('Cycle Span', 'चक्र अवधि')}</th><th>{_t('Citation', 'सन्दर्भ')}</th></tr></thead>",
            "    <tbody>",
            f"      <tr><td><strong>{_t('Yogini (36y)', 'योगिनी (36 वर्ष)')}</strong></td><td>{wrap_long_tokens(cur_y_md.name if cur_y_md else '—')} ({cur_y_md.lord if cur_y_md else ''})</td><td>{wrap_long_tokens(f'{cur_y_ad.name} ({cur_y_ad.lord})' if cur_y_ad else '—')}</td><td style='white-space: nowrap;'>{y_span_str}</td><td>BPHS Ch. 46</td></tr>",
            f"      <tr><td><strong>{_t('Chara (KN Rao)', 'चर (के.एन. राव)')}</strong></td><td>{wrap_long_tokens(cur_c_md.sign_name if cur_c_md else '—')} ({cur_c_md.duration_years if cur_c_md else ''}y)</td><td>{wrap_long_tokens(cur_c_ad.sign_name if cur_c_ad else '—')}</td><td style='white-space: nowrap;'>{c_span_str}</td><td>Jaimini Sutras</td></tr>",
            f"      <tr><td><strong>{_t('Ashtottari (108y)', 'अष्टोत्तरी (108 वर्ष)')}</strong></td><td>{asht_status}</td><td>{wrap_long_tokens(asht_reason)}</td><td style='white-space: nowrap;'>108-Year Cycle</td><td>BPHS Ch. 46 v. 13-14</td></tr>",
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 9: ASHTAKAVARGA COMPREHENSIVE (SAV North SVG, 8 BAV Tables, Prastara, Shodhana, Shodhya Pinda)
    if "ashtakavarga" in active_sections:
        graha_rashis = {p: g.rashi for p, g in state.grahas.items()}
        av = compute_ashtakavarga(state.ascendant_rashi, graha_rashis)
        sav_dict = {h: av.sav_by_house[h - 1] for h in range(1, 13)}
        sav_svg = render_ashtakavarga_north_svg(state.ascendant_rashi, sav_dict, f"SAV ({av.total_sav_bindus} Bindus)")

        html_parts.extend([
            "<div class='section-box page-break'>",
            f"  <div class='section-header'><span>{_t('Ashtakavarga Bindu System & Shodhana', 'अष्टकवर्ग एवं शोधन (Ashtakavarga)')}</span><span>{_t('Total SAV:', 'कुल सर्वाष्टकवर्ग:')} {av.total_sav_bindus} {_t('Bindus', 'बिन्दु')}</span></div>",
            "  <div class='charts-row'>",
            "    <div class='chart-card'>",
            f"      <div class='chart-caption'>{_t('Sarvashtakavarga (SAV) North Indian Chart', 'सर्वाष्टकवर्ग (SAV) कुण्डली चक्र')}</div>",
            f"      {sav_svg}",
            "    </div>",
            "    <div class='chart-card'>",
            f"      <div class='chart-caption'>{_t('Shodhya Pindas (Pinda Shodhana)', 'शोध्य पिण्ड (पिण्ड शोधन)')}</div>",
            "      <table class='data-table' style='margin-top:10px;'>",
            f"        <thead><tr><th>{_t('Planet', 'ग्रह')}</th><th>{_t('Rashi Pinda', 'राशि पिण्ड')}</th><th>{_t('Graha Pinda', 'ग्रह पिण्ड')}</th><th>{_t('Shodhya Pinda', 'शोध्य पिण्ड')}</th></tr></thead>",
            "        <tbody>",
        ])
        for p in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
            sh = av.planets[p].shodhana
            html_parts.append(f"<tr><td><strong>{_p_label(p, short_hi=True)}</strong></td><td>{sh.rashi_pinda}</td><td>{sh.graha_pinda}</td><td><strong>{sh.shodhya_pinda}</strong></td></tr>")
        html_parts.extend([
            "        </tbody>",
            "      </table>",
            "    </div>",
            "  </div>",
            "",
            f"  <div class='section-header' style='margin-top:8px;'><span>{_t('Bhinna Ashtakavarga (BAV) for 8 Reference Bodies (2-Block Split)', 'भिन्न अष्टकवर्ग (BAV) तालिका (8 आधार)')}</span></div>",
            f"  <div style='font-size:7.8pt; font-weight:700; margin-top:2px; margin-bottom:2px;'>{_t('Block 1: Signs 1–6 (Aries to Virgo)', 'भाग 1: राशि 1–6 (मेष से कन्या)')}</div>",
            "  <table class='data-table'>",
            "    <colgroup><col style='width: 22%;'>" + "".join("<col style='width: 13%;'>" for _ in range(6)) + "</colgroup>",
            f"    <thead><tr><th style='text-align:left;'>{_t('Body', 'ग्रह / लग्न')}</th>" + "".join(f"<th style='text-align:center;'>{get_clean_rashi(i+1)[1] if is_hi else RASHIS[i][:3].capitalize()} ({i+1})</th>" for i in range(6)) + "</tr></thead>",
            "    <tbody>",
        ])

        ref_rashis_list = [graha_rashis[p] for p in CONTRIBUTOR_NAMES[:7]] + [state.ascendant_rashi]
        bav_matrix: Dict[str, Tuple[List[int], int]] = {}
        for c_name in CONTRIBUTOR_NAMES:
            if c_name in av.planets:
                bav_matrix[c_name] = (av.planets[c_name].bav, av.planets[c_name].total_bindus)
            else:
                _, b_row, t_val = compute_prastara_and_bav("lagna", ref_rashis_list)
                bav_matrix[c_name] = (b_row, t_val)

        # Block 1 rows
        for c_name in CONTRIBUTOR_NAMES:
            b_row, _ = bav_matrix[c_name]
            cells1 = "".join(f"<td style='text-align:center;'>{b_row[i]}</td>" for i in range(6))
            html_parts.append(f"<tr><td><strong>{_p_label(c_name, short_hi=True)}</strong></td>{cells1}</tr>")
        sav_cells1 = "".join(f"<td style='text-align:center; font-weight:800; background:#f0f0f0;'>{av.sav[i]}</td>" for i in range(6))
        html_parts.append(f"<tr style='border-top:2px solid #000;'><td><strong>{_t('SAV TOTAL', 'सर्वाष्टक योग')}</strong></td>{sav_cells1}</tr>")
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            "",
            f"  <div style='font-size:7.8pt; font-weight:700; margin-top:6px; margin-bottom:2px;'>{_t('Block 2: Signs 7–12 (Libra to Pisces) & Total', 'भाग 2: राशि 7–12 (तुला से मीन) एवं योग')}</div>",
            "  <table class='data-table'>",
            "    <colgroup><col style='width: 22%;'>" + "".join("<col style='width: 11%;'>" for _ in range(6)) + "<col style='width: 12%;'></colgroup>",
            f"    <thead><tr><th style='text-align:left;'>{_t('Body', 'ग्रह / लग्न')}</th>" + "".join(f"<th style='text-align:center;'>{get_clean_rashi(i+1)[1] if is_hi else RASHIS[i][:3].capitalize()} ({i+1})</th>" for i in range(6, 12)) + f"<th style='text-align:center;'>{_t('Total', 'योग')}</th></tr></thead>",
            "    <tbody>",
        ])

        # Block 2 rows
        for c_name in CONTRIBUTOR_NAMES:
            b_row, tot_val = bav_matrix[c_name]
            cells2 = "".join(f"<td style='text-align:center;'>{b_row[i]}</td>" for i in range(6, 12))
            html_parts.append(f"<tr><td><strong>{_p_label(c_name, short_hi=True)}</strong></td>{cells2}<td style='text-align:center; font-weight:700;'>{tot_val}</td></tr>")
        sav_cells2 = "".join(f"<td style='text-align:center; font-weight:800; background:#f0f0f0;'>{av.sav[i]}</td>" for i in range(6, 12))
        html_parts.append(f"<tr style='border-top:2px solid #000;'><td><strong>{_t('SAV TOTAL', 'सर्वाष्टक योग')}</strong></td>{sav_cells2}<td style='text-align:center; font-weight:800; background:#e0e0e0;'>{av.total_sav_bindus}</td></tr>")
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            "",
            f"  <div class='section-header' style='margin-top:8px;'><span>{_t('Trikona & Ekadhipatya Shodhana Reductions', 'त्रिकोण एवं एकाधिपत्य शोधन')}</span></div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('Planet', 'ग्रह')}</th><th>{_t('Pre-Shodhana Sum', 'पूर्व-शोधन योग')}</th><th>{_t('Trikona Reduced Sum', 'त्रिकोण शोधित योग')}</th><th>{_t('Ekadhipatya Reduced Sum', 'एकाधिपत्य शोधित योग')}</th></tr></thead>",
            "    <tbody>",
        ])
        for p in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
            sh = av.planets[p].shodhana
            html_parts.append(f"<tr><td><strong>{_p_label(p, short_hi=True)}</strong></td><td>{av.planets[p].total_bindus}</td><td>{sum(sh.trikona_reduced)}</td><td>{sum(sh.ekadhipatya_reduced)}</td></tr>")
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 10: STRENGTH (SHADBALA, BHAVA BALA, ISHTA/KASHTA)
    if "strength" in active_sections:
        sb = calculate_shadbala(state, dt_utc, lat, lon)
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Shadbala (Planetary Strength) & Bhava Bala', 'षड्बल एवं भाव बल (Shadbala & Bhava Bala)')}</span></div>",
            f"  <div style='font-size:7.8pt; font-weight:700; margin-bottom:2px;'>{_t('Planetary Strength Components (Virupas)', 'ग्रह बल घटक (विरूप / Virupas)')}</div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('Planet', 'ग्रह')}</th><th>{_t('Sthana', 'स्थान बल')}</th><th>{_t('Dig', 'दिग्बल')}</th><th>{_t('Kala', 'काल बल')}</th><th>{_t('Chesta', 'चेष्टा बल')}</th><th>{_t('Naisargika', 'नैसर्गिक बल')}</th><th>{_t('Drik', 'दृक् बल')}</th></tr></thead>",
            "    <tbody>",
        ])
        for p_name in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
            b = sb.planets[p_name]
            chesta_cell = "—" if p_name in ("sun", "moon") else f"{b.chesta_bala:.1f}"
            html_parts.append(
                f"<tr><td><strong>{_p_label(p_name, short_hi=True)}</strong></td>"
                f"<td>{b.sthana_bala.total_sthana_bala:.1f}</td><td>{b.dig_bala:.1f}</td><td>{b.kaala_bala.total_kaala_bala:.1f}</td>"
                f"<td>{chesta_cell}</td><td>{b.naisargika_bala:.1f}</td><td>{b.drik_bala:.1f}</td></tr>"
            )
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            "",
            f"  <div style='font-size:7.8pt; font-weight:700; margin-top:4px; margin-bottom:2px;'>{_t('Total Strengths & Ishta/Kashta Phalas', 'कुल षड्बल एवं इष्ट/कष्ट फल')}</div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('Planet', 'ग्रह')}</th><th>{_t('Total Virupas', 'कुल विरूप')}</th><th>{_t('Rupas', 'रूप')}</th><th>{_t('Min Req', 'अपेक्षित')}</th><th>{_t('Strength %', 'सामर्थ्य %')}</th><th>{_t('Rank', 'क्रम')}</th><th>{_t('Ishta Phala', 'इष्ट फल')}</th><th>{_t('Kashta Phala', 'कष्ट फल')}</th></tr></thead>",
            "    <tbody>",
        ])
        for p_name in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
            b = sb.planets[p_name]
            html_parts.append(
                f"<tr><td><strong>{_p_label(p_name, short_hi=True)}</strong></td>"
                f"<td><strong>{b.total_shadbala:.1f}</strong></td><td>{b.shadbala_rupas:.2f}</td><td>{b.minimum_requirement:.1f}</td><td><strong>{b.strength_pct:.0f}%</strong></td><td>#{b.relative_rank}</td>"
                f"<td>{b.ishta_phala:.1f}</td><td>{b.kashta_phala:.1f}</td></tr>"
            )
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            "",
            f"  <div class='section-header' style='margin-top:6px;'><span>{_t('House Strength (Bhava Bala)', 'भाव बल (Bhava Bala)')}</span></div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('House', 'भाव')}</th><th>{_t('Ruler', 'स्वामी')}</th><th>{_t('Bhavadhipati', 'भावाधिपति')}</th><th>{_t('Bhavdig', 'भावदिग्बल')}</th><th>{_t('Bhavdrishti', 'भावदृष्टि')}</th><th>{_t('Total Virupas', 'कुल विरूप')}</th><th>{_t('Rupas', 'रूप')}</th><th>{_t('Rank', 'क्रम')}</th></tr></thead>",
            "    <tbody>",
        ])
        for bh in sb.bhavas:
            html_parts.append(
                f"<tr><td><strong>{_t(f'House {bh.bhava}', f'भाव {bh.bhava}')}</strong></td><td>{_p_label(bh.ruler, short_hi=True)}</td>"
                f"<td>{bh.bhavadhipati_bala:.1f}</td><td>{bh.bhavdig_bala:.1f}</td><td>{bh.bhavdrishti_bala:.1f}</td>"
                f"<td><strong>{bh.total_bhava_bala:.1f}</strong></td><td>{bh.bhava_rupas:.2f}</td><td>#{bh.relative_rank}</td></tr>"
            )
        html_parts.extend([
            "    </tbody>",
            "  </table>",
        ])

        if getattr(sb, "nodal_strengths", None):
            html_parts.extend([
                f"  <div class='section-header' style='margin-top:6px;'><span>{_t('18.3 Chaya Graha (Nodal) Strength Assessment', '18.3 छाया ग्रह (राहु-केतु) बल मूल्यांकन')}</span></div>",
                "  <table class='data-table'>",
                f"    <thead><tr><th>{_t('Node', 'ग्रह')}</th><th>{_t('D1 Sign / House', 'राशि / भाव')}</th><th>{_t('Dispositor (45%)', 'राशिस्वामी (45%)')}</th><th>{_t('D1 Dignity (20%)', 'D1 स्थिति (20%)')}</th><th>{_t('House & SAV (20%)', 'भाव व SAV (20%)')}</th><th>{_t('D9 & Drishti (15%)', 'D9 व दृष्टि (15%)')}</th><th>{_t('Composite %', 'समग्र %')}</th><th>{_t('Tier', 'स्तर')}</th></tr></thead>",
                "    <tbody>",
            ])
            for n_name in ("rahu", "ketu"):
                ns = sb.nodal_strengths.get(n_name)
                if not ns:
                    continue
                p_by_key = {p.key: p for p in ns.pillars}
                p1 = p_by_key["dispositor_shadbala"]
                p2 = p_by_key["d1_dignity"]
                p3 = p_by_key["house_sav"]
                p4 = p_by_key["d9_drishti"]
                html_parts.append(
                    f"<tr><td><strong>{_p_label(n_name, short_hi=True)}</strong><br/><span style='font-size:6.8pt;color:#555;'>{ns.nakshatra_name} P{ns.pada}</span></td>"
                    f"<td>{ns.d1_sign} (H{ns.house_num})</td>"
                    f"<td>{p1.raw_score:.0f} → +{p1.weighted_points:.1f}<br/><span style='font-size:6.8pt;color:#555;'>{p1.summary}</span></td>"
                    f"<td>{p2.raw_score:.0f} → +{p2.weighted_points:.1f} ({ns.d1_sign_dignity})</td>"
                    f"<td>{p3.raw_score:.0f} → +{p3.weighted_points:.1f} (SAV {ns.house_sav})</td>"
                    f"<td>{p4.raw_score:.0f} → +{p4.weighted_points:.1f} (D9 {ns.d9_sign})</td>"
                    f"<td><strong>{ns.composite_pct}%</strong></td><td>{ns.tier}</td></tr>"
                )
            html_parts.extend([
                "    </tbody>",
                "  </table>",
                f"  <div style='font-size:7pt; color:#444; margin-top:4px; line-height:1.35;'>"
                f"{_t('Per BPHS Ch. 27, Rahu & Ketu are mathematical shadow points (Chaya Grahas), so classical Virupa Shadbala applies strictly to the 7 Grahas. Formula: Dispositor Shadbala 45% (BPHS 34.16) + D1 Dignity 20% (BPHS 47.34-36) + House & SAV 20% (BPHS 47.73) + D9 & Drishti 15% (BPHS 47.38); D60+ excluded due to sub-degree & mean/true node sensitivity. Use alongside Dispositor Shadbala & Ishta/Kashta during Rahu/Ketu Dashas.', 'बृहत्पाराशर होराशास्त्र अ. 27 के अनुसार राहु-केतु छाया ग्रह हैं, अतः पारंपरिक षड्बल केवल ७ ग्रहों पर लागू होता है। यह ४-स्तंभ सूचकांक (राशिस्वामी 45% + D1 स्थिति 20% + भाव/SAV 20% + D9/दृष्टि 15%) D60 से स्वतंत्र एक पारदर्शी सहायक मूल्यांकन है।')}</div>",
            ])

        html_parts.extend([
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 11: YOGAS AND DOSHAS
    if "yogas_doshas" in active_sections:
        active_yogas, cancelled_yogas = evaluate_yogas(state)
        doshas = evaluate_doshas(state)
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Classical Yogas & Doshas (Source Cited)', 'शास्त्रीय योग एवं दोष (Classical Yogas & Doshas)')}</span></div>",
            "  <table class='data-table wide-table yoga-dosha-table'>",
            "    <colgroup><col style='width: 11%;'><col style='width: 21%;'><col style='width: 13%;'><col style='width: 40%;'><col style='width: 15%;'></colgroup>",
            f"    <thead><tr><th>{_t('Type', 'प्रकार')}</th><th>{_t('Name', 'नाम')}</th><th>{_t('Source Text', 'मूल ग्रन्थ')}</th><th>{_t('Classical Source Quote', 'शास्त्रीय श्लोक / उद्धरण')}</th><th class='status-cell'>{_t('Status', 'स्थिति')}</th></tr></thead>",
            "    <tbody>",
        ])
        for y in active_yogas[:6]:
            html_parts.append(
                f"<tr><td>{wrap_long_tokens(y.group.capitalize())}</td><td><strong>{wrap_long_tokens(y.name)}</strong></td>"
                f"<td>{wrap_long_tokens(f'{y.source_text} {y.chapter_verse}')}</td><td>{wrap_long_tokens(y.source_quote)}</td>"
                f"<td class='status-cell'><span class='badge badge-status-active'>{_t('Active', 'सक्रिय')}</span></td></tr>"
            )
        for y in cancelled_yogas[:2]:
            html_parts.append(
                f"<tr><td>{_t('Cancelled', 'निरस्त')}</td><td><strong>{wrap_long_tokens(y.name)}</strong></td>"
                f"<td>{wrap_long_tokens(y.chapter_verse)}</td><td>{wrap_long_tokens(y.cancellation_reason)}</td>"
                f"<td class='status-cell'><span class='badge badge-status-cancelled'>{_t('Cancelled', 'निरस्त')}</span></td></tr>"
            )
        for d_key, d in doshas.items():
            badge_cls = "badge-status-present" if d.is_present else "badge-status-absent"
            status_lbl = _t("PRESENT" if d.is_present else "ABSENT", "विद्यमान" if d.is_present else "अनुपस्थित")
            html_parts.append(
                f"<tr><td>{_t('Dosha', 'दोष')}</td><td><strong>{wrap_long_tokens(d.name)}</strong></td>"
                f"<td>{wrap_long_tokens(d.chapter_verse)}</td><td>{wrap_long_tokens(d.explanation)}</td>"
                f"<td class='status-cell'><span class='badge {badge_cls}'>{status_lbl}</span></td></tr>"
            )
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 12: CHAKRAS (SARVATOBHADRA 9x9 & KOTA)
    if "chakras" in active_sections:
        m = state.grahas["moon"]
        natal_pos = {p: g.sidereal_lon for p, g in state.grahas.items()}
        natal_pos["lagna"] = state.ascendant_sidereal
        sbc = compute_sarvatobhadra_state(dt_utc=eval_as_of_utc, natal_positions=natal_pos)
        kota = compute_kota_chakra_state(transit_dt_utc=eval_as_of_utc, birth_moon_lon=m.sidereal_lon, birth_moon_rashi=m.rashi)
        
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Sarvatobhadra & Kota Chakra Highlights', 'विशेष चक्र (सर्वतोभद्र एवं कोट चक्र)')}</span><span>{_t('As-Of:', 'दिनांक:')} {as_of_local_str}</span></div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('Chakra', 'चक्र')}</th><th>{_t('Special Star / Component', 'विशेष नक्षत्र / घटक')}</th><th>{_t('Value / Placement', 'मान / स्थिति')}</th><th>{_t('Significance / Status', 'महत्त्व / स्थिति')}</th></tr></thead>",
            "    <tbody>",
        ])
        for s_key, s_data in list(sbc.get("special_nakshatras", {}).items())[:6]:
            aff_str = _t("Afflicted (Malefic Vedha)", "पीड़ित (पाप वेध)") if s_data.get("is_afflicted") else _t("Clear", "शुद्ध")
            html_parts.append(f"<tr><td>{_t('Sarvatobhadra', 'सर्वतोभद्र')}</td><td>{s_key.capitalize()} (Star #{s_data.get('nakshatra_id')})</td><td>{s_data.get('nakshatra_name')}</td><td>{aff_str}</td></tr>")

        html_parts.append(f"<tr><td>{_t('Kota Chakra', 'कोट चक्र')}</td><td>{_t('Kota Lord / Paala', 'कोट स्वामी / पालक')}</td><td>{_p_label(kota.get('kota_lord', ''), short_hi=True)} / {_p_label(kota.get('kota_paala', ''), short_hi=True)}</td><td>{_t('Fortress Sovereign and Guardian', 'दुर्ग स्वामी एवं रक्षक')}</td></tr>")
        html_parts.append(f"<tr><td>{_t('Kota Chakra', 'कोट चक्र')}</td><td>{_t('Fortress Siege Status', 'दुर्ग वेध स्थिति')}</td><td>{kota.get('siege_status', 'None').capitalize()}</td><td>{kota.get('siege_desc_en', 'Normal')}</td></tr>")

        html_parts.extend([
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 13: TRANSITS & SADE SATI (ALL 9 PLANETS AT AS-OF DATE)
    if "transits" in active_sections:
        m_nat = state.grahas["moon"]
        transit_state = engine.get_state(
            dt=eval_as_of_utc,
            lat=lat,
            lon=lon,
            tz=active_tz,
            ayanamsa_id=ayanamsa_id,
            node_calc=node_calc,
        )
        ss_timeline = generate_sade_sati_timeline(natal_moon_rashi=m_nat.rashi, birth_dt_utc=dt_utc)
        as_of_d_str = eval_as_of_utc.strftime("%Y-%m-%d")
        current_ss = next((s for s in ss_timeline if s.start_date <= as_of_d_str <= s.end_date), None)
        ss_status = current_ss.phase_name_en if current_ss else _t("Inactive", "निष्क्रिय")

        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Transits & Sade Sati Overview', 'गोचर एवं साढ़े साती विवरण')}</span><span>{_t('As-Of:', 'दिनांक:')} {as_of_header_str}</span></div>",
            f"  <p style='font-size:7.5pt; color:#444; margin:2px 0 6px 0;'><strong>{_t('Natal Moon:', 'जन्म राशि:')}</strong> {_r_label(m_nat.rashi)} | <strong>{_t('Natal Lagna:', 'जन्म लग्न:')}</strong> {_r_label(state.ascendant_rashi)} | <strong>{_t('Sade Sati Status:', 'साढ़े साती:')}</strong> {ss_status}</p>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('Planet', 'ग्रह')}</th><th>{_t('Current Sign', 'वर्तमान राशि')}</th><th>{_t('Degree (DMS)', 'अंश')}</th><th>{_t('From Natal Moon', 'चन्द्र से भाव')}</th><th>{_t('From Natal Lagna', 'लग्न से भाव')}</th><th>{_t('Motion', 'गति')}</th></tr></thead>",
            "    <tbody>",
        ])
        for p_name in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]:
            tg = transit_state.grahas[p_name]
            h_moon = ((tg.rashi - m_nat.rashi) % 12) + 1
            h_lagna = ((tg.rashi - state.ascendant_rashi) % 12) + 1
            r_str = _r_label(tg.rashi)
            motion_str = _t("Retrograde (R)" if tg.retrograde else "Direct", "वक्री (R)" if tg.retrograde else "मार्गी")
            html_parts.append(
                f"<tr><td><strong>{_p_label(p_name, short_hi=True)}</strong></td><td>{r_str}</td>"
                f"<td>{tg.deg_dms}</td><td>{_t(f'House {h_moon}', f'भाव {h_moon}')}</td><td>{_t(f'House {h_lagna}', f'भाव {h_lagna}')}</td><td>{motion_str}</td></tr>"
            )
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 14: AVAKHADA CHAKRA
    if "avakhada" in active_sections:
        m = state.grahas["moon"]
        av_chk = calculate_avakhada_chakra(m.rashi, m.nakshatra, m.pada)
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Avakhada Chakra', 'अवकहड़ा चक्र')}</span></div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('Attribute', 'विशेषता')}</th><th>{_t('Value', 'मान')}</th><th>{_t('Attribute', 'विशेषता')}</th><th>{_t('Value', 'मान')}</th></tr></thead>",
            "    <tbody>",
            f"      <tr><td><strong>{_t('Varna (वर्ण)', 'वर्ण')}</strong></td><td>{av_chk.varna_hi if is_hi else f'{av_chk.varna} ({av_chk.varna_hi})'}</td><td><strong>{_t('Vashya (वश्य)', 'वश्य')}</strong></td><td>{av_chk.vashya_hi if is_hi else f'{av_chk.vashya} ({av_chk.vashya_hi})'}</td></tr>",
            f"      <tr><td><strong>{_t('Yoni (योनि)', 'योनि')}</strong></td><td>{av_chk.yoni_hi if is_hi else f'{av_chk.yoni} ({av_chk.yoni_hi})'}</td><td><strong>{_t('Gana (गण)', 'गण')}</strong></td><td>{av_chk.gana_hi if is_hi else f'{av_chk.gana} ({av_chk.gana_hi})'}</td></tr>",
            f"      <tr><td><strong>{_t('Nadi (नाडी)', 'नाडी')}</strong></td><td>{av_chk.nadi_hi if is_hi else f'{av_chk.nadi} ({av_chk.nadi_hi})'}</td><td><strong>{_t('Paya (पाया)', 'पाया')}</strong></td><td>{av_chk.paya_hi if is_hi else f'{av_chk.paya} ({av_chk.paya_hi})'}</td></tr>",
            f"      <tr><td><strong>{_t('Moon Rashi', 'चन्द्र राशि')}</strong></td><td>{_r_label(m.rashi)}</td><td><strong>{_t('Nakshatra', 'नक्षत्र')}</strong></td><td>{get_clean_nakshatra(m.nakshatra)[1] if is_hi else av_chk.nakshatra_name} ({_t('Lord:', 'स्वामी:')} {_p_label(av_chk.nakshatra_lord, short_hi=True)})</td></tr>",
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 15: VARSHAPHAL (Annual Solar Return for return year containing As-Of)
    if "varshaphal" in active_sections:
        natal_md = (state.datetime_utc.month, state.datetime_utc.day)
        as_of_md = (eval_as_of_utc.month, eval_as_of_utc.day)
        vp_year = eval_as_of_utc.year if as_of_md >= natal_md else eval_as_of_utc.year - 1

        vp = calculate_varshaphal(
            dt_utc,
            vp_year,
            lat,
            lon,
            active_tz=active_tz,
            engine=engine,
            method="tropical_return",
            mudda_start_rule="sun_fixed",
        )
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Varshaphal (Annual Solar Return)', 'वर्षफल (वार्षिक सूर्य प्रवेश)')}</span><span>{_t('Year', 'वर्ष')} {vp_year} ({_t('As-Of:', 'दिनांक:')} {as_of_local_str})</span></div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('Return Epoch', 'प्रवेश काल')}</th><th>{_t('Varsha Lagna', 'वर्ष लग्न')}</th><th>{_t('Varsha Moon', 'वर्ष चन्द्र')}</th><th>{_t('Muntha', 'मुन्था')}</th><th>{_t('Varsheshwara', 'वर्षेश्वर')}</th></tr></thead>",
            "    <tbody>",
            f"      <tr><td>{_fmt_dmy(vp.return_datetime_local_str)}</td><td>{vp.varsha_lagna_name} ({vp.varsha_lagna_deg_dms})</td><td>{vp.varsha_moon_name} ({vp.varsha_moon_nakshatra})</td><td>{vp.muntha_name} (H{vp.muntha_house_from_varsha_lagna})</td><td><strong>{_p_label(vp.varsheshwara, short_hi=True)}</strong></td></tr>",
            "    </tbody>",
            "  </table>",
            "",
            f"  <div class='section-header' style='margin-top:6px;'><span>{_t('Mudda Dasha Periods (Surya Sankranti Fixed Start)', 'मुद्दा दशा अवधि')}</span></div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>#</th><th>{_t('Lord', 'स्वामी')}</th><th>{_t('Start Date', 'प्रारम्भ')}</th><th>{_t('End Date', 'समाप्ति')}</th><th>{_t('Duration', 'अवधि')}</th></tr></thead>",
            "    <tbody>",
        ])
        for idx_d, d in enumerate(vp.mudda_dashas):
            html_parts.append(f"<tr><td>{idx_d+1}</td><td><strong>{_p_label(d.lord, short_hi=True)}</strong></td><td>{_fmt_dmy(d.start_local_str)}</td><td>{_fmt_dmy(d.end_local_str)}</td><td>{d.duration_days:.1f}d</td></tr>")
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    # SECTION 16: MATCHING (IF PARTNER CHART PROVIDED)
    if "matching" in active_sections and partner_kundali_data:
        p_dt = dt_parser.parse(partner_kundali_data["datetime_utc"])
        if p_dt.tzinfo is None: p_dt = p_dt.replace(tzinfo=timezone.utc)
        p_st = engine.get_state(p_dt, float(partner_kundali_data["lat"]), float(partner_kundali_data["lon"]))
        m_a = state.grahas["moon"]
        m_b = p_st.grahas["moon"]
        match_rep = calculate_ashtakoota_matching(
            groom_rashi=m_a.rashi, groom_nakshatra=m_a.nakshatra, groom_pada=m_a.pada,
            bride_rashi=m_b.rashi, bride_nakshatra=m_b.nakshatra, bride_pada=m_b.pada,
        )
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Ashtakoota Marriage Matching', 'अष्टकूट गुण मिलान')}</span><span>{_t('Score:', 'अंक:')} {match_rep.total_score:.1f} / 36</span></div>",
            "  <table class='data-table'>",
            f"    <thead><tr><th>{_t('Koota', 'कूट')}</th><th>{_t('Max', 'अधिकतम')}</th><th>{_t('Obtained', 'प्राप्त')}</th><th>{_t('Status', 'स्थिति')}</th></tr></thead>",
            "    <tbody>",
        ])
        for k_name, k in match_rep.kootas.items():
            html_parts.append(f"<tr><td>{k.koota_name}</td><td>{k.max_points}</td><td><strong>{k.points_obtained}</strong></td><td>{_t('Pass' if k.points_obtained > 0 else 'Defect', 'शुभ' if k.points_obtained > 0 else 'दोष')}</td></tr>")
        html_parts.extend([
            "    </tbody>",
            "  </table>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])


    # SECTION 17: PLAIN-LANGUAGE LEGEND
    if "legend" in active_sections:
        planets_legend = (
            "<strong>ग्रह संकेत:</strong> Su=सूर्य, Ch=चंद्र, Ma=मंगल, Bu=बुध, Gu=गुरु, Sk=शुक्र, Sa=शनि, Ra=राहु, Ke=केतु.<br/>"
            if is_hi else
            "<strong>Planets:</strong> Su=Sun, Mo=Moon, Ma=Mars, Me=Mercury, Ju=Jupiter, Ve=Venus, Sa=Saturn, Ra=Rahu, Ke=Ketu.<br/>"
        )
        flags_legend = (
            "<strong>संकेत:</strong> <strong>(R)</strong> = वक्री (Retrograde); <strong>(C)</strong> = अस्त (Combust); <strong>(V)</strong> = वर्गोत्तम (D1 एवं D9 में समान राशि).<br/>"
            if is_hi else
            "<strong>Flags:</strong> <strong>(R)</strong> = Retrograde motion (Vakri); <strong>(C)</strong> = Combust planet within solar orb; <strong>(V)</strong> = Vargottama (same sign in D1 and D9).<br/>"
        )
        dignity_legend = (
            "<strong>अवस्था:</strong> उच्च, मूलत्रिकोण, स्वक्षेत्र, अधिमित्र, मित्र, सम, शत्रु, अधिशत्रु, नीच.<br/>"
            if is_hi else
            "<strong>Dignity:</strong> Exalted, Moolatrikona, Own Sign, Great Friend, Friend, Neutral, Enemy, Great Enemy, Debilitated.<br/>"
        )
        note_legend = (
            "<strong>टिप्पणी:</strong> सभी गणनाएँ स्विस एफेमेरिस (Swiss Ephemeris) पर आधारित हैं। शास्त्रीय उद्धरण केवल पारम्परिक ग्रन्थों के सन्दर्भ हैं।"
            if is_hi else
            "<strong>Protocol Note:</strong> All calculations deterministic via Swiss Ephemeris. Astrological claims cite canonical texts and are explicitly labeled as textual claims without empirical outcome validation."
        )
        html_parts.extend([
            "<div class='section-box avoid-break'>",
            f"  <div class='section-header'><span>{_t('Plain-Language Symbols & Legend', 'पारिभाषिक शब्दावली एवं संकेत')}</span></div>",
            "  <div style='font-size:7.5pt; line-height:1.4; color:#333333;'>",
            f"    {planets_legend}",
            f"    {flags_legend}",
            f"    {dignity_legend}",
            f"    {note_legend}",
            "  </div>",
            f"  <div class='section-footer'>{footer_line}</div>",
            "</div>",
        ])

    html_parts.extend([
        "</div>",
        "</body>",
        "</html>",
    ])

    return "\n".join(html_parts)


def rasterize_pdf_pages(
    pdf_bytes: bytes,
    prefix: str = "print_kundali",
) -> Tuple[str, str]:
    """Rasterizes page 1 and the last page of a PDF to PNG under screenshots/."""
    os.makedirs("screenshots", exist_ok=True)
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    num_pages = len(doc)
    p1_path = f"screenshots/{prefix}_page1.png"
    plast_path = f"screenshots/{prefix}_lastpage.png"
    if num_pages >= 1:
        pix1 = doc[0].get_pixmap(dpi=150)
        pix1.save(p1_path)
        pix_last = doc[num_pages - 1].get_pixmap(dpi=150)
        pix_last.save(plast_path)
    return (p1_path, plast_path)


def generate_pdf_from_html(
    html_content: str,
    output_pdf_path: Optional[str] = None,
    save_screenshots: bool = False,
    prefix: str = "print_kundali",
    metadata: Optional[Dict[str, str]] = None,
    footer_text: Optional[str] = None,
) -> bytes:
    """Uses Playwright headless Chromium to render paginated A4 PDF and rasterize pages."""
    import concurrent.futures

    footer_left = footer_text or (
        "Descriptive comparison; no compatibility score"
        if prefix.startswith("compare")
        else "Calculated with Swiss Ephemeris / Parashari Engine"
    )

    def _render() -> bytes:
        browsers_path = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "").strip()
        explicit_missing_path = bool(browsers_path) and browsers_path != "0" and not os.path.isdir(browsers_path)
        launch_candidates = (
            ({"headless": True},)
            if explicit_missing_path
            else (
                {"headless": True},
                {"headless": True, "channel": "msedge", "args": ["--disable-gpu", "--disable-dev-shm-usage"]},
                {"headless": True, "channel": "chrome", "args": ["--disable-gpu", "--disable-dev-shm-usage"]},
            )
        )
        with sync_playwright() as p:
            browser = None
            last_err = None
            for launch_kw in launch_candidates:
                try:
                    browser = p.chromium.launch(**launch_kw)
                    break
                except Exception as exc:
                    last_err = exc
            if browser is None:
                raise ChromiumMissingError(CHROMIUM_MISSING_MESSAGE) from last_err
            context = browser.new_context(viewport={"width": 1280, "height": 1600})
            page = context.new_page()

            page.set_content(html_content, wait_until="networkidle")
            page.evaluate("() => document.fonts.ready")
            page.emulate_media(media="print")

            pdf_bytes = page.pdf(
                format="A4",
                print_background=True,
                display_header_footer=True,
                header_template="<div></div>",
                footer_template=(
                    f'<div style="font-size: 7.2pt; width: 100%; display: flex; '
                    f'justify-content: space-between; padding: 0 15mm; color: #555555; '
                    f'font-family: -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif;">'
                    f'<span>{footer_left}</span>'
                    f'<span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span>'
                    f'</div>'
                ),
            )

            browser.close()
            return pdf_bytes

    try:
        import asyncio
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None

    if loop is not None and loop.is_running():
        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            pdf_bytes = executor.submit(_render).result()
    else:
        pdf_bytes = _render()

    if metadata:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        doc.set_metadata(metadata)
        pdf_bytes = doc.tobytes(deflate=True)
        doc.close()

    if output_pdf_path:
        os.makedirs(os.path.dirname(os.path.abspath(output_pdf_path)), exist_ok=True)
        with open(output_pdf_path, "wb") as f:
            f.write(pdf_bytes)

    if save_screenshots:
        os.makedirs("screenshots", exist_ok=True)
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        num_pages = len(doc)
        if num_pages >= 1:
            pix1 = doc[0].get_pixmap(dpi=150)
            pix1.save(f"screenshots/{prefix}_page1.png")
            pix_last = doc[num_pages - 1].get_pixmap(dpi=150)
            pix_last.save(f"screenshots/{prefix}_lastpage.png")
        if prefix.startswith("compare"):
            os.makedirs("docs/screens", exist_ok=True)
            for idx, p_num in enumerate(range(min(3, num_pages))):
                pix = doc[p_num].get_pixmap(dpi=150)
                pix.save(f"docs/screens/compare_pdf_p{idx + 1}.png")
        doc.close()

    return pdf_bytes


def _render_compare_varga_svg(
    st: Any,
    varga_code: str = "D1",
    title: str = "",
    style: str = "north_indian",
    lang: str = "en",
) -> str:
    if st is None or not hasattr(st, "grahas"):
        return ""
    shod = build_shodashavarga_state(
        st.ascendant_sidereal,
        {p: g.sidereal_lon for p, g in st.grahas.items()},
        methods={
            "d2": "parashari",
            "d3": "parashari",
            "d4": "parashari",
            "d4_school": "parashari_kendra",
            "d7_school": "parashari_standard",
            "d30": "parashari",
            "d60": "parashari",
        },
    )
    chart_obj = shod.charts.get(varga_code)
    if not chart_obj:
        return ""
    v_asc = chart_obj.ascendant_rashi
    by_h = {}
    by_r = {}
    for p_name, g_v in chart_obj.planets.items():
        r = g_v.rashi
        h = ((r - v_asc) % 12) + 1
        is_ret = st.grahas[p_name].retrograde if p_name in st.grahas else False
        p_obj = {"planet": p_name, "is_retrograde": is_ret, "degree": g_v.deg_in_varga}
        by_h.setdefault(h, []).append(p_obj)
        by_r.setdefault(r, []).append(p_obj)
    if style == "south_indian":
        return render_south_indian_svg(v_asc, by_r, lang=lang, chart_title=title)
    else:
        return render_north_indian_svg(v_asc, by_h, lang=lang, chart_title=title)


def build_compare_document_html(
    comp_res: Any,
    chart_a_label: str = "Chart A",
    chart_b_label: str = "Chart B",
    chart_a_meta: Optional[Dict[str, Any]] = None,
    chart_b_meta: Optional[Dict[str, Any]] = None,
    chart_style: str = "north_indian",
    lang: str = "en",
    export_profile: str = "reading",
    custom_groups: Optional[List[str]] = None,
    share_profile: bool = False,
    selected_varga: str = "D1",
) -> str:
    """Builds a paginated A4 HTML document for Chart Comparison with heading 'Descriptive comparison; no compatibility score'."""
    meta_a = chart_a_meta or {}
    meta_b = chart_b_meta or {}

    if share_profile:
        name_a = "Chart A"
        name_b = "Chart B"
        place_a = "[Redacted Location]"
        place_b = "[Redacted Location]"
        lat_a = meta_a.get("lat")
        lon_a = meta_a.get("lon")
        lat_b = meta_b.get("lat")
        lon_b = meta_b.get("lon")
        coords_a = f"{round(lat_a, 1):.1f}° N, {round(lon_a, 1):.1f}° E" if lat_a is not None and lon_a is not None else "[Redacted]"
        coords_b = f"{round(lat_b, 1):.1f}° N, {round(lon_b, 1):.1f}° E" if lat_b is not None and lon_b is not None else "[Redacted]"
    else:
        name_a = meta_a.get("name", chart_a_label)
        name_b = meta_b.get("name", chart_b_label)
        place_a = meta_a.get("place_name", "Unknown Location")
        place_b = meta_b.get("place_name", "Unknown Location")
        lat_a = meta_a.get("lat")
        lon_a = meta_a.get("lon")
        lat_b = meta_b.get("lat")
        lon_b = meta_b.get("lon")
        coords_a = f"{lat_a:.4f}° N, {lon_a:.4f}° E" if lat_a is not None and lon_a is not None else "N/A"
        coords_b = f"{lat_b:.4f}° N, {lon_b:.4f}° E" if lat_b is not None and lon_b is not None else "N/A"

    badge_a = '<span class="badge badge-a">[A]</span>'
    badge_b = '<span class="badge badge-b">[B]</span>'
    lbl_a = f"{badge_a} {name_a}"
    lbl_b = f"{badge_b} {name_b}"

    # Resolve states for wheel generation
    st_a = getattr(comp_res, "chart_a_state", None)
    if (st_a is None or not hasattr(st_a, "grahas")) and meta_a and meta_a.get("lat") is not None:
        try:
            raw_dt_a = meta_a.get("datetime_utc") or meta_a.get("local_datetime")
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

    st_b = getattr(comp_res, "chart_b_state", None)
    if (st_b is None or not hasattr(st_b, "grahas")) and meta_b and meta_b.get("lat") is not None:
        try:
            raw_dt_b = meta_b.get("datetime_utc") or meta_b.get("local_datetime")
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

    sec_varga = selected_varga if selected_varga and selected_varga != "D1" else "D9"
    sec_varga_name = VARGA_NAMES.get(sec_varga, sec_varga)

    svg_d1_a = _render_compare_varga_svg(st_a, "D1", f"[A] {name_a} D1 Rashi", style=chart_style, lang=lang)
    svg_d1_b = _render_compare_varga_svg(st_b, "D1", f"[B] {name_b} D1 Rashi", style=chart_style, lang=lang)
    svg_v2_a = _render_compare_varga_svg(st_a, sec_varga, f"[A] {name_a} {sec_varga} {sec_varga_name}", style=chart_style, lang=lang)
    svg_v2_b = _render_compare_varga_svg(st_b, sec_varga, f"[B] {name_b} {sec_varga} {sec_varga_name}", style=chart_style, lang=lang)

    dt_str_a = _fmt_dmy(meta_a.get("local_datetime", "N/A"))
    dt_str_b = _fmt_dmy(meta_b.get("local_datetime", "N/A"))
    tz_a = meta_a.get("timezone", "Asia/Kolkata")
    tz_b = meta_b.get("timezone", "Asia/Kolkata")
    ayanamsa_a = meta_a.get("ayanamsa_id", "lahiri_chitra_paksha").replace("_", " ").title()
    ayanamsa_b = meta_b.get("ayanamsa_id", "lahiri_chitra_paksha").replace("_", " ").title()
    node_a = meta_a.get("node_calc", "mean_node").replace("_", " ").title()
    node_b = meta_b.get("node_calc", "mean_node").replace("_", " ").title()

    p_norm = (export_profile or "reading").lower().strip()

    lines = [
        "<!DOCTYPE html>",
        "<html lang='en'>",
        "<head>",
        "<meta charset='utf-8'/>",
        "<title>Descriptive comparison; no compatibility score</title>",
        "<style>",
        "  @page { size: A4 portrait; margin: 15mm; }",
        "  * { box-sizing: border-box; }",
        "  body {",
        "    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;",
        "    font-size: 8pt;",
        "    color: #111;",
        "    line-height: 1.35;",
        "    margin: 0;",
        "    padding: 0;",
        "    width: 180mm !important;",
        "    max-width: 180mm !important;",
        "  }",
        "  h1 { font-size: 13pt; margin-top: 0; margin-bottom: 2mm; font-weight: 800; border-bottom: 1.5pt solid #000; padding-bottom: 1.5mm; }",
        "  h2 { font-size: 9.5pt; margin-top: 4mm; margin-bottom: 1.5mm; font-weight: 700; border-bottom: 0.5pt solid #666; padding-bottom: 1mm; page-break-after: avoid; break-after: avoid; }",
        "  h3 { font-size: 8.5pt; margin-top: 3mm; margin-bottom: 1.5mm; font-weight: 700; page-break-after: avoid; break-after: avoid; }",
        "  .subtitle { font-size: 8.5pt; color: #222; margin-bottom: 3mm; }",
        "  table.data-table {",
        "    width: 100% !important;",
        "    max-width: 100% !important;",
        "    table-layout: fixed !important;",
        "    border-collapse: collapse;",
        "    margin-bottom: 4mm;",
        "    font-size: 7.2pt;",
        "    overflow-wrap: anywhere !important;",
        "    word-break: break-word !important;",
        "  }",
        "  table.data-table thead { display: table-header-group !important; }",
        "  table.data-table thead tr { page-break-inside: avoid !important; break-inside: avoid !important; }",
        "  table.data-table tr { page-break-inside: avoid !important; break-inside: avoid !important; }",
        "  table.data-table th {",
        "    background: #f0f0f0;",
        "    font-weight: 700;",
        "    border: 0.5pt solid #444;",
        "    padding: 1.5mm 2mm;",
        "    text-align: left;",
        "    overflow-wrap: anywhere !important;",
        "    word-break: break-word !important;",
        "  }",
        "  table.data-table td {",
        "    border: 0.5pt solid #666;",
        "    padding: 1.5mm 2mm;",
        "    text-align: left;",
        "    overflow-wrap: anywhere !important;",
        "    word-break: break-word !important;",
        "  }",
        "  .diff-col { font-weight: 700; color: #000; }",
        "  .charts-row {",
        "    display: flex;",
        "    flex-direction: row;",
        "    justify-content: space-between;",
        "    gap: 4mm;",
        "    margin-bottom: 4mm;",
        "    page-break-inside: avoid;",
        "    break-inside: avoid;",
        "    width: 100%;",
        "  }",
        "  .chart-col { flex: 1; max-width: 420px; width: 100%; text-align: center; }",
        "  .chart-title { font-size: 7.8pt; font-weight: 700; margin-bottom: 1.5mm; text-align: center; }",
        "  .wheel-box { max-width: 420px; width: 100%; height: auto; margin: 0 auto; }",
        "  .wheel-box svg { max-width: 420px; width: 100%; height: auto; }",
        "  .badge { display: inline-block; padding: 1px 4px; font-size: 7pt; font-weight: 700; border-radius: 3px; margin-right: 3px; }",
        "  .badge-a { background: #e0f2fe; color: #0369a1; border: 0.5pt solid #0284c7; }",
        "  .badge-b { background: #fef3c7; color: #b45309; border: 0.5pt solid #d97706; }",
        "  .note { font-size: 6.8pt; color: #555; margin-top: -2mm; margin-bottom: 3mm; font-style: italic; }",
        "  .page-break { page-break-before: always; break-before: page; }",
        "</style>",
        "</head>",
        "<body>",
        "<h1>Descriptive comparison; no compatibility score</h1>",
        f"<div class='subtitle'><strong>Comparative Synastry Analysis:</strong> {lbl_a} vs {lbl_b}<br/>",
        f"Lagna A: {comp_res.chart_a_summary.lagna_rashi_name} ({comp_res.chart_a_summary.lagna_deg_dms}) | "
        f"Lagna B: {comp_res.chart_b_summary.lagna_rashi_name} ({comp_res.chart_b_summary.lagna_deg_dms})<br/>",
        f"Moon A: {comp_res.chart_a_summary.picker_context} | Moon B: {comp_res.chart_b_summary.picker_context}</div>",
    ]

    # Wheels section: D1 Rashi and Selected Varga (e.g. D9 Navamsha)
    if svg_d1_a and svg_d1_b:
        lines.append("<h2>Natal D1 Rashi Wheels</h2>")
        lines.append("<div class='charts-row'>")
        lines.append(f"<div class='chart-col'><div class='chart-title'>{lbl_a} — D1 Rashi</div><div class='wheel-box'>{svg_d1_a}</div></div>")
        lines.append(f"<div class='chart-col'><div class='chart-title'>{lbl_b} — D1 Rashi</div><div class='wheel-box'>{svg_d1_b}</div></div>")
        lines.append("</div>")

    if svg_v2_a and svg_v2_b:
        lines.append(f"<h2>{sec_varga} ({sec_varga_name}) Wheels</h2>")
        lines.append("<div class='charts-row'>")
        lines.append(f"<div class='chart-col'><div class='chart-title'>{lbl_a} — {sec_varga} ({sec_varga_name})</div><div class='wheel-box'>{svg_v2_a}</div></div>")
        lines.append(f"<div class='chart-col'><div class='chart-title'>{lbl_b} — {sec_varga} ({sec_varga_name})</div><div class='wheel-box'>{svg_v2_b}</div></div>")
        lines.append("</div>")

    # Metadata & Astrological Settings Table (Full or Reading)
    if p_norm == "full" or meta_a:
        lines.append("<h2>1. Chart Metadata & Astrological Settings</h2>")
        lines.append("<table class='data-table'>")
        lines.append("<colgroup><col style='width: 32%'><col style='width: 34%'><col style='width: 34%'></colgroup>")
        lines.append(f"<thead><tr><th>Setting / Parameter</th><th>{lbl_a}</th><th>{lbl_b}</th></tr></thead><tbody>")
        lines.append(f"<tr><td>Name / Identifier</td><td>{name_a}</td><td>{name_b}</td></tr>")
        lines.append(f"<tr><td>Local Date & Time</td><td>{dt_str_a}</td><td>{dt_str_b}</td></tr>")
        lines.append(f"<tr><td>Birth Location</td><td>{place_a}</td><td>{place_b}</td></tr>")
        lines.append(f"<tr><td>Geographic Coordinates</td><td>{coords_a}</td><td>{coords_b}</td></tr>")
        lines.append(f"<tr><td>Timezone</td><td>{tz_a}</td><td>{tz_b}</td></tr>")
        lines.append(f"<tr><td>Ayanamsa System</td><td>{ayanamsa_a}</td><td>{ayanamsa_b}</td></tr>")
        lines.append(f"<tr><td>Lunar Node Scheme</td><td>{node_a}</td><td>{node_b}</td></tr>")
        lines.append("<tr><td>House System</td><td>Whole-Sign</td><td>Whole-Sign</td></tr>")
        lines.append(f"<tr><td>Lagna (Ascendant)</td><td>{comp_res.chart_a_summary.lagna_rashi_name} ({comp_res.chart_a_summary.lagna_deg_dms})</td><td>{comp_res.chart_b_summary.lagna_rashi_name} ({comp_res.chart_b_summary.lagna_deg_dms})</td></tr>")
        lines.append(f"<tr><td>Moon (Chandra)</td><td>{comp_res.chart_a_summary.moon_rashi_name} ({comp_res.chart_a_summary.moon_deg_dms})</td><td>{comp_res.chart_b_summary.moon_rashi_name} ({comp_res.chart_b_summary.moon_deg_dms})</td></tr>")
        lines.append(f"<tr><td>Lagna Mutual Relationship</td><td>{comp_res.lagna_comparison.mutual_relationship} ({comp_res.lagna_comparison.angular_separation_deg:.2f}°)</td><td>{comp_res.lagna_comparison.mutual_relationship} ({comp_res.lagna_comparison.angular_separation_deg:.2f}°)</td></tr>")
        lines.append(f"<tr><td>Moon Mutual Relationship</td><td>{comp_res.moon_comparison.mutual_relationship} ({comp_res.moon_comparison.angular_separation_deg:.2f}°)</td><td>{comp_res.moon_comparison.mutual_relationship} ({comp_res.moon_comparison.angular_separation_deg:.2f}°)</td></tr>")
        lines.append("</tbody></table>")

    # Side-by-Side Planet Positions & House Placements
    lines.append("<h2>2. Side-by-Side Planet Positions & House Placements</h2>")
    lines.append("<table class='data-table'>")
    lines.append("<colgroup><col style='width: 12%'><col style='width: 17%'><col style='width: 12%'><col style='width: 15%'><col style='width: 17%'><col style='width: 12%'><col style='width: 15%'></colgroup>")
    lines.append(f"<thead><tr><th>Graha</th><th>{lbl_a} Sign & Deg</th><th>{lbl_a} House (own)</th><th>In B's houses (from B Lagna)</th><th>{lbl_b} Sign & Deg</th><th>{lbl_b} House (own)</th><th>In A's houses (from A Lagna)</th></tr></thead>")
    lines.append("<tbody>")
    for p in comp_res.planet_mutual_placements:
        lines.append(
            f"<tr><td><strong>{p.planet.title()}</strong></td>"
            f"<td>{p.chart_a_rashi_name} ({p.chart_a_deg_dms})</td>"
            f"<td>H{p.house_a_own}</td>"
            f"<td>H{p.house_a_from_b_lagna}</td>"
            f"<td>{p.chart_b_rashi_name} ({p.chart_b_deg_dms})</td>"
            f"<td>H{p.house_b_own}</td>"
            f"<td>H{p.house_b_from_a_lagna}</td></tr>"
        )
    lines.append("</tbody></table>")
    lines.append("<p class='note'>Legend: House (own chart) = placement counted from natal Lagna. House in other chart = placement counted from other chart's Lagna.</p>")

    # Mutual House Placements
    lines.append("<h2>3. Mutual House Placements (Chart B relative to Chart A)</h2>")
    lines.append("<table class='data-table'>")
    lines.append("<colgroup><col style='width: 11%'><col style='width: 13%'><col style='width: 9%'><col style='width: 13%'><col style='width: 9%'><col style='width: 11%'><col style='width: 11%'><col style='width: 12%'><col style='width: 11%'></colgroup>")
    lines.append(f"<thead><tr><th>Graha</th><th>{name_a} Pos</th><th>A House (own)</th><th>{name_b} Pos</th><th>B House (own)</th><th>B in A Lagna</th><th>B in A Moon</th><th>Relationship</th><th>Separation</th></tr></thead>")
    lines.append("<tbody>")
    for p in comp_res.planet_mutual_placements:
        lines.append(
            f"<tr><td><strong>{p.planet.title()}</strong></td>"
            f"<td>{p.chart_a_rashi_name} ({p.chart_a_deg_dms})</td>"
            f"<td>H{p.house_a_own}</td>"
            f"<td>{p.chart_b_rashi_name} ({p.chart_b_deg_dms})</td>"
            f"<td>H{p.house_b_own}</td>"
            f"<td>H{p.house_b_from_a_lagna}</td>"
            f"<td>H{p.house_b_from_a_moon}</td>"
            f"<td>{p.mutual_relationship}</td>"
            f"<td>{p.angular_separation_deg:.2f}°</td></tr>"
        )
    lines.append("</tbody></table>")
    lines.append("<p class='note'>Note: \"B in A Lagna\" and \"B in A Moon\" show Chart B's placement counted from Chart A's Lagna and Moon reference signs.</p>")

    # Inter-Chart Parashari Aspects
    lines.append("<h2>4. Inter-Chart Parashari Aspects (Graha Drishti)</h2>")
    lines.append("<table class='data-table'>")
    lines.append("<colgroup><col style='width: 12%'><col style='width: 18%'><col style='width: 12%'><col style='width: 14%'><col style='width: 10%'><col style='width: 20%'><col style='width: 14%'></colgroup>")
    lines.append("<thead><tr><th>Source</th><th>Aspecting Graha</th><th>Target</th><th>Target Body</th><th>Offset</th><th>Aspect Rule</th><th>Orb</th></tr></thead>")
    lines.append("<tbody>")
    for asp in comp_res.inter_chart_aspects:
        orb_str = f"{asp.orb_deg:.2f}°" if (asp.degree_aspect and asp.orb_deg is not None) else "—"
        src_lbl = f"<span class='badge badge-a'>[A]</span>" if "A" in str(asp.source_chart) else f"<span class='badge badge-b'>[B]</span>"
        tgt_lbl = f"<span class='badge badge-b'>[B]</span>" if "B" in str(asp.target_chart) else f"<span class='badge badge-a'>[A]</span>"
        lines.append(f"<tr><td>{src_lbl} {asp.source_chart}</td><td>{asp.aspecting_graha.title()} ({asp.aspecting_deg_dms})</td><td>{tgt_lbl} {asp.target_chart}</td><td>{asp.target_name.title()}</td><td>H{asp.house_offset}</td><td>{asp.aspect_rule}</td><td>{orb_str}</td></tr>")
    lines.append("</tbody></table>")
    lines.append("<p class='note'>Caption: Inter-Chart Parashari Graha Drishti shows full aspects cast across charts (all cast 7th; Mars 4th/8th; Jupiter 5th/9th; Saturn 3rd/10th).</p>")

    # Vimshottari Dashas
    if hasattr(comp_res, "dasha_comparison") and comp_res.dasha_comparison:
        dc = comp_res.dasha_comparison
        lines.append("<h2>5. Vimshottari Dasha Running Lineage</h2>")
        lines.append("<table class='data-table'>")
        lines.append("<colgroup><col style='width: 16%'><col style='width: 18%'><col style='width: 24%'><col style='width: 18%'><col style='width: 24%'></colgroup>")
        lines.append(f"<thead><tr><th>Dasha Level</th><th>{lbl_a} Lord</th><th>{lbl_a} Span</th><th>{lbl_b} Lord</th><th>{lbl_b} Span</th></tr></thead><tbody>")
        max_levels = max(len(dc.chart_a.levels), len(dc.chart_b.levels))
        for i in range(max_levels):
            la = dc.chart_a.levels[i] if i < len(dc.chart_a.levels) else None
            lb = dc.chart_b.levels[i] if i < len(dc.chart_b.levels) else None
            lvl_name = getattr(la, "level", None) or getattr(lb, "level", None) or f"L{i+1}"
            lord_a = getattr(la, "lord", "—") if la else "—"
            start_a = getattr(la, "start_local", None) or getattr(la, "start_utc", "")
            end_a = getattr(la, "end_local", None) or getattr(la, "end_utc", "")
            span_a = f"{_fmt_dmy(start_a[:10])} to {_fmt_dmy(end_a[:10])}" if start_a and end_a else "—"

            lord_b = getattr(lb, "lord", "—") if lb else "—"
            start_b = getattr(lb, "start_local", None) or getattr(lb, "start_utc", "")
            end_b = getattr(lb, "end_local", None) or getattr(lb, "end_utc", "")
            span_b = f"{_fmt_dmy(start_b[:10])} to {_fmt_dmy(end_b[:10])}" if start_b and end_b else "—"
            lines.append(f"<tr><td><strong>{lvl_name}</strong></td><td>{lord_a}</td><td>{span_a}</td><td>{lord_b}</td><td>{span_b}</td></tr>")
        lines.append("</tbody></table>")

    # Ashtakavarga
    if hasattr(comp_res, "ashtakavarga_comparison") and comp_res.ashtakavarga_comparison:
        av = comp_res.ashtakavarga_comparison
        lines.append("<h2>6. Ashtakavarga Bindu Comparison</h2>")

        # SAV Table
        sav_item = av.items.get("SAV")
        if sav_item:
            lines.append("<h3>Sarvashtakavarga (SAV) by House</h3>")
            lines.append("<table class='data-table'>")
            lines.append("<colgroup><col style='width: 12%'><col style='width: 22%'><col style='width: 16%'><col style='width: 22%'><col style='width: 16%'><col style='width: 12%'></colgroup>")
            lines.append(f"<thead><tr><th>House</th><th>{lbl_a} Sign</th><th>{lbl_a} Bindus</th><th>{lbl_b} Sign</th><th>{lbl_b} Bindus</th><th>Difference</th></tr></thead><tbody>")
            for h in range(1, 13):
                sa = ((av.chart_a_lagna_rashi - 1 + h - 1) % 12) + 1
                sb = ((av.chart_b_lagna_rashi - 1 + h - 1) % 12) + 1
                ba = sav_item.chart_a_bindus_by_sign[sa - 1] if sa - 1 < len(sav_item.chart_a_bindus_by_sign) else 0
                bb = sav_item.chart_b_bindus_by_sign[sb - 1] if sb - 1 < len(sav_item.chart_b_bindus_by_sign) else 0
                diff = ba - bb
                diff_str = f"+{diff}" if diff > 0 else str(diff)
                sa_name = RASHIS[sa - 1] if sa <= len(RASHIS) else str(sa)
                sb_name = RASHIS[sb - 1] if sb <= len(RASHIS) else str(sb)
                lines.append(f"<tr><td>H{h}</td><td>{sa_name}</td><td>{ba}</td><td>{sb_name}</td><td>{bb}</td><td class='diff-col'>{diff_str}</td></tr>")
            lines.append(f"<tr><td><strong>Total</strong></td><td>—</td><td><strong>{sav_item.chart_a_total}</strong></td><td>—</td><td><strong>{sav_item.chart_b_total}</strong></td><td class='diff-col'><strong>{sav_item.chart_a_total - sav_item.chart_b_total:+d}</strong></td></tr>")
            lines.append("</tbody></table>")

        # BAV Tables split into 2 stacked blocks for zero overflow
        lines.append("<h3>Bhinna Ashtakavarga (BAV) — Stacked Signs 1–6</h3>")
        lines.append("<table class='data-table'>")
        lines.append("<colgroup><col style='width: 16%'><col style='width: 14%'><col style='width: 14%'><col style='width: 14%'><col style='width: 14%'><col style='width: 14%'><col style='width: 14%'></colgroup>")
        lines.append(f"<thead><tr><th>Item</th><th>Ar (1) [A|B]</th><th>Ta (2) [A|B]</th><th>Ge (3) [A|B]</th><th>Cn (4) [A|B]</th><th>Le (5) [A|B]</th><th>Vi (6) [A|B]</th></tr></thead><tbody>")
        for k, v in av.items.items():
            r_cols = []
            for s_idx in range(6):
                b_a = v.chart_a_bindus_by_sign[s_idx] if s_idx < len(v.chart_a_bindus_by_sign) else 0
                b_b = v.chart_b_bindus_by_sign[s_idx] if s_idx < len(v.chart_b_bindus_by_sign) else 0
                r_cols.append(f"{b_a} | {b_b}")
            lines.append(f"<tr><td><strong>{v.item_label}</strong></td><td>{r_cols[0]}</td><td>{r_cols[1]}</td><td>{r_cols[2]}</td><td>{r_cols[3]}</td><td>{r_cols[4]}</td><td>{r_cols[5]}</td></tr>")
        lines.append("</tbody></table>")

        lines.append("<h3>Bhinna Ashtakavarga (BAV) — Stacked Signs 7–12 & Total</h3>")
        lines.append("<table class='data-table'>")
        lines.append("<colgroup><col style='width: 16%'><col style='width: 12%'><col style='width: 12%'><col style='width: 12%'><col style='width: 12%'><col style='width: 12%'><col style='width: 12%'><col style='width: 12%'></colgroup>")
        lines.append(f"<thead><tr><th>Item</th><th>Li (7) [A|B]</th><th>Sc (8) [A|B]</th><th>Sg (9) [A|B]</th><th>Cp (10) [A|B]</th><th>Aq (11) [A|B]</th><th>Pi (12) [A|B]</th><th>Total [A|B]</th></tr></thead><tbody>")
        for k, v in av.items.items():
            r_cols = []
            for s_idx in range(6, 12):
                b_a = v.chart_a_bindus_by_sign[s_idx] if s_idx < len(v.chart_a_bindus_by_sign) else 0
                b_b = v.chart_b_bindus_by_sign[s_idx] if s_idx < len(v.chart_b_bindus_by_sign) else 0
                r_cols.append(f"{b_a} | {b_b}")
            lines.append(f"<tr><td><strong>{v.item_label}</strong></td><td>{r_cols[0]}</td><td>{r_cols[1]}</td><td>{r_cols[2]}</td><td>{r_cols[3]}</td><td>{r_cols[4]}</td><td>{r_cols[5]}</td><td><strong>{v.chart_a_total} | {v.chart_b_total}</strong></td></tr>")
        lines.append("</tbody></table>")

    # Strength (Shadbala & Bhava Bala)
    if hasattr(comp_res, "strength_comparison") and comp_res.strength_comparison:
        sc = comp_res.strength_comparison
        lines.append("<h2>7. Comparative Planetary & Bhava Strength</h2>")

        # Shadbala Table
        lines.append("<h3>Shadbala Breakdown (Six Classical Potencies)</h3>")
        lines.append("<table class='data-table'>")
        lines.append("<colgroup><col style='width: 16%'><col style='width: 14%'><col style='width: 14%'><col style='width: 14%'><col style='width: 14%'><col style='width: 14%'><col style='width: 14%'></colgroup>")
        lines.append(f"<thead><tr><th>Graha</th><th>{lbl_a} Virupas</th><th>{lbl_a} Strength %</th><th>{lbl_a} Rank</th><th>{lbl_b} Virupas</th><th>{lbl_b} Strength %</th><th>{lbl_b} Rank</th></tr></thead><tbody>")
        for p in sc.planets:
            lines.append(
                f"<tr><td><strong>{p.planet_label}</strong></td>"
                f"<td>{p.val_a_virupas:.1f}</td><td>{p.val_a_pct:.0f}%</td><td>#{p.val_a_rank}</td>"
                f"<td>{p.val_b_virupas:.1f}</td><td>{p.val_b_pct:.0f}%</td><td>#{p.val_b_rank}</td></tr>"
            )
        lines.append("</tbody></table>")

        # Bhava Bala Table
        lines.append("<h3>Bhava Bala (House Potency)</h3>")
        lines.append("<table class='data-table'>")
        lines.append("<colgroup><col style='width: 16%'><col style='width: 21%'><col style='width: 21%'><col style='width: 21%'><col style='width: 21%'></colgroup>")
        lines.append(f"<thead><tr><th>House</th><th>{lbl_a} Virupas</th><th>{lbl_a} Rupas</th><th>{lbl_b} Virupas</th><th>{lbl_b} Rupas</th></tr></thead><tbody>")
        for b in sc.bhavas:
            lines.append(f"<tr><td>H{b.house}</td><td>{b.val_a_virupas:.1f}</td><td>{b.val_a_rupas:.2f}</td><td>{b.val_b_virupas:.1f}</td><td>{b.val_b_rupas:.2f}</td></tr>")
        lines.append("</tbody></table>")

    # Comparative Parameter Matrix (For Full Profile or Custom Groups)
    if p_norm == "full" or (p_norm == "custom" and custom_groups):
        lines.append("<h2>8. Comparative Parameter Matrix</h2>")
        selected_grps = comp_res.groups
        if p_norm == "custom" and custom_groups:
            c_set = {g.strip().lower() for g in custom_groups}
            selected_grps = [g for g in comp_res.groups if g.title.strip().lower() in c_set or any(c in g.title.lower() for c in c_set)]

        for grp in selected_grps:
            lines.append(f"<h3>{grp.title}</h3>")
            lines.append("<table class='data-table'>")
            lines.append("<colgroup><col style='width: 24%'><col style='width: 16%'><col style='width: 20%'><col style='width: 20%'><col style='width: 20%'></colgroup>")
            lines.append(f"<thead><tr><th>Feature</th><th>Context</th><th>{lbl_a}</th><th>{lbl_b}</th><th>Difference</th></tr></thead><tbody>")
            for r in grp.rows:
                lines.append(f"<tr><td>{r.feature}</td><td>{r.context or '—'}</td><td>{r.val_a}</td><td>{r.val_b}</td><td class='diff-col'>{r.diff}</td></tr>")
            lines.append("</tbody></table>")

    lines.append("<p style='font-size: 7.2pt; color: #555; margin-top: 5mm; border-top: 0.5pt solid #ccc; padding-top: 2mm;'><em>Descriptive comparison only; strictly zero compatibility scores, quality ratings, or predictive claims.</em></p>")
    lines.append("</body></html>")

    output_html = "\n".join(lines)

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
            output_html = re.sub(re.escape(term), repl, output_html, flags=re.IGNORECASE)

    return output_html
