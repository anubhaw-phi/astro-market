"""Tests for Bug 2: missing timezone import in src/api/routes/compare.py for naive datetimes."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.routes.compare import get_app_db
from src.storage.app_db import AppDatabase


def test_compare_route_handles_naive_datetime_utc(tmp_path):
    """Verify GET /api/v1/kundalis/compare handles naive datetime_utc (tzinfo is None) without NameError."""
    db_path = tmp_path / "compare_naive_tz.sqlite"
    temp_db = AppDatabase(str(db_path))
    ka = temp_db.create_kundali(
        name="Test Native A",
        local_datetime="1992-07-15T10:30:00",
        timezone="Asia/Kolkata",
        lat=26.9124,
        lon=75.7873,
        place_name="Jaipur",
        datetime_utc="1992-07-15T05:00:00",  # Naive ISO string -> dt_parser.parse yields tzinfo is None
    )
    kb = temp_db.create_kundali(
        name="Test Native B",
        local_datetime="1996-03-20T14:45:00",
        timezone="Asia/Kolkata",
        lat=19.0760,
        lon=72.8777,
        place_name="Mumbai",
        datetime_utc="1996-03-20T09:15:00",
    )
    # Force legacy naive datetime_utc strings in SQLite so dt_parser.parse yields tzinfo is None
    with temp_db._get_connection() as con:
        con.execute("UPDATE kundalis SET datetime_utc = '1992-07-15T05:00:00' WHERE id = ?", (ka["id"],))
        con.execute("UPDATE kundalis SET datetime_utc = '1996-03-20T09:15:00' WHERE id = ?", (kb["id"],))
        con.commit()

    app.dependency_overrides[get_app_db] = lambda: temp_db
    try:
        client = TestClient(app, raise_server_exceptions=True)
        res = client.get(
            "/api/v1/kundalis/compare",
            params={"kundali_a": ka["id"], "kundali_b": kb["id"], "as_of": "2024-06-15T12:00:00Z"},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["chart_a_summary"]["label"] == "Test Native A"
        assert body["chart_b_summary"]["label"] == "Test Native B"
        groups_by_id = {g["id"]: g for g in body["groups"]}
        panch_features = {r["feature"] for r in groups_by_id["panchanga_special"]["rows"]}
        transit_features = {r["feature"] for r in groups_by_id["transits"]["rows"]}
        assert "Chara Karaka Atmakaraka (AtK)" in panch_features
        assert "Arudha Lagna (AL) Sign" in panch_features
        assert "Sade Sati Status (as-of)" in transit_features
    finally:
        app.dependency_overrides.clear()
