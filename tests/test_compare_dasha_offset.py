"""Tests for Task F-2: portable UTC offset formatting and compare dasha_comparison."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.astro.compare import compare_two_charts
from src.astro.core import AstroEngine
from src.astro.time_utils import format_utc_offset_hhmm


def test_format_utc_offset_hhmm_offsets():
    """Verify portable UTC offset helper for +05:30, -03:30, and +00:00."""
    tz_plus_530 = timezone(timedelta(hours=5, minutes=30))
    tz_minus_330 = timezone(timedelta(hours=-3, minutes=-30))
    tz_utc = timezone.utc

    dt_pos = datetime(2026, 12, 8, 17, 7, 0, tzinfo=tz_plus_530)
    dt_neg = datetime(2026, 12, 8, 8, 7, 0, tzinfo=tz_minus_330)
    dt_zero = datetime(2026, 12, 8, 11, 37, 0, tzinfo=tz_utc)

    assert format_utc_offset_hhmm(dt_pos) == "+05:30"
    assert format_utc_offset_hhmm(dt_neg) == "-03:30"
    assert format_utc_offset_hhmm(dt_zero) == "+00:00"

    assert format_utc_offset_hhmm(dt_pos, "%Y-%m-%d %H:%M:%S") == "2026-12-08 17:07:00 +05:30"
    assert format_utc_offset_hhmm(dt_neg, "%Y-%m-%d") == "2026-12-08 -03:30"
    assert format_utc_offset_hhmm(dt_zero, "%Y-%m-%d %H:%M:%S") == "2026-12-08 11:37:00 +00:00"


def test_compare_dasha_comparison_not_none_and_all_warnings_empty():
    """Verify compare_two_charts populates dasha_comparison and returns empty warnings across all sections."""
    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=False)
    dt_a = datetime(1992, 7, 15, 5, 0, tzinfo=timezone.utc)
    dt_b = datetime(1996, 3, 20, 9, 15, tzinfo=timezone.utc)
    st_a = engine.get_state(dt_a, lat=26.9124, lon=75.7873, ayanamsa_id="lahiri_chitra_paksha", node_calc="mean_node")
    st_b = engine.get_state(dt_b, lat=19.0760, lon=72.8777, ayanamsa_id="lahiri_chitra_paksha", node_calc="mean_node")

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
        tz_b="UTC",
        as_of="2024-06-15T12:00:00Z",
    )

    assert res.warnings == []
    assert res.dasha_comparison is not None
    assert len(res.dasha_comparison.chart_a.levels) == 4
    assert len(res.dasha_comparison.chart_b.levels) == 4
    assert res.dasha_comparison.chart_a.offset == "+05:30"
    assert res.dasha_comparison.chart_b.offset == "+00:00"
    assert res.dasha_comparison.chart_a.levels[0].start_local.endswith("+05:30")
    assert res.dasha_comparison.chart_b.levels[0].start_local.endswith("+00:00")
