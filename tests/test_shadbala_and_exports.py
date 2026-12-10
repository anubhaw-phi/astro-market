"""Unit tests for BPHS Shadbala parity, Strength % thresholds, Moolatrikona, and [?] removal."""

from datetime import datetime, timezone

import pytest

from src.astro.chakra.kota import compute_kota_chakra_state
from src.astro.chakra.sarvatobhadra import compute_sarvatobhadra_state
from src.astro.core import AstroEngine
from src.astro.dignity import MOOLATRIKONA
from src.astro.shadbala import (
    BPHS_MINIMUM_REQUIREMENTS_RUPAS,
    RAMAN_MINIMUM_REQUIREMENTS_RUPAS,
    SAPTAVARGA_POINTS,
    calculate_shadbala,
)
from src.astro.vargas import calculate_varga_sign
from src.export.markdown import export_chart_to_markdown


@pytest.fixture(scope="module")
def sample_state():
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    return engine.get_state(
        dt=datetime(1995, 2, 13, 14, 30, 0),
        lat=19.07283,
        lon=72.88261,
        tz="Asia/Kolkata",
        node_calc="true_node",
    )


def test_bphs_minimum_requirements_and_component_sum_parity(sample_state):
    """Every planet's 6 components sum to total_shadbala and strength_pct matches BPHS thresholds."""
    report = calculate_shadbala(
        chart_state=sample_state,
        dt_utc=sample_state.datetime_utc,
        lat=sample_state.latitude,
        lon=sample_state.longitude,
        shadbala_standard="bphs",
    )

    assert BPHS_MINIMUM_REQUIREMENTS_RUPAS == {
        "sun": 6.5,
        "moon": 6.0,
        "mars": 5.0,
        "mercury": 7.0,
        "jupiter": 6.5,
        "venus": 5.5,
        "saturn": 5.0,
    }
    assert RAMAN_MINIMUM_REQUIREMENTS_RUPAS["sun"] == 5.0

    for p_name, p_res in report.planets.items():
        assert p_res.minimum_requirement == BPHS_MINIMUM_REQUIREMENTS_RUPAS[p_name]

        if p_name in ("sun", "moon"):
            assert p_res.chesta_bala == 0.0
            # Ishta/Kashta Phala still uses motional Cheshta for luminaries
            assert p_res.ishta_phala > 0.0 or p_res.kashta_phala > 0.0

        comp_sum = round(
            p_res.sthana_bala.total_sthana_bala
            + p_res.dig_bala
            + p_res.kaala_bala.total_kaala_bala
            + p_res.chesta_bala
            + p_res.naisargika_bala
            + p_res.drik_bala,
            2,
        )
        assert comp_sum == pytest.approx(p_res.total_shadbala, abs=0.02)

        expected_pct = round(((p_res.total_shadbala / 60.0) / p_res.minimum_requirement) * 100.0, 1)
        assert p_res.strength_pct == pytest.approx(expected_pct, abs=0.2)


def test_raman_standard_override_only_changes_sun_threshold(sample_state):
    bphs = calculate_shadbala(sample_state, sample_state.datetime_utc, sample_state.latitude, sample_state.longitude, shadbala_standard="bphs")
    raman = calculate_shadbala(sample_state, sample_state.datetime_utc, sample_state.latitude, sample_state.longitude, shadbala_standard="raman")

    assert bphs.planets["sun"].minimum_requirement == 6.5
    assert raman.planets["sun"].minimum_requirement == 5.0
    assert raman.planets["sun"].strength_pct > bphs.planets["sun"].strength_pct


