"""Build the offline GeoNames SQLite + FTS5 database (data/places.db).

Usage:
    uv run python scripts/build_places_db.py --input cities1000.txt --admin1 admin1CodesASCII.txt --output data/places.db
"""

from __future__ import annotations

import argparse
import math
import os
import sqlite3
from pathlib import Path

SCHEMA_SQL = """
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
    population INTEGER NOT NULL DEFAULT 0
);
CREATE VIRTUAL TABLE places_fts USING fts5(
    name,
    asciiname,
    alternate_names,
    admin1,
    admin2,
    block_name,
    country_code,
    content='',
    tokenize='unicode61'
);
CREATE INDEX idx_places_name ON places(name);
CREATE INDEX idx_places_asciiname ON places(asciiname);
"""


def load_admin1_map(admin1_path: Path | None) -> dict[str, str]:
    """Load GeoNames admin1CodesASCII.txt mapping ('CC.ADMIN1' -> region name)."""
    if admin1_path is None or not admin1_path.exists():
        return {}
    mapping: dict[str, str] = {}
    with admin1_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            parts = line.rstrip("\r\n").split("\t")
            if len(parts) >= 2 and parts[0]:
                mapping[parts[0]] = parts[1]
    return mapping


def load_admin2_map(admin2_path: Path | None) -> dict[str, str]:
    """Load GeoNames admin2Codes.txt mapping ('CC.ADMIN1.ADMIN2' -> district name)."""
    if admin2_path is None or not admin2_path.exists():
        return {}
    mapping: dict[str, str] = {}
    with admin2_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            parts = line.rstrip("\r\n").split("\t")
            if len(parts) >= 2 and parts[0]:
                mapping[parts[0]] = parts[1]
    return mapping


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _collect_block_candidates(input_paths: list[Path]) -> dict[tuple[str, str], list[tuple[float, float, str]]]:
    """Collect PPLA3/PPLA4/ADM3 records grouped by (country_code, admin1_code) for block/tehsil fallback."""
    candidates: dict[tuple[str, str], list[tuple[float, float, str]]] = {}
    for cur_input in input_paths:
        with cur_input.open("r", encoding="utf-8") as fh:
            for line in fh:
                parts = line.rstrip("\r\n").split("\t")
                if len(parts) < 11:
                    continue
                if parts[7] not in ("PPLA3", "PPLA4", "ADM3"):
                    continue
                try:
                    lat = float(parts[4])
                    lon = float(parts[5])
                except ValueError:
                    continue
                key = (parts[8], parts[10])
                candidates.setdefault(key, []).append((lat, lon, parts[1]))
    return candidates


def _find_nearest_block(
    lat: float,
    lon: float,
    candidates: list[tuple[float, float, str]],
    max_km: float = 35.0,
) -> str | None:
    if not candidates:
        return None
    best_name: str | None = None
    best_dist = max_km
    for clat, clon, cname in candidates:
        # Quick bounding-box prefilter (~0.35 deg ~ 38 km)
        if abs(clat - lat) > 0.4 or abs(clon - lon) > 0.4:
            continue
        d = _haversine_km(lat, lon, clat, clon)
        if d <= best_dist:
            best_dist = d
            best_name = cname
    return best_name


