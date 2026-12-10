"""Structured, size-capped chart facts extractor and rule_engine chart_provider adapter."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Iterable

from src.astro.arudhas import compute_arudhas
from src.astro.ashtakavarga import compute_ashtakavarga
from src.astro.bhava_chalit import compute_bhava_chalit
from src.astro.karakas import compute_charakarakas
from src.astro.dasha import get_running_dasha
from src.astro.dasha_systems import get_running_chara_6_levels, get_running_yogini_6_levels
from src.astro.dignity import calculate_planet_dignity
from src.astro.panchanga_s5 import calculate_comprehensive_panchanga
from src.astro.shadbala import calculate_shadbala
from src.astro.special_lagnas import compute_special_lagnas
from src.astro.time_utils import datetime_to_jd
from src.astro.transits import compute_transit_state
from src.astro.vargas import build_shodashavarga_state
from src.astro.yogas import evaluate_chart_yogas_and_doshas, has_drishti

SIGN_NAMES: tuple[str, ...] = (
    "aries",
    "taurus",
    "gemini",
    "cancer",
    "leo",
    "virgo",
    "libra",
    "scorpio",
    "sagittarius",
    "capricorn",
    "aquarius",
    "pisces",
)

SIGN_LORDS: dict[int, str] = {
    1: "mars",
    2: "venus",
    3: "mercury",
    4: "moon",
    5: "sun",
    6: "mercury",
    7: "venus",
    8: "mars",
    9: "jupiter",
    10: "saturn",
    11: "saturn",
    12: "jupiter",
}

EXALTATION_SIGNS: dict[str, int] = {
    "sun": 1,
    "moon": 2,
    "mars": 10,
    "mercury": 6,
    "jupiter": 4,
    "venus": 12,
    "saturn": 7,
}

DEBILITATION_SIGNS: dict[str, int] = {
    "sun": 7,
    "moon": 8,
    "mars": 4,
    "mercury": 12,
    "jupiter": 10,
    "venus": 6,
    "saturn": 1,
}

OWN_SIGNS: dict[str, set[int]] = {
    "sun": {5},
    "moon": {4},
    "mars": {1, 8},
    "mercury": {3, 6},
    "jupiter": {9, 12},
    "venus": {2, 7},
    "saturn": {10, 11},
}

MAX_SECTION_CHARS = 3000
MAX_TOTAL_CHARS = 12000


def _sign_obj(rashi: int) -> dict[str, Any]:
    r = ((int(rashi) - 1) % 12) + 1
    return {"number": r, "name": SIGN_NAMES[r - 1]}


def _owned_houses_map(asc_rashi: int) -> dict[str, list[int]]:
    owned: dict[str, list[int]] = {}
    for h in range(1, 13):
        r = ((asc_rashi - 1 + (h - 1)) % 12) + 1
        lord = SIGN_LORDS[r]
        owned.setdefault(lord, []).append(h)
    return owned


def build_rule_chart(chart_state: Any) -> dict[str, Any]:
    """Adapt an AstroState into the dict shape expected by ``match_rules``."""
    asc = int(chart_state.ascendant_rashi)
    graha_rashis = {p.lower(): int(g.rashi) for p, g in chart_state.grahas.items()}
    grahas_out: dict[str, dict[str, Any]] = {}
    for p, g in chart_state.grahas.items():
        pl = p.lower()
        dig_res = calculate_planet_dignity(pl, int(g.rashi), float(g.degree), graha_rashis)
        grahas_out[pl] = {
            "rashi": int(g.rashi),
            "house": int(g.house),
            "dignity": dig_res.dignity,
            "combust": bool(g.combust),
        }

    vargas = build_shodashavarga_state(
        ascendant_sidereal=float(chart_state.ascendant_sidereal),
        graha_longitudes={p.lower(): float(g.sidereal_lon) for p, g in chart_state.grahas.items()},
    )
    d9 = vargas.charts["D9"]
    navamsha = {
        "ascendant_rashi": int(d9.ascendant_rashi),
        "planets": {p.lower(): int(vp.rashi) for p, vp in d9.planets.items()},
    }

    ar = compute_arudhas(asc, graha_rashis)
    sl = compute_special_lagnas(
        dt_utc=chart_state.datetime_utc,
        lat=float(chart_state.latitude),
        lon=float(chart_state.longitude),
        asc_sidereal=float(chart_state.ascendant_sidereal),
        moon_sidereal=float(chart_state.grahas["moon"].sidereal_lon),
        sun_sidereal=float(chart_state.grahas["sun"].sidereal_lon),
        ayanamsa_val=float(chart_state.ayanamsa_value),
    )
    ck = compute_charakarakas({
        p.lower(): (float(g.degree), str(g.deg_dms))
        for p, g in chart_state.grahas.items()
        if p.lower() not in ("rahu", "ketu")
    })

    gl_item = sl.items.get("ghatika_lagna") or sl.items.get("ghati_lagna")
    return {
        "ascendant_rashi": asc,
        "grahas": grahas_out,
        "navamsha": navamsha,
        "hora_lagna": int(sl.items["hora_lagna"].rashi) if "hora_lagna" in sl.items else None,
        "ghatika_lagna": int(gl_item.rashi) if gl_item is not None else None,
        "arudha_lagna": int(ar.arudhas[1].rashi),
        "atma_karaka": ck.assignments[0].planet.lower() if ck.assignments else None,
    }


def get_chart_facts(
    sections: Iterable[str],
    chart_state: Any,
    *,
    gochar_date: datetime | None = None,
    bav_planets: list[str] | None = None,
    vargas: list[str] | None = None,
) -> dict[str, Any]:
    """Extract structured, size-capped chart facts from existing engine outputs."""
    asc = int(chart_state.ascendant_rashi)
    dt_utc = chart_state.datetime_utc
    target_dt = gochar_date or datetime.now(timezone.utc)
    if target_dt.tzinfo is None:
        target_dt = target_dt.replace(tzinfo=timezone.utc)
    lat = float(chart_state.latitude)
    lon = float(chart_state.longitude)

    graha_rashis = {p.lower(): int(g.rashi) for p, g in chart_state.grahas.items()}
    graha_houses = {p.lower(): int(g.house) for p, g in chart_state.grahas.items()}
    owned_map = _owned_houses_map(asc)

    facts: dict[str, Any] = {}
    unavailable: list[str] = []
    caveats: list[str] = [
        "yuddha_bala is fixed at 0.0 in Shadbala Kaala Bala",
        "Varga dignity uses 'sama' approximation for non-exalted/non-debilitated/non-own placements",
        "208 unverified PyJHora yoga combinations are skipped by the yoga detector",
    ]

    sb_cache = None
    av_cache = None
    yd_cache = None

    def _sb():
        nonlocal sb_cache
        if sb_cache is None:
            sb_cache = calculate_shadbala(chart_state, dt_utc, lat, lon)
        return sb_cache

    def _av():
        nonlocal av_cache
        if av_cache is None:
            av_cache = compute_ashtakavarga(asc, graha_rashis)
        return av_cache

    def _yd():
        nonlocal yd_cache
        if yd_cache is None:
            yd_cache = evaluate_chart_yogas_and_doshas(chart_state)
        return yd_cache

    for sec in sections:
        if sec == "lagna":
            facts[sec] = {
                "sign": _sign_obj(asc),
                "degree": round(float(chart_state.ascendant_degree), 4),
                "sidereal_lon": round(float(chart_state.ascendant_sidereal), 4),
                "nakshatra": int(chart_state.ascendant_nakshatra),
                "pada": int(chart_state.ascendant_pada),
            }
        elif sec == "house_lords":
            facts[sec] = {
                str(h): {
                    "sign": _sign_obj(((asc - 1 + (h - 1)) % 12) + 1),
                    "lord": SIGN_LORDS[((asc - 1 + (h - 1)) % 12) + 1],
                }
                for h in range(1, 13)
            }
        elif sec == "placements":
            facts[sec] = {
                p.lower(): {
                    "sign": _sign_obj(g.rashi),
                    "house": int(g.house),
                    "degree": round(float(g.degree), 4),
                    "retrograde": bool(g.retrograde),
                    "combust": bool(g.combust),
                    "nakshatra": int(g.nakshatra),
                    "pada": int(g.pada),
                }
                for p, g in chart_state.grahas.items()
            }
        elif sec == "dignity":
            facts[sec] = {
                p.lower(): calculate_planet_dignity(p.lower(), int(g.rashi), float(g.degree), graha_rashis).dignity
                for p, g in chart_state.grahas.items()
            }
        elif sec == "planet_states":
            states: dict[str, list[str]] = {}
            for p, g in chart_state.grahas.items():
                pl = p.lower()
                tags: list[str] = []
                if EXALTATION_SIGNS.get(pl) == int(g.rashi):
                    tags.append("exalted")
                if DEBILITATION_SIGNS.get(pl) == int(g.rashi):
                    tags.append("debilitated")
                if int(g.rashi) in OWN_SIGNS.get(pl, set()):
                    tags.append("own")
                if bool(g.vargottama):
                    tags.append("vargottama")
                if bool(g.combust):
                    tags.append("combust")
                if bool(g.retrograde):
                    tags.append("retrograde")
                states[pl] = tags
            facts[sec] = states
        elif sec == "shadbala":
            sb = _sb()
            facts[sec] = {
                p: {
                    "total": round(float(pr.shadbala_rupas), 2),
                    "required": round(float(pr.minimum_requirement), 2),
                    "ratio_pct": round(float(pr.strength_pct), 1),
                    "label": "strong" if float(pr.strength_pct) >= 100.0 else "weak",
                }
                for p, pr in sb.planets.items()
            }
        elif sec == "ashtakavarga":
            av = _av()
            wanted = {p.lower() for p in bav_planets} if bav_planets else set(av.planets.keys())
            facts[sec] = {
                "sav": list(av.sav),
                "bav": {p: list(res.bav) for p, res in av.planets.items() if p in wanted},
            }
        elif sec == "drishti":
            per_planet: dict[str, list[int]] = {}
            per_house: dict[str, list[str]] = {str(h): [] for h in range(1, 13)}
            for p, r in graha_rashis.items():
                aspected_hs: list[int] = []
                for h in range(1, 13):
                    hr = ((asc - 1 + (h - 1)) % 12) + 1
                    if has_drishti(p, r, hr):
                        aspected_hs.append(h)
                        per_house[str(h)].append(p)
                per_planet[p] = aspected_hs
            facts[sec] = {"per_house": per_house, "per_planet": per_planet}
        elif sec == "vimshottari":
            vd = get_running_dasha(dt_utc, float(chart_state.grahas["moon"].sidereal_lon), target_dt)
            facts[sec] = {
                "mahadasha": {
                    "lord": vd.mahadasha_lord.lower(),
                    "start": vd.mahadasha_start.isoformat(),
                    "end": vd.mahadasha_end.isoformat(),
                    "houses_owned": owned_map.get(vd.mahadasha_lord.lower(), []),
                    "house_occupied": graha_houses.get(vd.mahadasha_lord.lower()),
                },
                "antardasha": {
                    "lord": vd.antardasha_lord.lower(),
                    "start": vd.antardasha_start.isoformat(),
                    "end": vd.antardasha_end.isoformat(),
                    "houses_owned": owned_map.get(vd.antardasha_lord.lower(), []),
                    "house_occupied": graha_houses.get(vd.antardasha_lord.lower()),
                },
                "pratyantardasha": {
                    "lord": vd.pratyantardasha_lord.lower(),
                    "start": vd.pratyantardasha_start.isoformat(),
                    "end": vd.pratyantardasha_end.isoformat(),
                    "houses_owned": owned_map.get(vd.pratyantardasha_lord.lower(), []),
                    "house_occupied": graha_houses.get(vd.pratyantardasha_lord.lower()),
                },
            }
        elif sec == "yogini":
            yd_run = get_running_yogini_6_levels(dt_utc, float(chart_state.grahas["moon"].sidereal_lon), target_dt)
            lvls = yd_run.get("levels", [])
            facts[sec] = [
                {
                    "level": lv["level_code"],
                    "yogini": lv["lord"],
                    "lord": str(lv.get("sub_lord") or "").lower(),
                    "start": lv["start_utc"].isoformat(),
                    "end": lv["end_utc"].isoformat(),
                    "houses_owned": owned_map.get(str(lv.get("sub_lord") or "").lower(), []),
                    "house_occupied": graha_houses.get(str(lv.get("sub_lord") or "").lower()),
                }
                for lv in lvls[:3]
            ]
        elif sec == "char_dasha":
            cd_run = get_running_chara_6_levels(dt_utc, asc, graha_rashis, target_dt)
            lvls = cd_run.get("levels", [])
            facts[sec] = [
                {
                    "level": lv["level_code"],
                    "sign": _sign_obj(lv["sign_index"]),
                    "lord": SIGN_LORDS[int(lv["sign_index"])],
                    "start": lv["start_utc"].isoformat(),
                    "end": lv["end_utc"].isoformat(),
                    "houses_owned": owned_map.get(SIGN_LORDS[int(lv["sign_index"])], []),
                    "house_occupied": graha_houses.get(SIGN_LORDS[int(lv["sign_index"])]),
                }
                for lv in lvls[:3]
            ]
        elif sec == "gochar":
            tr = compute_transit_state(target_dt, asc, graha_rashis["moon"], _av(), lat, lon)
            facts[sec] = {
                "as_of": str(tr.transit_dt_utc),
                "planets": {
                    p.lower(): {
                        "sign": _sign_obj(tp.rashi),
                        "house_from_lagna": int(tp.house_from_lagna),
                        "house_from_moon": int(tp.house_from_moon),
                        "bav_bindus": int(tp.bav_bindus),
                    }
                    for p, tp in tr.planets.items()
                },
            }
        elif sec == "vargas":
            vg = build_shodashavarga_state(
                float(chart_state.ascendant_sidereal),
                {p.lower(): float(g.sidereal_lon) for p, g in chart_state.grahas.items()},
            )
            wanted_v = set(vargas) if vargas else set(vg.charts.keys())
            facts[sec] = {
                vk: {
                    "lagna": _sign_obj(vc.ascendant_rashi),
                    "planets": {p.lower(): _sign_obj(vp.rashi) for p, vp in vc.planets.items()},
                }
                for vk, vc in vg.charts.items()
                if vk in wanted_v
            }
        elif sec == "yogas_detected":
            yd = _yd()
            facts[sec] = [
                {
                    "name": y.name,
                    "source": "app_detector",
                    "rule_source_verified": y.source_status in ("verified_bphs", "verified_bphs_text_unclear"),
                }
                for y in yd.active_yogas
            ]
        elif sec == "doshas":
            yd = _yd()
            facts[sec] = [
                {
                    "name": d.name,
                    "is_present": bool(d.is_present),
                    "source": "app_detector",
                    "rule_source_verified": d.source_status in ("verified_bphs", "verified_bphs_text_unclear"),
                }
                for d in yd.doshas.values()
            ]
        elif sec == "node_strength":
            sb = _sb()
            facts[sec] = {
                "kind": "app_defined",
                "nodes": {
                    n: {"composite_pct": ns.composite_pct, "tier": ns.tier}
                    for n, ns in sb.nodal_strengths.items()
                },
            }
            caveats.append("node_strength is an app_defined 4-pillar weighted composite (45/20/20/15)")
        elif sec == "panchanga":
            pc = calculate_comprehensive_panchanga(
                dt_utc, lat, lon, str(chart_state.timezone or "Asia/Kolkata"),
                int(chart_state.grahas["moon"].nakshatra), graha_rashis["moon"],
            )
            facts[sec] = {
                "tithi": pc.tithi.name_en,
                "vara": pc.vara.name_en,
                "nakshatra": pc.nakshatra.name_en,
                "yoga": pc.yoga.name_en,
                "karana": pc.karana.name_en,
                "sunrise_local": pc.solar_times.sunrise_local,
                "sunset_local": pc.solar_times.sunset_local,
            }
        elif sec == "chara_karakas":
            ck = compute_charakarakas({
                p.lower(): (float(g.degree), str(g.deg_dms))
                for p, g in chart_state.grahas.items()
                if p.lower() not in ("rahu", "ketu")
            })
            facts[sec] = {a.name: a.planet.lower() for a in ck.assignments}
        elif sec == "bhava_chalit":
            bc = compute_bhava_chalit(
                datetime_to_jd(dt_utc), lat, lon, float(chart_state.ayanamsa_value),
                {p.lower(): float(g.sidereal_lon) for p, g in chart_state.grahas.items()},
                graha_houses,
            )
            facts[sec] = {
                sp.planet.lower(): {"d1_house": int(sp.whole_sign_house), "chalit_house": int(sp.chalit_house)}
                for sp in bc.shifted_planets
            }
        elif sec == "bhava_bala":
            sb = _sb()
            facts[sec] = {
                str(b.bhava): {"rupas": round(float(b.bhava_rupas), 2), "rank": int(b.relative_rank)}
                for b in sb.bhavas
            }
        elif sec == "arudhas":
            ar = compute_arudhas(asc, graha_rashis)
            facts[sec] = {f"A{h}": _sign_obj(ap.rashi) for h, ap in ar.arudhas.items()}
        elif sec == "special_lagnas":
            sl = compute_special_lagnas(
                dt_utc=dt_utc,
                lat=lat,
                lon=lon,
                asc_sidereal=float(chart_state.ascendant_sidereal),
                moon_sidereal=float(chart_state.grahas["moon"].sidereal_lon),
                sun_sidereal=float(chart_state.grahas["sun"].sidereal_lon),
                ayanamsa_val=float(chart_state.ayanamsa_value),
            )
            facts[sec] = {
                item.symbol: _sign_obj(item.rashi)
                for item in sl.items.values()
            }
        else:
            unavailable.append(sec)

    # Enforce 3000-char per-section cap
    for sec_name in list(facts.keys()):
        raw_s = json.dumps(facts[sec_name], ensure_ascii=False)
        if len(raw_s) > MAX_SECTION_CHARS:
            facts.pop(sec_name)
            caveats.append(f"dropped section '{sec_name}' (exceeded {MAX_SECTION_CHARS} char cap)")

    # Enforce 12000-char total cap
    while facts and len(json.dumps({"facts": facts, "caveats": caveats, "unavailable": unavailable}, ensure_ascii=False)) > MAX_TOTAL_CHARS:
        dropped_sec = next(reversed(facts))
        facts.pop(dropped_sec)
        caveats.append(f"dropped section '{dropped_sec}' (exceeded {MAX_TOTAL_CHARS} total char cap)")

    return {"facts": facts, "caveats": caveats, "unavailable": unavailable}
