"""FastAPI route: /api/v1/daily-features"""

from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from dateutil import parser as dt_parser

from src.storage.duckdb_store import DuckDBStore

router = APIRouter(prefix="/api/v1", tags=["Daily Features"])

def get_read_store() -> DuckDBStore:
    # Read-only DuckDB connection isolation for API endpoints (Requirement 13)
    return DuckDBStore(db_path="data/duckdb/astro_features.duckdb", read_only=True)

@router.get("/daily-features")
def get_daily_features(
    start_date: str = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: str = Query(..., description="End date (YYYY-MM-DD)"),
    snapshot_type: Optional[str] = Query(None, description="Snapshot type (e.g. 'utc_00', 'ist_noon', 'nse_open')"),
    limit: int = Query(100, ge=1, le=1000, description="Max rows to return"),
):
    """Queries daily astrological feature vectors from DuckDB."""
    try:
        start_dt = dt_parser.parse(start_date).replace(tzinfo=timezone.utc)
        end_dt = dt_parser.parse(end_date).replace(tzinfo=timezone.utc)

        store = get_read_store()
        features = store.query_daily_features(
            start_dt=start_dt,
            end_dt=end_dt,
            snapshot_type=snapshot_type,
            limit=limit,
        )

        return {
            "count": len(features),
            "features": features,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
