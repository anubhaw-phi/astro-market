"""Tests for Bug 3: GET /api/v1/panchang/export across all modes (day, month) and formats (csv, markdown)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.routes.panchang import get_app_db
from src.storage.app_db import AppDatabase


def test_panchang_export_day_csv_and_markdown(tmp_path):
    """Verify mode=day works for both csv and markdown (with and without kundali_id)."""
    db_path = tmp_path / "panchang_export.sqlite"
    temp_db = AppDatabase(str(db_path))
    kundali = temp_db.create_kundali(
        name="Test Native",
        local_datetime="1992-07-15T10:30:00",
        timezone="Asia/Kolkata",
        lat=26.9124,
        lon=75.7873,
        place_name="Jaipur",
        datetime_utc="1992-07-15T05:00:00+00:00",
    )

    app.dependency_overrides[get_app_db] = lambda: temp_db
    try:
        client = TestClient(app, raise_server_exceptions=True)

        # 1. day + csv (no kundali_id)
        r_csv = client.get(
            "/api/v1/panchang/export",
            params={
                "mode": "day",
                "date": "2026-12-08",
                "lat": 26.9124,
                "lon": 75.7873,
                "tz": "Asia/Kolkata",
                "format": "csv",
            },
        )
        assert r_csv.status_code == 200
        assert "text/csv" in r_csv.headers.get("content-type", "")
        assert "Panchanga Day Export - 2026-12-08" in r_csv.text
        assert "Limb,Name,Start/End (Local),Details" in r_csv.text

        # 2. day + markdown (no kundali_id)
        r_md = client.get(
            "/api/v1/panchang/export",
            params={
                "mode": "day",
                "date": "2026-12-08",
                "lat": 26.9124,
                "lon": 75.7873,
                "tz": "Asia/Kolkata",
                "format": "markdown",
            },
        )
        assert r_md.status_code == 200
        assert "text/markdown" in r_md.headers.get("content-type", "")
        assert "# Vedic Panchanga: 2026-12-08" in r_md.text
        assert "| Tithi |" in r_md.text

        # 3. day + csv with synthetic kundali_id
        r_k = client.get(
            "/api/v1/panchang/export",
            params={
                "mode": "day",
                "date": "2026-12-08",
                "lat": 26.9124,
                "lon": 75.7873,
                "tz": "Asia/Kolkata",
                "kundali_id": kundali["id"],
                "format": "csv",
            },
        )
        assert r_k.status_code == 200
        assert "Tithi," in r_k.text
    finally:
        app.dependency_overrides.clear()


def test_panchang_export_month_csv_and_markdown():
    """Verify mode=month works for both csv and markdown."""
    client = TestClient(app, raise_server_exceptions=True)

    r_csv = client.get(
        "/api/v1/panchang/export",
        params={
            "mode": "month",
            "year": 2026,
            "month": 12,
            "lat": 26.9124,
            "lon": 75.7873,
            "tz": "Asia/Kolkata",
            "format": "csv",
        },
    )
    assert r_csv.status_code == 200
    assert "text/csv" in r_csv.headers.get("content-type", "")
    assert "Panchanga Month Export - December 2026" in r_csv.text
    assert "Date,Weekday,Tithi,Nakshatra,Paksha" in r_csv.text

    r_md = client.get(
        "/api/v1/panchang/export",
        params={
            "mode": "month",
            "year": 2026,
            "month": 12,
            "lat": 26.9124,
            "lon": 75.7873,
            "tz": "Asia/Kolkata",
            "format": "markdown",
        },
    )
    assert r_md.status_code == 200
    assert "text/markdown" in r_md.headers.get("content-type", "")
    assert "# Vedic Calendar: December 2026" in r_md.text
    assert "| 2026-12-01 |" in r_md.text
