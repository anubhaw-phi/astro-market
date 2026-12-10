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
                "id": "BPHS_V_037_007_01",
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
                "id": "BPHS_V_038_001_01",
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
    assert "BPHS_V_037_007_01" in ids
    assert "BPHS_V_038_001_01" not in ids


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


def test_taurus_kusum_and_moon_12th_not_verified():
    """Taurus-Lagna must not return BPHS_V_036_029 as verified; 12th-from-Moon must not return BPHS_V_037_007_03 as verified."""
    corpus = load_rule_corpus("data")
    taurus_chart = {"ascendant_rashi": 2, "grahas": {"venus": {"rashi": 2, "house": 1}}}
    res_taurus = match_rules(taurus_chart, question="career", corpus=corpus, limit=200)
    for r in res_taurus["matched_rules"]:
        if r["id"] == "BPHS_V_036_029":
            assert r["condition_status"] != "verified"

    moon_12th_chart = {
        "ascendant_rashi": 1,
        "grahas": {"moon": {"rashi": 4, "house": 4}, "jupiter": {"rashi": 3, "house": 3}},
    }
    res_moon = match_rules(moon_12th_chart, question="property", corpus=corpus, limit=200)
    for r in res_moon["matched_rules"]:
        if r["id"] == "BPHS_V_037_007_03":
            assert r["condition_status"] != "verified"


def test_all_four_condition_statuses_with_real_ids_and_status_counts():
    """Verify real IDs produce verified, partially_verified, not_evaluated, and unverified_missing_chart_fields."""
    corpus = load_rule_corpus("data")

    # 1. verified (Ch. 24 standard lord_placement)
    chart_v = {"ascendant_rashi": 1, "grahas": {"mars": {"rashi": 1, "house": 1}}}
    res_v = match_rules(chart_v, question="health", corpus=corpus, limit=50)
    r_v = next(r for r in res_v["matched_rules"] if r["id"] == "BPHS_V_024_001")
    assert r_v["condition_status"] == "verified"
    assert res_v["status_counts"].get("verified", 0) >= 1

    # 2. partially_verified (BPHS_V_036_029 Kusum with Moon+Mercury only)
    chart_pv = {
        "ascendant_rashi": 2,
        "grahas": {
            "venus": {"rashi": 2, "house": 1},
            "moon": {"rashi": 6, "house": 5},
            "mercury": {"rashi": 6, "house": 5},
            "saturn": {"rashi": 11, "house": 10},
        },
    }
    res_pv = match_rules(chart_pv, question="finance", corpus=corpus, limit=200)
    r_pv = next(r for r in res_pv["matched_rules"] if r["id"] == "BPHS_V_036_029")
    assert r_pv["condition_status"] == "partially_verified"

    # 3. not_evaluated (domain-only match on empty chart)
    res_ne = match_rules({}, question="wealth", corpus=corpus, limit=50)
    r_ne = next(r for r in res_ne["matched_rules"] if r["id"] == "BPHS_V_024_002")
    assert r_ne["condition_status"] == "not_evaluated"

    # 4. unverified_missing_chart_fields (Navamsha/AtmaKaraka rule without those fields)
    chart_um = {"ascendant_rashi": 1, "grahas": {"sun": {"rashi": 1, "house": 1}}}
    res_um = match_rules(chart_um, question="career", corpus=corpus, limit=200, limit_classical=50)
    r_um = next(r for r in res_um["matched_rules"] if r["id"] == "BPHS_V_040_003")
    assert r_um["condition_status"] == "unverified_missing_chart_fields"


def test_groups_and_houses_do_not_add_score():
    """Verify groups and houses no longer add score or appear in match_reasons."""
    corpus = {
        "rules": [
            {
                "id": "ONLY_GROUPS_HOUSES",
                "source": {"book": "BPHS", "ch": 34, "v": "1"},
                "chapter_title": "Test",
                "subject": "Test",
                "statement_type": "rule",
                "condition_text": "In Kendra.",
                "effect_text": "Test.",
                "effect_text_hi": None,
                "houses": [1],
                "planets": [],
                "signs": [],
                "groups": ["kendra"],
                "domains": [],
                "confidence": "high",
                "note": "Test",
            }
        ],
        "reference_profiles": {"bhavas": [], "grahas": []},
        "sources_loaded": ["synthetic.json"],
        "definition_effects": {},
    }
    chart = {"ascendant_rashi": 1, "grahas": {"mars": {"rashi": 1, "house": 1}}}
    res = match_rules(chart, question="", corpus=corpus)
    assert res["matched_rules"] == []