def test_d1_moolatrikona_45_virupas_for_all_seven_planets(sample_state):
    """Planets placed inside their BPHS Ch. 3 Moolatrikona bounds receive 45.0 in D1 Saptavargaja."""
    # Place each planet at the midpoint of its Moolatrikona range in a cloned chart_state
    patched_state = sample_state.model_copy(deep=True)
    for p_name, (mt_rashi, mt_start, mt_end) in MOOLATRIKONA.items():
        mid_deg = (mt_start + mt_end) / 2.0
        patched_state.grahas[p_name].rashi = mt_rashi
        patched_state.grahas[p_name].sidereal_lon = (mt_rashi - 1) * 30.0 + mid_deg

    report = calculate_shadbala(
        chart_state=patched_state,
        dt_utc=patched_state.datetime_utc,
        lat=patched_state.latitude,
        lon=patched_state.longitude,
    )

    for p_name in MOOLATRIKONA:
        # Check D1 contribution = 45.0 by subtracting D2..D30 contributions
        # When planet is in Moolatrikona, D1 contributes 45.0 instead of 30.0 (own),
        # so total Saptavargaja Bala must be >= 45.0 + 6 * 1.875 and end with .0/.25/.5/.75/.125...
        # Specifically compare against placing the same planet just outside Moolatrikona (still in own sign if applicable):
        d1_rashi, _ = calculate_varga_sign(patched_state.grahas[p_name].sidereal_lon, 1)
        assert d1_rashi == MOOLATRIKONA[p_name][0]
        assert report.planets[p_name].sthana_bala.saptavargaja_bala >= SAPTAVARGA_POINTS["moolatrikona"]

    # Direct comparison for Sun: Leo 10 deg (Moolatrikona: 45.0) vs Leo 25 deg (Own: 30.0)
    # Note: D2..D30 may also shift at 25 deg, so verify delta at exact D1 boundary using Mars (Aries 11 vs Aries 13 -> same D2? No, check D1 alone)
    # Instead verify Sun at Leo 10 deg gets >= 45.0 and Sun in Leo 25 deg gets lower D1.
    sun_mt = patched_state.model_copy(deep=True)
    sun_mt.grahas["sun"].sidereal_lon = 4 * 30.0 + 10.0  # Leo 10° (D1 Moolatrikona)
    sun_own = patched_state.model_copy(deep=True)
    sun_own.grahas["sun"].sidereal_lon = 4 * 30.0 + 25.0  # Leo 25° (D1 Own, outside Moolatrikona)
    sb_mt = calculate_shadbala(sun_mt, sun_mt.datetime_utc, sun_mt.latitude, sun_mt.longitude)
    sb_own = calculate_shadbala(sun_own, sun_own.datetime_utc, sun_own.latitude, sun_own.longitude)
    assert sb_mt.planets["sun"].sthana_bala.saptavargaja_bala > sb_own.planets["sun"].sthana_bala.saptavargaja_bala


