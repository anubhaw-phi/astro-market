"""Schema validation, consistency, API, and Dasha insights tests for BPHS Knowledge Base."""

from datetime import datetime, timezone
from fastapi.testclient import TestClient

from src.api.main import app
from src.astro.bphs_reference import (
    evaluate_active_dasha_insights,
    load_bhavas_bphs,
    load_grahas_bphs,
)
from src.astro.core import AstroEngine
from src.astro.dasha import get_running_dasha


EXPECTED_GRAHA_KEYS = [
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"
]
VALID_BHAVA_TAGS = {
    "Kendra", "Trikona", "Upachaya", "Dusthana", "Maraka", "Panaphara", "Apoklima"
}


def test_bhavas_bphs_json_schema_and_completeness():
    """Verify all 12 houses exist with zero missing fields and valid Bhavat Bhavam."""
    bhavas = load_bhavas_bphs()
    assert len(bhavas) == 12
    assert [b["house"] for b in bhavas] == list(range(1, 13))

    required_keys = {
        "house",
        "sanskrit_name",
        "bphs_chapters",
        "classification",
        "sthira_karakas",
        "bhavat_bhavam_house",
        "body_parts_health",
        "classical_significations",
        "modern_era_domains",
        "favorable_triggers",
        "unfavorable_triggers",
    }
    modern_keys = {
        "career_and_business",
        "finance_and_assets",
        "relationships_and_family",
        "psychology_and_lifestyle",
    }

    for b in bhavas:
        assert required_keys.issubset(b.keys())
        h = b["house"]
        assert isinstance(b["sanskrit_name"], str) and b["sanskrit_name"].strip()
        assert isinstance(b["bphs_chapters"], str) and "BPHS" in b["bphs_chapters"]
        assert isinstance(b["classification"], list) and len(b["classification"]) >= 1
        assert set(b["classification"]).issubset(VALID_BHAVA_TAGS)
        assert isinstance(b["sthira_karakas"], list) and len(b["sthira_karakas"]) >= 1
        assert all(p in EXPECTED_GRAHA_KEYS for p in b["sthira_karakas"])
        assert b["bhavat_bhavam_house"] == ((h - 1) * 2) % 12 + 1
        assert isinstance(b["body_parts_health"], list) and len(b["body_parts_health"]) >= 2
        assert isinstance(b["classical_significations"], list) and 5 <= len(b["classical_significations"]) <= 7

        mod = b["modern_era_domains"]
        assert set(mod.keys()) == modern_keys
        for mk in modern_keys:
            assert isinstance(mod[mk], list) and len(mod[mk]) >= 2
            assert all(isinstance(x, str) and x.strip() for x in mod[mk])

        fav = b["favorable_triggers"]
        assert isinstance(fav["criteria"], str) and fav["criteria"].strip()
        assert isinstance(fav["fruits"], list) and len(fav["fruits"]) >= 2

        unfav = b["unfavorable_triggers"]
        assert isinstance(unfav["criteria"], str) and unfav["criteria"].strip()
        assert isinstance(unfav["warnings"], list) and len(unfav["warnings"]) >= 2


def test_grahas_bphs_json_schema_and_sthira_karaka_symmetry():
    """Verify all 9 planets exist with zero missing fields and match Bhava Sthira Karakas."""
    grahas = load_grahas_bphs()
    bhavas = load_bhavas_bphs()

    assert len(grahas) == 9
    assert [g["planet"] for g in grahas] == EXPECTED_GRAHA_KEYS

    required_keys = {
        "planet",
        "sanskrit_name",
        "bphs_references",
        "natural_nature",
        "tatva",
        "guna",
        "caste_varna",
        "direction",
        "gem_and_color",
        "exaltation_sign",
        "exaltation_peak_deg",
        "moolatrikona_sign_range",
        "own_signs",
        "debilitation_sign",
        "debilitation_peak_deg",
        "sthira_karaka_for_houses",
        "body_parts_and_ailments",
        "classical_karakatwas",
        "modern_era_karakatwas",
        "strong_ishta_fruits",
        "afflicted_kashta_warnings",
    }

    for g in grahas:
        assert required_keys.issubset(g.keys())
        assert g["natural_nature"] in {"Benefic", "Malefic", "Conditional"}
        for str_key in (
            "sanskrit_name", "bphs_references", "tatva", "guna",
            "caste_varna", "direction", "gem_and_color",
            "exaltation_sign", "moolatrikona_sign_range", "debilitation_sign",
        ):
            assert isinstance(g[str_key], str) and g[str_key].strip()
        assert isinstance(g["exaltation_peak_deg"], (int, float))
        assert isinstance(g["debilitation_peak_deg"], (int, float))
        assert isinstance(g["own_signs"], list) and len(g["own_signs"]) >= 1
        assert isinstance(g["sthira_karaka_for_houses"], list)
        assert all(isinstance(h, int) and 1 <= h <= 12 for h in g["sthira_karaka_for_houses"])
        for arr_key in (
            "body_parts_and_ailments",
            "classical_karakatwas",
            "modern_era_karakatwas",
            "strong_ishta_fruits",
            "afflicted_kashta_warnings",
        ):
            assert isinstance(g[arr_key], list) and len(g[arr_key]) >= 2

    # Bidirectional check: every Bhava's sthira_karakas matches Graha's sthira_karaka_for_houses
    graha_to_houses = {g["planet"]: set(g["sthira_karaka_for_houses"]) for g in grahas}
    for b in bhavas:
        h = b["house"]
        for k in b["sthira_karakas"]:
            assert h in graha_to_houses[k], f"House {h} missing in {k}'s sthira_karaka_for_houses"
    for p, hs in graha_to_houses.items():
        for h in hs:
            b_entry = next(b for b in bhavas if b["house"] == h)
            assert p in b_entry["sthira_karakas"], f"{p} missing in H{h} sthira_karakas"


