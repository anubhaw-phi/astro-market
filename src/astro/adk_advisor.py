"""Google ADK Kundali Analysis Agent wired to get_chart_facts and query_classical_rules."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dateutil import parser as dt_parser
from google.adk.agents import Agent

from src.api.dependencies import get_ephe_settings
from src.astro.chart_facts import build_rule_chart, get_chart_facts as _extract_chart_facts
from src.astro.core import AstroEngine, AstroState
from src.astro.rule_engine import query_classical_rules as _query_rules
from src.storage.app_db import AppDatabase, get_default_app_db_path

_PLAYBOOK_PATH = Path(__file__).resolve().parents[2] / "docs" / "adk_kundali_analysis_playbook_v0.1.md"


def load_playbook_part_a(playbook_path: str | Path = _PLAYBOOK_PATH) -> str:
    """Load Part A instruction from docs/adk_kundali_analysis_playbook_v0.1.md."""
    text = Path(playbook_path).read_text(encoding="utf-8")
    return text.strip()


def load_kundali_chart_state(kundali_id: str, db_path: str | None = None) -> AstroState:
    """Load a saved Kundali by ID and compute its AstroState."""
    db = AppDatabase(db_path or get_default_app_db_path())
    k = db.get_kundali(kundali_id)
    if not k:
        raise ValueError(f"Kundali not found: {kundali_id}")

    dt_utc = dt_parser.parse(k["datetime_utc"])
    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)

    ephe_path, allow_moshier = get_ephe_settings()
    engine = AstroEngine(ephe_path=ephe_path, allow_moshier=allow_moshier)
    return engine.get_state(
        dt_utc,
        lat=float(k["lat"]),
        lon=float(k["lon"]),
        ayanamsa_id=k.get("ayanamsa_id") or "lahiri_chitra_paksha",
        node_calc=k.get("node_calc") or "mean_node",
    )


def create_kundali_advisor(
    kundali_id: str,
    model: str = "gemini-2.5-flash",
    db_path: str | None = None,
) -> tuple[Agent, list[dict[str, Any]]]:
    """Create a single Google ADK Agent with bound chart_provider and structured tool-call logging."""
    chart_state = load_kundali_chart_state(kundali_id, db_path=db_path)
    tool_log: list[dict[str, Any]] = []

    def chart_provider() -> dict[str, Any]:
        return build_rule_chart(chart_state)

    def get_chart_facts(
        sections: list[str],
        gochar_date: str | None = None,
        bav_planets: list[str] | None = None,
        vargas: list[str] | None = None,
    ) -> dict[str, Any]:
        """Fetch structured, size-capped chart facts for the bound Kundali."""
        parsed_dt = dt_parser.parse(gochar_date) if gochar_date else None
        res = _extract_chart_facts(
            sections,
            chart_state,
            gochar_date=parsed_dt,
            bav_planets=bav_planets,
            vargas=vargas,
        )
        tool_log.append({
            "tool": "get_chart_facts",
            "args": {"sections": sections, "gochar_date": gochar_date},
            "facts_keys": list(res["facts"].keys()),
            "unavailable": res["unavailable"],
        })
        return res

    def query_classical_rules(
        filters: dict[str, Any],
        lang: str = "en",
        limit_direct: int = 8,
        limit_classical: int = 4,
        limit_context: int = 4,
    ) -> dict[str, Any]:
        """Query classical BPHS rules against the bound Kundali without exposing chart_provider."""
        res = _query_rules(
            filters=filters,
            lang=lang,
            limit_direct=limit_direct,
            limit_classical=limit_classical,
            limit_context=limit_context,
            chart_provider=chart_provider,
        )
        tool_log.append({
            "tool": "query_classical_rules",
            "args": {"filters": filters, "lang": lang},
            "rule_ids": [r["id"] for r in res["rules"]],
            "invalid_filters": res["invalid_filters"],
            "notice": res["notice"],
        })
        return res

    agent = Agent(
        name="kundali_advisor",
        model=model,
        instruction=load_playbook_part_a(),
        tools=[get_chart_facts, query_classical_rules],
    )
    return agent, tool_log


def run_trading_loss_playbook_session(
    kundali_id: str,
    db_path: str | None = None,
    gochar_date: str | None = "2026-12-10T09:00:00Z",
) -> dict[str, Any]:
    """Execute the A7 trading-loss tool sequence against the bound ADK advisor tools."""
    agent, tool_log = create_kundali_advisor(kundali_id, db_path=db_path)
    facts_fn, rules_fn = agent.tools[0], agent.tools[1]

    facts_res = facts_fn(
        sections=["lagna", "house_lords", "placements", "dignity", "shadbala", "vimshottari", "gochar", "ashtakavarga"],
        gochar_date=gochar_date,
    )
    r_spec = rules_fn(filters={"houses": [5, 8, 11, 12]}, lang="en")
    r_leak = rules_fn(filters={"houses": [2, 12]}, lang="en")
    r_dom = rules_fn(filters={"domains": ["finance", "obstacles"]}, lang="en")
    r_pl = rules_fn(filters={"planets": ["mercury", "rahu"]}, lang="en")

    return {
        "agent_name": agent.name,
        "tool_log": tool_log,
        "facts": facts_res["facts"],
        "rules_by_call": {
            "speculation_5_8_11_12": r_spec["rules"],
            "leakage_2_12": r_leak["rules"],
            "domains_finance_obstacles": r_dom["rules"],
            "planets_mercury_rahu": r_pl["rules"],
        },
    }