def test_all_registry_evaluators_positive_and_negative():
    """Verify every registry evaluator: all clauses true -> verified; one clause false -> rejected; Kema Drum -> not_evaluated."""
    corpus = load_rule_corpus("data")

    def _status(chart: dict, q: str, rid: str) -> str | None:
        res = match_rules(chart, question=q, corpus=corpus, limit=250, limit_context=50, limit_classical=200)
        for r in res["matched_rules"]:
            if r["id"] == rid:
                return r["condition_status"]
        return None

    # Moon anchors: Sunaph (007_01), Anaph (007_02), Duradhar (007_03)
    assert _status({"ascendant_rashi": 1, "grahas": {"moon": {"rashi": 4, "house": 4}, "jupiter": {"rashi": 5, "house": 5}}}, "finance", "BPHS_V_037_007_01") == "verified"
    assert _status({"ascendant_rashi": 1, "grahas": {"moon": {"rashi": 4, "house": 4}, "jupiter": {"rashi": 3, "house": 3}}}, "finance", "BPHS_V_037_007_01") is None
    assert _status({"ascendant_rashi": 1, "grahas": {"moon": {"rashi": 4, "house": 4}, "jupiter": {"rashi": 3, "house": 3}}}, "health", "BPHS_V_037_007_02") == "verified"
    assert _status({"ascendant_rashi": 1, "grahas": {"moon": {"rashi": 4, "house": 4}, "jupiter": {"rashi": 5, "house": 5}}}, "health", "BPHS_V_037_007_02") is None
    assert _status({"ascendant_rashi": 1, "grahas": {"moon": {"rashi": 4, "house": 4}, "jupiter": {"rashi": 5, "house": 5}, "venus": {"rashi": 3, "house": 3}}}, "finance", "BPHS_V_037_007_03") == "verified"
    assert _status({"ascendant_rashi": 1, "grahas": {"moon": {"rashi": 4, "house": 4}, "jupiter": {"rashi": 3, "house": 3}}}, "finance", "BPHS_V_037_007_03") is None

    # Sun anchors: Vesi (001_01), Vosi (001_02), Ubhayachari (001_03)
    assert _status({"ascendant_rashi": 1, "grahas": {"sun": {"rashi": 1, "house": 1}, "jupiter": {"rashi": 2, "house": 2}}}, "career", "BPHS_V_038_001_01") == "verified"
    assert _status({"ascendant_rashi": 1, "grahas": {"sun": {"rashi": 1, "house": 1}, "jupiter": {"rashi": 12, "house": 12}}}, "career", "BPHS_V_038_001_01") is None
    assert _status({"ascendant_rashi": 1, "grahas": {"sun": {"rashi": 1, "house": 1}, "jupiter": {"rashi": 12, "house": 12}}}, "career", "BPHS_V_038_001_02") == "verified"
    assert _status({"ascendant_rashi": 1, "grahas": {"sun": {"rashi": 1, "house": 1}, "jupiter": {"rashi": 2, "house": 2}}}, "career", "BPHS_V_038_001_02") is None
    assert _status({"ascendant_rashi": 1, "grahas": {"sun": {"rashi": 1, "house": 1}, "jupiter": {"rashi": 2, "house": 2}, "venus": {"rashi": 12, "house": 12}}}, "career", "BPHS_V_038_001_03") == "verified"
    assert _status({"ascendant_rashi": 1, "grahas": {"sun": {"rashi": 1, "house": 1}, "jupiter": {"rashi": 2, "house": 2}}}, "career", "BPHS_V_038_001_03") is None

    # Kusum (036_029)
    assert _status({"ascendant_rashi": 2, "grahas": {"venus": {"rashi": 2, "house": 1}, "moon": {"rashi": 6, "house": 5}, "jupiter": {"rashi": 6, "house": 5}, "saturn": {"rashi": 11, "house": 10}}}, "finance", "BPHS_V_036_029") == "verified"
    assert _status({"ascendant_rashi": 2, "grahas": {"venus": {"rashi": 2, "house": 1}, "moon": {"rashi": 6, "house": 5}, "jupiter": {"rashi": 6, "house": 5}, "saturn": {"rashi": 10, "house": 9}}}, "finance", "BPHS_V_036_029") is None

    # Kalanidhi (036_031): Drishti only, yuti excluded
    assert _status({"ascendant_rashi": 1, "grahas": {"jupiter": {"rashi": 2, "house": 2}, "mercury": {"rashi": 8, "house": 8}, "venus": {"rashi": 8, "house": 8}}}, "career", "BPHS_V_036_031") == "verified"
    assert _status({"ascendant_rashi": 1, "grahas": {"jupiter": {"rashi": 2, "house": 2}, "mercury": {"rashi": 2, "house": 2}, "venus": {"rashi": 8, "house": 8}}}, "career", "BPHS_V_036_031") is None

    # 041_003: Aquarius Lagna (11) -> H5 Gemini owned by Mercury, Mercury in H5, Moon+Mars+Jupiter in H11
    assert _status({"ascendant_rashi": 11, "grahas": {"mercury": {"rashi": 3, "house": 5}, "moon": {"rashi": 9, "house": 11}, "mars": {"rashi": 9, "house": 11}, "jupiter": {"rashi": 9, "house": 11}}}, "finance", "BPHS_V_041_003") == "verified"
    assert _status({"ascendant_rashi": 11, "grahas": {"mercury": {"rashi": 3, "house": 5}, "moon": {"rashi": 9, "house": 11}, "mars": {"rashi": 9, "house": 11}}}, "finance", "BPHS_V_041_003") is None

    # 041_009: Leo Lagna, Sun in Leo, Mars & Jupiter yuti/aspect Sun
    assert _status({"ascendant_rashi": 5, "grahas": {"sun": {"rashi": 5, "house": 1}, "mars": {"rashi": 5, "house": 1}, "jupiter": {"rashi": 5, "house": 1}}}, "finance", "BPHS_V_041_009") == "verified"
    assert _status({"ascendant_rashi": 5, "grahas": {"sun": {"rashi": 5, "house": 1}, "jupiter": {"rashi": 5, "house": 1}}}, "finance", "BPHS_V_041_009") is None

    # 041_010: Cancer Lagna, Moon in Cancer, Mercury & Jupiter yuti/aspect Moon
    assert _status({"ascendant_rashi": 4, "grahas": {"moon": {"rashi": 4, "house": 1}, "mercury": {"rashi": 4, "house": 1}, "jupiter": {"rashi": 4, "house": 1}}}, "finance", "BPHS_V_041_010") == "verified"
    assert _status({"ascendant_rashi": 4, "grahas": {"moon": {"rashi": 4, "house": 1}, "jupiter": {"rashi": 4, "house": 1}}}, "finance", "BPHS_V_041_010") is None

    # 042_016_04: Sun in 2nd without Saturn drishti
    assert _status({"ascendant_rashi": 1, "grahas": {"sun": {"rashi": 2, "house": 2}, "saturn": {"rashi": 1, "house": 1}}}, "finance", "BPHS_V_042_016_04") == "verified"
    assert _status({"ascendant_rashi": 1, "grahas": {"sun": {"rashi": 2, "house": 2}, "saturn": {"rashi": 8, "house": 8}}}, "finance", "BPHS_V_042_016_04") is None

    # Kema Drum (037_011): no evaluator -> not_evaluated even with no planets in 2nd/12th from Moon
    assert _status({"ascendant_rashi": 1, "grahas": {"moon": {"rashi": 4, "house": 4}}}, "finance", "BPHS_V_037_011") == "not_evaluated"


