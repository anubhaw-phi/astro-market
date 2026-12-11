"""Tests for hybrid place search (local SQLite DB, online Photon fallback, auto mode)."""

import io
import json
import sqlite3
from pathlib import Path
from unittest.mock import patch

import pytest

from src.storage.places_db import PlacesDatabase


def _create_sample_db(db_path: Path) -> None:
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE places (
            geonameid INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            asciiname TEXT NOT NULL,
            admin1 TEXT,
            country_code TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            timezone TEXT NOT NULL,
            population INTEGER NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE places_fts USING fts5(
            name, asciiname, admin1, country_code,
            content='places', content_rowid='geonameid'
        )
        """
    )
    rows = [
        (1279233, "Ahmedabad", "Ahmedabad", "Gujarat", "IN", 23.0225, 72.5714, "Asia/Kolkata", 5577940),
        (1275004, "Kolkata", "Kolkata", "West Bengal", "IN", 22.5726, 88.3639, "Asia/Kolkata", 4631392),
    ]
    conn.executemany(
        "INSERT INTO places VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.execute("INSERT INTO places_fts(places_fts) VALUES('rebuild')")
    conn.commit()
    conn.close()


def _mock_photon_response(features):
    payload = json.dumps({"type": "FeatureCollection", "features": features}).encode("utf-8")
    resp = io.BytesIO(payload)
    resp.__enter__ = lambda s: s
    resp.__exit__ = lambda s, *args: None
    return resp


def test_local_mode_returns_local_source(tmp_path: Path):
    db_path = tmp_path / "places.db"
    _create_sample_db(db_path)
    db = PlacesDatabase(str(db_path))

    results = db.search_places("Ahmedabad", limit=10, mode="local")
    assert len(results) == 1
    assert results[0]["name"] == "Ahmedabad"
    assert results[0]["source"] == "local"


def test_local_mode_missing_db_raises(tmp_path: Path):
    db = PlacesDatabase(str(tmp_path / "missing.db"))
    with pytest.raises(FileNotFoundError):
        db.search_places("Ahmedabad", mode="local")


def test_online_mode_parses_photon_geojson(tmp_path: Path):
    db = PlacesDatabase(str(tmp_path / "missing.db"))
    features = [
        {
            "geometry": {"coordinates": [72.5028, 23.0497]},
            "properties": {
                "osm_id": 123456,
                "name": "Thaltej",
                "state": "Gujarat",
                "countrycode": "in",
            },
        }
    ]
    with patch("urllib.request.urlopen", return_value=_mock_photon_response(features)):
        results = db.search_places("Thaltej", limit=5, mode="online")

    assert len(results) == 1
    assert results[0]["name"] == "Thaltej"
    assert results[0]["admin1"] == "Gujarat"
    assert results[0]["country_code"] == "IN"
    assert results[0]["timezone"] == "Asia/Kolkata"
    assert results[0]["source"] == "online"


def test_auto_mode_falls_back_and_deduplicates(tmp_path: Path):
    db_path = tmp_path / "places.db"
    _create_sample_db(db_path)
    db = PlacesDatabase(str(db_path))

    # Local returns 1 result (< 3), so auto queries online and deduplicates Ahmedabad
    features = [
        {
            "geometry": {"coordinates": [72.5714, 23.0225]},
            "properties": {
                "osm_id": 999,
                "name": "Ahmedabad",
                "state": "Gujarat",
                "countrycode": "in",
            },
        },
        {
            "geometry": {"coordinates": [72.5028, 23.0497]},
            "properties": {
                "osm_id": 1000,
                "name": "Ahmedabad Cantonment",
                "state": "Gujarat",
                "countrycode": "in",
            },
        },
    ]
    with patch("urllib.request.urlopen", return_value=_mock_photon_response(features)):
        results = db.search_places("Ahmedabad", limit=10, mode="auto")

    assert len(results) == 2
    assert results[0]["source"] == "local"
    assert results[1]["name"] == "Ahmedabad Cantonment"
    assert results[1]["source"] == "online"


def test_multimatch_village_with_admin2_block_and_disambiguation(tmp_path: Path):
    db_path = tmp_path / "places_ext.db"
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE places (
            geonameid INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            asciiname TEXT NOT NULL,
            admin1 TEXT,
            admin2 TEXT,
            block_name TEXT,
            country_code TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            timezone TEXT NOT NULL,
            population INTEGER NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE VIRTUAL TABLE places_fts USING fts5(
            name, asciiname, admin1, admin2, block_name, country_code,
            content='places', content_rowid='geonameid'
        )
        """
    )
    rows = [
        (1, "Tarkulwa", "Tarkulwa", "Uttar Pradesh", "Deoria", None, "IN", 26.6305, 83.8966, "Asia/Kolkata", 500),
        (2, "Tarkulwa", "Tarkulwa", "Uttar Pradesh", None, "Captainganj", "IN", 26.9500, 83.7800, "Asia/Kolkata", 300),
        (3, "Tarkulwa", "Tarkulwa", "Uttar Pradesh", None, None, "IN", 27.1309, 83.5414, "Asia/Kolkata", 200),
        (4, "Tarkulwa", "Tarkulwa", "Uttar Pradesh", None, None, "IN", 26.9300, 83.0700, "Asia/Kolkata", 100),
    ]
    conn.executemany("INSERT INTO places VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", rows)
    conn.execute("INSERT INTO places_fts(places_fts) VALUES('rebuild')")
    conn.commit()
    conn.close()

    db = PlacesDatabase(str(db_path))
    results = db.search_places("Tarkulwa", limit=10, mode="local")
    assert len(results) == 4
    assert results[0]["display_name"] == "Tarkulwa, Deoria, Uttar Pradesh, IN"
    assert results[1]["display_name"] == "Tarkulwa, Captainganj, Uttar Pradesh, IN"
    assert results[2]["display_name"] == "Tarkulwa, Uttar Pradesh, IN (27.13°N, 83.54°E)"
    assert results[3]["display_name"] == "Tarkulwa, Uttar Pradesh, IN (26.93°N, 83.07°E)"

