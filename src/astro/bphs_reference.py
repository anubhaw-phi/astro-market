"""BPHS Classical + Modern Reference Loader and Multi-System Dasha Insights Evaluator.

Loads canonical Brihat Parashara Hora Shastra (BPHS) knowledge-base JSON datasets
(`data/bphs/bhavas_bphs.json` and `data/bphs/grahas_bphs.json`) and provides a
deterministic evaluator across:
- Vimshottari Dasha (Levels 1–4: MD, AD, PD, SD)
- Yogini Dasha (Levels 1–4 mapped to canonical Graha lords)
- Jaimini Chara Dasha (Levels 1–4 with Rashi Drishti, Chara Karakas, Bhava Bala & SAV)

All house-level fruits and warnings are strictly grouped and deduplicated per house
(H1–H12) so overlapping Dasha lords merge into one combined card.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from dateutil import parser as dt_parser

from src.astro.ashtakavarga import compute_ashtakavarga
from src.astro.bhava_chalit import compute_bhava_chalit
from src.astro.constants import NAKSHATRAS, RASHI_LORDS, get_nakshatra_lord
from src.astro.dasha import LEVEL_CODES, LEVEL_NAMES, get_running_dasha_6_levels
from src.astro.dasha_systems import (
    CHARA_SIGNS_ORDER,
    YOGINI_LORDS,
    get_running_chara_6_levels,
    get_running_yogini_6_levels,
)
from src.astro.karakas import compute_charakarakas
from src.astro.shadbala import calculate_shadbala
from src.astro.time_utils import datetime_to_jd, format_dms
from src.astro.types import AstroState


_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_BPHS_DIR = _PROJECT_ROOT / "data" / "bphs"

_RASHI_TITLES = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)

_LEVEL_WEIGHTS: Dict[int, float] = {
    1: 1.0,
    2: 0.75,
    3: 0.50,
    4: 0.25,
}

_LEVEL_ROLE_LABELS: Dict[int, str] = {
    1: "Primary Driver",
    2: "Primary Sub-Period",
    3: "Tactical Trigger",
    4: "Micro Trigger",
}

_KARAKA_SHORT_ALIAS: Dict[str, str] = {
    "AtK": "AK",
    "AmK": "AmK",
    "BhK": "BK",
    "MaK": "MK",
    "PuK": "PK",
    "GnK": "GK",
    "DaK": "DK",
}

_POSITIVE_KARAKAS = {"AtK", "AmK", "PuK", "DaK"}
_CHALLENGE_KARAKAS = {"GnK"}


def _read_json_file(path: Path) -> List[Dict[str, Any]]:
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError(f"Expected JSON array in {path}")
    return data


@lru_cache(maxsize=4)
def _cached_bhavas(path_str: str) -> List[Dict[str, Any]]:
    return _read_json_file(Path(path_str))


@lru_cache(maxsize=4)
def _cached_grahas(path_str: str) -> List[Dict[str, Any]]:
    return _read_json_file(Path(path_str))


def load_bhavas_bphs(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Loads all 12 BPHS Bhava entries from JSON."""
    target = Path(path) if path is not None else (_DEFAULT_BPHS_DIR / "bhavas_bphs.json")
    return _cached_bhavas(str(target.resolve()))