def test_structured_filters_and_house_keyword_removal():
    """Verify structured filters (a-d), filters=None parity (e), and 'house' keyword removal (f)."""
    corpus = load_rule_corpus("data")
    aries_chart = {
        "ascendant_rashi": 1,
        "grahas": {
            "sun": {"rashi": 10, "house": 10},
            "moon": {"rashi": 4, "house": 4},
            "mars": {"rashi": 1, "house": 1},
            "mercury": {"rashi": 10, "house": 10},
            "jupiter": {"rashi": 5, "house": 5},
            "venus": {"rashi": 4, "house": 4},
            "saturn": {"rashi": 10, "house": 10},
        },
    }

    # (a) houses=[5,8,11,12] with min_status="verified" returns Ch. 24 lord_placement entries for those houses
    res_a = match_rules(
        aries_chart,
        corpus=corpus,
        filters={"houses": [5, 8, 11, 12], "min_status": "verified"},
        limit=200,
    )
    ch24_a = [r for r in res_a["matched_rules"] if (r.get("source") or {}).get("ch") == 24]
    assert len(ch24_a) > 0
    assert all(r["condition_status"] == "verified" for r in ch24_a)

    # (b) subjects=["Rajju Yog"] returns definition with paired effect merged
    res_b = match_rules(aries_chart, corpus=corpus, filters={"subjects": ["Rajju Yog"]}, limit=50)
    assert len(res_b["classical_only"]) == 1
    assert res_b["classical_only"][0]["statement_type"] == "definition"
    assert res_b["classical_only"][0]["merged_ids"] == ["BPHS_V_035_018"]

    # (c) planets=["saturn"] returns only entries listing saturn in filter-matched buckets
    res_c = match_rules(aries_chart, corpus=corpus, filters={"planets": ["saturn"]}, limit=50)
    by_id = {r["id"]: r for r in corpus["rules"]}
    filtered_c = res_c["direct"] + res_c["classical_only"]
    assert len(filtered_c) > 0
    assert all("saturn" in (by_id[r["id"]].get("planets") or []) for r in filtered_c)

    # (d) invalid house 13 returns invalid_filters and no rules
    res_d = match_rules(aries_chart, corpus=corpus, filters={"houses": [13]})
    assert res_d["invalid_filters"] == ["invalid_house:13"]
    assert res_d["matched_rules"] == []

    # (e) filters=None parity for wealth yogas (direct verified/partially_verified first)
    ch_e = {"ascendant_rashi": 1, "grahas": {"mars": {"rashi": 1, "house": 1}, "venus": {"rashi": 4, "house": 4}}}
    res_e = match_rules(ch_e, question="wealth yogas", corpus=corpus, limit=15, filters=None)
    assert len(res_e["matched_rules"]) > 0
    assert res_e["direct"][0]["condition_status"] in ("verified", "partially_verified")

    # (f) "Lagna lord in 2nd house" no longer detects "property"
    assert "property" not in detect_domains("Lagna lord in 2nd house")