def test_bphs_reference_api_endpoints():
    """Verify /api/bphs-reference and /api/v1/bphs-reference return both JSON datasets."""
    client = TestClient(app)
    for url in ("/api/bphs-reference", "/api/v1/bphs-reference"):
        res = client.get(url)
        assert res.status_code == 200
        payload = res.json()
        assert len(payload["bhavas"]) == 12
        assert len(payload["grahas"]) == 9
        assert payload["meta"]["bhavas_count"] == 12
        assert payload["meta"]["grahas_count"] == 9


def test_evaluate_active_dasha_insights_real_chart():
    """Verify deterministic active MD + AD insight evaluation produces cited Fruits & Warnings."""
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    dt_utc = datetime(1992, 5, 14, 10, 30, tzinfo=timezone.utc)
    state = engine.get_state(dt=dt_utc, lat=19.076, lon=72.8777)
    running = get_running_dasha(
        birth_dt_utc=state.datetime_utc,
        moon_sidereal_lon=state.grahas["moon"].sidereal_lon,
        target_dt_utc=datetime(2026, 6, 1, tzinfo=timezone.utc),
    )

    bhavas = load_bhavas_bphs()
    grahas = load_grahas_bphs()
    result = evaluate_active_dasha_insights(
        chart_data={"state": state.model_dump(), "running_dasha": running.model_dump()},
        bhavas_json=bhavas,
        grahas_json=grahas,
    )

    assert len(result["lords"]) == 3
    assert result["active_dasha"]["mahadasha_lord"] == running.mahadasha_lord
    assert result["active_dasha"]["antardasha_lord"] == running.antardasha_lord
    assert result["active_dasha"]["pratyantardasha_lord"] == running.pratyantardasha_lord
    assert len(result["favorable_fruits"]) + len(result["caution_warnings"]) > 0

    for entry in result["favorable_fruits"] + result["caution_warnings"]:
        assert entry["scope"] in {"Mahadasha", "Antardasha", "Pratyantardasha"}
        assert entry["source_type"] in {"graha", "house"}
        assert "BPHS" in entry["rule_citation"]
        assert len(entry["items"]) >= 1


