"""Deterministic Classical Rule Engine for Jyotisha JSON Knowledge Bases.

Matches chart snapshots and user questions (English, Devanagari Hindi, Hinglish)
against structured verse-level JSON rule corpora in ``data/bphs/`` and optional
``data/phaladeepika/``, ``data/nadi/``, and ``data/prashna/`` directories.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

CANONICAL_DOMAINS: tuple[str, ...] = (
    "career",
    "business",
    "finance",
    "education",
    "marriage",
    "relationships",
    "family",
    "children",
    "health",
    "property",
    "travel",
    "foreign",
    "legal",
    "spirituality",
    "government",
    "obstacles",
)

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

MOVABLE_SIGNS = {1, 4, 7, 10}
FIXED_SIGNS = {2, 5, 8, 11}
DUAL_SIGNS = {3, 6, 9, 12}

KENDRA_HOUSES = {1, 4, 7, 10}
KON_HOUSES = {1, 5, 9}
PANAPHARA_HOUSES = {2, 5, 8, 11}
APOKLIMA_HOUSES = {3, 6, 9, 12}
UPACHAYA_HOUSES = {3, 6, 10, 11}

OWN_SIGNS: dict[str, set[int]] = {
    "sun": {5},
    "moon": {4},
    "mars": {1, 8},
    "mercury": {3, 6},
    "jupiter": {9, 12},
    "venus": {2, 7},
    "saturn": {10, 11},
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

SPECIAL_DRISHTI: dict[str, tuple[int, ...]] = {
    "mars": (4, 7, 8),
    "jupiter": (5, 7, 9),
    "saturn": (3, 7, 10),
}

DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "career": (
        "career", "job", "profession", "promotion", "work", "office", "vocation",
        "नौकरी", "करियर", "काम", "पदोन्नति", "प्रमोशन", "रोजगार",
        "naukri", "kaam", "kaamkaaj",
    ),
    "business": (
        "business", "trade", "startup", "commerce", "enterprise", "company", "profit",
        "व्यापार", "बिजनेस", "धंधा", "कारोबार",
        "vyapar", "dhandha", "karobar",
    ),
    "finance": (
        "finance", "money", "wealth", "income", "salary", "rich", "debt", "loan", "bank",
        "धन", "पैसा", "आय", "कमाई", "कर्ज", "आर्थिक", "संपत्ति",
        "paisa", "paise", "dhan", "kamai", "karz", "arthik",
    ),
    "education": (
        "education", "study", "studies", "exam", "degree", "school", "college", "learning",
        "शिक्षा", "पढ़ाई", "परीक्षा", "विद्या", "डिग्री",
        "padhai", "pariksha", "vidya", "shiksha",
    ),
    "marriage": (
        "marriage", "marry", "spouse", "wife", "husband", "wedding", "divorce", "matrimony",
        "विवाह", "शादी", "पति", "पत्नी", "जीवनसाथी",
        "shadi", "shaadi", "vivah", "biyah", "patni",
    ),
    "relationships": (
        "relationship", "relationships", "love", "partner", "romance", "friendship",
        "रिश्ता", "रिश्ते", "प्रेम", "प्यार", "संबंध",
        "rishta", "rishte", "pyar", "prem",
    ),
    "family": (
        "family", "parents", "mother", "father", "sibling", "brother", "sister", "home",
        "परिवार", "माता", "पिता", "भाई", "बहन", "घर",
        "parivar", "mata", "pita", "bhai", "behen", "ghar",
    ),
    "children": (
        "children", "child", "son", "daughter", "progeny", "pregnancy", "baby", "kids",
        "संतान", "बच्चा", "बच्चे", "पुत्र", "पुत्री",
        "santan", "baccha", "bacche", "putra",
    ),
    "health": (
        "health", "illness", "disease", "sick", "medical", "hospital", "body", "longevity",
        "स्वास्थ्य", "सेहत", "बीमारी", "रोग", "तबीयत", "आयु",
        "sehat", "bimari", "rog", "tabiyat",
    ),
    "property": (
        "property", "land", "real estate", "vehicle", "car", "flat", "plot",
        "संपत्ति", "मकान", "जमीन", "वाहन", "गाड़ी", "प्रॉपर्टी",
        "makan", "zameen", "jameen", "gadi",
    ),
    "travel": (
        "travel", "journey", "trip", "tour", "relocation", "transfer",
        "यात्रा", "सफर", "तबादला",
        "yatra", "safar", "ghumne",
    ),
    "foreign": (
        "foreign", "abroad", "overseas", "visa", "immigration", "settled abroad",
        "विदेश", "वीजा", "परदेश",
        "videsh", "pardes",
    ),
    "legal": (
        "legal", "court", "lawsuit", "case", "litigation", "dispute", "police",
        "कानूनी", "कोर्ट", "मुकदमा", "विवाद", "केस",
        "mukadma", "kanooni", "vivad",
    ),
    "spirituality": (
        "spiritual", "spirituality", "moksha", "meditation", "dharma", "temple", "pilgrimage",
        "आध्यात्म", "भक्ति", "मोक्ष", "ध्यान", "तीर्थ", "पूजा",
        "adhyatm", "bhakti", "pooja", "puja",
    ),
    "government": (
        "government", "govt", "politics", "minister", "authority", "ias", "civil service",
        "सरकार", "सरकारी", "राजनीति", "प्रशासन",
        "sarkar", "sarkari", "rajneeti",
    ),
    "obstacles": (
        "obstacle", "obstacles", "problem", "trouble", "enemy", "enemies", "struggle", "delay",
        "बाधा", "रुकावट", "शत्रु", "संकट", "परेशानी", "कष्ट",
        "badha", "rukawat", "pareshani", "kasht", "dushman",
    ),
}


def _load_json_file(path: Path) -> Any:
    """Read and parse a UTF-8 JSON file, raising ValueError on invalid JSON."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc}") from exc


