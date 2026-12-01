"""Partitioned Parquet storage and retrieval for astrological events."""

from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Dict, Any
import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

from src.events.generator import AstroEvent

EVENTS_SCHEMA = pa.schema([
    ("event_id", pa.string()),
    ("datetime_utc", pa.timestamp("s", tz="UTC")),
    ("year", pa.int32()),
    ("event_type", pa.string()),
    ("body_primary", pa.string()),
    ("body_secondary", pa.string()),
    ("value_from", pa.string()),
    ("value_to", pa.string()),
    ("is_india_visible", pa.bool_()),
    ("eclipse_type", pa.string()),
    ("ayanamsa_id", pa.string()),
    ("ephemeris_mode", pa.string()),
    ("details_json", pa.string()),
])

def save_events_to_parquet(
    events: List[AstroEvent],
    base_dir: str = "data/events",
) -> int:
    """Saves AstroEvents into partitioned Parquet directory (partitioned by year)."""
    if not events:
        return 0

    target_dir = Path(base_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    records = []
    for e in events:
        records.append({
            "event_id": e.event_id,
            "datetime_utc": e.datetime_utc,
            "year": e.year,
            "event_type": e.event_type,
            "body_primary": e.body_primary,
            "body_secondary": e.body_secondary,
            "value_from": e.value_from,
            "value_to": e.value_to,
            "is_india_visible": e.is_india_visible,
            "eclipse_type": e.eclipse_type,
            "ayanamsa_id": e.ayanamsa_id,
            "ephemeris_mode": e.ephemeris_mode,
            "details_json": e.details_json,
        })

    table = pa.Table.from_pylist(records, schema=EVENTS_SCHEMA)

    ds.write_dataset(
        data=table,
        base_dir=str(target_dir),
        format="parquet",
        partitioning=["year"],
        partitioning_flavor="hive",
        existing_data_behavior="overwrite_or_ignore",
    )

    return len(events)

def query_events(
    start_dt: datetime,
    end_dt: datetime,
    base_dir: str = "data/events",
    event_type: Optional[str] = None,
    body: Optional[str] = None,
) -> List[AstroEvent]:
    """Queries events from partitioned Parquet files within a UTC date range."""
    target_dir = Path(base_dir)
    if not target_dir.exists() or not any(target_dir.iterdir()):
        return []

    if start_dt.tzinfo is None:
        start_dt = start_dt.replace(tzinfo=timezone.utc)
    if end_dt.tzinfo is None:
        end_dt = end_dt.replace(tzinfo=timezone.utc)

    dataset = ds.dataset(str(target_dir), format="parquet", partitioning="hive", schema=EVENTS_SCHEMA)

    # Build filter expression
    expr = (ds.field("datetime_utc") >= start_dt) & (ds.field("datetime_utc") <= end_dt)
    if event_type:
        expr = expr & (ds.field("event_type") == event_type)
    if body:
        expr = expr & (ds.field("body_primary") == body)

    table = dataset.to_table(filter=expr)
    rows = table.to_pylist()

    events: List[AstroEvent] = []
    for r in rows:
        events.append(
            AstroEvent(
                event_id=r["event_id"],
                datetime_utc=r["datetime_utc"],
                year=r["year"],
                event_type=r["event_type"],
                body_primary=r["body_primary"],
                body_secondary=r["body_secondary"],
                value_from=r["value_from"],
                value_to=r["value_to"],
                is_india_visible=r["is_india_visible"],
                eclipse_type=r["eclipse_type"],
                ayanamsa_id=r["ayanamsa_id"],
                ephemeris_mode=r["ephemeris_mode"],
                details_json=r["details_json"],
            )
        )

    events.sort(key=lambda x: x.datetime_utc)
    return events
