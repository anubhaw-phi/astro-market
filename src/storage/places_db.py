"""Offline Place Search service using GeoNames SQLite database and timezonefinder.

Provides:
- Fast prefix and substring autocomplete over 170k+ cities (population > 1000)
- Region names from admin1CodesASCII
- Timezone directly from GeoNames
- Fallback to TimezoneFinder for arbitrary coordinates
"""

import json
import math
import os
import re
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Literal, Optional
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

    def search_places(
        self,
        query: str,
        limit: int = 20,
        mode: Literal["auto", "local", "online"] = "auto",
    ) -> List[Dict[str, Any]]:
        """Searches places using local SQLite FTS5, Photon online geocoder, or hybrid auto mode."""
        q = query.strip()
        if not q or len(q) < 2:
            return []

        if mode == "local":
            return self._disambiguate_display_names(self._dedupe_nearby(self._search_local(q, limit=limit * 2))[:limit])
        if mode == "online":
            return self._disambiguate_display_names(self._dedupe_nearby(self._search_online(q, limit=limit * 2))[:limit])

        # mode == "auto"
        local_results: List[Dict[str, Any]] = []
        if os.path.exists(self.db_path):
            local_results = self._dedupe_nearby(self._search_local(q, limit=limit * 2))

        if len(local_results) >= 3:
            return self._disambiguate_display_names(local_results[:limit])

        online_results = self._search_online(q, limit=limit)
        if not online_results:
            return self._disambiguate_display_names(local_results[:limit])

        return self._disambiguate_display_names(self._dedupe_nearby(local_results + online_results)[:limit])

    @staticmethod
    def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371.0
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    def _dedupe_nearby(self, results: List[Dict[str, Any]], radius_km: float = 10.0) -> List[Dict[str, Any]]:
        """Deduplicate entries with identical (name, admin1, country_code) within radius_km."""
        kept: List[Dict[str, Any]] = []
        for item in results:
            key = (
                (item.get("name") or "").strip().lower(),
                (item.get("admin1") or "").strip().lower(),
                (item.get("country_code") or "").strip().lower(),
            )
            lat = float(item.get("latitude", 0.0))
            lon = float(item.get("longitude", 0.0))
            is_dup = False
            for prev in kept:
                prev_key = (
                    (prev.get("name") or "").strip().lower(),
                    (prev.get("admin1") or "").strip().lower(),
                    (prev.get("country_code") or "").strip().lower(),
                )
                if key == prev_key and self._haversine_km(lat, lon, float(prev.get("latitude", 0.0)), float(prev.get("longitude", 0.0))) <= radius_km:
                    is_dup = True
                    break
            if not is_dup:
                kept.append(item)
        return kept

    @staticmethod
    def _format_display_name(d: Dict[str, Any]) -> str:
        parts: List[str] = []
        seen_lower: set[str] = set()
        for raw in (d.get("name"), d.get("block_name"), d.get("admin2"), d.get("admin1"), d.get("country_code")):
            val = (raw or "").strip()
            if not val:
                continue
            low = val.lower()
            if low in seen_lower:
                continue
            seen_lower.add(low)
            parts.append(val)
        return ", ".join(parts)

    @staticmethod
    def _disambiguate_display_names(results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        counts: Dict[str, int] = {}
        for r in results:
            dn = r.get("display_name") or ""
            counts[dn] = counts.get(dn, 0) + 1
        for r in results:
            dn = r.get("display_name") or ""
            if counts.get(dn, 0) > 1:
                lat = float(r.get("latitude", 0.0))
                lon = float(r.get("longitude", 0.0))
                ns = "N" if lat >= 0 else "S"
                ew = "E" if lon >= 0 else "W"
                r["display_name"] = f"{dn} ({abs(lat):.2f}°{ns}, {abs(lon):.2f}°{ew})"
        return results

    def _search_local(self, q: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Searches local SQLite places.db by prefix or substring, ranked by population."""
        clean_terms = re.findall(r"\w+", q)
        if not clean_terms:
            return []

        fts_query = " ".join(f'"{term}"*' for term in clean_terms)

        with self._get_connection() as con:
            cols = {row[1] for row in con.execute("PRAGMA table_info(places)").fetchall()}
            has_ext = "admin2" in cols and "block_name" in cols
            ext_select = "p.admin2, p.block_name," if has_ext else "NULL AS admin2, NULL AS block_name,"
            ext_plain = "admin2, block_name," if has_ext else "NULL AS admin2, NULL AS block_name,"

            sql = f"""
            SELECT p.geonameid, p.name, p.asciiname, p.admin1, {ext_select} p.country_code,
                   p.latitude, p.longitude, p.timezone, p.population
            FROM places_fts f
            JOIN places p ON f.rowid = p.geonameid
            WHERE places_fts MATCH ?
            ORDER BY p.population DESC
            LIMIT ?
            """
            try:
                rows = con.execute(sql, (fts_query, min(max(1, limit), 100))).fetchall()
            except sqlite3.OperationalError:
                like_pattern = f"%{clean_terms[0]}%"
                fallback_sql = f"""
                SELECT geonameid, name, asciiname, admin1, {ext_plain} country_code,
                       latitude, longitude, timezone, population
                FROM places
                WHERE name LIKE ? OR asciiname LIKE ?
                ORDER BY population DESC
                LIMIT ?
                """
                rows = con.execute(fallback_sql, (like_pattern, like_pattern, limit)).fetchall()

            results = []
            for r in rows:
                d = dict(r)
                d["display_name"] = self._format_display_name(d)
                d["source"] = "local"
                results.append(d)
            return results

    def _search_online(self, q: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Queries Photon (Komoot/OSM) geocoder API and maps GeoJSON features into PlaceResponse shape."""
        params: Dict[str, Any] = {"q": q, "limit": min(max(1, limit), 50)}
        if "," not in q:
            params["lat"] = 22.5
            params["lon"] = 79.0

        url = f"https://photon.komoot.io/api?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "astro-market/1.0 (jyotisha-workbench)"},
        )
        try:
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            return []

        features = payload.get("features") or []
        results: List[Dict[str, Any]] = []
        for feat in features:
            geom = feat.get("geometry") or {}
            coords = geom.get("coordinates") or []
            if len(coords) < 2:
                continue
            lon, lat = float(coords[0]), float(coords[1])
            props = feat.get("properties") or {}
            name = props.get("name") or props.get("city") or props.get("town") or props.get("village")
            if not name:
                continue
            admin1 = props.get("state") or props.get("county") or None
            country_code = (props.get("countrycode") or "").upper() or (props.get("country") or "")
            osm_id = props.get("osm_id")
            geonameid = -abs(int(osm_id)) if isinstance(osm_id, int) else None
            tz = self.get_timezone_for_coordinates(lat, lon)

            parts = [name]
            if admin1:
                parts.append(admin1)
            if country_code:
                parts.append(country_code)

            results.append(
                {
                    "geonameid": geonameid,
                    "name": name,
                    "asciiname": name,
                    "admin1": admin1,
                    "country_code": country_code,
                    "latitude": lat,
                    "longitude": lon,
                    "timezone": tz,
                    "population": 0,
                    "display_name": ", ".join(parts),
                    "source": "online",
                }
            )
            if len(results) >= limit:
                break
        return results

    def get_timezone_for_coordinates(self, lat: float, lon: float) -> str:
        """Resolves IANA timezone identifier for arbitrary latitude and longitude."""
        tf = self._get_timezone_finder()
        tz = tf.timezone_at(lat=lat, lng=lon)
        return tz or "UTC"