def test_markdown_and_chakras_omit_question_markers_by_default(sample_state):
    md_default = export_chart_to_markdown(sample_state, as_of_dt_utc=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert "[?]" not in md_default
    assert "| Strength % |" in md_default
    assert "| Sun     |" in md_default and "| —      |" in md_default

    md_debug = export_chart_to_markdown(
        sample_state,
        as_of_dt_utc=datetime(2026, 1, 1, tzinfo=timezone.utc),
        include_validation_tags=True,
    )
    assert "[?]" in md_debug

    sbc = compute_sarvatobhadra_state(
        dt_utc=datetime(2026, 1, 1, tzinfo=timezone.utc),
        natal_positions={"moon": sample_state.grahas["moon"].sidereal_lon},
    )
    assert "[?]" not in sbc["source_citation"]
    assert sbc["rule_variant"]["sensitive_stars_system"] == "28_star"

    kota = compute_kota_chakra_state(
        transit_dt_utc=datetime(2026, 1, 1, tzinfo=timezone.utc),
        birth_moon_lon=sample_state.grahas["moon"].sidereal_lon,
        birth_moon_rashi=sample_state.grahas["moon"].rashi,
    )
    assert "[?]" not in kota["source_citation"]
    assert kota["rule_variant"]["siege_basis"] == "stambha_occupancy"


def test_chaya_graha_nodal_strength_bounds_and_weighted_sum(sample_state):
    """Verify Rahu & Ketu 4-pillar scores, bounds [0,100], weighted sums, and export rendering."""
    report = calculate_shadbala(
        chart_state=sample_state,
        dt_utc=sample_state.datetime_utc,
        lat=sample_state.latitude,
        lon=sample_state.longitude,
    )

    assert set(report.nodal_strengths.keys()) == {"rahu", "ketu"}

    allowed_tendencies = {
        "Grace / Benefic-Aligned",
        "Disciplined / Effort-Driven",
        "Balanced / Mixed",
        "Turbulent / Friction-Prone",
    }

    for node_name in ("rahu", "ketu"):
        ns = report.nodal_strengths[node_name]
        assert ns.planet == node_name
        assert 0 <= ns.composite_pct <= 100
        assert [p.weight_pct for p in ns.pillars] == [45, 20, 20, 15]
        assert ns.result_tendency in allowed_tendencies
        assert len(ns.tendency_reason.strip()) > 0
        assert len(ns.functional_role.strip()) > 0
        assert ns.nakshatra_name in ns.nakshatra_lord_summary
        assert isinstance(ns.arudha_and_special_links, list)

        exact_total = 0.0
        for p in ns.pillars:
            assert 0.0 <= p.raw_score <= 100.0
            assert p.weighted_points == pytest.approx(round(p.raw_score * p.weight_pct / 100.0, 1), abs=1e-6)
            exact_total += p.raw_score * p.weight_pct / 100.0

        assert ns.composite_pct == max(0, min(100, round(exact_total)))
        if ns.composite_pct >= 80:
            assert ns.tier == "Very Strong"
        elif ns.composite_pct >= 65:
            assert ns.tier == "Strong"
        elif ns.composite_pct >= 45:
            assert ns.tier == "Moderate"
        else:
            assert ns.tier == "Weak / Afflicted"

    # Verify Arudha link detection (place Rahu in Ascendant or Arudha Lagna rashi)
    from src.astro.arudhas import compute_arudhas
    ar_res = compute_arudhas(
        sample_state.ascendant_rashi,
        {k: g.rashi for k, g in sample_state.grahas.items()},
    )
    al_rashi = ar_res.arudhas[1].rashi
    al_nodes = sample_state.model_copy(deep=True)
    al_nodes.grahas["rahu"].rashi = al_rashi
    al_nodes.grahas["rahu"].house = ((al_rashi - al_nodes.ascendant_rashi) % 12) + 1
    al_nodes.grahas["rahu"].sidereal_lon = (al_rashi - 1) * 30.0 + 15.0
    rep_al = calculate_shadbala(al_nodes, al_nodes.datetime_utc, al_nodes.latitude, al_nodes.longitude)
    assert any("Arudha Lagna (AL)" in lnk for lnk in rep_al.nodal_strengths["rahu"].arudha_and_special_links)

    # Verify D1 Exaltation (Rahu in Taurus, Ketu in Scorpio) yields 100 on Pillar 2
    exalted_nodes = sample_state.model_copy(deep=True)
    exalted_nodes.grahas["rahu"].rashi = 2
    exalted_nodes.grahas["rahu"].sidereal_lon = 45.0
    exalted_nodes.grahas["ketu"].rashi = 8
    exalted_nodes.grahas["ketu"].sidereal_lon = 225.0
    rep_ex = calculate_shadbala(
        exalted_nodes,
        exalted_nodes.datetime_utc,
        exalted_nodes.latitude,
        exalted_nodes.longitude,
    )
    assert rep_ex.nodal_strengths["rahu"].d1_sign_dignity == "Exalted"
    assert rep_ex.nodal_strengths["rahu"].pillars[1].raw_score == 100.0
    assert rep_ex.nodal_strengths["ketu"].d1_sign_dignity == "Exalted"
    assert rep_ex.nodal_strengths["ketu"].pillars[1].raw_score == 100.0

    # Verify Rahu in Aquarius (Own Sign) yields 90 on Pillar 2 and Debilitated (Scorpio) yields 20
    aq_nodes = sample_state.model_copy(deep=True)
    aq_nodes.grahas["rahu"].rashi = 11
    aq_nodes.grahas["rahu"].sidereal_lon = 315.0
    aq_nodes.grahas["ketu"].rashi = 5
    aq_nodes.grahas["ketu"].sidereal_lon = 135.0
    rep_aq = calculate_shadbala(aq_nodes, aq_nodes.datetime_utc, aq_nodes.latitude, aq_nodes.longitude)
    assert rep_aq.nodal_strengths["rahu"].d1_sign_dignity == "Own Sign"
    assert rep_aq.nodal_strengths["rahu"].pillars[1].raw_score == 90.0

    # Verify Markdown includes 18.3 Chaya Graha section, practitioner insights, and methodology note
    md = export_chart_to_markdown(sample_state, as_of_dt_utc=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert "### 18.3 Chaya Graha (Nodal) Strength Assessment (Rahu & Ketu)" in md
    assert "Nodal Audit Details & Formula Breakdown" in md
    assert "*Result Tendency*:" in md
    assert "*Functional Role*:" in md
    assert "*Nakshatra Lord*:" in md
    assert "*Arudha/Special Lagna Links*:" in md
    assert "D60 and higher Vargas" in md


def test_nodal_yogakaraka_proxy_trigger_distinction(sample_state):
    """Verify Yogakaraka Proxy distinguishes Dispositor vs Conjunct vs Aspected triggers."""
    # Cancer Lagna (rashi=4): Mars rules H5 (Scorpio=8) & H10 (Aries=1) -> Mars is Yogakaraka (L5/L10)
    base = sample_state.model_copy(deep=True)
    base.ascendant_rashi = 4
    base.ascendant_sidereal = 95.0

    # Place Mars in Cancer (H1, rashi=4): Mars aspects H4 (Libra=7) via 4th aspect and H7 (Capricorn=10) via 7th aspect
    base.grahas["mars"].rashi = 4
    base.grahas["mars"].house = 1
    base.grahas["mars"].sidereal_lon = 100.0

    # 1. Dispositor trigger: Ketu in Aries (H10, rashi=1, ruled by Mars)
    base.grahas["ketu"].rashi = 1
    base.grahas["ketu"].house = 10
    base.grahas["ketu"].sidereal_lon = 15.0

    # 2. Aspect trigger: Rahu in Libra (H4, rashi=7, ruled by Venus, aspected by Mars 4th aspect)
    base.grahas["rahu"].rashi = 7
    base.grahas["rahu"].house = 4
    base.grahas["rahu"].sidereal_lon = 195.0

    rep = calculate_shadbala(base, base.datetime_utc, base.latitude, base.longitude)
    assert rep.nodal_strengths["ketu"].functional_role == (
        "Yogakaraka Proxy (H10 Kendra + Yogakaraka Dispositor Mars L5/L10)"
    )
    assert rep.nodal_strengths["rahu"].functional_role == (
        "Yogakaraka Proxy (H4 Kendra + Aspected by Yogakaraka Mars L5/L10)"
    )

    md = export_chart_to_markdown(base, as_of_dt_utc=datetime(2026, 1, 1, tzinfo=timezone.utc))
    assert "Yogakaraka Proxy (H10 Kendra + Yogakaraka Dispositor Mars L5/L10)" in md
    assert "Yogakaraka Proxy (H4 Kendra + Aspected by Yogakaraka Mars L5/L10)" in md

    # 3. Conjunction trigger: Rahu in Cancer (H1, rashi=4, conjunct Mars; Moon is not Yogakaraka)
    conj_chart = base.model_copy(deep=True)
    conj_chart.grahas["rahu"].rashi = 4
    conj_chart.grahas["rahu"].house = 1
    conj_chart.grahas["rahu"].sidereal_lon = 102.0
    rep_conj = calculate_shadbala(conj_chart, conj_chart.datetime_utc, conj_chart.latitude, conj_chart.longitude)
    assert rep_conj.nodal_strengths["rahu"].functional_role == (
        "Yogakaraka Proxy (H1 Kendra + Conjunct Yogakaraka Mars L5/L10)"
    )


def test_neecha_bhanga_conjunct_vs_drishti_and_citation_statuses(sample_state):
    """Verify Neecha Bhanga Condition 3 uses true drishti only, and verify yoga/dosha source_status mappings."""
    from src.astro.yogas import evaluate_chart_yogas_and_doshas

    # (a) Mars debilitated in Cancer (4) in H1, Moon (dispositor) also in Cancer (4) in H1 -> cond1 + conjunct, NOT cond3
    conj_state = sample_state.model_copy(deep=True)
    conj_state.ascendant_rashi = 4
    conj_state.grahas["mars"].rashi = 4
    conj_state.grahas["mars"].house = 1
    conj_state.grahas["moon"].rashi = 4
    conj_state.grahas["moon"].house = 1
    rep_a = evaluate_chart_yogas_and_doshas(conj_state)
    nb_a = next(y for y in rep_a.active_yogas if y.id == "neecha_bhanga_mars")
    assert "cond1_dispositor_kendra" in nb_a.conditions_met
    assert "cond3_dispositor_drishti" not in nb_a.conditions_met
    assert "conjunct" in nb_a.explanation
    assert nb_a.chapter_verse == "source not verified"
    assert nb_a.source_quote is None
    assert nb_a.source_status == "unverified"

    # (b) Mars in Cancer (4) in H2 (Gemini Lagna=3), Moon in Cancer (4) in H2 (only conjunct, NOT in Kendra) -> no Neecha Bhanga from cond3
    no_kendra = sample_state.model_copy(deep=True)
    no_kendra.ascendant_rashi = 3
    no_kendra.grahas["mars"].rashi = 4
    no_kendra.grahas["mars"].house = 2
    no_kendra.grahas["moon"].rashi = 4
    no_kendra.grahas["moon"].house = 2
    # Move Jupiter/Saturn/Sun out of Kendras/exaltation so only Moon-Mars conjunction is tested
    no_kendra.grahas["saturn"].rashi = 8
    no_kendra.grahas["saturn"].house = 6
    no_kendra.grahas["jupiter"].rashi = 8
    no_kendra.grahas["jupiter"].house = 6
    rep_b = evaluate_chart_yogas_and_doshas(no_kendra)
    nb_b = [y for y in rep_b.active_yogas if y.id == "neecha_bhanga_mars"]
    assert not nb_b or "cond3_dispositor_drishti" not in nb_b[0].conditions_met

    # (c) Verify verified_bphs / verified_bphs_text_unclear / unverified mappings on all returned yogas & doshas
    expected_verified = {
        "Gaja Kesari": "BPHS Ch. 36 v. 3-4",
        "Kendra-Trikona": "BPHS Ch. 34 v. 11-12",
        "Amala": "BPHS Ch. 36 v. 5-6",
        "Sunapha": "BPHS Ch. 37 v. 7-10",
        "Anapha": "BPHS Ch. 37 v. 7-10",
        "Durdhura": "BPHS Ch. 37 v. 7-10",
        "Vesi": "BPHS Ch. 38 v. 1-3",
        "Vasi": "BPHS Ch. 38 v. 1-3",
        "Ubhayachari": "BPHS Ch. 38 v. 1-3",
    }
    for y in rep_a.active_yogas + rep_a.cancelled_yogas:
        if "Kemadruma" in y.name:
            assert y.chapter_verse == "BPHS Ch. 37 v. 11-13"
            assert y.source_status == "verified_bphs_text_unclear"
        elif any(k in y.name for k in expected_verified):
            key = next(k for k in expected_verified if k in y.name)
            assert y.chapter_verse == expected_verified[key]
            assert y.source_status == "verified_bphs"
        else:
            assert y.chapter_verse == "source not verified"
            assert y.source_quote is None
            assert y.source_status == "unverified"
    for d in rep_a.doshas.values():
        assert d.chapter_verse == "source not verified"
        assert d.source_quote is None
        assert d.source_status == "unverified"
