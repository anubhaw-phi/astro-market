"""Deterministic Classical Rule Engine for Jyotisha JSON Knowledge Bases.

Matches chart snapshots and user questions (English, Devanagari Hindi, Hinglish)
against structured verse-level JSON rule corpora in ``data/bphs/`` and optional
``data/phaladeepika/``, ``data/nadi/``, and ``data/prashna/`` directories.
"""

from __future__ import annotations

import json
import re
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
        "property", "house", "land", "real estate", "vehicle", "car", "flat", "plot",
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


def _evaluate_classical_conditions(
    entry: dict[str, Any],
    facts: dict[str, Any],
) -> tuple[bool, int, list[str], str]:
    """Evaluate Ch. 34-42 astrological condition primitives without guessing."""
    cond_raw = entry.get("condition_text") or ""
    if not cond_raw:
        return True, 0, [], "verified"

    cond = cond_raw.lower()
    matched_on: list[str] = []
    bonus = 0

    # 1. Check for optional chart fields not present in chart_data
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

    # 2. Anchor-relative yogas from Moon (Sunapha / Anapha / Durudhara) & Sun (Vesi / Vosi / Ubhayachari)
    moon_h = facts["graha_houses"].get("moon")
    sun_h = facts["graha_houses"].get("sun")
    if "from candr" in cond or "from moon" in cond:
        if moon_h is None:
            return False, 0, [], "contradicted"
        non_sun_planets = [
            p for p in facts["graha_houses"] if p not in ("sun", "moon", "rahu", "ketu")
        ]
        h2 = _relative_house(moon_h, 2)
        h12 = _relative_house(moon_h, 12)
        in_2nd = any(facts["graha_houses"][p] == h2 for p in non_sun_planets)
        in_12th = any(facts["graha_houses"][p] == h12 for p in non_sun_planets)
        if "2nd and the 12th from candr" in cond:
            if not (in_2nd and in_12th):
                return False, 0, [], "contradicted"
            bonus += 8
            matched_on.append("anchor:2nd_and_12th_from_moon")
        elif "2nd from candr" in cond:
            if not in_2nd:
                return False, 0, [], "contradicted"
            bonus += 6
            matched_on.append("anchor:2nd_from_moon")
        elif "12th from candr" in cond:
            if not in_12th:
                return False, 0, [], "contradicted"
            bonus += 6
            matched_on.append("anchor:12th_from_moon")

    if "from sūrya" in cond or "from sun" in cond:
        if sun_h is None:
            return False, 0, [], "contradicted"
        non_moon_planets = [
            p for p in facts["graha_houses"] if p not in ("sun", "moon", "rahu", "ketu")
        ]
        h2 = _relative_house(sun_h, 2)
        h12 = _relative_house(sun_h, 12)
        in_2nd = any(facts["graha_houses"][p] == h2 for p in non_moon_planets)
        in_12th = any(facts["graha_houses"][p] == h12 for p in non_moon_planets)
        if "2nd and the 12th from sūrya" in cond or "2nd and the 12th from sun" in cond:
            if not (in_2nd and in_12th):
                return False, 0, [], "contradicted"
            bonus += 8
            matched_on.append("anchor:2nd_and_12th_from_sun")
        elif "2nd from sūrya" in cond or "2nd from sun" in cond:
            if not in_2nd:
                return False, 0, [], "contradicted"
            bonus += 6
            matched_on.append("anchor:2nd_from_sun")
        elif "12th from sūrya" in cond or "12th from sun" in cond:
            if not in_12th:
                return False, 0, [], "contradicted"
            bonus += 6
            matched_on.append("anchor:12th_from_sun")

    # 3. Explicit Yuti (conjunction) between 2+ planets listed on the entry
    entry_planets = [p.lower() for p in (entry.get("planets") or []) if isinstance(p, str)]
    if "yuti" in cond and len(entry_planets) >= 2 and "or" not in cond:
        pa, pb = entry_planets[0], entry_planets[1]
        if pa in facts["graha_houses"] and pb in facts["graha_houses"]:
            if not _has_yuti(facts, pa, pb):
                return False, 0, [], "contradicted"
            bonus += 6
            matched_on.append(f"yuti:{pa}+{pb}")

    # 4. Dignity / Sign-in-Lagna checks
    if "sūrya is in simh identical with lagn" in cond:
        if facts["ascendant_rashi"] != 5 or facts["graha_rashis"].get("sun") != 5:
            return False, 0, [], "contradicted"
        bonus += 8
        matched_on.append("dignity:sun_own_leo_lagna")

    # 5. Multi-clause Ch. 34-42 yogas & wealth/penury rules
    rule_id = str(entry.get("id") or "")
    if rule_id == "BPHS_V_036_029" or "fixed lagn" in cond:
        if facts["ascendant_rashi"] not in FIXED_SIGNS:
            return False, 0, [], "contradicted"
        bonus += 8
        matched_on.append("yoga:kusum_fixed_lagna")

    if rule_id == "BPHS_V_036_031" or "guru is in dhan or putr" in cond:
        jup_h = facts["graha_houses"].get("jupiter")
        if jup_h not in (2, 5):
            return False, 0, [], "contradicted"
        merc_ok = _has_graha_drishti(facts, "mercury", "jupiter") or _has_yuti(facts, "mercury", "jupiter")
        ven_ok = _has_graha_drishti(facts, "venus", "jupiter") or _has_yuti(facts, "venus", "jupiter")
        if not (merc_ok and ven_ok):
            return False, 0, [], "contradicted"
        bonus += 10
        matched_on.append("yoga:kalanidhi")

    if rule_id == "BPHS_V_041_003":
        merc_ok = facts["graha_houses"].get("mercury") == 5 and _planet_dignity_matches(facts, "mercury", {"own"})
        eleventh_ok = any(facts["graha_houses"].get(p) == 11 for p in ("moon", "mars", "jupiter"))
        if not (merc_ok and eleventh_ok):
            return False, 0, [], "contradicted"
        bonus += 10
        matched_on.append("yoga:budh_h5_own_h11")

    if rule_id == "BPHS_V_041_010":
        moon_ok = facts["ascendant_rashi"] == 4 and facts["graha_houses"].get("moon") == 1
        benefic_ok = (
            _has_yuti(facts, "moon", "mercury")
            or _has_yuti(facts, "moon", "jupiter")
            or _has_graha_drishti(facts, "mercury", "moon")
            or _has_graha_drishti(facts, "jupiter", "moon")
        )
        if not (moon_ok and benefic_ok):
            return False, 0, [], "contradicted"
        bonus += 10
        matched_on.append("yoga:cancer_moon_benefic")

    if rule_id == "BPHS_V_042_016_04":
        if facts["graha_houses"].get("sun") != 2 or _has_graha_drishti(facts, "saturn", 2):
            return False, 0, [], "contradicted"
        bonus += 8
        matched_on.append("yoga:sun_h2_no_saturn_drishti")

    return True, bonus, matched_on, "verified"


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
    cond_status = "verified"

    entry_domains = [d.lower() for d in (entry.get("domains") or []) if isinstance(d, str)]
    if target_domains and entry_domains:
        matched_domains = [d for d in target_domains if d in entry_domains]
        if matched_domains:
            score += 12 * len(matched_domains)
            reasons.append(f"domains: {', '.join(matched_domains)}")

    if not facts["has_chart"]:
        if score > 0:
            if entry.get("condition_text") or entry.get("lord_placement"):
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

    entry_signs = [s.lower() for s in (entry.get("signs") or []) if isinstance(s, str)]
    if entry_signs:
        if facts["ascendant_sign"] not in entry_signs:
            return 0, [], "contradicted"
        score += 6
        reasons.append(f"lagna_sign: {facts['ascendant_sign']}")

    entry_houses = [int(h) for h in (entry.get("houses") or []) if h is not None]
    if entry_houses and not lord_pl:
        matched_houses = [h for h in entry_houses if h in facts["occupied_houses"]]
        if matched_houses:
            score += 2 * len(matched_houses)
            reasons.append(f"houses: {', '.join(f'H{h}' for h in matched_houses)}")

    entry_groups = [g.lower() for g in (entry.get("groups") or []) if isinstance(g, str)]
    if entry_groups:
        matched_groups = [g for g in entry_groups if g in facts["active_groups"]]
        if matched_groups:
            score += 2 * len(matched_groups)
            reasons.append(f"groups: {', '.join(matched_groups)}")

    if score > 0 and is_prashna:
        book_name = str((entry.get("source") or {}).get("book", "")).lower()
        if "prashna" in book_name:
            score += 4
            reasons.append("prashna_source")

    if score > 0:
        cond_ok, cond_bonus, cond_reasons, cond_status = _evaluate_classical_conditions(entry, facts)
        if not cond_ok:
            return 0, [], "contradicted"
        score += cond_bonus
        reasons.extend(cond_reasons)

    return score, reasons, cond_status


