"""BPHS Classical + Modern Reference Loader and Active Dasha Insights Evaluator.

Loads canonical Brihat Parashara Hora Shastra (BPHS) knowledge-base JSON datasets
(`data/bphs/bhavas_bphs.json` and `data/bphs/grahas_bphs.json`) and provides a
deterministic evaluator for active Vimshottari Mahadasha + Antardasha periods.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from dateutil import parser as dt_parser

from src.astro.ashtakavarga import compute_ashtakavarga
from src.astro.bhava_chalit import compute_bhava_chalit
from src.astro.constants import RASHI_LORDS
from src.astro.shadbala import calculate_shadbala
from src.astro.time_utils import datetime_to_jd
from src.astro.types import AstroState


_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_BPHS_DIR = _PROJECT_ROOT / "data" / "bphs"

_RASHI_TITLES = (
    "Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
    "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces",
)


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


def load_bphs_reference() -> Dict[str, Any]:
    """Returns combined BPHS reference payload for API & RAG agents."""
    bhavas = load_bhavas_bphs()
    grahas = load_grahas_bphs()
    return {
        "bhavas": bhavas,
        "grahas": grahas,
        "meta": {
            "bhavas_count": len(bhavas),
            "grahas_count": len(grahas),
            "source": "Brihat Parashara Hora Shastra (BPHS Ch. 3, 11–23, 27–28, 32, 47)",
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


def _extract_running_lords(running_dasha: Dict[str, Any]) -> Dict[str, Any]:
    """Normalizes RunningDasha or RunningDasha6 payloads."""
    if not running_dasha:
        return {}
    if "mahadasha_lord" in running_dasha and "antardasha_lord" in running_dasha:
        return {
            "mahadasha_lord": str(running_dasha["mahadasha_lord"]).lower(),
            "antardasha_lord": str(running_dasha["antardasha_lord"]).lower(),
            "pratyantardasha_lord": str(running_dasha.get("pratyantardasha_lord") or "").lower() or None,
            "mahadasha_start": running_dasha.get("mahadasha_start"),
            "mahadasha_end": running_dasha.get("mahadasha_end"),
            "antardasha_start": running_dasha.get("antardasha_start"),
            "antardasha_end": running_dasha.get("antardasha_end"),
        }
    levels = running_dasha.get("levels") or []
    md = levels[0] if len(levels) > 0 else {}
    ad = levels[1] if len(levels) > 1 else {}
    pd = levels[2] if len(levels) > 2 else {}
    return {
        "mahadasha_lord": str(md.get("lord", "")).lower(),
        "antardasha_lord": str(ad.get("lord", "")).lower(),
        "pratyantardasha_lord": str(pd.get("lord", "")).lower() or None,
        "mahadasha_start": md.get("start_utc"),
        "mahadasha_end": md.get("end_utc"),
        "antardasha_start": ad.get("start_utc"),
        "antardasha_end": ad.get("end_utc"),
    }


def _house_rashi(lagna_rashi: int, house_num: int) -> int:
    return ((lagna_rashi - 1 + (house_num - 1)) % 12) + 1


def _owned_houses_map(lagna_rashi: int) -> Dict[str, List[int]]:
    owned: Dict[str, List[int]] = {}
    for h in range(1, 13):
        r = _house_rashi(lagna_rashi, h)
        lord = RASHI_LORDS[r]
        owned.setdefault(lord, []).append(h)
    return owned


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
        dt_val = astro_state.datetime_utc
        report = calculate_shadbala(
            chart_state=astro_state,
            dt_utc=dt_val,
            lat=astro_state.latitude,
            lon=astro_state.longitude,
            ayanamsa_id=astro_state.ayanamsa_id,
        )
        return report.model_dump()
    except Exception:
        return {}


def evaluate_active_dasha_insights(
    chart_data: Any,
    bhavas_json: Optional[List[Dict[str, Any]]] = None,
    grahas_json: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Deterministically evaluates active Mahadasha + Antardasha Fruits & Warnings.

    Inspects the active Vimshottari Mahadasha and Antardasha lords against their
    owned houses, occupied D1 & Bhava Chalit houses, Shadbala % / Nodal Potency %,
    Ishta vs. Kashta Phala balance, and Ashtakavarga SAV bindus, returning
    rule-cited Favorable Fruits and Caution / Risk Warnings from the BPHS JSON KB.
    """
    bhavas_list = bhavas_json if bhavas_json is not None else load_bhavas_bphs()
    grahas_list = grahas_json if grahas_json is not None else load_grahas_bphs()

    bhavas_by_num: Dict[int, Dict[str, Any]] = {int(b["house"]): b for b in bhavas_list}
    grahas_by_key: Dict[str, Dict[str, Any]] = {str(g["planet"]).lower(): g for g in grahas_list}

    data_dict = _to_dict(chart_data)
    state_dict = _to_dict(data_dict.get("state") or data_dict)
    dasha_info = _extract_running_lords(_to_dict(data_dict.get("running_dasha")))

    md_lord = dasha_info.get("mahadasha_lord", "")
    ad_lord = dasha_info.get("antardasha_lord", "")
    if not md_lord or md_lord not in grahas_by_key:
        return {
            "active_dasha": dasha_info,
            "lords": [],
            "favorable_fruits": [],
            "caution_warnings": [],
            "summary": "Active Mahadasha/Antardasha period unavailable for chart evaluation.",
        }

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
    chalit_map = _resolve_chalit_houses(data_dict, state_dict, graha_d1_houses)

    # Ashtakavarga SAV array (12 elements indexed by rashi - 1)
    av_raw = _to_dict(data_dict.get("ashtakavarga"))
    if av_raw and isinstance(av_raw.get("sav"), list) and len(av_raw["sav"]) == 12:
        sav_by_rashi = [int(x) for x in av_raw["sav"]]
    elif len(graha_rashis) >= 7:
        sav_by_rashi = list(compute_ashtakavarga(ascendant_rashi=lagna_rashi, graha_rashis=graha_rashis).sav)
    else:
        sav_by_rashi = [28] * 12

    shadbala_dict = _resolve_shadbala(data_dict, state_dict)
    sb_planets = {str(k).lower(): _to_dict(v) for k, v in (shadbala_dict.get("planets") or {}).items()}
    sb_nodal = {str(k).lower(): _to_dict(v) for k, v in (shadbala_dict.get("nodal_strengths") or {}).items()}

    periods_to_eval: List[Tuple[str, str]] = [("Mahadasha", md_lord)]
    if ad_lord and ad_lord in grahas_by_key:
        periods_to_eval.append(("Antardasha", ad_lord))

    lord_profiles: List[Dict[str, Any]] = []
    favorable_fruits: List[Dict[str, Any]] = []
    caution_warnings: List[Dict[str, Any]] = []

    for scope, lord in periods_to_eval:
        g_ref = grahas_by_key[lord]
        g_st = grahas_state.get(lord, {})
        d1_house = graha_d1_houses.get(lord, 1)
        chalit_house = chalit_map.get(lord, d1_house)
        d1_rashi = int(g_st.get("rashi") or _house_rashi(lagna_rashi, d1_house))
        sav_occupied = int(sav_by_rashi[d1_rashi - 1])
        combust = bool(g_st.get("combust", False))
        retrograde = bool(g_st.get("retrograde", False))
        owned_houses = list(owned_map.get(lord, []))
        is_node = lord in ("rahu", "ketu")

        if is_node:
            ns = sb_nodal.get(lord, {})
            strength_pct = float(ns.get("composite_pct", 50.0))
            dispositor = str(ns.get("dispositor_name") or RASHI_LORDS[d1_rashi]).lower()
            result_tendency = str(ns.get("result_tendency") or "Balanced / Mixed")
            functional_role = str(ns.get("functional_role") or "")
            disp_sb = sb_planets.get(dispositor, {})
            ishta_phala = float(disp_sb.get("ishta_phala", 30.0))
            kashta_phala = float(disp_sb.get("kashta_phala", 30.0))
            planet_strong = strength_pct >= 65.0 and result_tendency != "Turbulent / Friction-Prone"
            planet_afflicted = (
                strength_pct < 50.0
                or result_tendency == "Turbulent / Friction-Prone"
                or d1_house in (6, 8, 12)
                or chalit_house in (6, 8, 12)
            )
            strength_note = f"Nodal Potency {strength_pct:.0f}% ({result_tendency}; Dispositor {dispositor.capitalize()})"
        else:
            sb = sb_planets.get(lord, {})
            strength_pct = float(sb.get("strength_pct") or round(float(sb.get("ratio", 1.0)) * 100.0, 1))
            ishta_phala = float(sb.get("ishta_phala", 30.0))
            kashta_phala = float(sb.get("kashta_phala", 30.0))
            dispositor = None
            result_tendency = None
            functional_role = None
            planet_strong = (strength_pct >= 100.0) and (ishta_phala >= kashta_phala) and not combust
            planet_afflicted = (
                (strength_pct < 100.0)
                or (kashta_phala > ishta_phala)
                or combust
                or d1_house in (6, 8, 12)
                or chalit_house in (6, 8, 12)
            )
            strength_note = f"Shadbala {strength_pct:.1f}% · Ishta {ishta_phala:.1f} vs Kashta {kashta_phala:.1f}"
            if combust:
                strength_note += " · Combust"

        lord_profiles.append({
            "scope": scope,
            "planet": lord,
            "sanskrit_name": g_ref["sanskrit_name"],
            "d1_house": d1_house,
            "chalit_house": chalit_house,
            "chalit_shifted": chalit_house != d1_house,
            "rashi_sign": _RASHI_TITLES[d1_rashi - 1],
            "owned_houses": owned_houses,
            "sav_bindus_occupied": sav_occupied,
            "strength_pct": round(strength_pct, 1),
            "ishta_phala": round(ishta_phala, 1),
            "kashta_phala": round(kashta_phala, 1),
            "combust": combust,
            "retrograde": retrograde,
            "dispositor": dispositor,
            "result_tendency": result_tendency,
            "functional_role": functional_role,
        })

        # 1. Planet-level Graha Fruits / Warnings
        if planet_strong:
            favorable_fruits.append({
                "scope": scope,
                "planet": lord,
                "source_type": "graha",
                "house": d1_house,
                "rule_citation": g_ref["bphs_references"],
                "reason": f"{scope} lord {lord.capitalize()} meets strength criteria ({strength_note})",
                "items": list(g_ref["strong_ishta_fruits"]),
            })
        if planet_afflicted:
            reasons: List[str] = []
            if not is_node and strength_pct < 100.0:
                reasons.append(f"Shadbala {strength_pct:.1f}% < 100%")
            if is_node and strength_pct < 50.0:
                reasons.append(f"Nodal Potency {strength_pct:.0f}% < 50%")
            if not is_node and kashta_phala > ishta_phala:
                reasons.append(f"Kashta {kashta_phala:.1f} > Ishta {ishta_phala:.1f}")
            if result_tendency == "Turbulent / Friction-Prone":
                reasons.append("Turbulent / Friction-Prone nodal delivery")
            if combust:
                reasons.append("Combust")
            if d1_house in (6, 8, 12) or chalit_house in (6, 8, 12):
                reasons.append(f"Dusthana placement (D1 H{d1_house}, Chalit H{chalit_house})")
            caution_warnings.append({
                "scope": scope,
                "planet": lord,
                "source_type": "graha",
                "house": d1_house,
                "rule_citation": g_ref["bphs_references"],
                "reason": f"{scope} lord {lord.capitalize()}: {', '.join(reasons)}",
                "items": list(g_ref["afflicted_kashta_warnings"]),
            })

        # 2. House-level Bhava Fruits / Warnings (D1 occupied, Chalit shifted, and Owned houses)
        candidate_houses: List[Tuple[int, str]] = [(d1_house, "D1 Occupied")]
        if chalit_house != d1_house:
            candidate_houses.append((chalit_house, f"Bhava Chalit Shift (from H{d1_house})"))
        for oh in owned_houses:
            if oh not in (d1_house, chalit_house):
                candidate_houses.append((oh, f"Owned by {lord.capitalize()}"))
            else:
                # Annotate dual activation cleanly
                candidate_houses = [
                    (h_num, f"{lbl} & Owned" if h_num == oh and "Owned" not in lbl else lbl)
                    for h_num, lbl in candidate_houses
                ]

        seen_houses: set[int] = set()
        for h_num, role_lbl in candidate_houses:
            if h_num in seen_houses or h_num not in bhavas_by_num:
                continue
            seen_houses.add(h_num)
            b_ref = bhavas_by_num[h_num]
            h_rashi = _house_rashi(lagna_rashi, h_num)
            h_sav = int(sav_by_rashi[h_rashi - 1])

            is_dusthana = h_num in (6, 8, 12)
            house_favorable = (h_sav >= 28 and not planet_afflicted) or (
                not is_dusthana and planet_strong and h_sav >= 25
            )
            house_warning = (h_sav < 25) or is_dusthana or planet_afflicted

            if house_favorable:
                favorable_fruits.append({
                    "scope": scope,
                    "planet": lord,
                    "source_type": "house",
                    "house": h_num,
                    "house_name": f"H{h_num} {b_ref['sanskrit_name']}",
                    "rule_citation": b_ref["bphs_chapters"],
                    "reason": f"H{h_num} {b_ref['sanskrit_name']} ({role_lbl}) · SAV {h_sav}/337 · {strength_note}",
                    "items": list(b_ref["favorable_triggers"]["fruits"]),
                })
            if house_warning:
                warn_bits: List[str] = [f"SAV {h_sav}/337"]
                if h_sav < 25:
                    warn_bits.append("low SAV < 25")
                if is_dusthana:
                    warn_bits.append("Dusthana activation")
                if planet_afflicted:
                    warn_bits.append("lord carries affliction/weakness")
                caution_warnings.append({
                    "scope": scope,
                    "planet": lord,
                    "source_type": "house",
                    "house": h_num,
                    "house_name": f"H{h_num} {b_ref['sanskrit_name']}",
                    "rule_citation": b_ref["bphs_chapters"],
                    "reason": f"H{h_num} {b_ref['sanskrit_name']} ({role_lbl}) · {', '.join(warn_bits)}",
                    "items": list(b_ref["unfavorable_triggers"]["warnings"]),
                })

    summary = (
        f"Active {md_lord.capitalize()} MD"
        + (f" / {ad_lord.capitalize()} AD" if ad_lord else "")
        + f": {len(favorable_fruits)} favorable trigger(s), {len(caution_warnings)} caution trigger(s)."
    )

    return {
        "active_dasha": dasha_info,
        "lords": lord_profiles,
        "favorable_fruits": favorable_fruits,
        "caution_warnings": caution_warnings,
        "summary": summary,
    }
