"""Comprehensive QA & Edge-Case Stress Tests across 5 diverse charts and Modules A-F."""

from __future__ import annotations

from datetime import datetime, timezone
import zoneinfo

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.api.routes.export import get_app_db as export_get_app_db
from src.api.routes.workbench import get_app_db as wb_get_app_db
from src.astro.ashtakavarga import compute_ashtakavarga
from src.astro.audit_export_service import build_full_audit_markdown
from src.astro.bhava_chalit import compute_bhava_chalit
from src.astro.bphs_reference import load_bhavas_bphs, load_grahas_bphs
from src.astro.core import AstroEngine
from src.astro.panchanga_s5 import calculate_comprehensive_panchanga
from src.astro.shadbala import calculate_shadbala
from src.astro.time_utils import datetime_to_jd
from src.astro.transits import generate_sade_sati_timeline
from src.astro.vargas import build_shodashavarga_state
from src.astro.workbench_service import build_prediction_workbench
from src.storage.app_db import AppDatabase

TEST_CHARTS = [
    {
        "id": "chart_1_anubhaw",
        "name": "Anubhaw (Standard Indian)",
        "local_dt": "1995-02-13T16:07:00",
        "tz": "Asia/Kolkata",
        "lat": 23.80,
        "lon": 86.43,
        "place": "Dhanbad, India",
    },
    {
        "id": "chart_2_pre1970",
        "name": "Historical Pre-1970",
        "local_dt": "1955-08-15T08:30:00",
        "tz": "Asia/Kolkata",
        "lat": 28.6139,
        "lon": 77.2090,
        "place": "New Delhi, India",
    },
    {
        "id": "chart_3_southern",
        "name": "Southern Hemisphere Sydney",
        "local_dt": "1990-11-22T14:15:00",
        "tz": "Australia/Sydney",
        "lat": -33.8688,
        "lon": 151.2093,
        "place": "Sydney, Australia",
    },
    {
        "id": "chart_4_dst_london",
        "name": "High-Lat DST London",
        "local_dt": "1988-03-27T02:30:00",
        "tz": "Europe/London",
        "lat": 51.5074,
        "lon": -0.1278,
        "place": "London, UK",
    },
    {
        "id": "chart_5_midnight",
        "name": "Zero-Hour Midnight Mumbai",
        "local_dt": "2000-01-01T00:01:00",
        "tz": "Asia/Kolkata",
        "lat": 19.0760,
        "lon": 72.8777,
        "place": "Mumbai, India",
    },
]

VARGA_16 = [
    "D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12",
    "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60",
]
PLANETS_7 = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]


def _to_utc(local_iso: str, tz_name: str) -> datetime:
    dt_naive = datetime.fromisoformat(local_iso)
    tz_obj = zoneinfo.ZoneInfo(tz_name)
    return dt_naive.replace(tzinfo=tz_obj).astimezone(timezone.utc)