def _format_matched_rule(
    entry: dict[str, Any],
    lang: str,
    score: int,
    reasons: list[str],
    paired_effect: dict[str, Any] | None,
    cond_status: str = "verified",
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
        "match_reasons": reasons,
        "matched_on": reasons,
        "condition_status": cond_status,
        "score": score,
    }


def match_rules(
    chart_data: dict[str, Any],
    question: str = "",
    is_prashna: bool = False,
    lang: str = "en",
    limit: int = 25,
    corpus: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Deterministically match chart facts and question domains against the rule corpus.

    Args:
        chart_data: Chart dictionary (either ``{"state": {...}}`` or direct state dict).
        question: Optional user question in English, Devanagari Hindi, or Hinglish.
        is_prashna: Whether the query is a Prashna (horary) chart query.
        lang: Output language (``"en"`` or ``"hi"``).
        limit: Maximum number of matched rules to return.
        corpus: Optional preloaded corpus from ``load_rule_corpus``.

    Returns:
        Dictionary containing ``matched_rules``, ``detected_domains``, ``total_matched``,
        ``lang``, ``is_prashna``, and ``sources_loaded``.
    """
    loaded_corpus = corpus if corpus is not None else load_rule_corpus()
    facts = _extract_chart_facts(chart_data)
    target_domains = detect_domains(question)
    definition_effects = loaded_corpus.get("definition_effects", {})

    scored_matches: list[tuple[int, dict[str, Any]]] = []
    for entry in loaded_corpus.get("rules", []):
        score, reasons, cond_status = _score_and_match_entry(
            entry=entry,
            facts=facts,
            target_domains=target_domains,
            is_prashna=is_prashna,
            include_narrative_or_list=False,
        )
        if score > 0:
            paired = _resolve_definition_effect(entry, definition_effects)
            formatted = _format_matched_rule(entry, lang, score, reasons, paired, cond_status)
            scored_matches.append((score, formatted))

    if not scored_matches:
        for entry in loaded_corpus.get("rules", []):
            score, reasons, cond_status = _score_and_match_entry(
                entry=entry,
                facts=facts,
                target_domains=target_domains,
                is_prashna=is_prashna,
                include_narrative_or_list=True,
            )
            if score > 0:
                paired = _resolve_definition_effect(entry, definition_effects)
                formatted = _format_matched_rule(entry, lang, score, reasons, paired, cond_status)
                scored_matches.append((score, formatted))

    scored_matches.sort(key=lambda item: (-item[0], str(item[1].get("id") or "")))
    top_rules = [item[1] for item in scored_matches[: max(0, limit)]]

    return {
        "matched_rules": top_rules,
        "detected_domains": target_domains,
        "total_matched": len(scored_matches),
        "lang": lang,
        "is_prashna": is_prashna,
        "sources_loaded": loaded_corpus.get("sources_loaded", []),
    }