def test_evaluate_active_dasha_insights_chalit_shift_and_nodes():
    """Verify synthetic MD strong + AD Rahu Chalit shift into Dusthana/low SAV."""
    bhavas = load_bhavas_bphs()
    grahas = load_grahas_bphs()

    # Cancer Lagna (4): Mars rules H5 (8) and H10 (1), placed in H10 (Aries=1) with SAV 32 and Shadbala 135%
    # Rahu placed in D1 H7 (Capricorn=10), shifted in Bhava Chalit to H8 (Aquarius=11) with SAV 22
    chart_data = {
        "state": {
            "ascendant_rashi": 4,
            "grahas": {
                "mars": {"rashi": 1, "house": 10, "combust": False, "retrograde": False},
                "rahu": {"rashi": 10, "house": 7, "combust": False, "retrograde": True},
            },
        },
        "running_dasha": {
            "mahadasha_lord": "mars",
            "antardasha_lord": "rahu",
        },
        "bhava_chalit": {
            "shifted_planets": [
                {"planet": "mars", "chalit_house": 10},
                {"planet": "rahu", "chalit_house": 8},
            ]
        },
        "ashtakavarga": {
            # rashi 1 (Aries/H10) -> 32; rashi 8 (Scorpio/H5) -> 30; rashi 10 (Cap/H7) -> 22; rashi 11 (Aq/H8) -> 21
            "sav": [32, 28, 28, 28, 28, 28, 28, 30, 28, 22, 21, 28]
        },
        "shadbala": {
            "planets": {
                "mars": {"strength_pct": 135.0, "ishta_phala": 45.0, "kashta_phala": 12.0},
                "saturn": {"strength_pct": 85.0, "ishta_phala": 18.0, "kashta_phala": 35.0},
            },
            "nodal_strengths": {
                "rahu": {
                    "composite_pct": 42,
                    "result_tendency": "Turbulent / Friction-Prone",
                    "functional_role": "Karmic",
                    "dispositor_name": "saturn",
                }
            },
        },
    }

    res = evaluate_active_dasha_insights(chart_data, bhavas, grahas)
    assert any(
        f["scope"] == "Mahadasha" and f["planet"] == "mars" and f["source_type"] == "graha"
        for f in res["favorable_fruits"]
    )
    assert any(
        f["scope"] == "Mahadasha" and f["planet"] == "mars" and f["house"] == 10
        for f in res["favorable_fruits"]
    )
    assert any(
        w["scope"] == "Antardasha" and w["planet"] == "rahu" and w["source_type"] == "graha"
        for w in res["caution_warnings"]
    )
    assert any(
        w["scope"] == "Antardasha" and w["planet"] == "rahu" and w["house"] == 8 and "Bhava Chalit Shift" in w["reason"]
        for w in res["caution_warnings"]
    )
    assert res["lords"][1]["chalit_shifted"] is True
    assert res["lords"][1]["chalit_house"] == 8


def test_dasha_house_deduplication_shared_house():
    """Verify two active lords sharing H7 merge into a single H7 card without duplicates."""
    bhavas = load_bhavas_bphs()
    grahas = load_grahas_bphs()

    # Cancer Lagna (4): H7 is Capricorn (10) owned by Saturn.
    # Place MD Mercury in Capricorn (H7) AND AD Saturn owns H7 (Capricorn=10).
    chart_data = {
        "state": {
            "ascendant_rashi": 4,
            "grahas": {
                "mercury": {"rashi": 10, "house": 7, "combust": False, "retrograde": False},
                "saturn": {"rashi": 11, "house": 8, "combust": False, "retrograde": False},
            },
        },
        "running_dasha": {
            "mahadasha_lord": "mercury",
            "antardasha_lord": "saturn",
        },
        "bhava_chalit": {
            "shifted_planets": [
                {"planet": "mercury", "chalit_house": 7},
                {"planet": "saturn", "chalit_house": 8},
            ]
        },
        "ashtakavarga": {
            # rashi 10 (Capricorn/H7) has 31 bindus >= 28; rashi 11 (H8) has 22 bindus < 25
            "sav": [28, 28, 28, 28, 28, 28, 28, 28, 28, 31, 22, 28]
        },
        "shadbala": {
            "planets": {
                "mercury": {"strength_pct": 122.0, "ishta_phala": 42.0, "kashta_phala": 14.0},
                "saturn": {"strength_pct": 115.0, "ishta_phala": 38.0, "kashta_phala": 16.0},
            },
            "nodal_strengths": {},
        },
    }

    res = evaluate_active_dasha_insights(chart_data, bhavas, grahas, system="vimshottari", max_level=2)

    fav_house_nums = [c["house"] for c in res["favorable_fruits"] if c["source_type"] == "house"]
    warn_house_nums = [c["house"] for c in res["caution_warnings"] if c["source_type"] == "house"]

    # Every house appears at most once in Favorable and at most once in Caution
    assert len(fav_house_nums) == len(set(fav_house_nums))
    assert len(warn_house_nums) == len(set(warn_house_nums))

    h7_favs = [c for c in res["favorable_fruits"] if c["source_type"] == "house" and c["house"] == 7]
    assert len(h7_favs) == 1
    badges_joined = " ".join(h7_favs[0]["trigger_badges"])
    assert "Occupied by MD Mercury" in badges_joined
    assert "Owned by AD Saturn" in badges_joined


