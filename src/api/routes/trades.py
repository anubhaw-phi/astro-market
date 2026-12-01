"""FastAPI routes for Trade Journal (local-only, gitignored, never transmitted to external APIs)."""

from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Depends, Body, UploadFile, File, Form
from pydantic import BaseModel, Field

from src.storage.app_db import AppDatabase, get_default_app_db_path
from src.astro.core import AstroEngine
from src.market.journal import (
    auto_detect_columns,
    parse_trade_csv,
    enrich_trades_with_astro,
    partition_trades,
    compute_bucket_analysis,
    evaluate_preregistered_hypotheses,
    STANDARD_COLUMNS,
)

router = APIRouter(prefix="/api/v1/trades", tags=["Trade Journal"])


def get_app_db() -> AppDatabase:
    return AppDatabase(get_default_app_db_path())


def get_engine() -> AstroEngine:
    return AstroEngine(ephe_path="data/ephe", allow_moshier=True)


class ColumnPreviewRequest(BaseModel):
    csv_text: str = Field(..., description="Raw CSV string")


class TradeImportRequest(BaseModel):
    csv_text: str = Field(..., description="Raw CSV string")
    journal_name: str = Field("My Trading Journal", description="Journal identifier")
    column_mapping: Optional[Dict[str, str]] = None
    kundali_id: Optional[str] = None
    timezone: str = "Asia/Kolkata"


@router.post("/preview")
def preview_trade_csv(req: ColumnPreviewRequest):
    """Parses first few lines of CSV and returns detected headers and suggested column mapping."""
    import csv, io
    f = io.StringIO(req.csv_text.strip())
    reader = csv.reader(f)
    try:
        raw_headers = next(reader)
    except StopIteration:
        raise HTTPException(status_code=400, detail="CSV is empty")

    sample_rows = []
    for _ in range(5):
        try:
            row = next(reader)
            if row:
                sample_rows.append(row)
        except StopIteration:
            break

    suggested = auto_detect_columns(raw_headers)
    return {
        "headers": raw_headers,
        "standard_columns": STANDARD_COLUMNS,
        "suggested_mapping": suggested,
        "sample_rows": sample_rows,
    }


@router.post("/import")
def import_trade_csv(
    req: TradeImportRequest,
    db: AppDatabase = Depends(get_app_db),
    engine: AstroEngine = Depends(get_engine),
):
    """Imports trade CSV, attaches astrological and behavioural features, partitions 30% holdout, and persists to local DB."""
    # 1. Parse CSV
    parsed_trades, validation_summary = parse_trade_csv(
        content=req.csv_text,
        column_mapping=req.column_mapping,
        default_tz=req.timezone,
    )

    if not parsed_trades:
        return {
            "success": False,
            "error": validation_summary.get("error", "No valid trades found in CSV"),
            "validation_summary": validation_summary,
        }

    # 2. Fetch Kundali data if provided
    kundali_data = None
    if req.kundali_id:
        kundali_data = db.get_kundali(req.kundali_id)

    # 3. Enrich trades with Astrological & Behavioural features
    enriched_trades = enrich_trades_with_astro(
        trades=parsed_trades,
        kundali_data=kundali_data,
        engine=engine,
        default_tz=req.timezone,
    )

    # 4. Partition 70% Discovery / 30% Locked Hold-out
    discovery, holdout = partition_trades(enriched_trades, holdout_ratio=0.30)
    all_partitioned = discovery + holdout

    # 5. Persist to local SQLite DB
    date_from = validation_summary.get("date_from") or ""
    date_to = validation_summary.get("date_to") or ""
    jid = db.create_trade_journal(
        name=req.journal_name,
        kundali_id=req.kundali_id,
    )
    db.insert_journal_trades(
        journal_id=jid,
        trades=all_partitioned,
        discovery_count=len(discovery),
        holdout_count=len(holdout),
        date_from=date_from,
        date_to=date_to,
    )

    return {
        "success": True,
        "journal_id": jid,
        "journal_name": req.journal_name,
        "total_trades": len(all_partitioned),
        "discovery_count": len(discovery),
        "holdout_count": len(holdout),
        "validation_summary": validation_summary,
    }


@router.get("/journals")
def list_journals(db: AppDatabase = Depends(get_app_db)):
    """Lists all locally saved trade journals."""
    return db.get_trade_journals()


@router.get("/journals/{journal_id}")
def get_journal_detail(
    journal_id: str,
    db: AppDatabase = Depends(get_app_db),
):
    """Retrieves journal metadata and sample trades."""
    meta = db.get_trade_journal(journal_id)
    if not meta:
        raise HTTPException(status_code=404, detail="Journal not found")
    trades = db.get_journal_trades(journal_id, discovery_only=False)
    return {
        "metadata": meta,
        "total_trades": len(trades),
        "trades": trades[:50],  # Return first 50 sample
    }


@router.get("/journals/{journal_id}/analysis")
def get_journal_analysis(
    journal_id: str,
    discovery_only: bool = False,
    db: AppDatabase = Depends(get_app_db),
):
    """Computes descriptive bucketed stats with 95% Wilson CI and N<20 flag."""
    trades = db.get_journal_trades(journal_id, discovery_only=discovery_only)
    if not trades:
        raise HTTPException(status_code=404, detail="No trades found for this journal")
    analysis = compute_bucket_analysis(trades)
    return analysis


@router.post("/journals/{journal_id}/test")
def run_preregistered_tests(
    journal_id: str,
    db: AppDatabase = Depends(get_app_db),
):
    """Runs 15 pre-declared hypotheses strictly on Discovery set (hold-out locked), applying BH-FDR."""
    all_trades = db.get_journal_trades(journal_id, discovery_only=False)
    if not all_trades:
        raise HTTPException(status_code=404, detail="No trades found for this journal")
    discovery_trades = [t for t in all_trades if not t.get("is_holdout")]
    result = evaluate_preregistered_hypotheses(
        discovery_trades=discovery_trades,
        total_trades_count=len(all_trades),
    )
    return result


@router.delete("/journals/{journal_id}")
def delete_journal(
    journal_id: str,
    db: AppDatabase = Depends(get_app_db),
):
    """Deletes a trade journal and all its trades from local DB."""
    ok = db.delete_trade_journal(journal_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Journal not found")
    return {"deleted": True, "journal_id": journal_id}