def test_buckets_ranking_caps_dedup_and_context():
    """Verify buckets, status-first ranking, caps/dropped_counts, pair dedup, and determinism."""
    corpus = load_rule_corpus("data")
    aries = {
        "ascendant_rashi": 1,
        "grahas": {
            "mars": {"rashi": 1, "house": 1},
            "venus": {"rashi": 7, "house": 7},
            "mercury": {"rashi": 10, "house": 10},
            "moon": {"rashi": 4, "house": 4},
            "sun": {"rashi": 10, "house": 10},
            "jupiter": {"rashi": 5, "house": 5},
            "saturn": {"rashi": 10, "house": 10},
        },
    }

    # (a) filters={"houses":[5,8,11,12]}
    res_a = match_rules(aries, corpus=corpus, filters={"houses": [5, 8, 11, 12]})
    assert len(res_a["direct"]) > 0
    assert all(r["bucket"] == "direct" for r in res_a["direct"])
    assert all(r["bucket"] == "chart_context" for r in res_a["chart_context"])
    assert all(r["bucket"] == "classical_only" for r in res_a["classical_only"])

    # (b) subjects=["Rajju Yog"] -> 1 row (definition with merged_ids)
    res_b = match_rules(aries, corpus=corpus, filters={"subjects": ["Rajju Yog"]}, include_context=False)
    assert len(res_b["matched_rules"]) == 1
    assert res_b["matched_rules"][0]["id"] == "BPHS_V_035_007_01"
    assert res_b["matched_rules"][0]["merged_ids"] == ["BPHS_V_035_018"]

    # (c) include_context=False -> chart_context empty
    res_c = match_rules(aries, corpus=corpus, filters={"houses": [5, 8, 11, 12]}, include_context=False)
    assert res_c["chart_context"] == []

    # (d) limits respected and dropped_counts add up
    res_d = match_rules(
        aries,
        corpus=corpus,
        filters={"houses": [5, 8, 11, 12]},
        limit_direct=2,
        limit_context=1,
        limit_classical=2,
        limit=25,
    )
    assert len(res_d["direct"]) <= 2
    assert len(res_d["chart_context"]) <= 1
    assert len(res_d["classical_only"]) <= 2
    assert (
        len(res_d["direct"]) + len(res_d["chart_context"]) + len(res_d["classical_only"])
        + sum(res_d["dropped_counts"].values())
        == res_d["total_matched"]
    )

    # (e) determinism
    res_e1 = match_rules(aries, corpus=corpus, filters={"houses": [5, 8, 11, 12]})
    res_e2 = match_rules(aries, corpus=corpus, filters={"houses": [5, 8, 11, 12]})
    assert [r["id"] for r in res_e1["matched_rules"]] == [r["id"] for r in res_e2["matched_rules"]]

    # (f) filters=None, question="wealth yogas" -> direct and classical_only ordered by status first
    res_f = match_rules(aries, question="wealth yogas", corpus=corpus, filters=None)
    st_order = {"verified": 0, "partially_verified": 1, "not_evaluated": 2, "unverified_missing_chart_fields": 3}
    d_ranks = [st_order[r["condition_status"]] for r in res_f["direct"]]
    c_ranks = [st_order[r["condition_status"]] for r in res_f["classical_only"]]
    assert d_ranks == sorted(d_ranks)
    assert c_ranks == sorted(c_ranks)