def build_places_db(
    input_path: Path | list[Path],
    output_path: Path,
    admin1_path: Path | None = None,
    admin2_path: Path | None = None,
    min_population: int = 0,
    batch_size: int = 5000,
) -> int:
    """Parse one or more GeoNames tab-delimited dumps (feature_class == 'P') and atomically write places.db."""
    input_paths = [input_path] if isinstance(input_path, Path) else list(input_path)
    for p in input_paths:
        if not p.exists():
            raise FileNotFoundError(f"GeoNames input file not found: {p}")

    admin1_map = load_admin1_map(admin1_path)
    admin2_map = load_admin2_map(admin2_path)
    block_candidates = _collect_block_candidates(input_paths)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.with_suffix(output_path.suffix + ".tmp")
    if tmp_path.exists():
        tmp_path.unlink()

    inserted = 0
    seen_ids: set[int] = set()
    places_batch: list[tuple[int, str, str, str | None, str | None, str | None, str, float, float, str, int]] = []
    fts_batch: list[tuple[int, str, str, str, str, str, str, str]] = []

    try:
        con = sqlite3.connect(str(tmp_path))
        con.executescript(SCHEMA_SQL)

        for cur_input in input_paths:
            with cur_input.open("r", encoding="utf-8") as fh:
                for line in fh:
                    parts = line.rstrip("\r\n").split("\t")
                    if len(parts) < 18:
                        continue
                    if parts[6] != "P":
                        continue
                    try:
                        geonameid = int(parts[0])
                        if geonameid in seen_ids:
                            continue
                        name = parts[1]
                        asciiname = parts[2] or name
                        alternatenames = parts[3]
                        lat = float(parts[4])
                        lon = float(parts[5])
                        country_code = parts[8]
                        admin1_code = parts[10]
                        admin2_code = parts[11]
                        population = int(parts[14] or 0)
                        tz = parts[17] or "UTC"
                    except (ValueError, IndexError):
                        continue

                    if population < min_population:
                        continue

                    seen_ids.add(geonameid)
                    admin1_name = admin1_map.get(f"{country_code}.{admin1_code}") or (admin1_code or None)
                    admin2_name = admin2_map.get(f"{country_code}.{admin1_code}.{admin2_code}") or None
                    block_name = None
                    if not admin2_name:
                        block_name = _find_nearest_block(
                            lat,
                            lon,
                            block_candidates.get((country_code, admin1_code), []),
                            max_km=35.0,
                        )
                    places_batch.append(
                        (
                            geonameid,
                            name,
                            asciiname,
                            admin1_name,
                            admin2_name,
                            block_name,
                            country_code,
                            lat,
                            lon,
                            tz,
                            population,
                        )
                    )
                    fts_batch.append(
                        (
                            geonameid,
                            name,
                            asciiname,
                            alternatenames,
                            admin1_name or "",
                            admin2_name or "",
                            block_name or "",
                            country_code,
                        )
                    )

                    if len(places_batch) >= batch_size:
                        con.executemany(
                            "INSERT OR REPLACE INTO places VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                            places_batch,
                        )
                        con.executemany(
                            "INSERT INTO places_fts(rowid, name, asciiname, alternate_names, admin1, admin2, block_name, country_code) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            fts_batch,
                        )
                        inserted += len(places_batch)
                        places_batch.clear()
                        fts_batch.clear()

        if places_batch:
            con.executemany(
                "INSERT OR REPLACE INTO places VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                places_batch,
            )
            con.executemany(
                "INSERT INTO places_fts(rowid, name, asciiname, alternate_names, admin1, admin2, block_name, country_code) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                fts_batch,
            )
            inserted += len(places_batch)

        con.commit()
        con.close()
        os.replace(tmp_path, output_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise

    return inserted


def main() -> None:
    parser = argparse.ArgumentParser(description="Build offline GeoNames SQLite + FTS5 places.db")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", type=Path, help="Path to a single GeoNames cities*.txt dump")
    group.add_argument("--inputs", nargs="+", type=Path, help="Paths to multiple GeoNames dumps (e.g. IN.txt cities500.txt)")
    parser.add_argument("--output", default=Path("data/places.db"), type=Path, help="Output SQLite DB path")
    parser.add_argument("--admin1", default=None, type=Path, help="Optional path to admin1CodesASCII.txt")
    parser.add_argument("--admin2", default=None, type=Path, help="Optional path to admin2Codes.txt")
    parser.add_argument("--min-population", default=0, type=int, help="Minimum population filter (default: 0)")
    args = parser.parse_args()

    inputs = [args.input] if args.input is not None else args.inputs
    count = build_places_db(
        input_path=inputs,
        output_path=args.output,
        admin1_path=args.admin1,
        admin2_path=args.admin2,
        min_population=args.min_population,
    )
    print(f"Built {args.output} with {count} places.")


if __name__ == "__main__":
    main()
