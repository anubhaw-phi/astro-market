"""Full-Application Classical & Mathematical Audit Markdown Export Service."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import zoneinfo

from dateutil import parser as dt_parser

from src.astro.arudhas import compute_arudhas
from src.astro.ashtakavarga import compute_ashtakavarga
from src.astro.bhava_chalit import compute_bhava_chalit
from src.astro.constants import NAKSHATRAS, RASHIS
from src.astro.dignity import calculate_planet_dignity
from src.astro.karakas import compute_charakarakas
from src.astro.shadbala import calculate_shadbala, _has_neecha_bhanga
from src.astro.special_lagnas import compute_special_lagnas
from src.astro.time_utils import datetime_to_jd, format_dms
from src.astro.transits import generate_sade_sati_timeline
from src.astro.types import AstroState
from src.astro.vargas import build_shodashavarga_state
from src.astro.workbench_service import (
    HOUSE_LIFE_AREA_LABELS,
    PANCHADHA_LABELS,
    PLANET_ORDER_9,
    build_prediction_workbench,
)

VARGA_ALL_16 = [
    "D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12",
    "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60",
]
PLANETS_7 = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]
RASHI_SHORT = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]


def _f(val: Optional[float], digits: int = 2) -> str:
    if val is None:
        return "—"
    return f"{val:.{digits}f}"


def _signed(val: float, digits: int = 2) -> str:
    sign = "+" if val > 0 else ""
    return f"{sign}{val:.{digits}f}"


def _fmt_local_dt(dt_val: Any, tz_str: str, date_only: bool = False) -> str:
    """Formats a datetime or ISO string strictly in the target local timezone with short TZ abbr."""
    if not dt_val:
        return "—"
    try:
        if isinstance(dt_val, str):
            dt = dt_parser.parse(dt_val)
        else:
            dt = dt_val
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        tz_obj = zoneinfo.ZoneInfo(tz_str or "Asia/Kolkata")
        loc = dt.astimezone(tz_obj)
        if date_only:
            return loc.strftime("%Y-%m-%d")
        tz_abbr = loc.tzname() or tz_str
        return f"{loc.strftime('%d-%m-%Y %H:%M:%S')} {tz_abbr}"
    except Exception:
        return str(dt_val)


def _fmt_local_time_only(local_str: Optional[str], tz_abbr: str) -> str:
    """Formats 'YYYY-MM-DD HH:MM:SS' as 'HH:MM:SS <TZ>'."""
    if not local_str:
        return "—"
    parts = str(local_str).split(" ")
    t_part = parts[1] if len(parts) > 1 else parts[0]
    return f"{t_part} {tz_abbr}".strip()


def build_full_audit_markdown(
    *,
    chart_name: str,
    place_name: str,
    chart_state: AstroState,
    dt_utc: datetime,
    lat: float,
    lon: float,
    target_dt_utc: datetime,
    active_tz: str,
    ayanamsa_id: str,
    node_calc: str,
    engine: Any,
    transit_lat: Optional[float] = None,
    transit_lon: Optional[float] = None,
    transit_tz: Optional[str] = None,
) -> str:
    """Generates a complete, line-by-line verifiable Markdown audit of every computed module."""
    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)
    if target_dt_utc.tzinfo is None:
        target_dt_utc = target_dt_utc.replace(tzinfo=timezone.utc)

    wb = build_prediction_workbench(
        chart_state=chart_state,
        dt_utc=dt_utc,
        lat=lat,
        lon=lon,
        target_dt_utc=target_dt_utc,
        active_tz=active_tz,
        ayanamsa_id=ayanamsa_id,
        node_calc=node_calc,
        engine=engine,
        transit_lat=transit_lat,
        transit_lon=transit_lon,
        transit_tz=transit_tz,
    )

    grahas = chart_state.grahas
    asc_rashi = chart_state.ascendant_rashi
    graha_rashis = {p: g.rashi for p, g in grahas.items()}
    graha_lons = {p: g.sidereal_lon for p, g in grahas.items()}

    shadbala = calculate_shadbala(
        chart_state=chart_state,
        dt_utc=dt_utc,
        lat=lat,
        lon=lon,
        ayanamsa_id=ayanamsa_id,
    )
    ashtakavarga = compute_ashtakavarga(
        ascendant_rashi=asc_rashi,
        graha_rashis=graha_rashis,
        ashtakavarga_school="jhora",
    )
    jd = datetime_to_jd(dt_utc)
    graha_houses = {p: g.house for p, g in grahas.items()}
    bhava_chalit = compute_bhava_chalit(
        jd_ut=jd,
        lat=lat,
        lon=lon,
        ayanamsa_val=chart_state.ayanamsa_value,
        graha_longitudes=graha_lons,
        graha_whole_sign_houses=graha_houses,
    )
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
    ss_timeline = generate_sade_sati_timeline(
        natal_moon_rashi=grahas["moon"].rashi,
        birth_dt_utc=dt_utc,
        years_forward=90,
        node_calc=node_calc,
    )

    jd = datetime_to_jd(dt_utc)
    bp = wb.get("birth_panchanga") or {}
    crux_by_id = {r["id"]: r for r in wb["graha_crux"]}
    chalit_by_planet = {sp.planet.lower(): sp for sp in bhava_chalit.shifted_planets}
    bhava_by_num = {b.bhava: b for b in shadbala.bhavas}
    max_bhava_bala = max((b.total_bhava_bala for b in shadbala.bhavas), default=1.0) or 1.0

    lines: List[str] = []
    add = lines.append
    analysis_tz = transit_tz or active_tz or "Asia/Kolkata"
    birth_tz = active_tz or "Asia/Kolkata"
    birth_tz_abbr = bp.get("tz_abbr") or (dt_utc.astimezone(zoneinfo.ZoneInfo(birth_tz)).tzname() or birth_tz)
    nak_display = str(bp.get("nakshatra_name_en") or "—")
    if "(Pada" not in nak_display and bp.get("nakshatra_pada"):
        nak_display = f"{nak_display} (Pada {bp['nakshatra_pada']})"

    add(f"# Full-Application Classical & Mathematical Audit — {chart_name}")
    add("")
    add(f"- **Generated:** `{_fmt_local_dt(datetime.now(timezone.utc), analysis_tz)}`")
    add(f"- **Analysis Timestamp:** `{_fmt_local_dt(wb['target_datetime'], analysis_tz)}`")
    add(f"- **Ayanamsa:** `{ayanamsa_id}` (`{format_dms(chart_state.ayanamsa_value)}`, `{chart_state.ayanamsa_value:.6f}°`)")
    add(f"- **Node Mode:** `{node_calc}`")
    add("")

    # ------------------------------------------------------------------
    # 1. Birth Metadata, Ayanamsa & 5-Limb Birth Panchanga
    # ------------------------------------------------------------------
    add("## 1. Birth Metadata, Ayanamsa & 5-Limb Birth Panchanga (*BPHS* Ch. 3)")
    add("")
    add("| Parameter | Value |")
    add("| :--- | :--- |")
    add(f"| Native Name | **{chart_name}** |")
    add(f"| Birth Place | {place_name or 'N/A'} (`{lat:.4f}°`, `{lon:.4f}°`, `{birth_tz}`) |")
    add(f"| Birth Datetime (Local) | `{_fmt_local_dt(dt_utc, birth_tz)}` |")
    add(f"| Julian Day (UT) | `{jd:.6f}` |")
    add(f"| Sidereal Ayanamsa | `{format_dms(chart_state.ayanamsa_value)}` (`{chart_state.ayanamsa_value:.6f}°`) |")
    add(f"| Sunrise / Sunset (Local) | `↑ {_fmt_local_time_only(bp.get('sunrise_local'), birth_tz_abbr)}` / `↓ {_fmt_local_time_only(bp.get('sunset_local'), birth_tz_abbr)}` |")
    add(f"| Vara (Weekday & Lord) | **{bp.get('vara_name_en', '—')}** (Lord: `{bp.get('vara_lord', '—')}`) |")
    add(f"| Tithi (& Lord) | **{bp.get('tithi_name_en', '—')}** (Lord: `{bp.get('tithi_lord', '—')}`) |")
    add(f"| Janma Nakshatra & Pada | **{nak_display}** (Lord: `{bp.get('nakshatra_lord', '—')}`) |")
    add(f"| Nitya Yoga | **{bp.get('yoga_name_en', '—')}** |")
    add(f"| Karana | **{bp.get('karana_name_en', '—')}** |")
    add("")

    # ------------------------------------------------------------------
    # 2. D1 Rashi & Sripati Bhava Chalit Cusps + Planetary Positions
    # ------------------------------------------------------------------
    add("## 2. D1 Rashi & Sripati Bhava Chalit Planetary Positions")
    add("")
    add("| Body | Sidereal Lon (0–360°) | Intra-Sign DMS | Sign (H#) | Chalit H# | Nakshatra (Pada / Lord) | Speed (°/d) | Flags | Dignity & Maitri | Avastha (Baladi / Jagradadi) | Karaka |")
    add("| :--- | ---: | ---: | :--- | :---: | :--- | ---: | :--- | :--- | :--- | :---: |")

    asc_row = crux_by_id["lagna"]
    add(
        f"| **Lagna** | `{chart_state.ascendant_sidereal:.4f}°` | `{chart_state.ascendant_deg_dms}` | "
        f"{RASHIS[asc_rashi - 1]} (H1) | H1 | {asc_row['nakshatra']} (P{asc_row['nakshatra_pada']} / {asc_row['nakshatra_lord'].title()}) | "
        f"— | — | Ascendant | {asc_row['baladi_avastha']} / {asc_row['jagradadi_avastha']} | Lagna |"
    )

    for p in PLANET_ORDER_9:
        g = grahas[p]
        dig = calculate_planet_dignity(p, g.rashi, g.degree, graha_rashis)
        nb = _has_neecha_bhanga(p, chart_state, graha_rashis, asc_rashi) if dig.dignity == "debilitated" else False
        sp = chalit_by_planet.get(p)
        ch_h = sp.chalit_house if sp else g.house
        ch_str = f"H{ch_h}" + (" (Shifted)" if sp and sp.shifted else "")
        flags: List[str] = []
        if g.retrograde and p not in ("rahu", "ketu"):
            flags.append("R")
        if g.combust:
            flags.append(f"C (orb {g.sun_elongation:.2f}°)")
        if g.vargottama:
            flags.append("V")
        if nb:
            flags.append("NB")
        maitri_str = PANCHADHA_LABELS.get(dig.panchadha_relationship, dig.panchadha_relationship.title())
        row_c = crux_by_id.get(p, {})
        add(
            f"| **{p.title()}** | `{g.sidereal_lon:.4f}°` | `{g.deg_dms}` | "
            f"{RASHIS[g.rashi - 1]} (H{g.house}) | {ch_str} | "
            f"{NAKSHATRAS[g.nakshatra - 1]} (P{g.pada} / {g.nakshatra_lord.title()}) | "
            f"`{_signed(g.speed, 2)}` | {', '.join(flags) or '—'} | "
            f"{dig.dignity.replace('_', ' ').title()} · {maitri_str} | "
            f"{row_c.get('baladi_avastha', '—')} / {row_c.get('jagradadi_avastha', '—')} | "
            f"{karaka_by_planet.get(p, '—')} |"
        )
    add("")

    add("### 2b. Sripati Bhava Chalit 12-House Cusp Boundaries")
    add("")
    add("| Bhava | Start (Sandhi) | Midpoint (Madhya) | End (Sandhi) | Sign at Madhya | Chalit Occupants |")
    add("| :---: | ---: | ---: | ---: | :--- | :--- |")
    for ch in bhava_chalit.houses:
        occ = ", ".join(o.title() for o in ch.occupants) if ch.occupants else "—"
        add(
            f"| **H{ch.house}** | `{ch.start_dms}` (`{ch.start_deg:.2f}°`) | "
            f"`{ch.madhya_dms}` (`{ch.madhya_deg:.2f}°`) | "
            f"`{ch.end_dms}` (`{ch.end_deg:.2f}°`) | {RASHIS[ch.sign_at_madhya - 1]} | {occ} |"
        )
    add("")

    # ------------------------------------------------------------------
    # 3. Complete Divisional Chart Matrix (D1 through D60)
    # ------------------------------------------------------------------
    add("## 3. Complete Divisional Chart Matrix (`D1` through `D60`)")
    add("")
    present_vargas = [vk for vk in VARGA_ALL_16 if vk == "D1" or vk in varga_state.charts]
    add("| Body | " + " | ".join(present_vargas) + " |")
    add("| :--- | " + " | ".join(":---" for _ in present_vargas) + " |")

    asc_cells: List[str] = []
    for vk in present_vargas:
        if vk == "D1":
            asc_cells.append(RASHIS[asc_rashi - 1])
        else:
            vc = varga_state.charts[vk]
            asc_cells.append(vc.ascendant_rashi_name)
    add("| **Lagna** | " + " | ".join(asc_cells) + " |")

    for p in PLANET_ORDER_9:
        p_cells: List[str] = []
        for vk in present_vargas:
            if vk == "D1":
                g = grahas[p]
                dig = calculate_planet_dignity(p, g.rashi, g.degree, graha_rashis)
                v_tag = " [V]" if g.vargottama else ""
                p_cells.append(f"{RASHIS[g.rashi - 1]} ({dig.dignity.replace('_', ' ').title()}){v_tag}")
            else:
                vc = varga_state.charts[vk]
                vp = vc.planets.get(p)
                if vp:
                    v_tag = " [V]" if vp.is_vargottama else ""
                    p_cells.append(f"{vp.rashi_name} ({vp.dignity.replace('_', ' ').title()}){v_tag}")
                else:
                    p_cells.append("—")
        add(f"| **{p.title()}** | " + " | ".join(p_cells) + " |")
    add("")

    # ------------------------------------------------------------------
    # 4. Shadbala (7 Physical Grahas) & Ishta / Kashta Phala
    # ------------------------------------------------------------------
    add("## 4. Shadbala (7 Physical Grahas) & Ishta / Kashta Phala (*BPHS* Ch. 27–28)")
    add("")
    add("| Planet | Sthana | Dig | Kaala | Cheshta | Naisargika | Drik | Total Virupas | Rupas | Req Rupas | Attainment % | Rank | Ishta | Kashta |")
    add("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: |")
    for p in PLANETS_7:
        ps = shadbala.planets[p]
        add(
            f"| **{p.title()}** | `{ps.sthana_bala.total_sthana_bala:.2f}` | `{ps.dig_bala:.2f}` | "
            f"`{ps.kaala_bala.total_kaala_bala:.2f}` | `{ps.chesta_bala:.2f}` | `{ps.naisargika_bala:.2f}` | "
            f"`{ps.drik_bala:.2f}` | **`{ps.total_shadbala:.2f}`** | `{ps.shadbala_rupas:.2f}` | "
            f"`{ps.minimum_requirement:.2f}` | **`{ps.strength_pct:.1f}%`** | #{ps.relative_rank} | "
            f"`{ps.ishta_phala:.2f}` | `{ps.kashta_phala:.2f}` |"
        )
    add("")

    add("### 4b. Sthana Bala & Kaala Bala Sub-Component Breakdown (Virupas)")
    add("")
    add("| Planet | Uchcha | Saptavargaja | Ojhayugma | Kendradi | Drekkana | Nathonnatha | Paksha | Tribhaga | Abda | Masa | Vara | Hora | Ayana | Yuddha |")
    add("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for p in PLANETS_7:
        sb = shadbala.planets[p].sthana_bala
        kb = shadbala.planets[p].kaala_bala
        add(
            f"| **{p.title()}** | `{sb.ochcha_bala:.2f}` | `{sb.saptavargaja_bala:.2f}` | `{sb.ojayugmarasyamsa_bala:.2f}` | "
            f"`{sb.kendra_bala:.2f}` | `{sb.drekkana_bala:.2f}` | "
            f"`{kb.nathonnatha_bala:.2f}` | `{kb.paksha_bala:.2f}` | `{kb.thribhaga_bala:.2f}` | "
            f"`{kb.abda_bala:.2f}` | `{kb.masa_bala:.2f}` | `{kb.vara_bala:.2f}` | "
            f"`{kb.hora_bala:.2f}` | `{kb.ayana_bala:.2f}` | `{kb.yuddha_bala:.2f}` |"
        )
    add("")

    # ------------------------------------------------------------------
    # 5. Chaya Graha (Rahu & Ketu) 4-Pillar Composite Strength Audit
    # ------------------------------------------------------------------
    add("## 5. Chaya Graha (`Rahu` & `Ketu`) 4-Pillar Composite Strength Audit (*BPHS* Ch. 34 & 47)")
    add("")
    for np_key in ("rahu", "ketu"):
        ns = shadbala.nodal_strengths.get(np_key)
        if not ns:
            continue
        add(f"### {np_key.title()} — Composite Score: `{ns.composite_pct}%` (`{ns.tier}`)")
        add("")
        add(f"- **D1 Sign / House:** `{ns.d1_sign}` (`H{ns.house_num}`) · **D1 Dignity:** `{ns.d1_sign_dignity}` · **House SAV:** `{ns.house_sav}`")
        add(f"- **Nakshatra / Pada:** `{ns.nakshatra_name} · P{ns.pada}` ({ns.nakshatra_lord_summary})")
        nb_tag = " · Neecha Bhanga" if ns.dispositor_neecha_bhanga else ""
        comb_tag = " · Combust" if ns.dispositor_combust else ""
        add(
            f"- **Dispositor:** `{ns.dispositor_name.title()}` in `H{ns.dispositor_house}` "
            f"(`{ns.dispositor_strength_pct:.1f}%` Shadbala, {ns.dispositor_dignity.replace('_', ' ').title()}{nb_tag}{comb_tag})"
        )
        add(f"- **D9 Navamsa:** `{ns.d9_sign}` (`{ns.d9_dignity}`)")
        add(f"- **Drishti & Conjunctions:** {', '.join(ns.aspects_and_conjunctions) if ns.aspects_and_conjunctions else 'None'}")
        add(f"- **Result Tendency:** `{ns.result_tendency}` — {ns.tendency_reason}")
        add(f"- **Functional Role:** {ns.functional_role}")
        add(f"- **Arudha / Special Lagna Links:** {', '.join(ns.arudha_and_special_links) if ns.arudha_and_special_links else 'None'}")
        add("")
        add("| Pillar | Weight | Raw Sub-Score | Weighted Points | Classical Basis & Inputs |")
        add("| :--- | :---: | ---: | ---: | :--- |")
        sum_parts: List[str] = []
        for pl in ns.pillars:
            add(f"| **{pl.name}** | `{pl.weight_pct}%` | `{pl.raw_score:.2f}` | `{pl.weighted_points:.2f}` | {pl.summary} (*{pl.citation}*) |")
            sum_parts.append(f"`{pl.raw_score:.2f} × {pl.weight_pct/100:.2f} = {pl.weighted_points:.2f}`")
        add("")
        add(f"**Exact Sum Formula:** {' + '.join(sum_parts)} = **`{sum(pl.weighted_points for pl in ns.pillars):.2f}`** → Rounded **`{ns.composite_pct}%`**")
        add("")

    # ------------------------------------------------------------------
    # 6. Bhava Bala (12 Houses) & Special Lagnas / Arudha Padas
    # ------------------------------------------------------------------
    add("## 6. Bhava Bala (12 Houses) & Special Lagnas / Arudha Padas (*BPHS* Ch. 5, 27, 29)")
    add("")
    add("| Bhava | Ruler | Bhavadhipati | Bhavdig | Bhavdrishti | Total Virupas | Rupas | Rel % | Rank | Bhavat Bhavam |")
    add("| :---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: |")
    for h in range(1, 13):
        bb = bhava_by_num[h]
        rel = bb.total_bhava_bala / max_bhava_bala * 100.0
        mirror = ((h - 1 + h - 1) % 12) + 1
        add(
            f"| **H{h}** | {bb.ruler.title()} | `{bb.bhavadhipati_bala:.2f}` | `{bb.bhavdig_bala:.2f}` | "
            f"`{bb.bhavdrishti_bala:.2f}` | **`{bb.total_bhava_bala:.2f}`** | `{bb.bhava_rupas:.2f}` | "
            f"`{rel:.1f}%` | #{bb.relative_rank} | H{mirror} |"
        )
    add("")

    add("### 6b. Arudha Padas & Special Lagnas")
    add("")
    add("| Symbol | Name | Sign | House from Lagna | Degree |")
    add("| :--- | :--- | :--- | :---: | ---: |")
    for _, item in arudhas_res.arudhas.items():
        add(f"| **{item.symbol}** | {item.name} | {RASHIS[item.rashi - 1]} | H{item.house_from_lagna} | — |")
    for _, sl_item in special_lagnas_res.items.items():
        sl_h = ((sl_item.rashi - asc_rashi + 12) % 12) + 1
        deg_str = getattr(sl_item, "deg_dms", None) or "—"
        add(f"| **{sl_item.symbol}** | {sl_item.name} | {RASHIS[sl_item.rashi - 1]} | H{sl_h} | `{deg_str}` |")
    add("")

    # ------------------------------------------------------------------
    # 7. Complete Ashtakavarga Tables (BPHS Ch. 66–72)
    # ------------------------------------------------------------------
    add("## 7. Complete Ashtakavarga Tables (*BPHS* Ch. 66–72)")
    add("")
    add("| Contributor | " + " | ".join(RASHI_SHORT) + " | Total | Rashi Pinda | Graha Pinda | Shodhya Pinda |")
    add("| :--- | " + " | ".join(":---:" for _ in range(12)) + " | :---: | :---: | :---: | :---: |")
    for key in [*PLANETS_7, "lagna"]:
        res = ashtakavarga.planets.get(key)
        if not res:
            continue
        sh = res.shodhana
        add(
            f"| **{key.title()}** | " + " | ".join(str(v) for v in res.bav) +
            f" | **{res.total_bindus}** | `{sh.rashi_pinda}` | `{sh.graha_pinda}` | `{sh.shodhya_pinda}` |"
        )
    add(
        "| **SAV (Sun–Sat)** | " + " | ".join(f"**{v}**" for v in ashtakavarga.sav) +
        f" | **{ashtakavarga.total_sav_bindus}** | — | — | — |"
    )
    add("")

    # ------------------------------------------------------------------
    # 8. Active Multi-System Dashas, Sade Sati, Varshaphal & Gochar Audit
    # ------------------------------------------------------------------
    add("## 8. Active Multi-System Dashas, Sade Sati, Varshaphal & Gochar Audit")
    add("")
    ts = wb["timing_strip"]

    add("### 8a. Active Dasha Chains (For Target Timestamp)")
    add("")
    for sys_key, sys_title in [("vimshottari", "Vimshottari"), ("yogini", "Yogini"), ("chara", "Jaimini Chara")]:
        chain = ts[sys_key]["chain"]
        add(f"- **{sys_title}:** " + " > ".join(
            f"`{c.get('raw_name', '')}` ({_fmt_local_dt(c.get('start_utc') or c.get('start_date'), birth_tz, date_only=True)} → {_fmt_local_dt(c.get('end_utc') or c.get('end_date'), birth_tz, date_only=True)})"
            for c in chain
        ))
    add("")

    add("### 8b. Shani Sade Sati & Dhaiya Timeline")
    add("")
    add("| Phase | Saturn Rashi | Start Date | End Date | Active Now |")
    add("| :--- | :--- | :---: | :---: | :---: |")
    for sp in ss_timeline[:18]:
        add(f"| {sp.phase_name_en} | {sp.saturn_rashi_name} | `{sp.start_date}` | `{sp.end_date}` | {'**YES**' if sp.is_active else 'No'} |")
    add("")

    add("### 8c. Varshaphal Score Audit (`X / 15 pts`)")
    add("")
    vp_info = ts["varshaphal"]
    ov_var = wb["overview"]["timing_breakdown"]["varshaphal_alignment"]
    add(
        f"- **Year {vp_info['target_year']}:** Varsha Lagna `{vp_info['varsha_lagna_name']}` · "
        f"Muntha `{vp_info['muntha_name']}` (`H{vp_info['muntha_house']}`) · "
        f"Varsheshwara `{vp_info['varsheshwara'].title()}` · "
        f"Mudda `{str(vp_info.get('active_mudda_lord') or '—').title()}` · "
        f"Score: **`{ov_var['points']} / {ov_var['weight']} pts`**"
    )
    add("")
    add("| Factor | Condition | Points |")
    add("| :--- | :--- | ---: |")
    for item in ov_var.get("audit_items") or []:
        add(f"| {item['label']} | {item['detail']} | `{_signed(item['delta'], 2)}` |")
    add("")

    add("### 8d. Live Gochar (Transits), Nadi ±3° Hits & Score Audit (`X / 25 pts`)")
    add("")
    ov_goc = wb["overview"]["timing_breakdown"]["gochar_transit_bav"]
    add(f"- **Overview Gochar Score:** **`{ov_goc['points']} / {ov_goc['weight']} pts`** · **Double Transit Houses:** `{', '.join(f'H{h}' for h in ts['double_transits']) or 'None'}`")
    add("")
    add("| Transit Planet | Rashi | DMS | H (Lagna) | H (Moon) | Transit BAV | SAV |")
    add("| :--- | :--- | ---: | :---: | :---: | :---: | :---: |")
    for tp_key in PLANET_ORDER_9:
        tp = wb["charts"]["transits"]["planets"].get(tp_key)
        if not tp:
            continue
        bav_s = f"`{tp['bav_bindus']}/8`" if tp_key not in ("rahu", "ketu") else "N/A"
        r_tag = " (R)" if tp.get("retrograde") and tp_key not in ("rahu", "ketu") else ""
        add(
            f"| **{tp_key.title()}{r_tag}** | {tp['rashi_name']} | `{tp['deg_dms']}` | "
            f"H{tp['house_from_lagna']} | H{tp['house_from_moon']} | {bav_s} | `{tp['sav_bindus']}` |"
        )
    add("")
    add("| Gochar Audit Factor | Condition | Points |")
    add("| :--- | :--- | ---: |")
    for item in ov_goc.get("audit_items") or []:
        add(f"| {item['label']} | {item['detail']} | `{_signed(item['delta'], 2)}` |")
    add("")

    # ------------------------------------------------------------------
    # 9. Single-Glance Workbench 12-House Quantitative Matrix
    # ------------------------------------------------------------------
    add("## 9. Single-Glance Workbench 12-House Quantitative Matrix (Layers A & B)")
    add("")
    add("| Scope | Natal % | Bhava (25) | Bhavapati (25) | Karaka (20) | Nak/Varga (15) | SAV/BAV (15) | Timing % | Vim (45) | Chara+Yog (15) | Gochar (25) | Varsha (15) |")
    add("| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

    scopes = [("Overview", wb["overview"])] + [
        (HOUSE_LIFE_AREA_LABELS[h]["short"], wb["life_areas"][str(h)])
        for h in range(1, 13)
    ]
    for label, sc in scopes:
        nb = sc["natal_breakdown"]
        tb = sc["timing_breakdown"]
        add(
            f"| **{label}** | **`{sc['natal_promise_pct']:.1f}%`** | "
            f"`{nb['bhava_strength']['points']:.2f}` | `{nb['bhavesha_strength']['points']:.2f}` | "
            f"`{nb['sthira_karaka_strength']['points']:.2f}` | `{nb['nakshatra_varga']['points']:.2f}` | "
            f"`{nb['ashtakavarga_capacity']['points']:.2f}` | **`{sc['timing_favorability_pct']:.1f}%`** | "
            f"`{tb['vimshottari_dasha']['points']:.2f}` | `{tb['secondary_dashas']['points']:.2f}` | "
            f"`{tb['gochar_transit_bav']['points']:.2f}` | `{tb['varshaphal_alignment']['points']:.2f}` |"
        )
    add("")

    return "\n".join(lines)
