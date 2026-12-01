"""SQLite Application Database for Kundali Profiles, Folders, and Tags.

Provides:
- Schema initialization (portable to PostgreSQL) with column migrations
- Environment-configured database path (APP_DB_PATH)
- Server derivation of UTC datetime from local_datetime + place + historical timezone table
- Verification of client UTC drift (reject if >1s)
- Lat (-90..90), Lon (-180..180), and Date (1800..2400) validations
- Complete CRUD for Kundalis, Folders (cascade or detach), and Tags
- Duplicate functionality
- JSON import (idempotent, no duplicates) and export
- Atomic zero-downtime hot backup and safe restore with pre-restore checkpoint
"""

import os
import sqlite3
import json
import uuid
import shutil
from datetime import datetime, timezone as dt_timezone
from pathlib import Path
from typing import List, Dict, Optional, Any, Tuple

from src.astro.time_utils import resolve_timezone_and_utc


def get_default_app_db_path() -> Path:
    """Returns the application DB path, respecting APP_DB_PATH environment variable."""
    return Path(os.environ.get("APP_DB_PATH", "data/app.db"))


DEFAULT_APP_DB_PATH = get_default_app_db_path()

APP_DB_SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS folders (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    parent_id VARCHAR(64),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (parent_id) REFERENCES folders(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS tags (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(64) UNIQUE NOT NULL,
    color VARCHAR(32) NOT NULL DEFAULT '#6366f1'
);

CREATE TABLE IF NOT EXISTS kundalis (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    datetime_utc TIMESTAMP NOT NULL,
    local_datetime VARCHAR(64) NOT NULL,
    timezone VARCHAR(64) NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    lon DOUBLE PRECISION NOT NULL,
    place_name VARCHAR(255) NOT NULL,
    utc_offset_used VARCHAR(32) NOT NULL DEFAULT '+00:00:00',
    offset_source VARCHAR(32) NOT NULL DEFAULT 'manual',
    tz_rule_version VARCHAR(32) NOT NULL DEFAULT 'tzdata_2024b_v1',
    pre_1906_setting VARCHAR(32) NOT NULL DEFAULT 'local_mean_time',
    time_source TEXT,
    time_known BOOLEAN NOT NULL DEFAULT 1,
    gender VARCHAR(16) NOT NULL DEFAULT 'unspecified',
    notes TEXT DEFAULT '',
    ayanamsa_id VARCHAR(32) NOT NULL DEFAULT 'lahiri_chitra_paksha',
    node_calc VARCHAR(32) NOT NULL DEFAULT 'mean_node',
    folder_id VARCHAR(64),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (folder_id) REFERENCES folders(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS kundali_tags (
    kundali_id VARCHAR(64) NOT NULL,
    tag_id VARCHAR(64) NOT NULL,
    PRIMARY KEY (kundali_id, tag_id),
    FOREIGN KEY (kundali_id) REFERENCES kundalis(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS settings (
    key VARCHAR(64) PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trade_journals (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    kundali_id VARCHAR(64),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    total_trades INTEGER NOT NULL DEFAULT 0,
    discovery_count INTEGER NOT NULL DEFAULT 0,
    holdout_count INTEGER NOT NULL DEFAULT 0,
    date_from VARCHAR(64),
    date_to VARCHAR(64),
    FOREIGN KEY (kundali_id) REFERENCES kundalis(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS trades (
    id VARCHAR(64) PRIMARY KEY,
    journal_id VARCHAR(64) NOT NULL,
    symbol VARCHAR(64) NOT NULL,
    side VARCHAR(16) NOT NULL,
    qty DOUBLE PRECISION NOT NULL,
    entry_time TIMESTAMP NOT NULL,
    exit_time TIMESTAMP,
    entry_price DOUBLE PRECISION NOT NULL,
    exit_price DOUBLE PRECISION,
    pnl DOUBLE PRECISION NOT NULL,
    holding_time_min DOUBLE PRECISION NOT NULL,
    is_holdout BOOLEAN NOT NULL DEFAULT 0,
    
    -- Behavioural features
    hour_of_day INTEGER NOT NULL,
    weekday INTEGER NOT NULL,
    holding_category VARCHAR(32) NOT NULL,
    size_category VARCHAR(32) NOT NULL,
    trades_since_loss INTEGER NOT NULL,
    
    -- Astrological features (attached at entry_time for kundali)
    moon_nakshatra_id INTEGER,
    moon_nakshatra_name VARCHAR(64),
    tithi_idx INTEGER,
    tithi_name VARCHAR(64),
    tithi_paksha VARCHAR(16),
    vara_idx INTEGER,
    vara_name VARCHAR(32),
    hora_lord VARCHAR(32),
    running_md VARCHAR(32),
    running_ad VARCHAR(32),
    running_pd VARCHAR(32),
    saturn_house_moon INTEGER,
    saturn_house_lagna INTEGER,
    jupiter_house_moon INTEGER,
    jupiter_house_lagna INTEGER,
    mars_house_moon INTEGER,
    mars_house_lagna INTEGER,
    rahu_house_moon INTEGER,
    rahu_house_lagna INTEGER,
    sade_sati_status VARCHAR(32),
    raw_json TEXT,
    FOREIGN KEY (journal_id) REFERENCES trade_journals(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_kundalis_name ON kundalis(name);
CREATE INDEX IF NOT EXISTS idx_kundalis_folder ON kundalis(folder_id);
CREATE INDEX IF NOT EXISTS idx_trades_journal ON trades(journal_id);
CREATE INDEX IF NOT EXISTS idx_trades_entry ON trades(entry_time);
"""


class AppDatabase:
    """Manages the application SQLite database for Kundali workbench entities."""

    def __init__(self, db_path: Optional[Path | str] = None):
        if db_path is None:
            self.db_path = get_default_app_db_path()
        else:
            self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        con = sqlite3.connect(str(self.db_path), timeout=10.0)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON;")
        con.execute("PRAGMA journal_mode = WAL;")
        return con

    def _init_db(self):
        with self._get_connection() as con:
            con.executescript(APP_DB_SCHEMA)
            # Automatic schema migration for new columns if table existed
            columns = {row["name"] for row in con.execute("PRAGMA table_info(kundalis)").fetchall()}
            if "utc_offset_used" not in columns:
                con.execute("ALTER TABLE kundalis ADD COLUMN utc_offset_used VARCHAR(32) DEFAULT '+00:00:00';")
            if "offset_source" not in columns:
                con.execute("ALTER TABLE kundalis ADD COLUMN offset_source VARCHAR(32) DEFAULT 'manual';")
            if "tz_rule_version" not in columns:
                con.execute("ALTER TABLE kundalis ADD COLUMN tz_rule_version VARCHAR(32) DEFAULT 'tzdata_2024b_v1';")
            if "pre_1906_setting" not in columns:
                con.execute("ALTER TABLE kundalis ADD COLUMN pre_1906_setting VARCHAR(32) DEFAULT 'local_mean_time';")
            if "time_source" not in columns:
                con.execute("ALTER TABLE kundalis ADD COLUMN time_source TEXT;")

    def _validate_and_derive_utc(
        self,
        local_datetime: str,
        timezone_str: str,
        place_name: str,
        lat: float,
        lon: float,
        client_datetime_utc: Optional[str] = None,
        pre_1906_setting: str = "local_mean_time",
    ) -> Tuple[str, str, str]:
        """Validates ranges and derives authoritative UTC datetime and timezone source."""
        # Validate coordinates
        if not (-90.0 <= lat <= 90.0):
            raise ValueError(f"Latitude {lat} must be between -90.0 and +90.0.")
        if not (-180.0 <= lon <= 180.0):
            raise ValueError(f"Longitude {lon} must be between -180.0 and +180.0.")

        # Parse local datetime
        try:
            dt_naive = datetime.fromisoformat(local_datetime.replace(" ", "T"))
        except Exception as e:
            raise ValueError(f"Invalid local_datetime format '{local_datetime}': {e}")

        # Validate date range 1800 - 2400
        if not (1800 <= dt_naive.year <= 2400):
            raise ValueError(f"Year {dt_naive.year} is outside allowable range [1800, 2400].")

        # Derive UTC via historical/modern timezone engine
        derived_utc, utc_offset_used, offset_source = resolve_timezone_and_utc(
            dt_naive=dt_naive,
            tz_name=timezone_str,
            place_name=place_name,
            pre_1906_setting=pre_1906_setting,
            lon=lon,
        )

        # Drift check if client supplied datetime_utc
        if client_datetime_utc:
            try:
                client_dt = datetime.fromisoformat(client_datetime_utc.replace("Z", "+00:00"))
                if client_dt.tzinfo is None:
                    client_dt = client_dt.replace(tzinfo=dt_timezone.utc)
                drift_s = abs((client_dt - derived_utc).total_seconds())
                if drift_s > 1.0:
                    raise ValueError(
                        f"Client datetime_utc '{client_datetime_utc}' drifts by {drift_s:.2f}s "
                        f"from server-derived UTC '{derived_utc.isoformat()}' (max allowed drift: 1s)."
                    )
            except ValueError as ve:
                raise ve
            except Exception as e:
                raise ValueError(f"Invalid client datetime_utc '{client_datetime_utc}': {e}")

        return derived_utc.isoformat(), utc_offset_used, offset_source

    # ---------------------------------------------------------
    # Kundali CRUD Operations
    # ---------------------------------------------------------

    def create_kundali(
        self,
        name: str,
        local_datetime: str,
        timezone: str,
        lat: float,
        lon: float,
        place_name: str,
        datetime_utc: Optional[str] = None,
        utc_offset_used: Optional[str] = None,
        offset_source: Optional[str] = None,
        time_known: bool = True,
        gender: str = "unspecified",
        notes: str = "",
        ayanamsa_id: str = "lahiri_chitra_paksha",
        node_calc: str = "mean_node",
        folder_id: Optional[str] = None,
        tag_ids: Optional[List[str]] = None,
        kundali_id: Optional[str] = None,
        tz_rule_version: str = "tzdata_2024b_v1",
        pre_1906_setting: str = "local_mean_time",
        time_source: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Creates a new Kundali record with server-derived UTC and validation."""
        # Validate and derive UTC
        derived_utc, derived_offset, derived_source = self._validate_and_derive_utc(
            local_datetime=local_datetime,
            timezone_str=timezone,
            place_name=place_name,
            lat=lat,
            lon=lon,
            client_datetime_utc=datetime_utc,
            pre_1906_setting=pre_1906_setting,
        )
        final_utc = derived_utc
        final_offset = utc_offset_used or derived_offset
        final_source = offset_source or derived_source

        kid = kundali_id or str(uuid.uuid4())
        now_iso = datetime.now(dt_timezone.utc).isoformat()

        with self._get_connection() as con:
            con.execute(
                """
                INSERT INTO kundalis (
                    id, name, datetime_utc, local_datetime, timezone,
                    lat, lon, place_name, utc_offset_used, offset_source,
                    tz_rule_version, pre_1906_setting, time_source,
                    time_known, gender, notes,
                    ayanamsa_id, node_calc, folder_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    kid, name, final_utc, local_datetime, timezone,
                    lat, lon, place_name, final_offset, final_source,
                    tz_rule_version, pre_1906_setting, time_source,
                    1 if time_known else 0,
                    gender, notes, ayanamsa_id, node_calc, folder_id,
                    now_iso, now_iso
                ),
            )
            if tag_ids:
                for tid in set(tag_ids):
                    con.execute(
                        "INSERT OR IGNORE INTO kundali_tags (kundali_id, tag_id) VALUES (?, ?)",
                        (kid, tid),
                    )

        return self.get_kundali(kid)  # type: ignore

    def get_kundali(self, kundali_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves a single Kundali by ID, including associated tags."""
        with self._get_connection() as con:
            row = con.execute("SELECT * FROM kundalis WHERE id = ?", (kundali_id,)).fetchone()
            if not row:
                return None
            k_dict = dict(row)
            k_dict["time_known"] = bool(k_dict["time_known"])

            # Fetch tags
            tags_rows = con.execute(
                """
                SELECT t.id, t.name, t.color
                FROM tags t
                JOIN kundali_tags kt ON t.id = kt.tag_id
                WHERE kt.kundali_id = ?
                """,
                (kundali_id,),
            ).fetchall()
            k_dict["tags"] = [dict(t) for t in tags_rows]
            return k_dict

    def list_kundalis(
        self,
        search: Optional[str] = None,
        folder_id: Optional[str] = None,
        tag_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Dict[str, Any]]:
        """Lists Kundalis with optional search and folder/tag filters."""
        query = ["SELECT k.* FROM kundalis k"]
        params: List[Any] = []
        joins = []
        where = []

        if tag_id:
            joins.append("JOIN kundali_tags kt ON k.id = kt.kundali_id")
            where.append("kt.tag_id = ?")
            params.append(tag_id)

        if folder_id:
            where.append("k.folder_id = ?")
            params.append(folder_id)

        if search:
            where.append("(k.name LIKE ? OR k.place_name LIKE ? OR k.notes LIKE ?)")
            pattern = f"%{search}%"
            params.extend([pattern, pattern, pattern])

        if joins:
            query.extend(joins)
        if where:
            query.append("WHERE " + " AND ".join(where))

        query.append("ORDER BY k.updated_at DESC LIMIT ? OFFSET ?")
        params.extend([limit, offset])

        with self._get_connection() as con:
            rows = con.execute(" ".join(query), params).fetchall()
            results = []
            for r in rows:
                kd = dict(r)
                kd["time_known"] = bool(kd["time_known"])
                t_rows = con.execute(
                    """
                    SELECT t.id, t.name, t.color
                    FROM tags t
                    JOIN kundali_tags kt ON t.id = kt.tag_id
                    WHERE kt.kundali_id = ?
                    """,
                    (kd["id"],),
                ).fetchall()
                kd["tags"] = [dict(t) for t in t_rows]
                results.append(kd)
            return results

    def update_kundali(
        self,
        kundali_id: str,
        name: Optional[str] = None,
        datetime_utc: Optional[str] = None,
        local_datetime: Optional[str] = None,
        timezone: Optional[str] = None,
        lat: Optional[float] = None,
        lon: Optional[float] = None,
        place_name: Optional[str] = None,
        utc_offset_used: Optional[str] = None,
        offset_source: Optional[str] = None,
        time_known: Optional[bool] = None,
        gender: Optional[str] = None,
        notes: Optional[str] = None,
        ayanamsa_id: Optional[str] = None,
        node_calc: Optional[str] = None,
        folder_id: Optional[str] = None,
        tag_ids: Optional[List[str]] = None,
        tz_rule_version: Optional[str] = None,
        pre_1906_setting: Optional[str] = None,
        time_source: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Updates an existing Kundali record, re-deriving UTC if datetime or place changed."""
        existing = self.get_kundali(kundali_id)
        if not existing:
            return None

        eff_local_dt = local_datetime if local_datetime is not None else existing["local_datetime"]
        eff_tz = timezone if timezone is not None else existing["timezone"]
        eff_place = place_name if place_name is not None else existing["place_name"]
        eff_lat = lat if lat is not None else existing["lat"]
        eff_lon = lon if lon is not None else existing["lon"]
        eff_pre1906 = pre_1906_setting if pre_1906_setting is not None else existing.get("pre_1906_setting", "local_mean_time")

        # If any of datetime, tz, place, lat, lon changed, re-validate and derive UTC
        derived_utc, derived_offset, derived_src = self._validate_and_derive_utc(
            local_datetime=eff_local_dt,
            timezone_str=eff_tz,
            place_name=eff_place,
            lat=eff_lat,
            lon=eff_lon,
            client_datetime_utc=datetime_utc,
            pre_1906_setting=eff_pre1906,
        )

        updates = [
            "datetime_utc = ?",
            "local_datetime = ?",
            "timezone = ?",
            "lat = ?",
            "lon = ?",
            "place_name = ?",
            "utc_offset_used = ?",
            "offset_source = ?",
            "updated_at = ?"
        ]
        params = [
            derived_utc,
            eff_local_dt,
            eff_tz,
            eff_lat,
            eff_lon,
            eff_place,
            utc_offset_used or derived_offset,
            offset_source or derived_src,
            datetime.now(dt_timezone.utc).isoformat()
        ]

        if tz_rule_version is not None:
            updates.append("tz_rule_version = ?")
            params.append(tz_rule_version)
        if pre_1906_setting is not None:
            updates.append("pre_1906_setting = ?")
            params.append(pre_1906_setting)
        if time_source is not None:
            updates.append("time_source = ?")
            params.append(time_source)

        if name is not None:
            updates.append("name = ?")
            params.append(name)
        if time_known is not None:
            updates.append("time_known = ?")
            params.append(1 if time_known else 0)
        if gender is not None:
            updates.append("gender = ?")
            params.append(gender)
        if notes is not None:
            updates.append("notes = ?")
            params.append(notes)
        if ayanamsa_id is not None:
            updates.append("ayanamsa_id = ?")
            params.append(ayanamsa_id)
        if node_calc is not None:
            updates.append("node_calc = ?")
            params.append(node_calc)
        if folder_id is not None:
            updates.append("folder_id = ?")
            params.append(folder_id)

        params.append(kundali_id)

        with self._get_connection() as con:
            con.execute(f"UPDATE kundalis SET {', '.join(updates)} WHERE id = ?", params)

            if tag_ids is not None:
                con.execute("DELETE FROM kundali_tags WHERE kundali_id = ?", (kundali_id,))
                for tid in set(tag_ids):
                    con.execute(
                        "INSERT OR IGNORE INTO kundali_tags (kundali_id, tag_id) VALUES (?, ?)",
                        (kundali_id, tid),
                    )

        return self.get_kundali(kundali_id)

    def delete_kundali(self, kundali_id: str) -> bool:
        """Deletes a Kundali profile by ID."""
        with self._get_connection() as con:
            cur = con.execute("DELETE FROM kundalis WHERE id = ?", (kundali_id,))
            return cur.rowcount > 0

    def duplicate_kundali(self, kundali_id: str, new_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Duplicates a Kundali profile under a new ID and optional new name."""
        k = self.get_kundali(kundali_id)
        if not k:
            return None

        tag_ids = [t["id"] for t in k.get("tags", [])]
        name = new_name or f"{k['name']} (Copy)"

        return self.create_kundali(
            name=name,
            datetime_utc=k["datetime_utc"],
            local_datetime=k["local_datetime"],
            timezone=k["timezone"],
            lat=k["lat"],
            lon=k["lon"],
            place_name=k["place_name"],
            utc_offset_used=k.get("utc_offset_used"),
            offset_source=k.get("offset_source"),
            time_known=k["time_known"],
            gender=k["gender"],
            notes=k["notes"],
            ayanamsa_id=k["ayanamsa_id"],
            node_calc=k["node_calc"],
            folder_id=k["folder_id"],
            tag_ids=tag_ids,
            tz_rule_version=k.get("tz_rule_version", "tzdata_2024b_v1"),
            pre_1906_setting=k.get("pre_1906_setting", "local_mean_time"),
            time_source=k.get("time_source"),
        )

    # ---------------------------------------------------------
    # Folders Operations
    # ---------------------------------------------------------

    def create_folder(self, name: str, parent_id: Optional[str] = None) -> Dict[str, Any]:
        fid = str(uuid.uuid4())
        now_iso = datetime.now(dt_timezone.utc).isoformat()
        with self._get_connection() as con:
            con.execute(
                "INSERT INTO folders (id, name, parent_id, created_at) VALUES (?, ?, ?, ?)",
                (fid, name, parent_id, now_iso),
            )
        return {"id": fid, "name": name, "parent_id": parent_id, "created_at": now_iso}

    def list_folders(self) -> List[Dict[str, Any]]:
        with self._get_connection() as con:
            rows = con.execute("SELECT * FROM folders ORDER BY name ASC").fetchall()
            return [dict(r) for r in rows]

    def delete_folder(self, folder_id: str, cascade: bool = False) -> bool:
        """Deletes a folder.

        Args:
            folder_id: Folder identifier to delete.
            cascade: If True, deletes child kundalis inside the folder.
                     If False (default), detaches child kundalis (sets folder_id=NULL).
        """
        with self._get_connection() as con:
            if cascade:
                con.execute("DELETE FROM kundalis WHERE folder_id = ?", (folder_id,))
            else:
                con.execute("UPDATE kundalis SET folder_id = NULL WHERE folder_id = ?", (folder_id,))
            cur = con.execute("DELETE FROM folders WHERE id = ?", (folder_id,))
            return cur.rowcount > 0

    # ---------------------------------------------------------
    # Tags Operations
    # ---------------------------------------------------------

    def create_tag(self, name: str, color: str = "#6366f1") -> Dict[str, Any]:
        tid = str(uuid.uuid4())
        with self._get_connection() as con:
            con.execute("INSERT INTO tags (id, name, color) VALUES (?, ?, ?)", (tid, name, color))
        return {"id": tid, "name": name, "color": color}

    def list_tags(self) -> List[Dict[str, Any]]:
        with self._get_connection() as con:
            rows = con.execute("SELECT * FROM tags ORDER BY name ASC").fetchall()
            return [dict(r) for r in rows]

    def delete_tag(self, tag_id: str) -> bool:
        with self._get_connection() as con:
            cur = con.execute("DELETE FROM tags WHERE id = ?", (tag_id,))
            return cur.rowcount > 0

    # ---------------------------------------------------------
    # Import / Export JSON
    # ---------------------------------------------------------

    def export_all_json(self) -> Dict[str, Any]:
        """Exports all folders, tags, and kundalis as structured JSON."""
        return {
            "version": "1.0",
            "exported_at": datetime.now(dt_timezone.utc).isoformat(),
            "folders": self.list_folders(),
            "tags": self.list_tags(),
            "kundalis": self.list_kundalis(limit=10000),
        }

    def import_json(self, payload: Dict[str, Any]) -> Dict[str, int]:
        """Imports folders, tags, and kundalis from a JSON payload without silent duplicates.

        If a kundali with the same ID or (name, local_datetime, lat, lon) exists,
        it is updated rather than creating a duplicate row.
        """
        imported_folders = 0
        imported_tags = 0
        kundalis_created = 0
        kundalis_updated = 0

        # 1. Folders
        for f in payload.get("folders", []):
            try:
                fid = f.get("id") or str(uuid.uuid4())
                with self._get_connection() as con:
                    con.execute(
                        "INSERT OR IGNORE INTO folders (id, name, parent_id, created_at) VALUES (?, ?, ?, ?)",
                        (fid, f["name"], f.get("parent_id"), f.get("created_at", datetime.now(dt_timezone.utc).isoformat())),
                    )
                imported_folders += 1
            except Exception:
                pass

        # 2. Tags
        for t in payload.get("tags", []):
            try:
                tid = t.get("id") or str(uuid.uuid4())
                with self._get_connection() as con:
                    con.execute(
                        "INSERT OR IGNORE INTO tags (id, name, color) VALUES (?, ?, ?)",
                        (tid, t["name"], t.get("color", "#6366f1")),
                    )
                imported_tags += 1
            except Exception:
                pass

        # 3. Kundalis (Idempotent: update existing, create new)
        for k in payload.get("kundalis", []):
            try:
                kid = k.get("id")
                tag_ids = [t["id"] if isinstance(t, dict) else t for t in k.get("tags", [])]

                existing = None
                if kid:
                    existing = self.get_kundali(kid)
                if not existing:
                    # Match by business key (name, local_datetime, lat, lon)
                    with self._get_connection() as con:
                        match = con.execute(
                            "SELECT id FROM kundalis WHERE name = ? AND local_datetime = ? AND lat = ? AND lon = ?",
                            (k["name"], k["local_datetime"], float(k["lat"]), float(k["lon"]))
                        ).fetchone()
                        if match:
                            existing = self.get_kundali(match["id"])
                            kid = match["id"]

                if existing:
                    self.update_kundali(
                        kundali_id=kid,
                        name=k["name"],
                        local_datetime=k["local_datetime"],
                        timezone=k["timezone"],
                        lat=float(k["lat"]),
                        lon=float(k["lon"]),
                        place_name=k["place_name"],
                        time_known=k.get("time_known", True),
                        gender=k.get("gender", "unspecified"),
                        notes=k.get("notes", ""),
                        ayanamsa_id=k.get("ayanamsa_id", "lahiri_chitra_paksha"),
                        node_calc=k.get("node_calc", "mean_node"),
                        folder_id=k.get("folder_id"),
                        tag_ids=tag_ids,
                    )
                    kundalis_updated += 1
                else:
                    self.create_kundali(
                        name=k["name"],
                        local_datetime=k["local_datetime"],
                        timezone=k["timezone"],
                        lat=float(k["lat"]),
                        lon=float(k["lon"]),
                        place_name=k["place_name"],
                        time_known=k.get("time_known", True),
                        gender=k.get("gender", "unspecified"),
                        notes=k.get("notes", ""),
                        ayanamsa_id=k.get("ayanamsa_id", "lahiri_chitra_paksha"),
                        node_calc=k.get("node_calc", "mean_node"),
                        folder_id=k.get("folder_id"),
                        tag_ids=tag_ids,
                        kundali_id=kid,
                    )
                    kundalis_created += 1
            except Exception:
                pass

        return {
            "folders_imported": imported_folders,
            "tags_imported": imported_tags,
            "kundalis_imported": kundalis_created + kundalis_updated,
            "kundalis_created": kundalis_created,
            "kundalis_updated": kundalis_updated,
        }

    # ---------------------------------------------------------
    # Backup & Safe Restore
    # ---------------------------------------------------------

    def backup_to_file(self, target_path: Path | str) -> str:
        """Atomic hot backup using SQLite online backup API."""
        dest_path = Path(target_path)
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        with self._get_connection() as src_con:
            dest_con = sqlite3.connect(str(dest_path))
            try:
                src_con.backup(dest_con)
            finally:
                dest_con.close()
        return str(dest_path.resolve())

    def restore_from_file(self, source_path: Path | str) -> bool:
        """Safely restores the database from an uploaded SQLite backup file.

        Performs:
        1. Magic byte header verification (first 16 bytes == 'SQLite format 3\\x00')
        2. Expected table structure verification (kundalis, folders, tags, kundali_tags, settings)
        3. Automatic pre-restore backup (app.db.pre_restore_<timestamp>)
        4. Atomic hot restore via SQLite online backup API
        """
        src_path = Path(source_path)
        if not src_path.exists():
            raise FileNotFoundError(f"Backup file '{src_path}' not found.")

        # 1. Header validation
        with open(src_path, "rb") as f:
            header = f.read(16)
            if header != b"SQLite format 3\x00":
                raise ValueError("Uploaded file is not a valid SQLite database (invalid header magic).")

        # 2. Table validation
        src_con = sqlite3.connect(f"file:{src_path.resolve()}?mode=ro", uri=True)
        try:
            cur = src_con.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = {row[0] for row in cur.fetchall()}
            required_tables = {"kundalis", "folders", "tags", "kundali_tags", "settings"}
            missing = required_tables - tables
            if missing:
                raise ValueError(f"Uploaded database is missing required tables: {sorted(list(missing))}")
        finally:
            src_con.close()

        # 3. Pre-restore backup of active database
        timestamp_str = datetime.now(dt_timezone.utc).strftime("%Y%m%d_%H%M%S")
        pre_restore_path = self.db_path.parent / f"{self.db_path.name}.pre_restore_{timestamp_str}"
        self.backup_to_file(pre_restore_path)

        # 4. Atomic restore
        src_con = sqlite3.connect(str(src_path))
        try:
            with self._get_connection() as dest_con:
                src_con.backup(dest_con)
        finally:
            src_con.close()

        # 5. Re-init and migrate if necessary
        self._init_db()
        return True

    # ---------------------------------------------------------
    # App Settings & Default Kundali
    # ---------------------------------------------------------

    def set_setting(self, key: str, value: str):
        """Sets a configuration setting key-value pair."""
        with self._get_connection() as con:
            con.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))

    def get_setting(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Gets a configuration setting value."""
        with self._get_connection() as con:
            row = con.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else default

    def set_default_kundali(self, kundali_id: str):
        """Sets the default kundali to open on workbench startup."""
        self.set_setting("default_kundali_id", kundali_id)

    def get_default_kundali(self) -> Optional[Dict[str, Any]]:
        """Retrieves the default kundali profile if configured."""
        kid = self.get_setting("default_kundali_id")
        if not kid:
            return None
        return self.get_kundali(kid)

    # ---------------------------------------------------------
    # Trade Journal CRUD
    # ---------------------------------------------------------

    def create_trade_journal(
        self,
        name: str,
        kundali_id: Optional[str] = None,
        journal_id: Optional[str] = None,
    ) -> str:
        jid = journal_id or str(uuid.uuid4())
        with self._get_connection() as con:
            con.execute(
                """
                INSERT INTO trade_journals (id, name, kundali_id)
                VALUES (?, ?, ?)
                """,
                (jid, name, kundali_id),
            )
        return jid

    def insert_journal_trades(
        self,
        journal_id: str,
        trades: List[Dict[str, Any]],
        discovery_count: int,
        holdout_count: int,
        date_from: str,
        date_to: str,
    ):
        with self._get_connection() as con:
            for t in trades:
                con.execute(
                    """
                    INSERT INTO trades (
                        id, journal_id, symbol, side, qty, entry_time, exit_time,
                        entry_price, exit_price, pnl, holding_time_min, is_holdout,
                        hour_of_day, weekday, holding_category, size_category, trades_since_loss,
                        moon_nakshatra_id, moon_nakshatra_name, tithi_idx, tithi_name, tithi_paksha,
                        vara_idx, vara_name, hora_lord, running_md, running_ad, running_pd,
                        saturn_house_moon, saturn_house_lagna, jupiter_house_moon, jupiter_house_lagna,
                        mars_house_moon, mars_house_lagna, rahu_house_moon, rahu_house_lagna,
                        sade_sati_status, raw_json
                    ) VALUES (
                        ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?,
                        ?, ?, ?, ?,
                        ?, ?
                    )
                    """,
                    (
                        t.get("id") or str(uuid.uuid4()),
                        journal_id,
                        t.get("symbol", ""),
                        t.get("side", "BUY"),
                        float(t.get("qty", 1.0)),
                        t.get("entry_time"),
                        t.get("exit_time"),
                        float(t.get("entry_price", 0.0)),
                        float(t.get("exit_price", 0.0)) if t.get("exit_price") is not None else None,
                        float(t.get("pnl", 0.0)),
                        float(t.get("holding_time_min", 0.0)),
                        1 if t.get("is_holdout") else 0,
                        int(t.get("hour_of_day", 0)),
                        int(t.get("weekday", 0)),
                        str(t.get("holding_category", "intraday")),
                        str(t.get("size_category", "medium")),
                        int(t.get("trades_since_loss", 0)),
                        t.get("moon_nakshatra_id"),
                        t.get("moon_nakshatra_name"),
                        t.get("tithi_idx"),
                        t.get("tithi_name"),
                        t.get("tithi_paksha"),
                        t.get("vara_idx"),
                        t.get("vara_name"),
                        t.get("hora_lord"),
                        t.get("running_md"),
                        t.get("running_ad"),
                        t.get("running_pd"),
                        t.get("saturn_house_moon"),
                        t.get("saturn_house_lagna"),
                        t.get("jupiter_house_moon"),
                        t.get("jupiter_house_lagna"),
                        t.get("mars_house_moon"),
                        t.get("mars_house_lagna"),
                        t.get("rahu_house_moon"),
                        t.get("rahu_house_lagna"),
                        t.get("sade_sati_status"),
                        json.dumps(t.get("raw_data", {})),
                    ),
                )
            # Update journal summary
            con.execute(
                """
                UPDATE trade_journals
                SET total_trades = ?, discovery_count = ?, holdout_count = ?, date_from = ?, date_to = ?
                WHERE id = ?
                """,
                (len(trades), discovery_count, holdout_count, date_from, date_to, journal_id),
            )

    def get_trade_journals(self) -> List[Dict[str, Any]]:
        with self._get_connection() as con:
            rows = con.execute("SELECT * FROM trade_journals ORDER BY created_at DESC").fetchall()
            return [dict(r) for r in rows]

    def get_trade_journal(self, journal_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as con:
            row = con.execute("SELECT * FROM trade_journals WHERE id = ?", (journal_id,)).fetchone()
            return dict(row) if row else None

    def get_journal_trades(
        self,
        journal_id: str,
        discovery_only: bool = False,
    ) -> List[Dict[str, Any]]:
        with self._get_connection() as con:
            if discovery_only:
                rows = con.execute(
                    "SELECT * FROM trades WHERE journal_id = ? AND is_holdout = 0 ORDER BY entry_time ASC",
                    (journal_id,),
                ).fetchall()
            else:
                rows = con.execute(
                    "SELECT * FROM trades WHERE journal_id = ? ORDER BY entry_time ASC",
                    (journal_id,),
                ).fetchall()
            return [dict(r) for r in rows]

    def delete_trade_journal(self, journal_id: str) -> bool:
        with self._get_connection() as con:
            cur = con.execute("DELETE FROM trade_journals WHERE id = ?", (journal_id,))
            return cur.rowcount > 0
