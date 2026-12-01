"""Offline Place Search service using GeoNames SQLite database and timezonefinder.

Provides:
- Fast prefix and substring autocomplete over 170k+ cities (population > 1000)
- Region names from admin1CodesASCII
- Timezone directly from GeoNames
- Fallback to TimezoneFinder for arbitrary coordinates
"""

import os
import re
import sqlite3
from pathlib import Path
from typing import List, Dict, Optional, Any
from timezonefinder import TimezoneFinder


def get_default_places_db_path() -> Path:
    return Path(os.environ.get("PLACES_DB_PATH", "data/places.db"))


class PlacesDatabase:
    """Manages offline place search queries against bundled GeoNames SQLite database."""

    def __init__(self, db_path: Optional[Path | str] = None):
        self.db_path = Path(db_path) if db_path is not None else get_default_places_db_path()
        self._tf: Optional[TimezoneFinder] = None

    def _get_connection(self) -> sqlite3.Connection:
        if not self.db_path.exists():
            raise FileNotFoundError(
                f"Places database '{self.db_path}' not found. Run 'scripts/build_places_db.py' to generate it."
            )
        con = sqlite3.connect(f"file:{self.db_path.resolve()}?mode=ro", uri=True, timeout=5.0)
        con.row_factory = sqlite3.Row
        return con

    def _get_timezone_finder(self) -> TimezoneFinder:
        if self._tf is None:
            self._tf = TimezoneFinder()
        return self._tf

    def search_places(self, query: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Searches places by prefix or substring, returning results ranked by population."""
        q = query.strip()
        if not q or len(q) < 2:
            return []

        # Sanitize query for FTS5 (allow alphanumeric, spaces, and hyphens)
        clean_terms = re.findall(r"\w+", q)
        if not clean_terms:
            return []

        fts_query = " ".join(f'"{term}"*' for term in clean_terms)

        sql = """
        SELECT p.geonameid, p.name, p.asciiname, p.admin1, p.country_code,
               p.latitude, p.longitude, p.timezone, p.population
        FROM places_fts f
        JOIN places p ON f.rowid = p.geonameid
        WHERE places_fts MATCH ?
        ORDER BY p.population DESC
        LIMIT ?
        """

        try:
            with self._get_connection() as con:
                rows = con.execute(sql, (fts_query, min(max(1, limit), 100))).fetchall()
                results = []
                for r in rows:
                    d = dict(r)
                    parts = [d["name"]]
                    if d.get("admin1"):
                        parts.append(d["admin1"])
                    parts.append(d["country_code"])
                    d["display_name"] = ", ".join(parts)
                    results.append(d)
                return results
        except sqlite3.OperationalError:
            # Fallback to standard LIKE if FTS fails
            like_pattern = f"%{clean_terms[0]}%"
            fallback_sql = """
            SELECT geonameid, name, asciiname, admin1, country_code,
                   latitude, longitude, timezone, population
            FROM places
            WHERE name LIKE ? OR asciiname LIKE ?
            ORDER BY population DESC
            LIMIT ?
            """
            with self._get_connection() as con:
                rows = con.execute(fallback_sql, (like_pattern, like_pattern, limit)).fetchall()
                results = []
                for r in rows:
                    d = dict(r)
                    parts = [d["name"]]
                    if d.get("admin1"):
                        parts.append(d["admin1"])
                    parts.append(d["country_code"])
                    d["display_name"] = ", ".join(parts)
                    results.append(d)
                return results

    def get_timezone_for_coordinates(self, lat: float, lon: float) -> str:
        """Resolves IANA timezone identifier for arbitrary latitude and longitude."""
        tf = self._get_timezone_finder()
        tz = tf.timezone_at(lat=lat, lng=lon)
        return tz or "UTC"