def _normalize_subject(subject: str | None) -> str:
    """Normalize a rule subject string for definition-to-effect pairing."""
    return " ".join((subject or "").strip().lower().split())


def load_rule_corpus(data_dir: str | Path = "data") -> dict[str, Any]:
    """Load BPHS and optional classical rule corpora from disk.

    Args:
        data_dir: Root data directory containing ``bphs/`` and optional
            ``phaladeepika/``, ``nadi/``, and ``prashna/`` subdirectories.

    Returns:
        Structured corpus dictionary with ``rules``, ``reference_profiles``,
        ``sources_loaded``, and ``definition_effects``.
    """
    root = Path(data_dir)
    if not root.exists():
        raise FileNotFoundError(f"Data directory not found: {root}")

    rules: list[dict[str, Any]] = []
    reference_profiles: dict[str, list[dict[str, Any]]] = {"bhavas": [], "grahas": []}
    sources_loaded: list[str] = []

    folders = ("bphs", "phaladeepika", "nadi", "prashna")
    for folder in folders:
        folder_path = root / folder
        if not folder_path.exists() or not folder_path.is_dir():
            continue

        for json_file in sorted(folder_path.glob("*.json")):
            payload = _load_json_file(json_file)
            rel_name = f"{folder}/{json_file.name}"

            if json_file.name == "bhavas_bphs.json" and isinstance(payload, list):
                reference_profiles["bhavas"] = payload
                sources_loaded.append(rel_name)
                continue
            if json_file.name == "grahas_bphs.json" and isinstance(payload, list):
                reference_profiles["grahas"] = payload
                sources_loaded.append(rel_name)
                continue

            entries = payload.get("entries", []) if isinstance(payload, dict) else payload
            if not isinstance(entries, list):
                raise ValueError(f"Expected list or dict with 'entries' in {json_file}")

            for entry in entries:
                if isinstance(entry, dict):
                    rules.append(entry)
            sources_loaded.append(rel_name)

    definition_effects: dict[str, dict[str, Any]] = {}
    for entry in rules:
        if entry.get("statement_type") == "effect" and entry.get("effect_text"):
            subj_key = _normalize_subject(entry.get("subject"))
            if subj_key and subj_key not in definition_effects:
                definition_effects[subj_key] = entry

    return {
        "rules": rules,
        "reference_profiles": reference_profiles,
        "sources_loaded": sources_loaded,
        "definition_effects": definition_effects,
    }


def detect_domains(question: str) -> list[str]:
    """Map an English, Devanagari Hindi, or Hinglish question to canonical domains."""
    if not question or not question.strip():
        return []

    q_lower = question.lower()
    matched: list[str] = []
    for domain in CANONICAL_DOMAINS:
        keywords = DOMAIN_KEYWORDS.get(domain, ())
        for kw in keywords:
            if kw.isascii():
                if re.search(rf"\b{re.escape(kw)}\b", q_lower):
                    matched.append(domain)
                    break
            elif kw in q_lower:
                matched.append(domain)
                break
    return matched


def _extract_chart_facts(chart_data: dict[str, Any]) -> dict[str, Any]:
    """Extract normalized ascendant, house lords, placements, and groups from chart_data."""
    state = chart_data.get("state", chart_data) if isinstance(chart_data, dict) else {}
    has_chart = bool(
        isinstance(state, dict)
        and (state.get("ascendant_rashi") is not None or state.get("grahas"))
    )
    asc_rashi = int(state.get("ascendant_rashi") or 1) if isinstance(state, dict) else 1
    asc_rashi = ((asc_rashi - 1) % 12) + 1
    asc_sign = SIGN_NAMES[asc_rashi - 1]

    house_rashis: dict[int, int] = {
        h: ((asc_rashi - 1 + (h - 1)) % 12) + 1 for h in range(1, 13)
    }
    house_lords: dict[int, str] = {h: SIGN_LORDS[r] for h, r in house_rashis.items()}

    grahas_raw = state.get("grahas", {}) if isinstance(state, dict) else {}
    graha_houses: dict[str, int] = {}
    graha_rashis: dict[str, int] = {}
    graha_dignities: dict[str, str] = {}
    graha_combust: dict[str, bool] = {}
    for planet, g_info in grahas_raw.items():
        if not isinstance(g_info, dict):
            continue
        p_key = planet.lower()
        if "house" in g_info and g_info["house"] is not None:
            graha_houses[p_key] = int(g_info["house"])
        elif "rashi" in g_info and g_info["rashi"] is not None:
            r = ((int(g_info["rashi"]) - 1) % 12) + 1
            graha_houses[p_key] = ((r - asc_rashi) % 12) + 1
        if "rashi" in g_info and g_info["rashi"] is not None:
            graha_rashis[p_key] = ((int(g_info["rashi"]) - 1) % 12) + 1
        if g_info.get("dignity"):
            graha_dignities[p_key] = str(g_info["dignity"]).lower()
        if "combust" in g_info:
            graha_combust[p_key] = bool(g_info["combust"])

    chara_karakas = state.get("chara_karakas", {}) if isinstance(state, dict) else {}
    atma_karaka = str(
        state.get("atma_karaka")
        or (chara_karakas.get("AtmaKaraka") if isinstance(chara_karakas, dict) else "")
        or (chara_karakas.get("atma_karaka") if isinstance(chara_karakas, dict) else "")
        or ""
    ).lower() or None

    lord_placements: set[tuple[int, int]] = set()
    for house_num, lord_planet in house_lords.items():
        if lord_planet in graha_houses:
            lord_placements.add((house_num, graha_houses[lord_planet]))

    occupied_houses = set(graha_houses.values())
    active_groups: set[str] = set()
    if asc_rashi in MOVABLE_SIGNS:
        active_groups.add("movable")
    elif asc_rashi in FIXED_SIGNS:
        active_groups.add("fixed")
    elif asc_rashi in DUAL_SIGNS:
        active_groups.add("dual")

    if occupied_houses & KENDRA_HOUSES:
        active_groups.add("kendra")
    if occupied_houses & KON_HOUSES:
        active_groups.add("kon")
    if occupied_houses & PANAPHARA_HOUSES:
        active_groups.add("panaphara")
    if occupied_houses & APOKLIMA_HOUSES:
        active_groups.add("apoklima")
    if occupied_houses & UPACHAYA_HOUSES:
        active_groups.add("upachaya")

    return {
        "has_chart": has_chart,
        "ascendant_rashi": asc_rashi,
        "ascendant_sign": asc_sign,
        "house_lords": house_lords,
        "graha_houses": graha_houses,
        "graha_rashis": graha_rashis,
        "graha_dignities": graha_dignities,
        "graha_combust": graha_combust,
        "atma_karaka": atma_karaka,
        "navamsha": state.get("navamsha"),
        "hora_lagna": state.get("hora_lagna"),
        "ghatika_lagna": state.get("ghatika_lagna"),
        "arudha_lagna": state.get("arudha_lagna"),
        "lord_placements": lord_placements,
        "occupied_houses": occupied_houses,
        "active_groups": active_groups,
    }


