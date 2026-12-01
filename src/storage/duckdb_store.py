"""DuckDB feature store implementation.

Provides:
- Schema initialization from sql/schema.sql (portable ANSI SQL)
- Strict connection management: read-only connections for API endpoints, single writer for batch scripts
- Ingestion of AstroState snapshots into:
  * planet_daily (long format)
  * astro_wide (wide format for rapid filtering)
  * planet_pairs (all 36 unique pairs)
  * rashi_occupancy (SQL view)
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import duckdb

from src.astro.types import AstroState
from src.astro.constants import GRAHAS

SQL_SCHEMA_PATH = Path(__file__).resolve().parent.parent.parent / "sql" / "schema.sql"

class DuckDBStore:
    """Manages DuckDB feature store with read-only/single-writer separation."""

    def __init__(
        self,
        db_path: str = "data/duckdb/astro_features.duckdb",
        read_only: bool = True,
    ):
        self.db_path = Path(db_path)
        self.read_only = read_only
        self._ensure_initialized()

    def _ensure_initialized(self):
        """Initializes database and executes sql/schema.sql if DB does not exist."""
        if not self.db_path.exists():
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            # Create with write connection and execute portable schema
            con = duckdb.connect(str(self.db_path), read_only=False)
            try:
                schema_sql = SQL_SCHEMA_PATH.read_text(encoding="utf-8")
                con.execute(schema_sql)
            finally:
                con.close()

    def get_connection(self) -> duckdb.DuckDBPyConnection:
        """Returns DuckDB connection with requested read_only mode."""
        return duckdb.connect(str(self.db_path), read_only=self.read_only)

    def insert_snapshot(
        self,
        snapshot_id: str,
        snapshot_type: str,
        state: AstroState,
        ref_active_dashas: Optional[Dict[str, Dict[str, str]]] = None,
    ):
        """Inserts a single snapshot into planet_daily, astro_wide, and planet_pairs."""
        self.insert_snapshots_batch([(snapshot_id, snapshot_type, state, ref_active_dashas)])

    def insert_snapshots_batch(
        self,
        batch_items: List[Tuple[str, str, AstroState, Optional[Dict[str, Dict[str, str]]]]],
    ):
        """Inserts a batch of snapshots into DuckDB inside a single transaction.

        Must be called on a store instance created with read_only=False!
        """
        if self.read_only:
            raise PermissionError("Cannot insert into DuckDBStore with read_only=True.")
        if not batch_items:
            return

        con = self.get_connection()
        try:
            con.begin()
            daily_rows = []
            wide_rows = []
            pair_rows = []

            for snapshot_id, snapshot_type, state, ref_active_dashas in batch_items:
                ref_dashas = ref_active_dashas or {}
                # 1. planet_daily (9 rows per snapshot)
                for planet_name in GRAHAS:
                    g = state.grahas[planet_name]
                    daily_rows.append({
                        "snapshot_id": snapshot_id,
                        "snapshot_type": snapshot_type,
                        "datetime_utc": state.datetime_utc,
                        "planet": planet_name,
                        "tropical_lon": g.tropical_lon,
                        "ayanamsa_value": g.ayanamsa_value,
                        "sidereal_lon": g.sidereal_lon,
                        "rashi": g.rashi,
                        "degree": g.degree,
                        "nakshatra": g.nakshatra,
                        "pada": g.pada,
                        "speed": g.speed,
                        "is_retrograde": g.retrograde,
                        "is_combust": g.combust,
                        "is_vargottama": g.vargottama,
                        "declination": g.declination,
                        "latitude": g.latitude,
                        "sun_elongation": g.sun_elongation,
                        "moon_illumination": g.moon_illumination,
                        "rashi_lord": g.rashi_lord,
                        "nakshatra_lord": g.nakshatra_lord,
                        "house_from_lagna_nse": g.house_from_lagna_refs.get("nse", 0),
                        "house_from_moon_nse": g.house_from_moon_refs.get("nse", 0),
                        "house_from_lagna_bse": g.house_from_lagna_refs.get("bse", 0),
                        "house_from_moon_bse": g.house_from_moon_refs.get("bse", 0),
                        "house_from_lagna_ind": g.house_from_lagna_refs.get("india_independence", 0),
                        "house_from_moon_ind": g.house_from_moon_refs.get("india_independence", 0),
                        "ayanamsa_id": state.ayanamsa_id,
                        "ephemeris_mode": state.ephemeris_mode,
                    })

                # 2. astro_wide (1 row per snapshot)
                wide_dict = {
                    "snapshot_id": snapshot_id,
                    "snapshot_type": snapshot_type,
                    "datetime_utc": state.datetime_utc,
                    "tithi": state.panchanga.tithi_idx,
                    "tithi_fraction": state.panchanga.tithi_fraction,
                    "yoga": state.panchanga.yoga_idx,
                    "karana": state.panchanga.karana_idx,
                    "vara": state.panchanga.vara_idx,
                }
                for p in GRAHAS:
                    gp = state.grahas[p]
                    wide_dict.update({
                        f"{p}_rashi": gp.rashi,
                        f"{p}_nakshatra": gp.nakshatra,
                        f"{p}_pada": gp.pada,
                        f"{p}_degree": gp.degree,
                        f"{p}_speed": gp.speed,
                        f"{p}_retrograde": gp.retrograde,
                        f"{p}_combust": gp.combust,
                        f"{p}_vargottama": gp.vargottama,
                    })
                wide_dict.update({
                    "nse_running_mahadasha": ref_dashas.get("nse", {}).get("mahadasha", "none"),
                    "nse_running_antardasha": ref_dashas.get("nse", {}).get("antardasha", "none"),
                    "bse_running_mahadasha": ref_dashas.get("bse", {}).get("mahadasha", "none"),
                    "bse_running_antardasha": ref_dashas.get("bse", {}).get("antardasha", "none"),
                    "ind_running_mahadasha": ref_dashas.get("india_independence", {}).get("mahadasha", "none"),
                    "ind_running_antardasha": ref_dashas.get("india_independence", {}).get("antardasha", "none"),
                })
                wide_rows.append(wide_dict)

                # 3. planet_pairs (36 rows per snapshot)
                for pair in state.pairs:
                    pair_rows.append({
                        "snapshot_id": snapshot_id,
                        "datetime_utc": state.datetime_utc,
                        "planet1": pair.planet1,
                        "planet2": pair.planet2,
                        "angular_separation": pair.angular_separation,
                        "same_rashi": pair.same_rashi,
                        "same_nakshatra": pair.same_nakshatra,
                        "house_distance": pair.house_distance,
                        "aspect_type_sign": pair.aspect_type_sign,
                        "aspect_type_degree": pair.aspect_type_degree,
                        "is_applying": pair.is_applying,
                    })

            # Vectorized PyArrow ingestion
            import pyarrow as pa
            tbl_daily = pa.Table.from_pylist(daily_rows)
            con.register("_batch_daily", tbl_daily)
            con.execute("INSERT OR REPLACE INTO planet_daily SELECT * FROM _batch_daily")
            con.unregister("_batch_daily")

            tbl_wide = pa.Table.from_pylist(wide_rows)
            con.register("_batch_wide", tbl_wide)
            con.execute("INSERT OR REPLACE INTO astro_wide SELECT * FROM _batch_wide")
            con.unregister("_batch_wide")

            tbl_pairs = pa.Table.from_pylist(pair_rows)
            con.register("_batch_pairs", tbl_pairs)
            con.execute("INSERT OR REPLACE INTO planet_pairs SELECT * FROM _batch_pairs")
            con.unregister("_batch_pairs")

            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()

    def query_daily_features(
        self,
        start_dt: datetime,
        end_dt: datetime,
        snapshot_type: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """Queries astro_wide records within a date range."""
        con = self.get_connection()
        try:
            query = "SELECT * FROM astro_wide WHERE datetime_utc >= ? AND datetime_utc <= ?"
            params = [start_dt, end_dt]
            if snapshot_type:
                query += " AND snapshot_type = ?"
                params.append(snapshot_type)
            query += " ORDER BY datetime_utc ASC LIMIT ?"
            params.append(limit)

            cursor = con.execute(query, params)
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            return [dict(zip(columns, row)) for row in rows]
        finally:
            con.close()

    def query_rashi_occupancy(
        self,
        snapshot_id: str,
    ) -> List[Dict[str, Any]]:
        """Queries rashi occupancy view for a specific snapshot."""
        con = self.get_connection()
        try:
            cursor = con.execute("""
                SELECT * FROM rashi_occupancy
                WHERE snapshot_id = ?
                ORDER BY rashi ASC
            """, [snapshot_id])
            columns = [desc[0] for desc in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
        finally:
            con.close()
