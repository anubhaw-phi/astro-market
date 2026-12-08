from datetime import datetime, timezone

from src.astro.bphs_reference import load_bphs_reference
from src.astro.shadbala import calculate_shadbala
from src.astro.workbench_service import build_prediction_workbench
from src.astro.core import AstroEngine


def test_bphs_reference_hi_overlay():
    ref_en = load_bphs_reference(lang="en")
    ref_hi = load_bphs_reference(lang="hi")
    assert len(ref_hi["bhavas"]) == 12
    assert len(ref_hi["grahas"]) == 9
    assert ref_en["bhavas"][0]["sanskrit_name"] == "Tanu Bhava"
    assert "पहला भाव" in ref_hi["bhavas"][0]["sanskrit_name"]
    assert any(ord(c) >= 0x0900 for c in ref_hi["bhavas"][0]["favorable_triggers"]["fruits"][0])
    assert any(ord(c) >= 0x0900 for c in ref_hi["grahas"][0]["strong_ishta_fruits"][0])


def test_shadbala_and_workbench_hi():
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    dt_utc = datetime(1995, 2, 13, 10, 37, tzinfo=timezone.utc)
    state = engine.get_state(dt_utc, lat=23.7957, lon=86.4304)

    sb_hi = calculate_shadbala(state, dt_utc, lat=23.7957, lon=86.4304, lang="hi")
    rahu = sb_hi.nodal_strengths["rahu"]
    assert rahu.tier in {"बहुत मजबूत", "मजबूत", "मध्यम", "कमजोर", "कमजोर / पीड़ित"}
    assert any(ord(c) >= 0x0900 for c in rahu.pillars[0].name)

    wb_hi = build_prediction_workbench(
        chart_state=state,
        dt_utc=dt_utc,
        lat=23.7957,
        lon=86.4304,
        target_dt_utc=datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc),
        engine=engine,
        lang="hi",
    )
    assert wb_hi["overview"]["timing_status"] in {"अनुकूल समय", "मिला-जुला समय", "सावधानी का समय"}
    assert any(ord(c) >= 0x0900 for c in wb_hi["overview"]["natal_breakdown"]["bhava_strength"]["reasons"][0])
    assert any(ord(c) >= 0x0900 for c in wb_hi["life_areas"]["1"]["favorable_alerts"][0]["items"][0])