def _relative_house(from_house: int, offset: int) -> int:
    """Return the 1-based house at ``offset`` (1..12) from ``from_house``."""
    return ((from_house - 1 + offset - 1) % 12) + 1


def _has_yuti(chart_data: dict[str, Any], planet_a: str, planet_b: str) -> bool:
    """Return True if two planets occupy the same sign or house."""
    facts = chart_data if "graha_houses" in chart_data else _extract_chart_facts(chart_data)
    pa, pb = planet_a.lower(), planet_b.lower()
    if pa in facts["graha_rashis"] and pb in facts["graha_rashis"]:
        return facts["graha_rashis"][pa] == facts["graha_rashis"][pb]
    if pa in facts["graha_houses"] and pb in facts["graha_houses"]:
        return facts["graha_houses"][pa] == facts["graha_houses"][pb]
    return False


def _has_graha_drishti(
    chart_data: dict[str, Any],
    from_planet: str,
    to_target: str | int,
) -> bool:
    """Return True if ``from_planet`` casts Parashari Graha Drishti onto ``to_target``."""
    facts = chart_data if "graha_houses" in chart_data else _extract_chart_facts(chart_data)
    fp = from_planet.lower()
    if fp not in facts["graha_houses"]:
        return False
    from_house = facts["graha_houses"][fp]
    offsets = SPECIAL_DRISHTI.get(fp, (7,))
    aspected_houses = {_relative_house(from_house, off) for off in offsets}

    if isinstance(to_target, int):
        return to_target in aspected_houses
    target_str = str(to_target).lower()
    if target_str in ("lagna", "ascendant", "h1"):
        return 1 in aspected_houses
    if target_str in facts["graha_houses"]:
        return facts["graha_houses"][target_str] in aspected_houses
    return False


def _planet_dignity_matches(
    chart_data: dict[str, Any],
    planet: str,
    expected_states: set[str] | list[str] | tuple[str, ...],
) -> bool:
    """Return True if ``planet`` satisfies any of ``expected_states``."""
    facts = chart_data if "graha_houses" in chart_data else _extract_chart_facts(chart_data)
    p = planet.lower()
    expected = {s.lower() for s in expected_states}

    if "combust" in expected and facts["graha_combust"].get(p) is True:
        return True

    dig = facts["graha_dignities"].get(p, "")
    if dig and dig in expected:
        return True

    rashi = facts["graha_rashis"].get(p)
    if rashi is not None:
        if "exalted" in expected and EXALTATION_SIGNS.get(p) == rashi:
            return True
        if "debilitated" in expected and DEBILITATION_SIGNS.get(p) == rashi:
            return True
        if "own" in expected and rashi in OWN_SIGNS.get(p, set()):
            return True
    return False


def _eval_moon_anchor(facts: dict[str, Any], mode: str) -> tuple[bool, int, list[str], str]:
    """Evaluate Sunapha (2nd), Anapha (12th), or Durudhara (both) from Moon."""
    moon_h = facts["graha_houses"].get("moon")
    if moon_h is None:
        return False, 0, [], "contradicted"
    non_sun = [p for p in facts["graha_houses"] if p not in ("sun", "moon", "rahu", "ketu")]
    in_2nd = any(facts["graha_houses"][p] == _relative_house(moon_h, 2) for p in non_sun)
    in_12th = any(facts["graha_houses"][p] == _relative_house(moon_h, 12) for p in non_sun)
    if mode == "2nd" and in_2nd:
        return True, 6, ["anchor:2nd_from_moon"], "verified"
    if mode == "12th" and in_12th:
        return True, 6, ["anchor:12th_from_moon"], "verified"
    if mode == "both" and in_2nd and in_12th:
        return True, 8, ["anchor:2nd_and_12th_from_moon"], "verified"
    return False, 0, [], "contradicted"