def test_subjects_filter_no_sanskrit_terms_and_query_classical_rules():
    """Verify subjects filter excludes sanskrit_terms-only hits and test query_classical_rules (a-f)."""
    from src.astro.rule_engine import GEMINI_RULES_INSTRUCTIONS, query_classical_rules

    assert "Answer only from rules returned by query_classical_rules." in GEMINI_RULES_INSTRUCTIONS
    corpus = load_rule_corpus("data")
    aries = {
        "ascendant_rashi": 1,
        "grahas": {
            "mars": {"rashi": 1, "house": 1},
            "venus": {"rashi": 7, "house": 7},
            "mercury": {"rashi": 10, "house": 10},
            "moon": {"rashi": 4, "house": 4},
            "sun": {"rashi": 10, "house": 10},
            "jupiter": {"rashi": 5, "house": 5},
            "saturn": {"rashi": 10, "house": 10},
        },
    }

    # Step 1: subjects=["Surya"] must not match entries lacking Surya/sun in subject and planets
    res_surya = match_rules(aries, corpus=corpus, filters={"subjects": ["Surya"]}, include_context=False, limit=50)
    by_id = {r["id"]: r for r in corpus["rules"]}
    for r in res_surya["matched_rules"]:
        raw = by_id[r["id"]]
        subj = (raw.get("subject") or "").lower()
        planets = [p.lower() for p in (raw.get("planets") or [])]
        assert "surya" in subj or "sūrya" in subj or "sun" in planets

    # (a) filters={"houses":[5,8,11,12]} returns slim rules with citations
    res_a = query_classical_rules(filters={"houses": [5, 8, 11, 12]}, chart_provider=lambda: aries)
    assert len(res_a["rules"]) > 0
    assert res_a["rules"][0]["citation"].startswith("BPHS Ch.")

    # (b) invalid filter returns invalid_filters and no rules
    res_b = query_classical_rules(filters={"houses": [99]}, chart_provider=lambda: aries)
    assert res_b["invalid_filters"] == ["invalid_house:99"]
    assert res_b["rules"] == []
    assert "invalid filter" in res_b["notice"]

    # (c) chart_provider=None raises
    with pytest.raises(ValueError):
        query_classical_rules(filters={"houses": [1]}, chart_provider=None)

    # (d) serialized length under 8000 for a broad query
    res_d = query_classical_rules(
        filters={"domains": ["finance"]},
        limit_direct=50,
        limit_classical=50,
        limit_context=50,
        chart_provider=lambda: aries,
    )
    assert len(json.dumps(res_d, ensure_ascii=False)) <= 8000

    # (e) no returned key outside the allowed list
    allowed_keys = {
        "id", "citation", "subject", "bucket", "condition_status",
        "text", "condition_text", "matched_filters", "note", "merged_ids",
    }
    for rule in res_a["rules"]:
        assert set(rule.keys()) == allowed_keys

    # (f) lang="hi" returns Hindi text where effect_text_hi exists
    res_hi = query_classical_rules(filters={"houses": [5, 8, 11, 12]}, lang="hi", chart_provider=lambda: aries)
    assert any(ord(c) >= 0x0900 for c in (res_hi["rules"][0]["text"] or ""))