@pytest.mark.parametrize("spec", TEST_CHARTS, ids=[c["id"] for c in TEST_CHARTS])
def test_modules_a_to_e_invariants(spec):
    """Stress-tests Modules A through E mathematical invariants across 5 diverse charts."""
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    dt_utc = _to_utc(spec["local_dt"], spec["tz"])
    target_dt = datetime(2026, 12, 4, 8, 45, tzinfo=timezone.utc)

    state = engine.get_state(dt_utc, lat=spec["lat"], lon=spec["lon"])
    grahas = state.grahas
    graha_rashis = {p: g.rashi for p, g in grahas.items()}
    graha_lons = {p: g.sidereal_lon for p, g in grahas.items()}
    graha_houses = {p: g.house for p, g in grahas.items()}

    # Module A: Kundali, Vargas D1-D60, Sripati Bhava Chalit
    vargas = build_shodashavarga_state(
        ascendant_sidereal=state.ascendant_sidereal,
        graha_longitudes=graha_lons,
    )
    for vk in VARGA_16:
        if vk == "D1":
            assert 1 <= state.ascendant_rashi <= 12
        else:
            vc = vargas.charts[vk]
            assert 1 <= vc.ascendant_rashi <= 12
            assert len(vc.planets) == 9

    chalit = compute_bhava_chalit(
        jd_ut=datetime_to_jd(dt_utc),
        lat=spec["lat"],
        lon=spec["lon"],
        ayanamsa_val=state.ayanamsa_value,
        graha_longitudes=graha_lons,
        graha_whole_sign_houses=graha_houses,
    )
    assert len(chalit.houses) == 12
    # Sripati cusps strictly increasing mod 360
    madhyas = [h.madhya_deg for h in chalit.houses]
    for i in range(12):
        step = (madhyas[(i + 1) % 12] - madhyas[i]) % 360.0
        assert 5.0 < step < 85.0, f"{spec['id']} cusp step {i}: {step}"

    # Module B: Shadbala, Ishta/Kashta & Chaya Grahas
    shadbala = calculate_shadbala(
        chart_state=state,
        dt_utc=dt_utc,
        lat=spec["lat"],
        lon=spec["lon"],
    )
    for p in PLANETS_7:
        ps = shadbala.planets[p]
        comp_sum = (
            ps.sthana_bala.total_sthana_bala
            + ps.dig_bala
            + ps.kaala_bala.total_kaala_bala
            + ps.chesta_bala
            + ps.naisargika_bala
            + ps.drik_bala
        )
        assert abs(comp_sum - ps.total_shadbala) <= 0.15, f"{spec['id']} {p}: {comp_sum} vs {ps.total_shadbala}"
        assert 0.0 <= ps.ishta_phala <= 60.0
        assert 0.0 <= ps.kashta_phala <= 60.0

    for chaya in ("rahu", "ketu"):
        ns = shadbala.nodal_strengths[chaya]
        assert 0 <= ns.composite_pct <= 100
        assert len(ns.pillars) == 4

    # Module C: Bhava Bala & Ashtakavarga
    for bb in shadbala.bhavas:
        b_sum = bb.bhavadhipati_bala + bb.bhavdig_bala + bb.bhavdrishti_bala
        assert abs(b_sum - bb.total_bhava_bala) <= 0.15

    av = compute_ashtakavarga(ascendant_rashi=state.ascendant_rashi, graha_rashis=graha_rashis)
    assert av.total_sav_bindus == 337
    assert sum(av.sav) == 337
    for p in [*PLANETS_7, "lagna"]:
        res = av.planets[p]
        assert all(0 <= v <= 8 for v in res.bav)
        sh = res.shodhana
        assert sh.rashi_pinda + sh.graha_pinda == sh.shodhya_pinda

    # Module D & E: Panchanga, Dashas, Sade Sati, Varshaphal, Gochar & Workbench
    panch = calculate_comprehensive_panchanga(
        dt_utc=dt_utc,
        lat=spec["lat"],
        lon=spec["lon"],
        tz_str=spec["tz"],
        natal_moon_nakshatra=grahas["moon"].nakshatra,
        natal_moon_rashi=grahas["moon"].rashi,
    )
    assert panch.solar_times.sunrise_local
    assert panch.solar_times.sunset_local
    # Midnight boundary check for Mumbai 2000-01-01 00:01 IST (Saturday civil, Friday Vedic Vara before sunrise!)
    if spec["id"] == "chart_5_midnight":
        assert panch.solar_times.sunrise_local.startswith("2000-01-01 07:")
        assert panch.vara.name_en == "Friday"

    ss = generate_sade_sati_timeline(
        natal_moon_rashi=grahas["moon"].rashi,
        birth_dt_utc=dt_utc,
        years_forward=90,
    )
    assert len(ss) > 0

    wb = build_prediction_workbench(
        chart_state=state,
        dt_utc=dt_utc,
        lat=spec["lat"],
        lon=spec["lon"],
        target_dt_utc=target_dt,
        active_tz=spec["tz"],
        ayanamsa_id="lahiri_chitra_paksha",
        node_calc="mean_node",
        engine=engine,
    )
    assert 0.0 <= wb["overview"]["natal_promise_pct"] <= 100.0
    assert 0.0 <= wb["overview"]["timing_favorability_pct"] <= 100.0
    for h in range(1, 13):
        area = wb["life_areas"][str(h)]
        assert 0.0 <= area["natal_promise_pct"] <= 100.0
        assert 0.0 <= area["timing_favorability_pct"] <= 100.0
        assert 0.0 <= area["timing_breakdown"]["gochar_transit_bav"]["points"] <= 25.0
        assert 0.0 <= area["timing_breakdown"]["varshaphal_alignment"]["points"] <= 15.0

    # Rahu/Ketu Ishta/Kashta must be None in Graha Crux
    for row in wb["graha_crux"]:
        if row["id"] in ("rahu", "ketu"):
            assert row["ishta_phala"] is None
            assert row["kashta_phala"] is None

    # Full Audit Markdown generation
    md = build_full_audit_markdown(
        chart_name=spec["name"],
        place_name=spec["place"],
        chart_state=state,
        dt_utc=dt_utc,
        lat=spec["lat"],
        lon=spec["lon"],
        target_dt_utc=target_dt,
        active_tz=spec["tz"],
        ayanamsa_id="lahiri_chitra_paksha",
        node_calc="mean_node",
        engine=engine,
    )
    assert "## 1." in md and "## 9." in md
    assert "NaN" not in md and "`None`" not in md and "| None |" not in md