def _eval_sun_anchor(facts: dict[str, Any], mode: str) -> tuple[bool, int, list[str], str]:
    """Evaluate Vesi (2nd), Vosi (12th), or Ubhayachari (both) from Sun."""
    sun_h = facts["graha_houses"].get("sun")
    if sun_h is None:
        return False, 0, [], "contradicted"
    non_moon = [p for p in facts["graha_houses"] if p not in ("sun", "moon", "rahu", "ketu")]
    in_2nd = any(facts["graha_houses"][p] == _relative_house(sun_h, 2) for p in non_moon)
    in_12th = any(facts["graha_houses"][p] == _relative_house(sun_h, 12) for p in non_moon)
    if mode == "2nd" and in_2nd:
        return True, 6, ["anchor:2nd_from_sun"], "verified"
    if mode == "12th" and in_12th:
        return True, 6, ["anchor:12th_from_sun"], "verified"
    if mode == "both" and in_2nd and in_12th:
        return True, 8, ["anchor:2nd_and_12th_from_sun"], "verified"
    return False, 0, [], "contradicted"


def _eval_kusum_036_029(facts: dict[str, Any]) -> tuple[bool, int, list[str], str]:
    """Evaluate BPHS_V_036_029 Kusum Yog."""
    if facts["ascendant_rashi"] not in FIXED_SIGNS:
        return False, 0, [], "contradicted"
    if facts["graha_houses"].get("venus") not in KENDRA_HOUSES:
        return False, 0, [], "contradicted"
    if facts["graha_houses"].get("moon") not in KON_HOUSES:
        return False, 0, [], "contradicted"
    if facts["graha_houses"].get("saturn") != 10:
        return False, 0, [], "contradicted"
    if _has_yuti(facts, "moon", "jupiter") or _has_yuti(facts, "moon", "venus"):
        return True, 10, ["yoga:kusum"], "verified"
    if _has_yuti(facts, "moon", "mercury"):
        return True, 6, ["yoga:kusum_moon_with_mercury_only"], "partially_verified"
    return False, 0, [], "contradicted"


def _eval_kalanidhi_036_031(facts: dict[str, Any]) -> tuple[bool, int, list[str], str]:
    """Evaluate BPHS_V_036_031 Kalanidhi Yog (Drishti only, yuti excluded)."""
    if facts["graha_houses"].get("jupiter") not in (2, 5):
        return False, 0, [], "contradicted"
    if not _has_graha_drishti(facts, "mercury", "jupiter"):
        return False, 0, [], "contradicted"
    if not _has_graha_drishti(facts, "venus", "jupiter"):
        return False, 0, [], "contradicted"
    return True, 10, ["yoga:kalanidhi"], "verified"


def _eval_041_003(facts: dict[str, Any]) -> tuple[bool, int, list[str], str]:
    """Evaluate BPHS_V_041_003: 5th owned by Budh, Budh in 5th, Moon+Mars+Jupiter all in 11th."""
    if facts["house_lords"].get(5) != "mercury":
        return False, 0, [], "contradicted"
    if facts["graha_houses"].get("mercury") != 5:
        return False, 0, [], "contradicted"
    if not all(facts["graha_houses"].get(p) == 11 for p in ("moon", "mars", "jupiter")):
        return False, 0, [], "contradicted"
    return True, 10, ["yoga:budh_h5_moon_mars_jup_h11"], "verified"


def _eval_041_009(facts: dict[str, Any]) -> tuple[bool, int, list[str], str]:
    """Evaluate BPHS_V_041_009: Simh Lagn, Sun in Simh, Mars & Jupiter yuti/aspect Sun."""
    if facts["ascendant_rashi"] != 5 or facts["graha_rashis"].get("sun") != 5:
        return False, 0, [], "contradicted"
    mars_ok = _has_yuti(facts, "mars", "sun") or _has_graha_drishti(facts, "mars", "sun")
    jup_ok = _has_yuti(facts, "jupiter", "sun") or _has_graha_drishti(facts, "jupiter", "sun")
    if not (mars_ok and jup_ok):
        return False, 0, [], "contradicted"
    return True, 10, ["yoga:leo_sun_mars_jupiter"], "verified"


def _eval_041_010(facts: dict[str, Any]) -> tuple[bool, int, list[str], str]:
    """Evaluate BPHS_V_041_010: Kark Lagn, Moon in Kark, Mercury & Jupiter yuti/aspect Moon."""
    if facts["ascendant_rashi"] != 4 or facts["graha_rashis"].get("moon") != 4:
        return False, 0, [], "contradicted"
    merc_ok = _has_yuti(facts, "mercury", "moon") or _has_graha_drishti(facts, "mercury", "moon")
    jup_ok = _has_yuti(facts, "jupiter", "moon") or _has_graha_drishti(facts, "jupiter", "moon")
    if not (merc_ok and jup_ok):
        return False, 0, [], "contradicted"
    return True, 10, ["yoga:cancer_moon_mercury_jupiter"], "verified"


