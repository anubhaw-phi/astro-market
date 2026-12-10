"""Unit tests for get_chart_facts and build_rule_chart (src/astro/chart_facts.py)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from src.astro.chart_facts import build_rule_chart, get_chart_facts
from src.astro.core import AstroEngine
from src.astro.rule_engine import match_rules


@pytest.fixture(scope="module")
def fixed_state():
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=False)
    dt = datetime(1992, 7, 15, 5, 0, tzinfo=timezone.utc)
    return engine.get_state(dt, lat=26.9124, lon=75.7873)


def test_placements_house_formula_and_shadbala_ratio(fixed_state):
    res = get_chart_facts(["lagna", "placements", "shadbala"], fixed_state)
    asc = res["facts"]["lagna"]["sign"]["number"]
    for p, info in res["facts"]["placements"].items():
        expected_h = ((info["sign"]["number"] - asc) % 12) + 1
        assert info["house"] == expected_h, f"{p}: {info['house']} != {expected_h}"

    for p, sb in res["facts"]["shadbala"].items():
        expected_ratio = (sb["total"] / sb["required"]) * 100.0
        assert abs(sb["ratio_pct"] - expected_ratio) <= 0.5, f"{p}: {sb['ratio_pct']} vs {expected_ratio}"

    caveat_txt = " | ".join(res["caveats"])
    assert "yuddha_bala" in caveat_txt
    assert "sama" in caveat_txt
    assert "208" in caveat_txt


def test_unknown_section_caps_and_json_serializable(fixed_state):
    all_secs = [
        "lagna", "house_lords", "placements", "dignity", "planet_states",
        "shadbala", "ashtakavarga", "drishti", "vimshottari", "yogini",
        "char_dasha", "gochar", "vargas", "yogas_detected", "doshas",
        "node_strength", "panchanga", "chara_karakas", "bhava_chalit",
        "bhava_bala", "arudhas", "special_lagnas", "unknown_xyz",
    ]
    res = get_chart_facts(all_secs, fixed_state, gochar_date=datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc))
    assert "unknown_xyz" in res["unavailable"]

    dumped = json.dumps(res, ensure_ascii=False)
    assert len(dumped) <= 12000
    assert "ephemeris_mode" not in dumped  # no raw AstroState dump
    for sec, val in res["facts"].items():
        assert len(json.dumps(val, ensure_ascii=False)) <= 3000, f"{sec} exceeded 3000 chars"


def test_gochar_date_changes_output(fixed_state):
    r1 = get_chart_facts(["gochar"], fixed_state, gochar_date=datetime(2025, 1, 1, 0, 0, tzinfo=timezone.utc))
    r2 = get_chart_facts(["gochar"], fixed_state, gochar_date=datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc))
    assert r1["facts"]["gochar"]["as_of"] != r2["facts"]["gochar"]["as_of"]
    assert r1["facts"]["gochar"]["planets"]["sun"]["sign"] != r2["facts"]["gochar"]["planets"]["sun"]["sign"]


def test_build_rule_chart_with_match_rules_parity(fixed_state):
    rule_chart = build_rule_chart(fixed_state)
    for key in ("ascendant_rashi", "grahas", "navamsha", "hora_lagna", "ghatika_lagna", "arudha_lagna", "atma_karaka"):
        assert key in rule_chart

    raw_chart = {"ascendant_rashi": fixed_state.ascendant_rashi, "grahas": {p: {"rashi": g.rashi, "house": g.house} for p, g in fixed_state.grahas.items()}}
    res_built = match_rules(rule_chart, filters={"houses": [5, 8, 11, 12]}, include_context=False)
    res_raw = match_rules(raw_chart, filters={"houses": [5, 8, 11, 12]}, include_context=False)
    assert [r["id"] for r in res_built["direct"]] == [r["id"] for r in res_raw["direct"]]
