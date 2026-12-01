"""FastAPI route: /api/v1/events"""

from datetime import datetime, timezone
from typing import Optional, List
from fastapi import APIRouter, HTTPException, Query
from dateutil import parser as dt_parser

from src.events.store import query_events
from src.events.generator import EventGenerator

router = APIRouter(prefix="/api/v1", tags=["Events"])

@router.get("/events")
def get_events(
    start_date: str = Query(..., description="Start date (YYYY-MM-DD or ISO)"),
    end_date: str = Query(..., description="End date (YYYY-MM-DD or ISO)"),
    event_type: Optional[str] = Query(None, description="Event type filter"),
    body: Optional[str] = Query(None, description="Planet / body filter"),
):
    """Retrieves partitioned Parquet events for given date range.
    
    If Parquet files are not yet generated for the requested interval, computes on-the-fly.
    """
    try:
        start_dt = dt_parser.parse(start_date).replace(tzinfo=timezone.utc)
        end_dt = dt_parser.parse(end_date).replace(tzinfo=timezone.utc)

        # 1. Try querying Parquet store
        events = query_events(
            start_dt=start_dt,
            end_dt=end_dt,
            event_type=event_type,
            body=body,
        )

        # 2. If no events stored yet in Parquet for this interval, compute on-the-fly
        if not events:
            gen = EventGenerator()
            events = gen.generate_all_events(start_dt, end_dt)
            if event_type:
                events = [e for e in events if e.event_type == event_type]
            if body:
                events = [e for e in events if e.body_primary == body]

        return {
            "count": len(events),
            "events": [
                {
                    "event_id": e.event_id,
                    "datetime_utc": e.datetime_utc.isoformat(),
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
                    "details": e.details_json,
                }
                for e in events
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