def _eval_042_016_04(facts: dict[str, Any]) -> tuple[bool, int, list[str], str]:
    """Evaluate BPHS_V_042_016_04: Sun in 2nd without Saturn drishti."""
    if facts["graha_houses"].get("sun") != 2 or _has_graha_drishti(facts, "saturn", 2):
        return False, 0, [], "contradicted"
    return True, 8, ["yoga:sun_h2_no_saturn_drishti"], "verified"


RULE_EVALUATORS: dict[str, Any] = {
    "BPHS_V_037_007_01": lambda f: _eval_moon_anchor(f, "2nd"),
    "BPHS_V_037_007_02": lambda f: _eval_moon_anchor(f, "12th"),
    "BPHS_V_037_007_03": lambda f: _eval_moon_anchor(f, "both"),
    "BPHS_V_038_001_01": lambda f: _eval_sun_anchor(f, "2nd"),
    "BPHS_V_038_001_02": lambda f: _eval_sun_anchor(f, "12th"),
    "BPHS_V_038_001_03": lambda f: _eval_sun_anchor(f, "both"),
    "BPHS_V_036_029": _eval_kusum_036_029,
    "BPHS_V_036_031": _eval_kalanidhi_036_031,
    "BPHS_V_041_003": _eval_041_003,
    "BPHS_V_041_009": _eval_041_009,
    "BPHS_V_041_010": _eval_041_010,
    "BPHS_V_042_016_04": _eval_042_016_04,
}


def _evaluate_classical_conditions(
    entry: dict[str, Any],
    facts: dict[str, Any],
) -> tuple[bool, int, list[str], str]:
    """Evaluate Ch. 34-42 astrological conditions via explicit rule-id registry."""
    cond_raw = entry.get("condition_text") or ""
    if not cond_raw:
        return True, 0, [], "not_evaluated"

    cond = cond_raw.lower()
    if any(tok in cond for tok in ("navāńś", "navamsh", "karakāńś")) and not facts.get("navamsha"):
        return True, 0, [], "unverified_missing_chart_fields"
    if any(tok in cond for tok in ("horā lagn", "hora lagna")) and not facts.get("hora_lagna"):
        return True, 0, [], "unverified_missing_chart_fields"
    if any(tok in cond for tok in ("ghaṭikā", "ghatika")) and not facts.get("ghatika_lagna"):
        return True, 0, [], "unverified_missing_chart_fields"
    if any(tok in cond for tok in ("arudh", "arudha")) and not facts.get("arudha_lagna"):
        return True, 0, [], "unverified_missing_chart_fields"
    if any(tok in cond for tok in ("atma karak", "ātma kārak")) and not facts.get("atma_karaka"):
        return True, 0, [], "unverified_missing_chart_fields"

    rule_id = str(entry.get("id") or "")
    evaluator = RULE_EVALUATORS.get(rule_id)
    if evaluator is None:
        return True, 0, [], "not_evaluated"

    return evaluator(facts)


def _resolve_definition_effect(
    entry: dict[str, Any],
    definition_effects: dict[str, dict[str, Any]],
) -> dict[str, Any] | None:
    """Pair a definition row lacking effect_text with its matching effect entry."""
    if entry.get("statement_type") != "definition" or entry.get("effect_text"):
        return None
    subj_key = _normalize_subject(entry.get("subject"))
    return definition_effects.get(subj_key)


def _score_and_match_entry(
    entry: dict[str, Any],
    facts: dict[str, Any],
    target_domains: list[str],
    is_prashna: bool,
    include_narrative_or_list: bool = False,
) -> tuple[int, list[str], str]:
    """Deterministically score a single rule entry against chart facts and domains."""
    stmt_type = entry.get("statement_type")
    if not include_narrative_or_list and stmt_type in ("narrative", "list"):
        return 0, [], "skipped"

    score = 0
    reasons: list[str] = []
    cond_status = "not_evaluated"
    cond_raw = (entry.get("condition_text") or "").strip()
    rule_id = str(entry.get("id") or "")

    entry_domains = [d.lower() for d in (entry.get("domains") or []) if isinstance(d, str)]
    if target_domains and entry_domains:
        matched_domains = [d for d in target_domains if d in entry_domains]
        if matched_domains:
            score += 12 * len(matched_domains)
            reasons.append(f"domains: {', '.join(matched_domains)}")

    if not facts["has_chart"]:
        if score > 0:
            if any(
                tok in cond_raw.lower()
                for tok in (
                    "navāńś", "navamsh", "karakāńś",
                    "horā lagn", "hora lagna",
                    "ghaṭikā", "ghatika",
                    "arudh", "arudha",
                    "atma karak", "ātma kārak",
                )
            ):
                cond_status = "unverified_missing_chart_fields"
            return score, reasons, cond_status
        return 0, [], "no_chart_no_domain"

    lord_pl = entry.get("lord_placement")
    if isinstance(lord_pl, dict) and "lord_of_house" in lord_pl and "placed_in_house" in lord_pl:
        pair = (int(lord_pl["lord_of_house"]), int(lord_pl["placed_in_house"]))
        if pair not in facts["lord_placements"]:
            return 0, [], "contradicted"
        score += 10
        reasons.append(f"lord_placement: H{pair[0]} lord in H{pair[1]}")
        if re.match(
            r"^Lord of the \d+(?:st|nd|rd|th) house \([^)]+\) is placed in the \d+(?:st|nd|rd|th) house \([^)]+\)\.$",
            cond_raw,
        ):
            cond_status = "verified"
        else:
            cond_status = "partially_verified"

    entry_signs = [s.lower() for s in (entry.get("signs") or []) if isinstance(s, str)]
    if entry_signs:
        if facts["ascendant_sign"] not in entry_signs:
            return 0, [], "contradicted"
        score += 6
        reasons.append(f"lagna_sign: {facts['ascendant_sign']}")
        if re.match(r"^[A-Za-z]+ Lagn\.$", cond_raw):
            cond_status = "verified"
        else:
            cond_status = "partially_verified"

    if score > 0 and is_prashna:
        book_name = str((entry.get("source") or {}).get("book", "")).lower()
        if "prashna" in book_name:
            score += 4
            reasons.append("prashna_source")

    if score > 0 or rule_id in RULE_EVALUATORS:
        cond_ok, cond_bonus, cond_reasons, eval_status = _evaluate_classical_conditions(entry, facts)
        if not cond_ok:
            return 0, [], "contradicted"
        score += cond_bonus
        reasons.extend(cond_reasons)
        if eval_status == "unverified_missing_chart_fields":
            cond_status = "unverified_missing_chart_fields"
        elif eval_status in ("verified", "partially_verified"):
            cond_status = eval_status

    return score, reasons, cond_status


