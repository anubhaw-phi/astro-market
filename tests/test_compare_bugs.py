"""Tests for Bug 1 in src/astro/compare.py (Chara Karakas, Arudhas, Sade Sati, Ketu varga, warnings)."""

from __future__ import annotations

from datetime import datetime, timezone

from src.astro.compare import compare_two_charts
from src.astro.core import AstroEngine
from src.astro.vargas import build_shodashavarga_state


def _make_synthetic_pair():
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=False)
    dt_a = datetime(1992, 7, 15, 5, 0, tzinfo=timezone.utc)  # Test Native (Moon in Capricorn)
    dt_b = datetime(1996, 3, 20, 9, 15, tzinfo=timezone.utc)  # Test Native B
    st_a = engine.get_state(dt_a, lat=26.9124, lon=75.7873, ayanamsa_id="lahiri_chitra_paksha", node_calc="mean_node")
    st_b = engine.get_state(dt_b, lat=19.0760, lon=72.8777, ayanamsa_id="lahiri_chitra_paksha", node_calc="mean_node")
    return dt_a, dt_b, st_a, st_b


def test_compare_includes_chara_karakas_arudhas_and_sade_sati():
    """Verify Chara Karakas, Arudhas, and active Sade Sati transit rows are present in compare output."""
    dt_a, dt_b, st_a, st_b = _make_synthetic_pair()
    # 2024-06-15: Saturn in Aquarius (2nd from Capricorn Moon of Test Native -> active Sade Sati)
    res = compare_two_charts(
        chart_a=st_a,
        chart_b=st_b,
        chart_a_label="Test Native A",
        chart_b_label="Test Native B",
        dt_a_utc=dt_a,
        dt_b_utc=dt_b,
        lat_a=26.9124,
        lon_a=75.7873,
        lat_b=19.0760,
        lon_b=72.8777,
        tz_a="Asia/Kolkata",
        tz_b="Asia/Kolkata",
        as_of="2024-06-15T12:00:00Z",
    )

    groups_by_id = {g.id: g for g in res.groups}

    panch_features = {r.feature: r for r in groups_by_id["panchanga_special"].rows}
    assert "Chara Karaka Atmakaraka (AtK)" in panch_features
    assert "Chara Karaka Darakaraka (DaK)" in panch_features
    assert panch_features["Chara Karaka Atmakaraka (AtK)"].val_a != ""
    assert "Arudha Lagna (AL) Sign" in panch_features
    assert "Darapada (A7) Sign" in panch_features
    assert "Upapada Lagna (UL) Sign" in panch_features

    transit_features = {r.feature: r for r in groups_by_id["transits"].rows}
    assert "Sade Sati Status (as-of)" in transit_features
    assert transit_features["Sade Sati Status (as-of)"].val_a != "Not Active"
    assert "Transit Saturn House from Moon" in transit_features
    assert not [w for w in res.warnings if w.startswith(("panchanga_special:", "transits:", "vargas:"))]


def test_compare_ketu_varga_matches_shodashavarga_engine():
    """Verify Ketu's divisional signs in compare match build_shodashavarga_state (no forced +6 override)."""
    dt_a, dt_b, st_a, st_b = _make_synthetic_pair()
    res = compare_two_charts(
        chart_a=st_a,
        chart_b=st_b,
        chart_a_label="Test Native A",
        chart_b_label="Test Native B",
        dt_a_utc=dt_a,
        dt_b_utc=dt_b,
        lat_a=26.9124,
        lon_a=75.7873,
        lat_b=19.0760,
        lon_b=72.8777,
    )
    groups_by_id = {g.id: g for g in res.groups}
    varga_rows = {r.feature: r for r in groups_by_id["vargas"].rows}

    shod_a = build_shodashavarga_state(st_a.ascendant_sidereal, {p: g.sidereal_lon for p, g in st_a.grahas.items()})
    shod_b = build_shodashavarga_state(st_b.ascendant_sidereal, {p: g.sidereal_lon for p, g in st_b.grahas.items()})

    for vc in ["D1", "D2", "D4", "D9", "D10", "D16", "D20", "D24", "D30"]:
        row = varga_rows[f"{vc} Ketu Sign"]
        assert row.val_a == shod_a.charts[vc].planets["ketu"].rashi_name
        assert row.val_b == shod_b.charts[vc].planets["ketu"].rashi_name


def test_compare_surfaces_warnings_instead_of_silent_pass(monkeypatch):
    """Verify section errors are logged and added to warnings list instead of silently swallowed."""
    import src.astro.compare as cmp_mod

    def _boom(*_args, **_kwargs):
        raise RuntimeError("injected transit failure")

    monkeypatch.setattr(cmp_mod, "compute_transit_state", _boom)

    dt_a, dt_b, st_a, st_b = _make_synthetic_pair()
    res = cmp_mod.compare_two_charts(
        chart_a=st_a,
        chart_b=st_b,
        chart_a_label="Test Native A",
        chart_b_label="Test Native B",
        dt_a_utc=dt_a,
        dt_b_utc=dt_b,
        lat_a=26.9124,
        lon_a=75.7873,
        lat_b=19.0760,
        lon_b=72.8777,
    )
    assert hasattr(res, "warnings")
    assert any("transits" in w.lower() and "injected transit failure" in w for w in res.warnings)
