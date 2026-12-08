"""Tests for the Single-Glance Prediction Workbench engine and FastAPI routes."""

from datetime import datetime, timezone
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.routes.workbench import get_app_db
from src.astro.core import AstroEngine
from src.astro.workbench_service import build_prediction_workbench
from src.storage.app_db import AppDatabase


def test_build_prediction_workbench_weights_and_crux():
    """Verify Layer A (25/25/20/15/15) & Layer B (45/15/25/15) scoring plus Graha/Bhava Crux."""
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    birth_dt = datetime(1992, 7, 15, 5, 0, tzinfo=timezone.utc)
    target_dt = datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc)

    state = engine.get_state(birth_dt, lat=26.9124, lon=75.7873)
    payload = build_prediction_workbench(
        chart_state=state,
        dt_utc=birth_dt,
        lat=26.9124,
        lon=75.7873,
        target_dt_utc=target_dt,
        active_tz="Asia/Kolkata",
        engine=engine,
    )

    assert "overview" in payload
    assert len(payload["life_areas"]) == 12
    assert len(payload["graha_crux"]) == 10  # Lagna + 9 Grahas
    assert len(payload["bhava_crux"]) == 12
    assert payload["graha_crux"][0]["id"] == "lagna"

    # Domain Varga mappings
    assert payload["life_areas"]["7"]["domain_varga"] == "D9"
    assert payload["life_areas"]["10"]["domain_varga"] == "D10"
    assert payload["life_areas"]["4"]["domain_varga"] == "D4"
    assert payload["life_areas"]["5"]["domain_varga"] == "D7"
    assert payload["life_areas"]["9"]["domain_varga"] == "D20"

    for h in range(1, 13):
        area = payload["life_areas"][str(h)]
        assert area["bphs_name"] != f"Bhava {h}"
        assert "BPHS" in area["bphs_citation"]
        assert 0.0 <= area["natal_promise_pct"] <= 100.0
        assert 0.0 <= area["timing_favorability_pct"] <= 100.0
        assert area["timing_risk_pct"] == round(100.0 - area["timing_favorability_pct"], 1)

        natal_weights = sum(p["weight"] for p in area["natal_breakdown"].values())
        timing_weights = sum(p["weight"] for p in area["timing_breakdown"].values())
        assert natal_weights == 100
        assert timing_weights == 100

        natal_sum = sum(p["points"] for p in area["natal_breakdown"].values())
        timing_sum = sum(p["points"] for p in area["timing_breakdown"].values())
        assert abs(area["natal_promise_pct"] - round(natal_sum, 1)) <= 0.2
        assert abs(area["timing_favorability_pct"] - round(timing_sum, 1)) <= 0.2

    # Check Nakshatra Lord full condition + Avasthas + Varga rollup on 9 Grahas
    for row in payload["graha_crux"][1:]:
        nlc = row["nakshatra_lord_condition"]
        assert nlc["lord"]
        assert 1 <= nlc["house"] <= 12
        assert nlc["shadbala_pct"] > 0
        assert row["baladi_avastha"] in {"Bala", "Kumara", "Yuva", "Vriddha", "Mrita"}
        assert row["jagradadi_avastha"] in {"Jagrata", "Swapna", "Sushupta"}
        assert "D9" in row["varga_rollup"]
        assert "D10" in row["varga_rollup"]
        if row["id"] in ("rahu", "ketu"):
            assert row["ishta_phala"] is None
            assert row["kashta_phala"] is None
        else:
            assert isinstance(row["ishta_phala"], float)
            assert isinstance(row["kashta_phala"], float)


def test_workbench_api_endpoint_roundtrip(tmp_path):
    """Verify FastAPI /api/v1/kundalis/{id}/workbench returns HTTP 200 with full payload."""
    db_path = tmp_path / "workbench_test.sqlite"
    temp_db = AppDatabase(str(db_path))
    kundali = temp_db.create_kundali(
        name="Workbench Test Chart",
        local_datetime="1992-07-15T10:30:00",
        timezone="Asia/Kolkata",
        lat=26.9124,
        lon=75.7873,
        place_name="Jaipur",
        datetime_utc="1992-07-15T05:00:00+00:00",
        ayanamsa_id="lahiri_chitra_paksha",
        node_calc="mean_node",
    )

    app.dependency_overrides[get_app_db] = lambda: temp_db
    try:
        client = TestClient(app)
        res = client.get(
            f"/api/v1/kundalis/{kundali['id']}/workbench",
            params={"target_datetime": "2026-06-15T12:00:00Z"},
        )
        assert res.status_code == 200
        body = res.json()
        assert len(body["life_areas"]) == 12
        assert len(body["graha_crux"]) == 10
        assert len(body["bhava_crux"]) == 12
        assert "vimshottari" in body["timing_strip"]
        assert "chara" in body["timing_strip"]
        assert "yogini" in body["timing_strip"]
        assert "varshaphal" in body["timing_strip"]
        assert isinstance(body["timing_strip"]["sade_sati_status"], str)
        assert "D9" in body["charts"]["shodashavarga"]
        assert "planets" in body["charts"]["transits"]
        assert "bav_by_planet" in body["charts"]
        assert len(body["charts"]["bav_by_planet"]["jupiter"]) == 12

        alias_res = client.get(
            "/api/workbench",
            params={
                "kundali_id": kundali["id"],
                "target_datetime": "2026-06-15T12:00:00Z",
                "transit_lat": 19.076,
                "transit_lon": 72.8777,
                "transit_tz": "Asia/Kolkata",
            },
        )
        assert alias_res.status_code == 200
        alias_body = alias_res.json()
        assert alias_body["timing_strip"]["transit_location"]["lat"] == 19.076
        assert alias_body["timing_strip"]["transit_location"]["lon"] == 72.8777
    finally:
        app.dependency_overrides.clear()