def _format_matched_rule(
    entry: dict[str, Any],
    lang: str,
    score: int,
    reasons: list[str],
    paired_effect: dict[str, Any] | None,
    cond_status: str = "verified",
    bucket: str = "direct",
    matched_filters: list[str] | None = None,
) -> dict[str, Any]:
    """Format a matched rule with conversational Hindi localization and fallback."""
    en_text = entry.get("effect_text")
    hi_text = entry.get("effect_text_hi")

    if paired_effect is not None:
        en_text = paired_effect.get("effect_text") or en_text
        hi_text = paired_effect.get("effect_text_hi") or hi_text

    localized_text = hi_text if (lang == "hi" and isinstance(hi_text, str) and hi_text.strip()) else en_text

    return {
        "id": entry.get("id"),
        "source": entry.get("source"),
        "chapter_title": entry.get("chapter_title"),
        "subject": entry.get("subject"),
        "statement_type": entry.get("statement_type"),
        "condition_text": entry.get("condition_text"),
        "effect_text": en_text,
        "effect_text_hi": hi_text,
        "localized_effect_text": localized_text,
        "domains": entry.get("domains") or [],
        "sanskrit_terms": entry.get("sanskrit_terms") or [],
        "confidence": entry.get("confidence"),
        "note": entry.get("note"),
        "paired_effect_id": paired_effect.get("id") if paired_effect else None,
        "merged_ids": [],
        "bucket": bucket,
        "matched_filters": matched_filters if matched_filters is not None else [],
        "match_reasons": reasons,
        "matched_on": reasons,
        "condition_status": cond_status,
        "score": score,
    }


ALLOWED_FILTER_KEYS = frozenset({"domains", "houses", "planets", "subjects", "statement_types", "min_status"})
ALLOWED_PLANETS = frozenset({"sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"})
STATUS_RANK: dict[str, int] = {
    "verified": 3,
    "partially_verified": 2,
    "not_evaluated": 1,
    "unverified_missing_chart_fields": 0,
}


def _strip_diacritics(text: str) -> str:
    """Normalize text to lowercase ASCII-folded form for diacritic-insensitive matching."""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower().strip()


def _validate_filters(filters: dict[str, Any]) -> list[str]:
    """Validate structured filter keys and values, returning a list of error strings."""
    errors: list[str] = []
    for k in filters:
        if k not in ALLOWED_FILTER_KEYS:
            errors.append(f"unknown_filter_key:{k}")
    if "domains" in filters:
        for d in filters["domains"] or []:
            if str(d).lower() not in CANONICAL_DOMAINS:
                errors.append(f"invalid_domain:{d}")
    if "houses" in filters:
        for h in filters["houses"] or []:
            if isinstance(h, bool) or not isinstance(h, int) or not (1 <= h <= 12):
                errors.append(f"invalid_house:{h}")
    if "planets" in filters:
        for p in filters["planets"] or []:
            if str(p).lower() not in ALLOWED_PLANETS:
                errors.append(f"invalid_planet:{p}")
    if "min_status" in filters and filters["min_status"] is not None:
        ms = str(filters["min_status"])
        if ms not in ("verified", "partially_verified", "not_evaluated"):
            errors.append(f"invalid_min_status:{ms}")
    return errors