def test_bphs_reference_and_exports_module_f(tmp_path):
    """Verifies BPHS Reference completeness and Full Audit / Markdown / PDF export endpoints."""
    bhavas = load_bhavas_bphs()
    grahas = load_grahas_bphs()
    assert len(bhavas) == 12
    assert len(grahas) == 9

    db_path = tmp_path / "qa_exports.sqlite"
    temp_db = AppDatabase(str(db_path))
    kundali = temp_db.create_kundali(
        name="QA Pre-1970",
        local_datetime="1955-08-15T08:30:00",
        timezone="Asia/Kolkata",
        lat=28.6139,
        lon=77.2090,
        place_name="New Delhi",
        datetime_utc="1955-08-15T03:00:00+00:00",
        ayanamsa_id="lahiri_chitra_paksha",
        node_calc="mean_node",
    )

    app.dependency_overrides[wb_get_app_db] = lambda: temp_db
    app.dependency_overrides[export_get_app_db] = lambda: temp_db
    try:
        client = TestClient(app)

        # 1. Full Audit Markdown
        r_audit = client.get(f"/api/charts/{kundali['id']}/full-audit-markdown")
        assert r_audit.status_code == 200
        assert "**337**" in r_audit.text

        # 2. Standard Markdown Export
        r_md = client.post(
            "/api/v1/export/markdown",
            json={
                "datetime_str": "1955-08-15 08:30:00",
                "latitude": 28.6139,
                "longitude": 77.2090,
                "timezone": "Asia/Kolkata",
                "preset": "basic",
                "lang": "en",
            },
        )
        assert r_md.status_code == 200
        assert len(r_md.text) > 500

        # 3. PDF Export
        r_pdf = client.post(
            "/api/v1/export/pdf",
            json={
                "kundali_id": kundali["id"],
                "preset": "basic",
                "lang": "en",
                "tz": "Asia/Kolkata",
            },
        )
        assert r_pdf.status_code == 200
        assert r_pdf.content.startswith(b"%PDF")
    finally:
        app.dependency_overrides.clear()


def test_1955_elder_yogini_and_chara_active_in_2026():
    """Verify 1955-08-15 chart has active Yogini (4x36y) and Chara (2x12 Rashi) periods in 2026 (age 71)."""
    from src.astro.dasha_systems import (
        compute_chara_dasha_tree,
        compute_yogini_dasha_tree,
        get_running_chara_6_levels,
        get_running_yogini_6_levels,
    )

    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    birth_utc = _to_utc("1955-08-15T08:30:00", "Asia/Kolkata")
    target_2026 = datetime(2026, 12, 4, 9, 0, tzinfo=timezone.utc)
    state = engine.get_state(birth_utc, lat=28.6139, lon=77.2090)
    moon_lon = state.grahas["moon"].sidereal_lon
    graha_rashis = {p: g.rashi for p, g in state.grahas.items()}

    y_tree = compute_yogini_dasha_tree(birth_utc, moon_lon, max_level=1)
    c_tree = compute_chara_dasha_tree(birth_utc, state.ascendant_rashi, graha_rashis, max_level=1)

    assert len(y_tree) == 32  # 4 cycles x 8 Yoginis = 144 years
    assert len(c_tree) == 24  # 2 rounds x 12 Rashis
    assert any(md.start_utc <= target_2026 < md.end_utc for md in y_tree)
    assert any(md.start_utc <= target_2026 < md.end_utc for md in c_tree)

    y_run = get_running_yogini_6_levels(birth_utc, moon_lon, target_2026)
    c_run = get_running_chara_6_levels(birth_utc, state.ascendant_rashi, graha_rashis, target_2026)
    assert len(y_run["levels"]) >= 3
    assert len(c_run["levels"]) >= 3
    for lvl in y_run["levels"][:3]:
        assert lvl["start_utc"] <= target_2026 < lvl["end_utc"]
    for lvl in c_run["levels"][:3]:
        assert lvl["start_utc"] <= target_2026 < lvl["end_utc"]
