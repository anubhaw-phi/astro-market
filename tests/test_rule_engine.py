"""Unit tests for the deterministic classical rule engine (src/astro/rule_engine.py)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.astro.rule_engine import detect_domains, load_rule_corpus, match_rules


def test_detect_domains_en_hi_hinglish():
    """Verify domain detection across English, Devanagari Hindi, and Hinglish."""
    assert detect_domains("When will my marriage and career improve?") == ["career", "marriage"]
    assert detect_domains("मेरी शादी और नौकरी कब होगी?") == ["career", "marriage"]
    assert detect_domains("Naukri aur shadi ke baare mein batayein, paisa aur videsh?") == [
        "career",
        "finance",
        "marriage",
        "foreign",
    ]
    assert detect_domains("") == []


def test_ch24_lord_placement_matching_and_rejection():
    """Verify Ch. 24 lord_placement matches active chart placements and rejects non-matching ones."""
    corpus = load_rule_corpus("data")
    # Aries Lagna (1): H1 lord Mars in H1 (1), H2 lord Venus in H4 (4)
    chart_data = {
        "ascendant_rashi": 1,
        "grahas": {
            "mars": {"rashi": 1, "house": 1},
            "venus": {"rashi": 4, "house": 4},
        },
    }
    res = match_rules(chart_data, question="health and marriage", corpus=corpus, limit=200)
    matched_ids = {r["id"] for r in res["matched_rules"]}

    # BPHS_V_024_001 is Lagn lord in H1; BPHS_V_024_002 is Lagn lord in H2 (must NOT match)
    assert "BPHS_V_024_001" in matched_ids
    assert "BPHS_V_024_002" not in matched_ids


def test_ch34_lagna_filtering_and_ch35_definition_to_effect():
    """Verify Ch. 34 Lagna sign filtering and Ch. 35 definition-to-effect resolution."""
    synthetic_corpus = {
        "rules": [
            {
                "id": "SYN_CH34_CANCER",
                "source": {"book": "BPHS", "ch": 34, "v": "10"},
                "chapter_title": "Yoga Karakas",
                "subject": "Cancer Lagna Yogakaraka",
                "statement_type": "rule",
                "condition_text": "Mars is Yogakaraka for Cancer Lagna.",
                "effect_text": "Mars gives high status and property.",
                "effect_text_hi": "मंगल उच्च पद और संपत्ति देता है।",
                "houses": [5, 10],
                "planets": ["mars"],
                "signs": ["cancer"],
                "groups": ["kendra", "kon"],
                "domains": ["career", "property"],
                "sanskrit_terms": ["Yogakaraka"],
                "confidence": "high",
                "note": "Test note Ch. 34",
            },
            {
                "id": "SYN_CH35_DEF",
                "source": {"book": "BPHS", "ch": 35, "v": "2"},
                "chapter_title": "Nabhasa Yogas",
                "subject": "Rajju Yoga",
                "statement_type": "definition",
                "condition_text": "All planets in movable signs.",
                "effect_text": None,
                "effect_text_hi": None,
                "houses": [],
                "planets": [],
                "signs": [],
                "groups": ["movable"],
                "domains": ["travel"],
                "sanskrit_terms": ["Rajju"],
                "confidence": "medium",
                "note": "Definition row",
            },
            {
                "id": "SYN_CH35_EFF",
                "source": {"book": "BPHS", "ch": 35, "v": "3"},
                "chapter_title": "Nabhasa Yogas",
                "subject": "Rajju Yoga",
                "statement_type": "effect",
                "condition_text": None,
                "effect_text": "Fond of travel and handsome.",
                "effect_text_hi": "यात्रा का शौकीन और सुंदर होता है।",
                "houses": [],
                "planets": [],
                "signs": [],
                "groups": [],
                "domains": ["travel"],
                "sanskrit_terms": ["Rajju"],
                "confidence": "high",
                "note": "Effect row",
            },
        ],
        "reference_profiles": {"bhavas": [], "grahas": []},
        "sources_loaded": ["synthetic.json"],
        "definition_effects": {},
    }
    synthetic_corpus["definition_effects"]["rajju yoga"] = synthetic_corpus["rules"][2]

    # Aries Lagna (movable): Cancer rule must NOT match; Rajju definition must pair with Rajju effect
    aries_chart = {"ascendant_rashi": 1, "grahas": {"mars": {"rashi": 1, "house": 1}}}
    res = match_rules(aries_chart, question="travel", corpus=synthetic_corpus, lang="en")
    ids = [r["id"] for r in res["matched_rules"]]
    assert "SYN_CH34_CANCER" not in ids
    assert "SYN_CH35_DEF" in ids

    def_rule = next(r for r in res["matched_rules"] if r["id"] == "SYN_CH35_DEF")
    assert def_rule["paired_effect_id"] == "SYN_CH35_EFF"
    assert def_rule["localized_effect_text"] == "Fond of travel and handsome."


def test_hindi_localization_and_english_fallback_plus_metadata():
    """Verify lang='hi' uses effect_text_hi, falls back to English when None, and preserves confidence/note."""
    corpus = {
        "rules": [
            {
                "id": "R_HI",
                "source": {"book": "BPHS", "ch": 24, "v": "1"},
                "chapter_title": "Test",
                "subject": "Test Hi",
                "statement_type": "effect",
                "condition_text": "H1 in H1",
                "effect_text": "English text.",
                "effect_text_hi": "सरल हिंदी फल।",
                "lord_placement": {"lord_of_house": 1, "placed_in_house": 1},
                "domains": ["health"],
                "confidence": "verified",
                "note": "Keep this note",
            },
            {
                "id": "R_NO_HI",
                "source": {"book": "BPHS", "ch": 24, "v": "2"},
                "chapter_title": "Test",
                "subject": "Test Fallback",
                "statement_type": "effect",
                "condition_text": "H1 in H1",
                "effect_text": "Fallback English only.",
                "effect_text_hi": None,
                "lord_placement": {"lord_of_house": 1, "placed_in_house": 1},
                "domains": ["health"],
                "confidence": "provisional",
                "note": "Fallback note",
            },
        ],
        "reference_profiles": {"bhavas": [], "grahas": []},
        "sources_loaded": ["test.json"],
        "definition_effects": {},
    }
    chart = {"ascendant_rashi": 1, "grahas": {"mars": {"rashi": 1, "house": 1}}}

    res_hi = match_rules(chart, question="health", lang="hi", corpus=corpus)
    by_id = {r["id"]: r for r in res_hi["matched_rules"]}

    assert by_id["R_HI"]["localized_effect_text"] == "सरल हिंदी फल।"
    assert by_id["R_HI"]["confidence"] == "verified"
    assert by_id["R_HI"]["note"] == "Keep this note"

    assert by_id["R_NO_HI"]["localized_effect_text"] == "Fallback English only."
    assert by_id["R_NO_HI"]["confidence"] == "provisional"
    assert by_id["R_NO_HI"]["note"] == "Fallback note"


def test_missing_optional_rule_folders_handled_gracefully(tmp_path: Path):
    """Verify load_rule_corpus succeeds when phaladeepika/, nadi/, prashna/ are absent."""
    bphs_dir = tmp_path / "bphs"
    bphs_dir.mkdir()
    sample = {
        "meta": {"book": "BPHS"},
        "entries": [
            {
                "id": "T1",
                "statement_type": "effect",
                "effect_text": "Test rule.",
                "effect_text_hi": None,
                "houses": [1],
                "domains": ["health"],
            }
        ],
    }
    (bphs_dir / "bphs_verses_test.json").write_text(json.dumps(sample), encoding="utf-8")

    corpus = load_rule_corpus(tmp_path)
    assert len(corpus["rules"]) == 1
    assert corpus["sources_loaded"] == ["bphs/bphs_verses_test.json"]


def test_post_rules_match_api_full_and_empty_chart_en_hi():
    """Verify POST /api/v1/rules/match and /api/rules/match with full and empty chart_data in en/hi."""
    from fastapi.testclient import TestClient

    from src.api.main import app

    client = TestClient(app)
    full_chart = {
        "ascendant_rashi": 1,
        "grahas": {
            "mars": {"rashi": 1, "house": 1},
            "venus": {"rashi": 4, "house": 4},
        },
    }

    r_en = client.post(
        "/api/v1/rules/match",
        json={"chart_data": full_chart, "question": "career and marriage", "lang": "en", "limit": 10},
    )
    assert r_en.status_code == 200
    body_en = r_en.json()
    assert body_en["lang"] == "en"
    assert body_en["detected_domains"] == ["career", "marriage"]
    assert len(body_en["matched_rules"]) > 0
    assert len(body_en["matched_rules"]) <= 10

    r_hi = client.post(
        "/api/rules/match",
        json={"chart_data": {}, "question": "मेरी शादी और नौकरी", "lang": "hi", "limit": 5},
    )
    assert r_hi.status_code == 200
    body_hi = r_hi.json()
    assert body_hi["lang"] == "hi"
    assert body_hi["detected_domains"] == ["career", "marriage"]
    assert len(body_hi["matched_rules"]) > 0
    assert any(
        ord(c) >= 0x0900
        for c in (body_hi["matched_rules"][0].get("localized_effect_text") or "")
    )

    r_422 = client.post("/api/v1/rules/match", json={"lang": "fr"})
    assert r_422.status_code == 422


def test_parashari_drishti_and_yuti_primitives():
    """Verify Parashari special aspects (Mars/Jupiter/Saturn) and yuti conjunctions + rejection."""
    from src.astro.rule_engine import _has_graha_drishti, _has_yuti

    chart = {
        "ascendant_rashi": 1,
        "grahas": {
            "mars": {"rashi": 1, "house": 1},
            "jupiter": {"rashi": 1, "house": 1},
            "saturn": {"rashi": 4, "house": 4},
        },
    }
    assert _has_yuti(chart, "mars", "jupiter") is True
    assert _has_yuti(chart, "mars", "saturn") is False

    # Mars in H1 aspects H4, H7, H8
    assert _has_graha_drishti(chart, "mars", "saturn") is True  # H4
    assert _has_graha_drishti(chart, "mars", 8) is True
    assert _has_graha_drishti(chart, "mars", 5) is False

    # Jupiter in H1 aspects H5, H7, H9
    assert _has_graha_drishti(chart, "jupiter", 5) is True
    assert _has_graha_drishti(chart, "jupiter", 9) is True
    assert _has_graha_drishti(chart, "jupiter", 4) is False

    # Saturn in H4 aspects 3rd (H6), 7th (H10), 10th (H1)
    assert _has_graha_drishti(chart, "saturn", "lagna") is True
    assert _has_graha_drishti(chart, "saturn", 6) is True
    assert _has_graha_drishti(chart, "saturn", 10) is True


def test_anchor_relative_yogas_sunapha_vesi_and_rejection():
    """Verify Sunapha (2nd from Moon) and Vesi (2nd from Sun) match when present and reject when absent."""
    corpus = {
        "rules": [
            {
                "id": "SYN_SUNAPHA",
                "source": {"book": "BPHS", "ch": 37, "v": "1"},
                "chapter_title": "Chandr Yogas",
                "subject": "Sunapha Yoga",
                "statement_type": "effect",
                "condition_text": "A Grah other than Sūrya is in the 2nd from Candr.",
                "effect_text": "Self-earned wealth and intelligence.",
                "effect_text_hi": "स्वयं के प्रयास से धन और बुद्धि मिलती है।",
                "houses": [],
                "planets": ["moon"],
                "signs": [],
                "groups": [],
                "domains": ["finance"],
                "confidence": "high",
                "note": "Sunapha",
            },
            {
                "id": "SYN_VESI",
                "source": {"book": "BPHS", "ch": 38, "v": "1"},
                "chapter_title": "Sūrya Yogas",
                "subject": "Vesi Yoga",
                "statement_type": "effect",
                "condition_text": "A Grah other than Candr is in the 2nd from Sūrya.",
                "effect_text": "Truthful and balanced.",
                "effect_text_hi": "सत्यवादी और संतुलित स्वभाव।",
                "houses": [],
                "planets": ["sun"],
                "signs": [],
                "groups": [],
                "domains": ["career"],
                "confidence": "high",
                "note": "Vesi",
            },
        ],
        "reference_profiles": {"bhavas": [], "grahas": []},
        "sources_loaded": ["synthetic.json"],
        "definition_effects": {},
    }

    # Moon in H4, Jupiter in H5 (2nd from Moon) -> Sunapha matches; Sun in H1, nothing in H2 -> Vesi rejected
    chart = {
        "ascendant_rashi": 1,
        "grahas": {
            "sun": {"rashi": 1, "house": 1},
            "moon": {"rashi": 4, "house": 4},
            "jupiter": {"rashi": 5, "house": 5},
        },
    }
    res = match_rules(chart, question="finance and career", corpus=corpus)
    ids = {r["id"] for r in res["matched_rules"]}
    assert "SYN_SUNAPHA" in ids
    assert "SYN_VESI" not in ids


def test_dignity_and_missing_optional_fields_not_hallucinated():
    """Verify dignity matching and unverified_missing_chart_fields when Navamsha/AtmaKaraka absent."""
    from src.astro.rule_engine import _planet_dignity_matches

    chart = {
        "ascendant_rashi": 5,
        "grahas": {
            "sun": {"rashi": 5, "house": 1, "combust": False},
            "jupiter": {"rashi": 4, "house": 12},
        },
    }
    assert _planet_dignity_matches(chart, "sun", {"own"}) is True
    assert _planet_dignity_matches(chart, "jupiter", {"exalted"}) is True
    assert _planet_dignity_matches(chart, "jupiter", {"debilitated"}) is False

    corpus = {
        "rules": [
            {
                "id": "SYN_NAV_ONLY",
                "source": {"book": "BPHS", "ch": 39, "v": "6"},
                "chapter_title": "Karaka",
                "subject": "Navamsha rule",
                "statement_type": "rule",
                "condition_text": "Atma Karak is in own Navāńś.",
                "effect_text": "High status.",
                "effect_text_hi": None,
                "houses": [1],
                "planets": ["sun"],
                "signs": [],
                "groups": [],
                "domains": ["career"],
                "confidence": "medium",
                "note": "Needs Navamsha",
            }
        ],
        "reference_profiles": {"bhavas": [], "grahas": []},
        "sources_loaded": ["synthetic.json"],
        "definition_effects": {},
    }
    res = match_rules(chart, question="career", corpus=corpus)
    assert res["matched_rules"][0]["condition_status"] == "unverified_missing_chart_fields"


def test_contradicted_multi_clause_yogas_rejected_and_domain_ranking():
    """Verify contradicted Kusum/Kalanidhi yogas are rejected and domain rules outrank generic rules."""
    corpus = {
        "rules": [
            {
                "id": "BPHS_V_036_029",
                "source": {"book": "BPHS", "ch": 36, "v": "29"},
                "chapter_title": "Yogas",
                "subject": "Kusum Yog",
                "statement_type": "rule",
                "condition_text": "Fixed Lagn with Sukr in Kendr.",
                "effect_text": "Kusum Yog.",
                "effect_text_hi": None,
                "houses": [1],
                "planets": ["venus"],
                "signs": [],
                "groups": ["fixed", "kendra"],
                "domains": ["career"],
                "confidence": "high",
                "note": "Kusum",
            },
            {
                "id": "BPHS_V_036_031",
                "source": {"book": "BPHS", "ch": 36, "v": "31"},
                "chapter_title": "Yogas",
                "subject": "Kalanidhi Yog",
                "statement_type": "rule",
                "condition_text": "Guru is in Dhan or Putr Bhava aspected by Budh and Sukr.",
                "effect_text": "Kalanidhi Yog.",
                "effect_text_hi": None,
                "houses": [2, 5],
                "planets": ["jupiter", "mercury", "venus"],
                "signs": [],
                "groups": [],
                "domains": ["career"],
                "confidence": "high",
                "note": "Kalanidhi",
            },
            {
                "id": "GENERIC_NO_DOMAIN",
                "source": {"book": "BPHS", "ch": 34, "v": "1"},
                "chapter_title": "General",
                "subject": "Generic",
                "statement_type": "rule",
                "condition_text": "Planet in Kendra.",
                "effect_text": "Generic Kendra.",
                "effect_text_hi": None,
                "houses": [1],
                "planets": ["venus"],
                "signs": [],
                "groups": ["kendra"],
                "domains": [],
                "confidence": "medium",
                "note": "Generic",
            },
            {
                "id": "DOMAIN_MATCHED",
                "source": {"book": "BPHS", "ch": 24, "v": "1"},
                "chapter_title": "Career",
                "subject": "Career rule",
                "statement_type": "effect",
                "condition_text": "H1 lord in H1.",
                "effect_text": "Strong career.",
                "effect_text_hi": None,
                "houses": [1],
                "planets": [],
                "signs": [],
                "groups": [],
                "lord_placement": {"lord_of_house": 1, "placed_in_house": 1},
                "domains": ["career"],
                "confidence": "high",
                "note": "Career",
            },
        ],
        "reference_profiles": {"bhavas": [], "grahas": []},
        "sources_loaded": ["synthetic.json"],
        "definition_effects": {},
    }

    # Cancer Lagna (4, movable -> contradicts Kusum Fixed Lagna), Jupiter in H1 (contradicts Kalanidhi H2/H5)
    cancer_chart = {
        "ascendant_rashi": 4,
        "grahas": {
            "moon": {"rashi": 4, "house": 1},
            "venus": {"rashi": 4, "house": 1},
            "jupiter": {"rashi": 4, "house": 1},
            "mercury": {"rashi": 10, "house": 7},
        },
    }
    res = match_rules(cancer_chart, question="career", corpus=corpus)
    ids = [r["id"] for r in res["matched_rules"]]
    assert "BPHS_V_036_029" not in ids
    assert "BPHS_V_036_031" not in ids
    assert ids[0] == "DOMAIN_MATCHED"