def _match_filters_with_reasons(
    entry: dict[str, Any],
    filters: dict[str, Any],
    cond_status: str,
) -> tuple[bool, list[str]]:
    """Return (passed, matched_filters) for structured filter keys (OR within key, AND across keys)."""
    matched: list[str] = []

    if filters.get("domains"):
        allowed_d = {str(d).lower() for d in filters["domains"]}
        entry_d = [str(d).lower() for d in (entry.get("domains") or [])]
        hits = [d for d in entry_d if d in allowed_d]
        if not hits:
            return False, []
        matched.extend(f"domain {d}" for d in hits)

    if filters.get("houses"):
        allowed_h = set(filters["houses"])
        h_reasons: list[str] = []
        lp = entry.get("lord_placement")
        if isinstance(lp, dict):
            lh = lp.get("lord_of_house")
            ph = lp.get("placed_in_house")
            if lh is not None and int(lh) in allowed_h:
                h_reasons.append(f"house {int(lh)}: lord_of")
            if ph is not None and int(ph) in allowed_h:
                h_reasons.append(f"house {int(ph)}: placed_in")
        for h in entry.get("houses") or []:
            if h is not None and int(h) in allowed_h:
                tag = f"house {int(h)}: in_houses"
                if tag not in h_reasons:
                    h_reasons.append(tag)
        if not h_reasons:
            return False, []
        matched.extend(h_reasons)

    if filters.get("planets"):
        allowed_p = {str(p).lower() for p in filters["planets"]}
        entry_p = [str(p).lower() for p in (entry.get("planets") or [])]
        hits = [p for p in entry_p if p in allowed_p]
        if not hits:
            return False, []
        matched.extend(f"planet {p}" for p in hits)

    if filters.get("subjects"):
        needles = [(str(s), _strip_diacritics(str(s))) for s in filters["subjects"] if str(s).strip()]
        haystack = [_strip_diacritics(str(entry.get("subject") or ""))]
        haystack.extend(_strip_diacritics(str(p)) for p in (entry.get("planets") or []))
        s_hits = [orig for orig, norm in needles if any(norm in h for h in haystack if h)]
        if not s_hits:
            return False, []
        matched.extend(f"subject {s}" for s in s_hits)

    if filters.get("statement_types"):
        allowed_st = {str(s).lower() for s in filters["statement_types"]}
        st = str(entry.get("statement_type") or "").lower()
        if st not in allowed_st:
            return False, []
        matched.append(f"statement_type {st}")

    if filters.get("min_status"):
        req_rank = STATUS_RANK[str(filters["min_status"])]
        if STATUS_RANK.get(cond_status, 0) < req_rank:
            return False, []
        matched.append(f"min_status {filters['min_status']}")

    return True, matched


