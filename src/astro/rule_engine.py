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
    asc_rashi = int(state.get("ascendant_rashi") or 1)
    asc_rashi = ((asc_rashi - 1) % 12) + 1
    asc_sign = SIGN_NAMES[asc_rashi - 1]

    house_rashis: dict[int, int] = {
        h: ((asc_rashi - 1 + (h - 1)) % 12) + 1 for h in range(1, 13)
    }
    house_lords: dict[int, str] = {h: SIGN_LORDS[r] for h, r in house_rashis.items()}

    grahas_raw = state.get("grahas", {}) if isinstance(state, dict) else {}
    graha_houses: dict[str, int] = {}
    graha_rashis: dict[str, int] = {}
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
        "ascendant_rashi": asc_rashi,
        "ascendant_sign": asc_sign,
        "house_lords": house_lords,
        "graha_houses": graha_houses,
        "graha_rashis": graha_rashis,
        "lord_placements": lord_placements,
        "occupied_houses": occupied_houses,
        "active_groups": active_groups,
    }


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
) -> tuple[int, list[str]]:
    """Deterministically score a single rule entry against chart facts and domains."""
    stmt_type = entry.get("statement_type")
    if not include_narrative_or_list and stmt_type in ("narrative", "list"):
        return 0, []

    score = 0
    reasons: list[str] = []

    lord_pl = entry.get("lord_placement")
    if isinstance(lord_pl, dict) and "lord_of_house" in lord_pl and "placed_in_house" in lord_pl:
        pair = (int(lord_pl["lord_of_house"]), int(lord_pl["placed_in_house"]))
        if pair not in facts["lord_placements"]:
            return 0, []
        score += 10
        reasons.append(f"lord_placement: H{pair[0]} lord in H{pair[1]}")

    entry_signs = [s.lower() for s in (entry.get("signs") or []) if isinstance(s, str)]
    if entry_signs:
        if facts["ascendant_sign"] not in entry_signs:
            return 0, []
        score += 6
        reasons.append(f"lagna_sign: {facts['ascendant_sign']}")

    entry_planets = [p.lower() for p in (entry.get("planets") or []) if isinstance(p, str)]
    if entry_planets:
        matched_planets = [p for p in entry_planets if p in facts["graha_houses"]]
        if not matched_planets:
            return 0, []
        score += 3 * len(matched_planets)
        reasons.append(f"planets: {', '.join(matched_planets)}")

    entry_houses = [int(h) for h in (entry.get("houses") or []) if h is not None]
    if entry_houses and not lord_pl:
        matched_houses = [h for h in entry_houses if h in facts["occupied_houses"]]
        if matched_houses:
            score += 3 * len(matched_houses)
            reasons.append(f"houses: {', '.join(f'H{h}' for h in matched_houses)}")

    entry_groups = [g.lower() for g in (entry.get("groups") or []) if isinstance(g, str)]
    if entry_groups:
        matched_groups = [g for g in entry_groups if g in facts["active_groups"]]
        if matched_groups:
            score += 2 * len(matched_groups)
            reasons.append(f"groups: {', '.join(matched_groups)}")

    entry_domains = [d.lower() for d in (entry.get("domains") or []) if isinstance(d, str)]
    if target_domains and entry_domains:
        matched_domains = [d for d in target_domains if d in entry_domains]
        if matched_domains:
            score += 5 * len(matched_domains)
            reasons.append(f"domains: {', '.join(matched_domains)}")

    if score > 0 and is_prashna:
        book_name = str((entry.get("source") or {}).get("book", "")).lower()
        if "prashna" in book_name:
            score += 4
            reasons.append("prashna_source")

    return score, reasons


def _format_matched_rule(
    entry: dict[str, Any],
    lang: str,
    score: int,
    reasons: list[str],
    paired_effect: dict[str, Any] | None,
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
        score, reasons = _score_and_match_entry(
            entry=entry,
            facts=facts,
            target_domains=target_domains,
            is_prashna=is_prashna,
            include_narrative_or_list=False,
        )
        if score > 0:
            paired = _resolve_definition_effect(entry, definition_effects)
            formatted = _format_matched_rule(entry, lang, score, reasons, paired)
            scored_matches.append((score, formatted))

    if not scored_matches:
        for entry in loaded_corpus.get("rules", []):
            score, reasons = _score_and_match_entry(
                entry=entry,
                facts=facts,
                target_domains=target_domains,
                is_prashna=is_prashna,
                include_narrative_or_list=True,
            )
            if score > 0:
                paired = _resolve_definition_effect(entry, definition_effects)
                formatted = _format_matched_rule(entry, lang, score, reasons, paired)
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