def test_dasha_depth_l1_to_l4_filtering():
    """Verify max_level 1..4 returns exact MD..SD hierarchy and Nakshatra Lord data."""
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    dt_utc = datetime(1992, 5, 14, 10, 30, tzinfo=timezone.utc)
    state = engine.get_state(dt=dt_utc, lat=19.076, lon=72.8777)

    bhavas = load_bhavas_bphs()
    grahas = load_grahas_bphs()
    target = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)

    for depth in (1, 2, 3, 4):
        res = evaluate_active_dasha_insights(
            chart_data={"state": state.model_dump()},
            bhavas_json=bhavas,
            grahas_json=grahas,
            system="vimshottari",
            max_level=depth,
            target_dt_utc=target,
        )
        assert res["max_level"] == depth
        assert len(res["chain"]) == depth
        assert len(res["lords"]) == depth
        assert [c["level"] for c in res["chain"]] == list(range(1, depth + 1))
        assert all(ld.get("nakshatra_lord_summary") for ld in res["lords"])
        if depth == 4:
            assert res["chain"][3]["level_code"] == "SD"


def test_vimshottari_yogini_chara_dasha_insights_and_api(tmp_path, monkeypatch):
    """Verify Vimshottari, Yogini, and Chara Dasha evaluations and API routes."""
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    dt_utc = datetime(1992, 5, 14, 10, 30, tzinfo=timezone.utc)
    state = engine.get_state(dt=dt_utc, lat=19.076, lon=72.8777)

    bhavas = load_bhavas_bphs()
    grahas = load_grahas_bphs()
    target = datetime(2026, 6, 1, 12, 0, tzinfo=timezone.utc)

    # 1. Yogini L1..L3
    yog = evaluate_active_dasha_insights(
        chart_data={"state": state.model_dump()},
        bhavas_json=bhavas,
        grahas_json=grahas,
        system="yogini",
        max_level=3,
        target_dt_utc=target,
    )
    assert yog["system"] == "yogini"
    assert len(yog["chain"]) == 3
    assert yog["chain"][0]["raw_name"] in {
        "Mangala", "Pingala", "Dhanya", "Bhramari", "Bhadrika", "Ulka", "Siddha", "Sankata"
    }
    assert len(yog["favorable_fruits"]) + len(yog["caution_warnings"]) > 0

    # 2. Chara Dasha L1..L4 with Rashi Drishti, Chara Karakas, Bhava Bala & SAV
    chara = evaluate_active_dasha_insights(
        chart_data={"state": state.model_dump()},
        bhavas_json=bhavas,
        grahas_json=grahas,
        system="chara",
        max_level=4,
        target_dt_utc=target,
    )
    assert chara["system"] == "chara"
    assert len(chara["chain"]) == 4
    assert chara["chain"][0]["sign_index"] in range(1, 13)
    assert any(ld.get("bhava_rank") is not None for ld in chara["lords"])
    assert len(chara["favorable_fruits"]) + len(chara["caution_warnings"]) > 0
    # Verify deduplication in Chara houses
    chara_fav_h = [c["house"] for c in chara["favorable_fruits"] if c["source_type"] == "house"]
    chara_warn_h = [c["house"] for c in chara["caution_warnings"] if c["source_type"] == "house"]
    assert len(chara_fav_h) == len(set(chara_fav_h))
    assert len(chara_warn_h) == len(set(chara_warn_h))

    # 3. API integration test with temporary SQLite DB
    from src.storage.app_db import AppDatabase
    db_file = tmp_path / "test_bphs_api.db"
    db = AppDatabase(db_file)
    rec = db.create_kundali(
        name="Test Native",
        local_datetime="1992-05-14T16:00:00",
        timezone="Asia/Kolkata",
        lat=19.076,
        lon=72.8777,
        place_name="Mumbai, India",
    )
    monkeypatch.setenv("APP_DB_PATH", str(db_file))
    client = TestClient(app)

    for sys_name in ("vimshottari", "yogini", "chara"):
        r = client.get(
            "/api/bphs-reference/dasha-insights",
            params={
                "kundali_id": rec["id"],
                "system": sys_name,
                "max_level": 4,
                "target_datetime": "2026-06-01T12:00:00Z",
            },
        )
        assert r.status_code == 200
        body = r.json()
        assert body["system"] == sys_name
        assert body["max_level"] == 4
        assert len(body["chain"]) == 4

    # Lineage override endpoint test (e.g. clicking a specific row in DashaWorkbench)
    r_lin = client.get(
        "/api/v1/bphs-reference/dasha-insights",
        params={
            "kundali_id": rec["id"],
            "system": "vimshottari",
            "max_level": 3,
            "lineage": "mercury,saturn,venus",
        },
    )
    assert r_lin.status_code == 200
    assert [c["planet"] for c in r_lin.json()["chain"]] == ["mercury", "saturn", "venus"]