def _dedupe_definition_effect_pairs(rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Drop standalone effect rows when their paired definition row is present, recording merged_ids."""
    paired_to_drop: set[str] = set()
    for r in rules:
        pid = r.get("paired_effect_id")
        if r.get("statement_type") == "definition" and pid:
            paired_to_drop.add(str(pid))

    if not paired_to_drop:
        return rules

    present_ids = {str(r.get("id")) for r in rules if r.get("id")}
    kept: list[dict[str, Any]] = []
    for r in rules:
        rid = str(r.get("id") or "")
        if rid in paired_to_drop:
            continue
        pid = r.get("paired_effect_id")
        if r.get("statement_type") == "definition" and pid and str(pid) in present_ids:
            r["merged_ids"] = [str(pid)]
        kept.append(r)
    return kept


def _rank_key(rule: dict[str, Any]) -> tuple[int, int, str]:
    """Sort by status (verified first), then matched filter/domain count (desc), then id (asc)."""
    st = str(rule.get("condition_status") or "not_evaluated")
    st_order = {"verified": 0, "partially_verified": 1, "not_evaluated": 2, "unverified_missing_chart_fields": 3}
    return (st_order.get(st, 4), -len(rule.get("matched_filters") or []), str(rule.get("id") or ""))


def match_rules(
    chart_data: dict[str, Any],
    question: str = "",
    is_prashna: bool = False,
    lang: str = "en",
    limit: int = 25,
    corpus: dict[str, Any] | None = None,
    filters: dict[str, Any] | None = None,
    include_context: bool = True,
    limit_direct: int = 10,
    limit_classical: int = 5,
    limit_context: int = 5,
) -> dict[str, Any]:
    """Deterministically match, bucket, and rank classical rules against chart facts and filters/domains."""
    loaded_corpus = corpus if corpus is not None else load_rule_corpus()
    if filters is not None:
        invalid_filters = _validate_filters(filters)
        if invalid_filters:
            return {
                "matched_rules": [],
                "direct": [],
                "chart_context": [],
                "classical_only": [],
                "dropped_counts": {"direct": 0, "chart_context": 0, "classical_only": 0},
                "detected_domains": [],
                "total_matched": 0,
                "status_counts": {},
                "applied_filters": filters,
                "invalid_filters": invalid_filters,
                "lang": lang,
                "is_prashna": is_prashna,
                "sources_loaded": loaded_corpus.get("sources_loaded", []),
            }
        target_domains: list[str] = []
    else:
        invalid_filters = []
        target_domains = detect_domains(question)

    facts = _extract_chart_facts(chart_data)
    definition_effects = loaded_corpus.get("definition_effects", {})

    direct_all: list[dict[str, Any]] = []
    classical_all: list[dict[str, Any]] = []
    context_all: list[dict[str, Any]] = []

    for entry in loaded_corpus.get("rules", []):
        score, reasons, cond_status = _score_and_match_entry(
            entry=entry,
            facts=facts,
            target_domains=target_domains,
            is_prashna=is_prashna,
            include_narrative_or_list=False,
        )
        if cond_status in ("contradicted", "skipped"):
            continue

        rule_id = str(entry.get("id") or "")
        if filters is not None:
            passed_filter, matched_filters = _match_filters_with_reasons(entry, filters, cond_status)
        else:
            entry_d = [str(d).lower() for d in (entry.get("domains") or [])]
            matched_domains = [d for d in target_domains if d in entry_d]
            matched_filters = [f"domain {d}" for d in matched_domains]
            passed_filter = bool(matched_domains) if target_domains else (score > 0)

        paired = _resolve_definition_effect(entry, definition_effects)
        if passed_filter:
            bucket = "direct" if cond_status in ("verified", "partially_verified") else "classical_only"
            formatted = _format_matched_rule(
                entry, lang, max(score, 1), reasons, paired, cond_status, bucket, matched_filters
            )
            if bucket == "direct":
                direct_all.append(formatted)
            else:
                classical_all.append(formatted)
        elif include_context and facts["has_chart"] and cond_status == "verified":
            entry_signs = [s.lower() for s in (entry.get("signs") or []) if isinstance(s, str)]
            is_lagna_ctx = bool(entry_signs and facts["ascendant_sign"] in entry_signs)
            is_eval_ctx = rule_id in RULE_EVALUATORS
            if is_lagna_ctx or is_eval_ctx:
                formatted = _format_matched_rule(
                    entry, lang, max(score, 1), reasons, paired, cond_status, "chart_context", []
                )
                context_all.append(formatted)

    direct_dedup = sorted(_dedupe_definition_effect_pairs(direct_all), key=_rank_key)
    context_dedup = sorted(_dedupe_definition_effect_pairs(context_all), key=_rank_key)
    classical_dedup = sorted(_dedupe_definition_effect_pairs(classical_all), key=_rank_key)

    direct_capped = direct_dedup[: max(0, limit_direct)]
    context_capped = context_dedup[: max(0, limit_context)] if include_context else []
    classical_capped = classical_dedup[: max(0, limit_classical)]

    dropped_counts = {
        "direct": max(0, len(direct_dedup) - len(direct_capped)),
        "chart_context": max(0, len(context_dedup) - len(context_capped)),
        "classical_only": max(0, len(classical_dedup) - len(classical_capped)),
    }

    combined = (direct_capped + context_capped + classical_capped)[: max(0, limit)]
    status_counts: dict[str, int] = {}
    for rule in combined:
        st = str(rule.get("condition_status") or "not_evaluated")
        status_counts[st] = status_counts.get(st, 0) + 1

    return {
        "matched_rules": combined,
        "direct": direct_capped,
        "chart_context": context_capped,
        "classical_only": classical_capped,
        "dropped_counts": dropped_counts,
        "detected_domains": target_domains,
        "total_matched": len(direct_dedup) + len(context_dedup) + len(classical_dedup),
        "status_counts": status_counts,
        "applied_filters": filters,
        "invalid_filters": invalid_filters,
        "lang": lang,
        "is_prashna": is_prashna,
        "sources_loaded": loaded_corpus.get("sources_loaded", []),
    }


GEMINI_RULES_INSTRUCTIONS = (
    "Answer only from rules returned by query_classical_rules. "
    "Cite each claim with its citation. "
    "Make one tool call per sub-question; use one filter key where possible. "
    "condition_status verified: say it is true in this chart. "
    "partially_verified: say which part was not checked (condition_text). "
    "not_evaluated or bucket classical_only: say it is a classical principle, not checked against this chart. "
    "If no rules return, say none was found; never add rules from memory. "
    "If a rule has a note, mention that the text is unclear. "
    "Keep astrological reading separate from advice and never give financial advice."
)


def _format_citation(source: Any) -> str:
    """Format a rule source dict into a concise citation string like 'BPHS Ch. 24 v. 58'."""
    if not isinstance(source, dict):
        return ""
    book = source.get("book") or "BPHS"
    ch = source.get("ch")
    v = source.get("v")
    if ch is not None and v is not None:
        return f"{book} Ch. {ch} v. {v}"
    if ch is not None:
        return f"{book} Ch. {ch}"
    return str(book)


def query_classical_rules(
    filters: dict[str, Any],
    lang: str = "en",
    limit_direct: int = 8,
    limit_classical: int = 4,
    limit_context: int = 4,
    chart_provider: Any = None,
) -> dict[str, Any]:
    """Gemini-facing slim wrapper over match_rules using an app-supplied chart_provider."""
    if chart_provider is None or not callable(chart_provider):
        raise ValueError("chart_provider callable must be supplied by the application")

    chart_data = chart_provider()
    raw = match_rules(
        chart_data=chart_data,
        lang=lang,
        filters=filters,
        limit_direct=limit_direct,
        limit_classical=limit_classical,
        limit_context=limit_context,
    )

    slim_rules: list[dict[str, Any]] = []
    for r in raw["matched_rules"]:
        slim_rules.append({
            "id": r.get("id"),
            "citation": _format_citation(r.get("source")),
            "subject": r.get("subject"),
            "bucket": r.get("bucket"),
            "condition_status": r.get("condition_status"),
            "text": r.get("localized_effect_text"),
            "condition_text": r.get("condition_text"),
            "matched_filters": r.get("matched_filters") or [],
            "note": r.get("note") if r.get("confidence") == "unclear" else None,
            "merged_ids": r.get("merged_ids") or [],
        })

    if raw["invalid_filters"]:
        base_notice = f"invalid filter: {', '.join(raw['invalid_filters'])}"
    elif not slim_rules:
        base_notice = "no matching rules"
    else:
        base_notice = "Only rules with condition_status 'verified' were checked against the chart; others are partially verified or classical principles."
    result: dict[str, Any] = {
        "rules": slim_rules,
        "invalid_filters": raw["invalid_filters"],
        "notice": base_notice,
    }

    dropped_for_size = 0
    while slim_rules and len(json.dumps(result, ensure_ascii=False)) > 8000:
        slim_rules.pop()
        dropped_for_size += 1
        result["notice"] = (
            f"{base_notice} (dropped {dropped_for_size} lowest-ranked rules to fit 8000 char cap)"
        )

    if not slim_rules and dropped_for_size == 0 and not raw["invalid_filters"]:
        result["notice"] = "no matching rules"

    return result