def load_grahas_bphs(path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Loads all 9 BPHS Graha entries from JSON."""
    target = Path(path) if path is not None else (_DEFAULT_BPHS_DIR / "grahas_bphs.json")
    return _cached_grahas(str(target.resolve()))


def load_bphs_reference(lang: str = "en") -> Dict[str, Any]:
    """Returns combined BPHS reference payload for API & RAG agents."""
    bhavas = load_bhavas_bphs()
    grahas = load_grahas_bphs()
    if lang == "hi":
        bhavas_out = []
        for b in bhavas:
            item = dict(b)
            for k in (
                "sanskrit_name",
                "classification",
                "body_parts_health",
                "classical_significations",
                "modern_era_domains",
                "favorable_triggers",
                "unfavorable_triggers",
            ):
                if f"{k}_hi" in item and item[f"{k}_hi"] is not None:
                    item[k] = item[f"{k}_hi"]
            bhavas_out.append(item)
        grahas_out = []
        for g in grahas:
            item = dict(g)
            for k in (
                "sanskrit_name",
                "natural_nature",
                "tatva",
                "guna",
                "classical_karakatwas",
                "modern_era_karakatwas",
                "strong_ishta_fruits",
                "afflicted_kashta_warnings",
            ):
                if f"{k}_hi" in item and item[f"{k}_hi"] is not None:
                    item[k] = item[f"{k}_hi"]
            grahas_out.append(item)
        bhavas, grahas = bhavas_out, grahas_out
    return {
        "bhavas": bhavas,
        "grahas": grahas,
        "meta": {
            "bhavas_count": len(bhavas),
            "grahas_count": len(grahas),
            "source": "बृहत्पाराशर होराशास्त्र (BPHS अध्याय 3, 11–23, 27–28, 32, 47)" if lang == "hi" else "Brihat Parashara Hora Shastra (BPHS Ch. 3, 11–23, 27–28, 32, 47)",
        },
    }


def _to_dict(obj: Any) -> Dict[str, Any]:
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    return dict(obj)


def _house_rashi(lagna_rashi: int, house_num: int) -> int:
    return ((lagna_rashi - 1 + (house_num - 1)) % 12) + 1


def _owned_houses_map(lagna_rashi: int) -> Dict[str, List[int]]:
    owned: Dict[str, List[int]] = {}
    for h in range(1, 13):
        r = _house_rashi(lagna_rashi, h)
        lord = RASHI_LORDS[r]
        owned.setdefault(lord, []).append(h)
    return owned


def _get_rashi_drishti_sources(target_rashi: int) -> List[int]:
    """Returns all rashis (1-12) that cast Jaimini Rashi Drishti onto target_rashi."""
    movable = {1, 4, 7, 10}
    fixed = {2, 5, 8, 11}
    dual = {3, 6, 9, 12}

    if target_rashi in movable:
        adjacent_fixed = (target_rashi % 12) + 1
        return sorted(r for r in fixed if r != adjacent_fixed)
    if target_rashi in fixed:
        adjacent_movable = ((target_rashi - 2) % 12) + 1
        return sorted(r for r in movable if r != adjacent_movable)
    return sorted(r for r in dual if r != target_rashi)


def _resolve_chalit_houses(
    chart_data: Dict[str, Any],
    state_dict: Dict[str, Any],
    graha_whole_sign: Dict[str, int],
) -> Dict[str, int]:
    """Resolves Chalit house per planet from provided payload or Swiss Ephemeris."""
    chalit_raw = _to_dict(chart_data.get("bhava_chalit"))
    if chalit_raw and chalit_raw.get("shifted_planets"):
        return {
            str(item["planet"]).lower(): int(item["chalit_house"])
            for item in chalit_raw["shifted_planets"]
            if "planet" in item and "chalit_house" in item
        }

    grahas = state_dict.get("grahas") or {}
    if (
        state_dict.get("datetime_utc")
        and state_dict.get("latitude") is not None
        and state_dict.get("longitude") is not None
        and state_dict.get("ayanamsa_value") is not None
        and grahas
    ):
        try:
            dt_raw = state_dict["datetime_utc"]
            dt_val = dt_parser.parse(dt_raw) if isinstance(dt_raw, str) else dt_raw
            jd_ut = datetime_to_jd(dt_val)
            graha_lons = {k: float(v["sidereal_lon"]) for k, v in grahas.items()}
            bc = compute_bhava_chalit(
                jd_ut=jd_ut,
                lat=float(state_dict["latitude"]),
                lon=float(state_dict["longitude"]),
                ayanamsa_val=float(state_dict["ayanamsa_value"]),
                graha_longitudes=graha_lons,
                graha_whole_sign_houses=graha_whole_sign,
            )
            return {sp.planet.lower(): sp.chalit_house for sp in bc.shifted_planets}
        except Exception:
            pass

    return dict(graha_whole_sign)


def _resolve_shadbala(
    chart_data: Dict[str, Any],
    state_dict: Dict[str, Any],
) -> Dict[str, Any]:
    """Resolves ShadbalaReport dict from chart_data or computes it when full AstroState is present."""
    existing = _to_dict(chart_data.get("shadbala"))
    if existing and (existing.get("planets") or existing.get("nodal_strengths")):
        return existing

    try:
        astro_state = AstroState(**state_dict)
        report = calculate_shadbala(
            chart_state=astro_state,
            dt_utc=astro_state.datetime_utc,
            lat=astro_state.latitude,
            lon=astro_state.longitude,
            ayanamsa_id=astro_state.ayanamsa_id,
        )
        return report.model_dump()
    except Exception:
        return {}


def _resolve_birth_and_target_dt(
    state_dict: Dict[str, Any],
    target_dt_utc: Optional[datetime],
) -> Tuple[Optional[datetime], datetime]:
    birth_raw = state_dict.get("datetime_utc")
    birth_dt: Optional[datetime] = None
    if birth_raw:
        birth_dt = dt_parser.parse(birth_raw) if isinstance(birth_raw, str) else birth_raw
        if birth_dt.tzinfo is None:
            birth_dt = birth_dt.replace(tzinfo=timezone.utc)

    tgt = target_dt_utc or datetime.now(timezone.utc)
    if tgt.tzinfo is None:
        tgt = tgt.replace(tzinfo=timezone.utc)
    return birth_dt, tgt


def _resolve_chain_levels(
    system: str,
    max_level: int,
    data_dict: Dict[str, Any],
    state_dict: Dict[str, Any],
    graha_rashis: Dict[str, int],
    lagna_rashi: int,
    target_dt_utc: Optional[datetime],
    lineage_override: Optional[List[str]],
) -> List[Dict[str, Any]]:
    """Resolves ordered dasha level descriptors up to max_level (1..4)."""
    if lineage_override:
        chain: List[Dict[str, Any]] = []
        for idx, raw in enumerate(lineage_override[:max_level], start=1):
            raw_clean = str(raw).strip()
            entry: Dict[str, Any] = {
                "level": idx,
                "level_code": LEVEL_CODES.get(idx, f"L{idx}"),
                "level_name": LEVEL_NAMES.get(idx, f"Level {idx}"),
                "raw_name": raw_clean,
                "weight": _LEVEL_WEIGHTS.get(idx, 0.25),
                "role_label": _LEVEL_ROLE_LABELS.get(idx, "Sub-Trigger"),
                "start_utc": None,
                "end_utc": None,
            }
            if system == "yogini":
                yog_title = raw_clean.capitalize()
                mapped = YOGINI_LORDS.get(yog_title, raw_clean).lower()
                entry["planet"] = mapped
                entry["display_tag"] = f"{LEVEL_CODES.get(idx, f'L{idx}')} {yog_title} ({mapped.capitalize()})"
            elif system == "chara":
                sign_idx = next(
                    (i + 1 for i, name in enumerate(CHARA_SIGNS_ORDER) if name.lower() == raw_clean.lower()),
                    1,
                )
                entry["sign_index"] = sign_idx
                entry["sign_name"] = CHARA_SIGNS_ORDER[sign_idx - 1]
                entry["house"] = ((sign_idx - lagna_rashi) % 12) + 1
                entry["planet"] = RASHI_LORDS[sign_idx]
                entry["display_tag"] = f"{LEVEL_CODES.get(idx, f'L{idx}')} {entry['sign_name']} (H{entry['house']})"
            else:
                entry["planet"] = raw_clean.lower()
                entry["display_tag"] = f"{LEVEL_CODES.get(idx, f'L{idx}')} {raw_clean.capitalize()}"
            chain.append(entry)
        return chain

    birth_dt, tgt_dt = _resolve_birth_and_target_dt(state_dict, target_dt_utc)
    moon_lon = _to_dict(state_dict.get("grahas") or {}).get("moon", {}).get("sidereal_lon")

    if system == "vimshottari":
        rd = _to_dict(data_dict.get("running_dasha"))
        # Compute 6-level lineage from AstroEngine state whenever possible (needed for L4 SD & custom target_dt)
        if birth_dt is not None and moon_lon is not None and (target_dt_utc is not None or not rd or max_level >= 4 or "levels" not in rd):
            if not rd or target_dt_utc is not None or max_level > 3:
                run6 = get_running_dasha_6_levels(
                    birth_dt_utc=birth_dt,
                    moon_sidereal_lon=float(moon_lon),
                    target_dt_utc=tgt_dt,
                )
                return [
                    {
                        "level": lv.level,
                        "level_code": lv.level_code,
                        "level_name": lv.level_name,
                        "raw_name": lv.lord.capitalize(),
                        "planet": lv.lord.lower(),
                        "display_tag": f"{lv.level_code} {lv.lord.capitalize()}",
                        "weight": _LEVEL_WEIGHTS.get(lv.level, 0.25),
                        "role_label": _LEVEL_ROLE_LABELS.get(lv.level, "Sub-Trigger"),
                        "start_utc": lv.start_utc.isoformat(),
                        "end_utc": lv.end_utc.isoformat(),
                    }
                    for lv in run6.levels[:max_level]
                ]

        # Fallback to explicit running_dasha dict (e.g. unit tests passing synthetic dicts)
        if rd and "levels" in rd and isinstance(rd["levels"], list):
            out = []
            for lv_raw in rd["levels"][:max_level]:
                lv = _to_dict(lv_raw)
                lvl_num = int(lv.get("level", len(out) + 1))
                lord = str(lv.get("lord", "")).lower()
                code = str(lv.get("level_code") or LEVEL_CODES.get(lvl_num, f"L{lvl_num}"))
                out.append({
                    "level": lvl_num,
                    "level_code": code,
                    "level_name": str(lv.get("level_name") or LEVEL_NAMES.get(lvl_num, f"Level {lvl_num}")),
                    "raw_name": lord.capitalize(),
                    "planet": lord,
                    "display_tag": f"{code} {lord.capitalize()}",
                    "weight": _LEVEL_WEIGHTS.get(lvl_num, 0.25),
                    "role_label": _LEVEL_ROLE_LABELS.get(lvl_num, "Sub-Trigger"),
                    "start_utc": lv.get("start_utc"),
                    "end_utc": lv.get("end_utc"),
                })
            return out

        out = []
        legacy_map = [
            (1, "mahadasha_lord", "mahadasha_start", "mahadasha_end"),
            (2, "antardasha_lord", "antardasha_start", "antardasha_end"),
            (3, "pratyantardasha_lord", "pratyantardasha_start", "pratyantardasha_end"),
            (4, "sookshma_lord", "sookshma_start", "sookshma_end"),
        ]
        for lvl_num, k_lord, k_s, k_e in legacy_map[:max_level]:
            lord = str(rd.get(k_lord) or "").lower()
            if not lord:
                continue
            code = LEVEL_CODES[lvl_num]
            out.append({
                "level": lvl_num,
                "level_code": code,
                "level_name": LEVEL_NAMES[lvl_num],
                "raw_name": lord.capitalize(),
                "planet": lord,
                "display_tag": f"{code} {lord.capitalize()}",
                "weight": _LEVEL_WEIGHTS[lvl_num],
                "role_label": _LEVEL_ROLE_LABELS[lvl_num],
                "start_utc": rd.get(k_s).isoformat() if hasattr(rd.get(k_s), "isoformat") else rd.get(k_s),
                "end_utc": rd.get(k_e).isoformat() if hasattr(rd.get(k_e), "isoformat") else rd.get(k_e),
            })
        return out

    if system == "yogini":
        ry = _to_dict(data_dict.get("running_yogini"))
        if not ry and birth_dt is not None and moon_lon is not None:
            ry = get_running_yogini_6_levels(
                birth_dt_utc=birth_dt,
                moon_sidereal_lon=float(moon_lon),
                target_dt_utc=tgt_dt,
            )
        levels = ry.get("levels") or []
        out = []
        for lv_raw in levels[:max_level]:
            lv = _to_dict(lv_raw)
            lvl_num = int(lv.get("level", len(out) + 1))
            yog_name = str(lv.get("lord") or lv.get("name") or "").capitalize()
            sub_lord = str(lv.get("sub_lord") or YOGINI_LORDS.get(yog_name, "")).lower()
            code = str(lv.get("level_code") or LEVEL_CODES.get(lvl_num, f"L{lvl_num}"))
            out.append({
                "level": lvl_num,
                "level_code": code,
                "level_name": str(lv.get("level_name") or LEVEL_NAMES.get(lvl_num, f"Level {lvl_num}")),
                "raw_name": yog_name,
                "planet": sub_lord,
                "display_tag": f"{code} {yog_name} ({sub_lord.capitalize()})",
                "weight": _LEVEL_WEIGHTS.get(lvl_num, 0.25),
                "role_label": _LEVEL_ROLE_LABELS.get(lvl_num, "Sub-Trigger"),
                "start_utc": lv.get("start_utc").isoformat() if hasattr(lv.get("start_utc"), "isoformat") else lv.get("start_utc"),
                "end_utc": lv.get("end_utc").isoformat() if hasattr(lv.get("end_utc"), "isoformat") else lv.get("end_utc"),
            })
        return out

    if system == "chara":
        rc = _to_dict(data_dict.get("running_chara"))
        if not rc and birth_dt is not None and graha_rashis:
            rc = get_running_chara_6_levels(
                birth_dt_utc=birth_dt,
                ascendant_rashi=lagna_rashi,
                graha_rashis=graha_rashis,
                target_dt_utc=tgt_dt,
            )
        levels = rc.get("levels") or []
        out = []
        for lv_raw in levels[:max_level]:
            lv = _to_dict(lv_raw)
            lvl_num = int(lv.get("level", len(out) + 1))
            sign_name = str(lv.get("lord") or lv.get("sign_name") or "")
            sign_idx = int(lv.get("sign_index") or next(
                (i + 1 for i, n in enumerate(CHARA_SIGNS_ORDER) if n.lower() == sign_name.lower()),
                1,
            ))
            sign_name = CHARA_SIGNS_ORDER[sign_idx - 1]
            house_num = ((sign_idx - lagna_rashi) % 12) + 1
            rashi_lord = RASHI_LORDS[sign_idx]
            code = str(lv.get("level_code") or LEVEL_CODES.get(lvl_num, f"L{lvl_num}"))
            out.append({
                "level": lvl_num,
                "level_code": code,
                "level_name": str(lv.get("level_name") or LEVEL_NAMES.get(lvl_num, f"Level {lvl_num}")),
                "raw_name": sign_name,
                "sign_index": sign_idx,
                "sign_name": sign_name,
                "house": house_num,
                "planet": rashi_lord,
                "display_tag": f"{code} {sign_name} (H{house_num})",
                "weight": _LEVEL_WEIGHTS.get(lvl_num, 0.25),
                "role_label": _LEVEL_ROLE_LABELS.get(lvl_num, "Sub-Trigger"),
                "start_utc": lv.get("start_utc").isoformat() if hasattr(lv.get("start_utc"), "isoformat") else lv.get("start_utc"),
                "end_utc": lv.get("end_utc").isoformat() if hasattr(lv.get("end_utc"), "isoformat") else lv.get("end_utc"),
            })
        return out

    return []


def _append_unique(lst: List[str], item: str) -> None:
    if item and item not in lst:
        lst.append(item)


def _evaluate_planet_metrics(
    lord: str,
    grahas_state: Dict[str, Dict[str, Any]],
    graha_d1_houses: Dict[str, int],
    chalit_map: Dict[str, int],
    lagna_rashi: int,
    sav_by_rashi: List[int],
    sb_planets: Dict[str, Dict[str, Any]],
    sb_nodal: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Extracts unified Shadbala/Nodal, Ishta/Kashta, and Nakshatra Lord status for a planet."""
    g_st = grahas_state.get(lord, {})
    d1_house = graha_d1_houses.get(lord, 1)
    chalit_house = chalit_map.get(lord, d1_house)
    d1_rashi = int(g_st.get("rashi") or _house_rashi(lagna_rashi, d1_house))
    sav_occ = int(sav_by_rashi[d1_rashi - 1])
    combust = bool(g_st.get("combust", False))
    retrograde = bool(g_st.get("retrograde", False))
    is_node = lord in ("rahu", "ketu")

    # Nakshatra & Nakshatra Lord condition
    nak_idx = int(g_st.get("nakshatra") or 0)
    nak_name = NAKSHATRAS[(nak_idx - 1) % 27].replace("_", " ").title() if nak_idx >= 1 else ""
    nak_lord = str(g_st.get("nakshatra_lord") or (get_nakshatra_lord(nak_idx) if nak_idx >= 1 else "")).lower()
    nak_lord_summary = None
    nak_lord_weak = False
    if nak_lord:
        if nak_lord in ("rahu", "ketu"):
            nl_pct = float(sb_nodal.get(nak_lord, {}).get("composite_pct", 50.0))
            nl_label = f"{nak_lord.capitalize()} ({nl_pct:.0f}% Nodal)"
            nak_lord_weak = nl_pct < 50.0
        else:
            nl_pct = float(sb_planets.get(nak_lord, {}).get("strength_pct", 100.0))
            nl_label = f"{nak_lord.capitalize()} ({nl_pct:.0f}% Shadbala)"
            nak_lord_weak = nl_pct < 100.0
        nl_h = graha_d1_houses.get(nak_lord)
        if nl_h in (6, 8, 12):
            nak_lord_weak = True
        nak_lord_summary = (f"{nak_name} · Lord: {nl_label}" + (f" (H{nl_h})" if nl_h else "")).strip(" ·")

    if is_node:
        ns = sb_nodal.get(lord, {})
        strength_pct = float(ns.get("composite_pct", 50.0))
        dispositor = str(ns.get("dispositor_name") or RASHI_LORDS[d1_rashi]).lower()
        result_tendency = str(ns.get("result_tendency") or "Balanced / Mixed")
        functional_role = str(ns.get("functional_role") or "")
        disp_sb = sb_planets.get(dispositor, {})
        ishta_phala = float(disp_sb.get("ishta_phala", 30.0))
        kashta_phala = float(disp_sb.get("kashta_phala", 30.0))
        strong = strength_pct >= 65.0 and result_tendency != "Turbulent / Friction-Prone"
        afflicted = (
            strength_pct < 50.0
            or result_tendency == "Turbulent / Friction-Prone"
            or d1_house in (6, 8, 12)
            or chalit_house in (6, 8, 12)
        )
        note = f"Nodal {strength_pct:.0f}% ({result_tendency}; Dispositor {dispositor.capitalize()})"
        affliction_reasons: List[str] = []
        if strength_pct < 50.0:
            affliction_reasons.append(f"Nodal Potency {strength_pct:.0f}% < 50%")
        if result_tendency == "Turbulent / Friction-Prone":
            affliction_reasons.append("Turbulent nodal tendency")
        if d1_house in (6, 8, 12) or chalit_house in (6, 8, 12):
            affliction_reasons.append(f"Dusthana (D1 H{d1_house}, Chalit H{chalit_house})")
    else:
        sb = sb_planets.get(lord, {})
        strength_pct = float(sb.get("strength_pct") or round(float(sb.get("ratio", 1.0)) * 100.0, 1))
        ishta_phala = float(sb.get("ishta_phala", 30.0))
        kashta_phala = float(sb.get("kashta_phala", 30.0))
        dispositor = None
        result_tendency = None
        functional_role = None
        strong = (strength_pct >= 100.0) and (ishta_phala >= kashta_phala) and not combust
        afflicted = (
            (strength_pct < 100.0)
            or (kashta_phala > ishta_phala)
            or combust
            or d1_house in (6, 8, 12)
            or chalit_house in (6, 8, 12)
        )
        note = f"Shadbala {strength_pct:.1f}% · Ishta {ishta_phala:.1f} vs Kashta {kashta_phala:.1f}"
        if combust:
            note += " · Combust"
        affliction_reasons = []
        if strength_pct < 100.0:
            affliction_reasons.append(f"Shadbala {strength_pct:.1f}% < 100%")
        if kashta_phala > ishta_phala:
            affliction_reasons.append(f"Kashta {kashta_phala:.1f} > Ishta {ishta_phala:.1f}")
        if combust:
            affliction_reasons.append("Combust")
        if d1_house in (6, 8, 12) or chalit_house in (6, 8, 12):
            affliction_reasons.append(f"Dusthana (D1 H{d1_house}, Chalit H{chalit_house})")

    if nak_lord_summary:
        note += f" · {nak_lord_summary}"

    return {
        "d1_house": d1_house,
        "chalit_house": chalit_house,
        "chalit_shifted": chalit_house != d1_house,
        "d1_rashi": d1_rashi,
        "rashi_sign": _RASHI_TITLES[d1_rashi - 1],
        "sav_bindus_occupied": sav_occ,
        "strength_pct": round(strength_pct, 1),
        "ishta_phala": round(ishta_phala, 1),
        "kashta_phala": round(kashta_phala, 1),
        "combust": combust,
        "retrograde": retrograde,
        "dispositor": dispositor,
        "result_tendency": result_tendency,
        "functional_role": functional_role,
        "nakshatra_lord": nak_lord or None,
        "nakshatra_lord_summary": nak_lord_summary,
        "nak_lord_weak": nak_lord_weak,
        "strong": strong,
        "afflicted": afflicted,
        "strength_note": note,
        "affliction_reasons": affliction_reasons,
    }


def _evaluate_single_system_insights(
    system: str,
    max_level: int,
    data_dict: Dict[str, Any],
    state_dict: Dict[str, Any],
    bhavas_by_num: Dict[int, Dict[str, Any]],
    grahas_by_key: Dict[str, Dict[str, Any]],
    sav_by_rashi: List[int],
    shadbala_dict: Dict[str, Any],
    chalit_map: Dict[str, int],
    target_dt_utc: Optional[datetime],
    lineage_override: Optional[List[str]],
    lang: str = "en",
) -> Dict[str, Any]:
    """Computes deduplicated Dasha insights for a single system (vimshottari/yogini/chara)."""
    lagna_rashi = int(state_dict.get("ascendant_rashi") or 1)
    grahas_state: Dict[str, Dict[str, Any]] = {
        str(k).lower(): _to_dict(v) for k, v in (state_dict.get("grahas") or {}).items()
    }
    graha_rashis = {k: int(v["rashi"]) for k, v in grahas_state.items() if "rashi" in v}
    graha_d1_houses = {
        k: int(v.get("house") or (((int(v["rashi"]) - lagna_rashi) % 12) + 1))
        for k, v in grahas_state.items()
        if "rashi" in v
    }
    owned_map = _owned_houses_map(lagna_rashi)
    sb_planets = {str(k).lower(): _to_dict(v) for k, v in (shadbala_dict.get("planets") or {}).items()}
    sb_nodal = {str(k).lower(): _to_dict(v) for k, v in (shadbala_dict.get("nodal_strengths") or {}).items()}
    sb_bhavas = {
        int(_to_dict(b).get("bhava")): _to_dict(b)
        for b in (shadbala_dict.get("bhavas") or [])
        if _to_dict(b).get("bhava") is not None
    }

    # Chara Karakas for Jaimini analysis
    planet_karaka_map: Dict[str, Tuple[str, str]] = {}
    if system == "chara" and grahas_state:
        deg_input: Dict[str, Tuple[float, str]] = {}
        for p in ("sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"):
            if p in grahas_state:
                deg = float(grahas_state[p].get("degree", 0.0))
                dms = str(grahas_state[p].get("deg_dms") or format_dms(deg))
                deg_input[p] = (deg, dms)
        if deg_input:
            k_res = compute_charakarakas(deg_input, karaka_scheme="7_karakas")
            for a in k_res.assignments:
                short = _KARAKA_SHORT_ALIAS.get(a.symbol, a.symbol)
                planet_karaka_map[a.planet.lower()] = (a.symbol, short)

    chain = _resolve_chain_levels(
        system=system,
        max_level=max_level,
        data_dict=data_dict,
        state_dict=state_dict,
        graha_rashis=graha_rashis,
        lagna_rashi=lagna_rashi,
        target_dt_utc=target_dt_utc,
        lineage_override=lineage_override,
    )

    if not chain:
        return {
            "system": system,
            "max_level": max_level,
            "active_dasha": {},
            "chain": [],
            "lords": [],
            "favorable_fruits": [],
            "caution_warnings": [],
            "summary": f"Active {system.capitalize()} Dasha lineage unavailable for evaluation.",
        }

    # Deduplicated buckets:
    # - house_buckets[(kind, house_num)] guarantees at most 1 Favorable card and 1 Warning card per house (1..12)
    # - planet_buckets[(kind, planet)] guarantees at most 1 Favorable card and 1 Warning card per planet
    house_buckets: Dict[Tuple[str, int], Dict[str, Any]] = {}
    planet_buckets: Dict[Tuple[str, str], Dict[str, Any]] = {}
    lord_profiles: List[Dict[str, Any]] = []

    def _add_house_trigger(
        kind: str,
        house_num: int,
        trigger_badge: str,
        detail: str,
        scope_name: str,
        weight: float,
        primary_planet: str,
    ) -> None:
        if house_num not in bhavas_by_num:
            return
        b_ref = bhavas_by_num[house_num]
        key = (kind, house_num)
        bucket = house_buckets.get(key)
        if lang == "hi":
            fav_src = b_ref.get("favorable_triggers_hi") or b_ref["favorable_triggers"]
            unfav_src = b_ref.get("unfavorable_triggers_hi") or b_ref["unfavorable_triggers"]
            h_name = f"भाव {house_num} {b_ref.get('sanskrit_name_hi') or b_ref['sanskrit_name']}"
        else:
            fav_src = b_ref["favorable_triggers"]
            unfav_src = b_ref["unfavorable_triggers"]
            h_name = f"H{house_num} {b_ref['sanskrit_name']}"
        items = list(fav_src["fruits"]) if kind == "favorable" else list(unfav_src["warnings"])
        if bucket is None:
            bucket = {
                "kind": kind,
                "scope": scope_name,
                "planet": primary_planet,
                "source_type": "house",
                "house": house_num,
                "house_name": h_name,
                "rule_citation": b_ref["bphs_chapters"],
                "trigger_badges": [],
                "details": [],
                "weight": weight,
                "items": items,
            }
            house_buckets[key] = bucket
        _append_unique(bucket["trigger_badges"], trigger_badge)
        _append_unique(bucket["details"], detail)
        if weight > bucket["weight"]:
            bucket["weight"] = weight
            bucket["scope"] = scope_name
            bucket["planet"] = primary_planet

    def _add_planet_trigger(
        kind: str,
        planet: str,
        trigger_badge: str,
        detail: str,
        scope_name: str,
        weight: float,
        house_num: int,
    ) -> None:
        g_ref = grahas_by_key.get(planet)
        if not g_ref:
            return
        key = (kind, planet)
        bucket = planet_buckets.get(key)
        if lang == "hi":
            items = (
                list(g_ref.get("strong_ishta_fruits_hi") or g_ref["strong_ishta_fruits"])
                if kind == "favorable"
                else list(g_ref.get("afflicted_kashta_warnings_hi") or g_ref["afflicted_kashta_warnings"])
            )
        else:
            items = (
                list(g_ref["strong_ishta_fruits"])
                if kind == "favorable"
                else list(g_ref["afflicted_kashta_warnings"])
            )
        if bucket is None:
            bucket = {
                "kind": kind,
                "scope": scope_name,
                "planet": planet,
                "source_type": "graha",
                "house": house_num,
                "rule_citation": g_ref["bphs_references"],
                "trigger_badges": [],
                "details": [],
                "weight": weight,
                "items": items,
            }
            planet_buckets[key] = bucket
        _append_unique(bucket["trigger_badges"], trigger_badge)
        _append_unique(bucket["details"], detail)
        if weight > bucket["weight"]:
            bucket["weight"] = weight
            bucket["scope"] = scope_name

    for lv in chain:
        lvl_num = int(lv["level"])
        lvl_code = lv["level_code"]
        scope_name = lv["level_name"]
        weight = float(lv["weight"])
        lord = str(lv.get("planet") or "").lower()
        if lord not in grahas_by_key:
            continue

        g_ref = grahas_by_key[lord]
        pm = _evaluate_planet_metrics(
            lord=lord,
            grahas_state=grahas_state,
            graha_d1_houses=graha_d1_houses,
            chalit_map=chalit_map,
            lagna_rashi=lagna_rashi,
            sav_by_rashi=sav_by_rashi,
            sb_planets=sb_planets,
            sb_nodal=sb_nodal,
        )
        owned_houses = list(owned_map.get(lord, []))

        if system in ("vimshottari", "yogini"):
            actor_label = (
                f"{lvl_code} {lv['raw_name']} ({lord.capitalize()})"
                if system == "yogini"
                else f"{lvl_code} {lord.capitalize()}"
            )
            lord_profiles.append({
                "level": lvl_num,
                "level_code": lvl_code,
                "scope": scope_name,
                "role_label": lv["role_label"],
                "weight": weight,
                "raw_name": lv["raw_name"],
                "planet": lord,
                "sanskrit_name": g_ref["sanskrit_name"],
                "d1_house": pm["d1_house"],
                "chalit_house": pm["chalit_house"],
                "chalit_shifted": pm["chalit_shifted"],
                "rashi_sign": pm["rashi_sign"],
                "owned_houses": owned_houses,
                "sav_bindus_occupied": pm["sav_bindus_occupied"],
                "strength_pct": pm["strength_pct"],
                "ishta_phala": pm["ishta_phala"],
                "kashta_phala": pm["kashta_phala"],
                "combust": pm["combust"],
                "retrograde": pm["retrograde"],
                "dispositor": pm["dispositor"],
                "result_tendency": pm["result_tendency"],
                "functional_role": pm["functional_role"],
                "nakshatra_lord": pm["nakshatra_lord"],
                "nakshatra_lord_summary": pm["nakshatra_lord_summary"],
            })

            # Graha-level trigger (higher levels MD/AD or sub-triggers PD/SD if notable)
            if pm["strong"]:
                _add_planet_trigger(
                    kind="favorable",
                    planet=lord,
                    trigger_badge=actor_label,
                    detail=pm["strength_note"],
                    scope_name=scope_name,
                    weight=weight,
                    house_num=pm["d1_house"],
                )
            if pm["afflicted"]:
                aff_txt = ", ".join(pm["affliction_reasons"])
                if pm["nakshatra_lord_summary"] and pm["nak_lord_weak"]:
                    aff_txt += f"; Nakshatra lord weak ({pm['nakshatra_lord_summary']})"
                _add_planet_trigger(
                    kind="caution",
                    planet=lord,
                    trigger_badge=actor_label,
                    detail=aff_txt,
                    scope_name=scope_name,
                    weight=weight,
                    house_num=pm["d1_house"],
                )

            # House-level triggers (D1 occupied, Chalit shifted, Owned houses)
            candidate_houses: List[Tuple[int, str]] = [(pm["d1_house"], f"Occupied by {actor_label}")]
            if pm["chalit_shifted"]:
                candidate_houses.append(
                    (pm["chalit_house"], f"Bhava Chalit Shift ({actor_label} from H{pm['d1_house']})")
                )
            for oh in owned_houses:
                if oh == pm["d1_house"]:
                    candidate_houses[0] = (oh, f"Occupied & Owned by {actor_label}")
                elif pm["chalit_shifted"] and oh == pm["chalit_house"]:
                    candidate_houses = [
                        (h, f"{lbl} & Owned" if h == oh else lbl)
                        for h, lbl in candidate_houses
                    ]
                else:
                    candidate_houses.append((oh, f"Owned by {actor_label}"))

            for h_num, badge in candidate_houses:
                h_rashi = _house_rashi(lagna_rashi, h_num)
                h_sav = int(sav_by_rashi[h_rashi - 1])
                is_dusthana = h_num in (6, 8, 12)
                house_favorable = (h_sav >= 28 and not pm["afflicted"]) or (
                    not is_dusthana and pm["strong"] and h_sav >= 25
                )
                house_warning = (h_sav < 25) or is_dusthana or pm["afflicted"]

                if house_favorable:
                    _add_house_trigger(
                        kind="favorable",
                        house_num=h_num,
                        trigger_badge=badge,
                        detail=f"SAV {h_sav}/337 · {pm['strength_note']}",
                        scope_name=scope_name,
                        weight=weight,
                        primary_planet=lord,
                    )
                if house_warning:
                    w_bits: List[str] = [f"SAV {h_sav}/337"]
                    if h_sav < 25:
                        w_bits.append("low SAV < 25")
                    if is_dusthana:
                        w_bits.append("Dusthana activation")
                    if pm["afflicted"]:
                        w_bits.append(f"{actor_label} carries affliction")
                    _add_house_trigger(
                        kind="caution",
                        house_num=h_num,
                        trigger_badge=badge,
                        detail=", ".join(w_bits),
                        scope_name=scope_name,
                        weight=weight,
                        primary_planet=lord,
                    )

        elif system == "chara":
            sign_idx = int(lv["sign_index"])
            sign_name = str(lv["sign_name"])
            house_num = int(lv["house"])
            h_sav = int(sav_by_rashi[sign_idx - 1])
            bh_info = sb_bhavas.get(house_num, {})
            bh_bal = float(bh_info.get("total_bhava_bala", 0.0))
            bh_rank = bh_info.get("relative_rank")

            occupants = [p for p, r in graha_rashis.items() if r == sign_idx]
            occ_labels: List[str] = []
            has_pos_karaka = False
            has_gk_challenge = False
            for occ in occupants:
                k_pair = planet_karaka_map.get(occ)
                if k_pair:
                    sym, short = k_pair
                    occ_labels.append(f"{occ.capitalize()} ({short})")
                    if sym in _POSITIVE_KARAKAS:
                        has_pos_karaka = True
                    if sym in _CHALLENGE_KARAKAS:
                        has_gk_challenge = True
                else:
                    occ_labels.append(occ.capitalize())
                    if occ in ("jupiter", "venus", "mercury"):
                        has_pos_karaka = True
                    elif occ in ("saturn", "rahu", "ketu"):
                        has_gk_challenge = True

            drishti_rashis = _get_rashi_drishti_sources(sign_idx)
            rashi_drishti_hits: List[str] = []
            for p_name, p_rashi in graha_rashis.items():
                if p_rashi in drishti_rashis:
                    k_pair = planet_karaka_map.get(p_name)
                    k_tag = f" ({k_pair[1]})" if k_pair else ""
                    rashi_drishti_hits.append(f"{p_name.capitalize()}{k_tag} from {_RASHI_TITLES[p_rashi - 1]}")
                    if k_pair and k_pair[0] in _POSITIVE_KARAKAS:
                        has_pos_karaka = True
                    elif p_name in ("jupiter", "venus"):
                        has_pos_karaka = True
                    if k_pair and k_pair[0] in _CHALLENGE_KARAKAS:
                        has_gk_challenge = True

            lord_profiles.append({
                "level": lvl_num,
                "level_code": lvl_code,
                "scope": scope_name,
                "role_label": lv["role_label"],
                "weight": weight,
                "raw_name": sign_name,
                "sign_index": sign_idx,
                "sign_name": sign_name,
                "planet": lord,
                "sanskrit_name": g_ref["sanskrit_name"],
                "d1_house": house_num,
                "chalit_house": house_num,
                "chalit_shifted": False,
                "rashi_sign": sign_name,
                "owned_houses": owned_houses,
                "sav_bindus_occupied": h_sav,
                "bhava_bala": round(bh_bal, 1) if bh_bal else None,
                "bhava_rank": bh_rank,
                "occupants": occ_labels,
                "rashi_drishti": rashi_drishti_hits,
                "strength_pct": pm["strength_pct"],
                "ishta_phala": pm["ishta_phala"],
                "kashta_phala": pm["kashta_phala"],
                "combust": pm["combust"],
                "retrograde": pm["retrograde"],
                "dispositor": None,
                "result_tendency": None,
                "functional_role": None,
                "nakshatra_lord": pm["nakshatra_lord"],
                "nakshatra_lord_summary": pm["nakshatra_lord_summary"],
            })

            sign_badge = f"Chara {lvl_code} {sign_name} (H{house_num})"
            bh_txt = f"Bhava Bala #{bh_rank} ({bh_bal:.0f}v)" if bh_rank else ""
            ctx_parts = [p for p in [
                f"SAV {h_sav}/337",
                bh_txt,
                f"Lord {lord.capitalize()} {pm['strength_pct']:.0f}%",
                f"Occ: {', '.join(occ_labels)}" if occ_labels else "",
                f"Rashi Drishti: {', '.join(rashi_drishti_hits[:2])}" if rashi_drishti_hits else "",
            ] if p]

            is_dusthana = house_num in (6, 8, 12)
            chara_favorable = (h_sav >= 28 or pm["strong"] or has_pos_karaka) and not (is_dusthana and h_sav < 25 and pm["afflicted"])
            chara_warning = (h_sav < 25) or is_dusthana or pm["afflicted"] or has_gk_challenge

            if chara_favorable:
                _add_house_trigger(
                    kind="favorable",
                    house_num=house_num,
                    trigger_badge=sign_badge,
                    detail=" · ".join(ctx_parts),
                    scope_name=scope_name,
                    weight=weight,
                    primary_planet=lord,
                )
            if chara_warning:
                w_ctx = [f"SAV {h_sav}/337"]
                if h_sav < 25:
                    w_ctx.append("low SAV < 25")
                if is_dusthana:
                    w_ctx.append("Dusthana house")
                if pm["afflicted"]:
                    w_ctx.append(f"Rashi lord {lord.capitalize()} strained ({pm['strength_pct']:.0f}%)")
                if has_gk_challenge:
                    w_ctx.append("GK / malefic pressure")
                _add_house_trigger(
                    kind="caution",
                    house_num=house_num,
                    trigger_badge=sign_badge,
                    detail=" · ".join(w_ctx),
                    scope_name=scope_name,
                    weight=weight,
                    primary_planet=lord,
                )

            if pm["strong"]:
                _add_planet_trigger(
                    kind="favorable",
                    planet=lord,
                    trigger_badge=f"Rashi Lord of {sign_badge}",
                    detail=pm["strength_note"],
                    scope_name=scope_name,
                    weight=weight,
                    house_num=pm["d1_house"],
                )
            elif pm["afflicted"]:
                _add_planet_trigger(
                    kind="caution",
                    planet=lord,
                    trigger_badge=f"Rashi Lord of {sign_badge}",
                    detail=", ".join(pm["affliction_reasons"]),
                    scope_name=scope_name,
                    weight=weight,
                    house_num=pm["d1_house"],
                )

    def _finalize_bucket(b: Dict[str, Any]) -> Dict[str, Any]:
        badges_str = " · ".join(b["trigger_badges"])
        details_str = " | ".join(b["details"][:2])
        if b["source_type"] == "house":
            reason = f"{b['house_name']} — {badges_str} ({details_str})"
        else:
            reason = f"{badges_str}: {details_str}"
        out = {
            "scope": b["scope"],
            "planet": b["planet"],
            "source_type": b["source_type"],
            "house": b["house"],
            "trigger_badges": b["trigger_badges"],
            "weight": b["weight"],
            "rule_citation": b["rule_citation"],
            "reason": reason,
            "items": b["items"],
        }
        if "house_name" in b:
            out["house_name"] = b["house_name"]
        return out

    fav_combined = [
        _finalize_bucket(b)
        for b in list(planet_buckets.values()) + list(house_buckets.values())
        if b["kind"] == "favorable"
    ]
    warn_combined = [
        _finalize_bucket(b)
        for b in list(planet_buckets.values()) + list(house_buckets.values())
        if b["kind"] == "caution"
    ]

    fav_combined.sort(key=lambda x: (-x["weight"], 0 if x["source_type"] == "graha" else 1, x["house"]))
    warn_combined.sort(key=lambda x: (-x["weight"], 0 if x["source_type"] == "graha" else 1, x["house"]))

    active_dasha_meta = {
        "mahadasha_lord": chain[0]["raw_name"].lower() if len(chain) > 0 else "",
        "antardasha_lord": chain[1]["raw_name"].lower() if len(chain) > 1 else "",
        "pratyantardasha_lord": chain[2]["raw_name"].lower() if len(chain) > 2 else None,
        "sookshma_lord": chain[3]["raw_name"].lower() if len(chain) > 3 else None,
    }
    chain_lbl = " > ".join(c["display_tag"] for c in chain)
    summary = (
        f"{system.capitalize()} ({chain_lbl}): "
        f"{len(fav_combined)} favorable insight(s), {len(warn_combined)} caution trigger(s)."
    )

    return {
        "system": system,
        "max_level": max_level,
        "active_dasha": active_dasha_meta,
        "chain": chain,
        "lords": lord_profiles,
        "favorable_fruits": fav_combined,
        "caution_warnings": warn_combined,
        "summary": summary,
    }


def evaluate_active_dasha_insights(
    chart_data: Any,
    bhavas_json: Optional[List[Dict[str, Any]]] = None,
    grahas_json: Optional[List[Dict[str, Any]]] = None,
    system: str = "vimshottari",
    max_level: int = 3,
    target_dt_utc: Optional[datetime] = None,
    lineage_override: Optional[List[str]] = None,
    lang: str = "en",
) -> Dict[str, Any]:
    """Deterministically evaluates active Dasha Fruits & Warnings up to max_level (1..4).

    Supports:
    - system: 'vimshottari', 'yogini', 'chara', or 'all'
    - max_level: 1 (MD), 2 (MD>AD), 3 (MD>AD>PD, default), 4 (MD>AD>PD>SD)
    - Deduplicates all house cards per house (1..12) and planet cards per planet.
    """
    bhavas_list = bhavas_json if bhavas_json is not None else load_bhavas_bphs()
    grahas_list = grahas_json if grahas_json is not None else load_grahas_bphs()

    bhavas_by_num: Dict[int, Dict[str, Any]] = {int(b["house"]): b for b in bhavas_list}
    grahas_by_key: Dict[str, Dict[str, Any]] = {str(g["planet"]).lower(): g for g in grahas_list}

    max_level = max(1, min(4, int(max_level)))
    req_system = (system or "vimshottari").lower()
    if req_system not in ("vimshottari", "yogini", "chara", "all"):
        req_system = "vimshottari"

    data_dict = _to_dict(chart_data)
    state_dict = _to_dict(data_dict.get("state") or data_dict)
    lagna_rashi = int(state_dict.get("ascendant_rashi") or 1)
    grahas_state: Dict[str, Dict[str, Any]] = {
        str(k).lower(): _to_dict(v) for k, v in (state_dict.get("grahas") or {}).items()
    }
    graha_rashis = {k: int(v["rashi"]) for k, v in grahas_state.items() if "rashi" in v}
    graha_d1_houses = {
        k: int(v.get("house") or (((int(v["rashi"]) - lagna_rashi) % 12) + 1))
        for k, v in grahas_state.items()
        if "rashi" in v
    }

    chalit_map = _resolve_chalit_houses(data_dict, state_dict, graha_d1_houses)

    av_raw = _to_dict(data_dict.get("ashtakavarga"))
    if av_raw and isinstance(av_raw.get("sav"), list) and len(av_raw["sav"]) == 12:
        sav_by_rashi = [int(x) for x in av_raw["sav"]]
    elif len(graha_rashis) >= 7:
        sav_by_rashi = list(compute_ashtakavarga(ascendant_rashi=lagna_rashi, graha_rashis=graha_rashis).sav)
    else:
        sav_by_rashi = [28] * 12

    shadbala_dict = _resolve_shadbala(data_dict, state_dict)

    if req_system == "all":
        systems_out = {
            sys_key: _evaluate_single_system_insights(
                system=sys_key,
                max_level=max_level,
                data_dict=data_dict,
                state_dict=state_dict,
                bhavas_by_num=bhavas_by_num,
                grahas_by_key=grahas_by_key,
                sav_by_rashi=sav_by_rashi,
                shadbala_dict=shadbala_dict,
                chalit_map=chalit_map,
                target_dt_utc=target_dt_utc,
                lineage_override=None,
                lang=lang,
            )
            for sys_key in ("vimshottari", "yogini", "chara")
        }
        primary = dict(systems_out["vimshottari"])
        primary["systems"] = systems_out
        return primary

    return _evaluate_single_system_insights(
        system=req_system,
        max_level=max_level,
        data_dict=data_dict,
        state_dict=state_dict,
        bhavas_by_num=bhavas_by_num,
        grahas_by_key=grahas_by_key,
        sav_by_rashi=sav_by_rashi,
        shadbala_dict=shadbala_dict,
        chalit_map=chalit_map,
        target_dt_utc=target_dt_utc,
        lineage_override=lineage_override,
        lang=lang,
    )
