"""Tests enforcing Swiss Ephemeris file presence, health output, and loud failures."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from src.api.main import app
from src.astro.adapter import EphemerisMissingError
from src.astro.core import AstroEngine


def test_ephemeris_missing_allow_moshier_false_raises_on_startup(tmp_path, monkeypatch):
    """(a) Missing ephe files + ALLOW_MOSHIER=false must raise EphemerisMissingError on startup."""
    empty_dir = tmp_path / "missing_ephe"
    empty_dir.mkdir()
    monkeypatch.setenv("EPHE_PATH", str(empty_dir))
    monkeypatch.setenv("ALLOW_MOSHIER", "false")

    with pytest.raises(EphemerisMissingError) as exc_info:
        with TestClient(app):
            pass

    msg = str(exc_info.value)
    assert "download_ephemeris.py" in msg
    assert "ALLOW_MOSHIER=true" in msg


def test_health_missing_ephe_allow_moshier_true_reports_moshier(tmp_path, monkeypatch):
    """(b) Missing ephe files + ALLOW_MOSHIER=true must report ephemeris_mode == 'moshier'."""
    empty_dir = tmp_path / "missing_ephe"
    empty_dir.mkdir()
    monkeypatch.setenv("EPHE_PATH", str(empty_dir))
    monkeypatch.setenv("ALLOW_MOSHIER", "true")

    with TestClient(app) as client:
        res = client.get("/api/v1/health")

    assert res.status_code == 200
    body = res.json()
    assert body["ephemeris_mode"] == "moshier"
    assert body["ephe_path"] == empty_dir.as_posix()
    assert body["ephe_files"] == {
        "sepl_18.se1": False,
        "semo_18.se1": False,
        "seas_18.se1": False,
    }


def test_health_files_present_reports_swiss_files(monkeypatch):
    """(c) Present data/ephe files + ALLOW_MOSHIER=false must report 'swiss_files'."""
    monkeypatch.setenv("EPHE_PATH", "data/ephe")
    monkeypatch.setenv("ALLOW_MOSHIER", "false")

    with TestClient(app) as client:
        res = client.get("/api/v1/health")

    assert res.status_code == 200
    body = res.json()
    assert body["ephemeris_mode"] == "swiss_files"
    assert body["ephe_path"] == "data/ephe"
    assert body["ephe_files"] == {
        "sepl_18.se1": True,
        "semo_18.se1": True,
        "seas_18.se1": True,
    }


def test_route_missing_ephe_allow_moshier_false_fails_loudly(tmp_path, monkeypatch):
    """(d) Calling a calculation route with missing ephe + ALLOW_MOSHIER=false must fail loudly."""
    empty_dir = tmp_path / "missing_ephe"
    empty_dir.mkdir()
    monkeypatch.setenv("EPHE_PATH", str(empty_dir))
    monkeypatch.setenv("ALLOW_MOSHIER", "false")

    client = TestClient(app, raise_server_exceptions=True)
    with pytest.raises(EphemerisMissingError):
        client.post(
            "/api/v1/chart",
            json={
                "datetime_str": "1992-07-15 10:30:00",
                "latitude": 26.9124,
                "longitude": 75.7873,
                "timezone": "Asia/Kolkata",
            },
        )


def test_normal_suite_runs_in_swiss_files_mode(monkeypatch):
    """Normal test engine and health check must run in Swiss files mode, not Moshier fallback."""
    monkeypatch.setenv("EPHE_PATH", "data/ephe")
    monkeypatch.setenv("ALLOW_MOSHIER", "false")

    engine = AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    assert engine.adapter.ephemeris_mode == "swieph"

    state = engine.get_state(
        datetime(1992, 7, 15, 5, 0, tzinfo=timezone.utc),
        lat=26.9124,
        lon=75.7873,
    )
    assert state.ephemeris_mode == "swieph"

    with TestClient(app) as client:
        health = client.get("/api/v1/health").json()
    assert health["ephemeris_mode"] == "swiss_files"