def test_gochar_and_varshaphal_audit_matches_chart_b():
    """Verify Gochar & Varshaphal audit_items sum to displayed points and match Chart B's exact transit BAV & rashis."""
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    birth_dt = datetime(1992, 7, 15, 5, 0, tzinfo=timezone.utc)
    target_dt = datetime(2026, 12, 4, 7, 0, tzinfo=timezone.utc)

    state = engine.get_state(birth_dt, lat=26.9124, lon=75.7873)
    payload = build_prediction_workbench(
        chart_state=state,
        dt_utc=birth_dt,
        lat=26.9124,
        lon=75.7873,
        target_dt_utc=target_dt,
        active_tz="Asia/Kolkata",
        engine=engine,
    )

    transits = payload["charts"]["transits"]["planets"]
    for scope_obj in [payload["overview"], *payload["life_areas"].values()]:
        goc = scope_obj["timing_breakdown"]["gochar_transit_bav"]
        var = scope_obj["timing_breakdown"]["varshaphal_alignment"]
        assert "audit_items" in goc and len(goc["audit_items"]) >= 5
        assert "audit_items" in var and len(var["audit_items"]) == 5

        goc_sum = max(0.0, min(25.0, sum(x["delta"] for x in goc["audit_items"])))
        var_sum = max(0.0, min(15.0, sum(x["delta"] for x in var["audit_items"])))
        assert abs(goc["points"] - round(goc_sum, 2)) <= 0.01
        assert abs(var["points"] - round(var_sum, 2)) <= 0.01

        # Verify Jupiter & Saturn audit lines match Chart B's exact rashi, house, and BAV
        audit_text = " | ".join(f"{x['label']}: {x['detail']}" for x in goc["audit_items"])
        for tp in ("jupiter", "saturn"):
            t_info = transits[tp]
            assert t_info["rashi_name"] in audit_text
            assert f"BAV {t_info['bav_bindus']}/8" in audit_text
            if t_info["house_from_lagna"] == t_info["house_from_moon"]:
                assert f"H{t_info['house_from_lagna']} (Lagna & Moon)" in audit_text


def test_full_audit_markdown_endpoint(tmp_path):
    """Verify /api/charts/{chart_id}/full-audit-markdown returns all 9 sections and SAV=337."""
    db_path = tmp_path / "audit_md_test.sqlite"
    temp_db = AppDatabase(str(db_path))
    kundali = temp_db.create_kundali(
        name="Test Native Audit",
        local_datetime="1992-07-15T10:30:00",
        timezone="Asia/Kolkata",
        lat=26.9124,
        lon=75.7873,
        place_name="Jaipur",
        datetime_utc="1992-07-15T05:00:00+00:00",
        ayanamsa_id="lahiri_chitra_paksha",
        node_calc="mean_node",
    )

    app.dependency_overrides[get_app_db] = lambda: temp_db
    try:
        client = TestClient(app)
        res = client.get(
            f"/api/charts/{kundali['id']}/full-audit-markdown",
            params={"target_datetime": "2026-12-04T08:45:00Z"},
        )
        assert res.status_code == 200
        assert "text/markdown" in res.headers.get("content-type", "")
        md = res.text
        for sec_num in range(1, 15):
            assert f"## {sec_num}." in md, f"Missing section ## {sec_num}."
        assert "**337**" in md
        assert "Exact Sum Formula:" in md
        assert "D60" in md
        assert "Bhrigu Nandi Nadi" in md
        assert "Kota Swami" in md

        # Also verify /api/v1/export/markdown with preset='llm_context'
        from src.api.routes.export import get_app_db as export_db_dep
        app.dependency_overrides[export_db_dep] = lambda: temp_db
        r_llm = client.post(
            "/api/v1/export/markdown",
            json={
                "name": "Test Native Audit",
                "datetime_str": "1992-07-15 10:30:00",
                "latitude": 26.9124,
                "longitude": 75.7873,
                "timezone": "Asia/Kolkata",
                "preset": "llm_context",
                "lang": "en",
            },
        )
        assert r_llm.status_code == 200
        for sec_num in range(1, 15):
            assert f"## {sec_num}." in r_llm.text
    finally:
        app.dependency_overrides.clear()
