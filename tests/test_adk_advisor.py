"""Unit tests for the Google ADK Kundali Advisor (src/astro/adk_advisor.py)."""

from __future__ import annotations

import inspect
from pathlib import Path

from src.astro.adk_advisor import (
    create_kundali_advisor,
    load_playbook_part_a,
    run_trading_loss_playbook_session,
)
from src.storage.app_db import AppDatabase


def _create_synthetic_db(tmp_path: Path) -> tuple[str, str]:
    db_path = str(tmp_path / "adk_test.sqlite")
    db = AppDatabase(db_path)
    rec = db.create_kundali(
        name="Test Native",
        local_datetime="1992-07-15T10:30:00",
        timezone="Asia/Kolkata",
        lat=26.9124,
        lon=75.7873,
        place_name="Jaipur, India",
        datetime_utc="1992-07-15T05:00:00+00:00",
        ayanamsa_id="lahiri_chitra_paksha",
        node_calc="mean_node",
    )
    return db_path, rec["id"]


def test_create_kundali_advisor_tools_and_instruction(tmp_path: Path):
    db_path, kid = _create_synthetic_db(tmp_path)
    agent, tool_log = create_kundali_advisor(kid, db_path=db_path)

    assert agent.name == "kundali_advisor"
    assert agent.instruction == load_playbook_part_a()
    assert len(agent.tools) == 2

    # Ensure chart_provider / chart_data are NOT exposed to the LLM
    rules_sig = inspect.signature(agent.tools[1])
    assert "chart_provider" not in rules_sig.parameters
    assert "chart_data" not in rules_sig.parameters

    # Invalid filter notice
    bad = agent.tools[1](filters={"houses": [99]})
    assert bad["invalid_filters"] == ["invalid_house:99"]
    assert "invalid filter" in bad["notice"]
    assert bad["rules"] == []
    assert len(tool_log) == 1


def test_trading_loss_playbook_session(tmp_path: Path):
    db_path, kid = _create_synthetic_db(tmp_path)
    out = run_trading_loss_playbook_session(kid, db_path=db_path)

    assert len(out["tool_log"]) == 5
    assert out["tool_log"][0]["tool"] == "get_chart_facts"
    assert all(entry["tool"] == "query_classical_rules" for entry in out["tool_log"][1:])
    assert len(out["rules_by_call"]["speculation_5_8_11_12"]) > 0
    assert len(out["rules_by_call"]["leakage_2_12"]) > 0
