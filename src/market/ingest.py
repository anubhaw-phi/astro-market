"""Market data ingestion and quality validation engine for Phase 2 Pilot."""

import os
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Tuple
import duckdb
import pandas as pd
import urllib.request
import yfinance as yf
import pytz

from src.astro.core import AstroEngine

DATA_DIR = Path("data/market")
RAW_DIR = Path("data/raw")
DB_PATH = DATA_DIR / "market.duckdb"

DATA_DIR.mkdir(parents=True, exist_ok=True)
RAW_DIR.mkdir(parents=True, exist_ok=True)


def init_market_db(conn: duckdb.DuckDBPyConnection) -> None:
    """Initializes DuckDB tables for Phase 2 Market Data."""
    conn.execute("""
    CREATE TABLE IF NOT EXISTS raw_downloads (
        download_id VARCHAR PRIMARY KEY,
        symbol VARCHAR NOT NULL,
        source VARCHAR NOT NULL,
        url_or_endpoint VARCHAR NOT NULL,
        download_timestamp TIMESTAMP NOT NULL,
        raw_file_path VARCHAR NOT NULL,
        file_sha256 VARCHAR NOT NULL,
        row_count INT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS market_prices (
        symbol VARCHAR NOT NULL,
        trade_date DATE NOT NULL,
        open_raw DOUBLE,
        high_raw DOUBLE,
        low_raw DOUBLE,
        close_raw DOUBLE NOT NULL,
        adj_close DOUBLE,
        volume BIGINT,
        frequency VARCHAR NOT NULL,
        currency VARCHAR NOT NULL,
        unit VARCHAR NOT NULL,
        source_series_id VARCHAR NOT NULL,
        data_source VARCHAR NOT NULL,
        is_interpolated BOOLEAN DEFAULT FALSE,
        download_id VARCHAR REFERENCES raw_downloads(download_id),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (symbol, trade_date)
    );

    CREATE TABLE IF NOT EXISTS market_calendar_astro_join (
        trade_date DATE NOT NULL,
        market VARCHAR NOT NULL,
        is_trading_day BOOLEAN NOT NULL,
        snapshot_type VARCHAR NOT NULL,
        snapshot_timestamp TIMESTAMP NOT NULL,
        sun_lon DOUBLE NOT NULL,
        moon_lon DOUBLE NOT NULL,
        mars_lon DOUBLE NOT NULL,
        mercury_lon DOUBLE NOT NULL,
        jupiter_lon DOUBLE NOT NULL,
        venus_lon DOUBLE NOT NULL,
        saturn_lon DOUBLE NOT NULL,
        rahu_lon DOUBLE NOT NULL,
        ketu_lon DOUBLE NOT NULL,
        PRIMARY KEY (trade_date, market, snapshot_type)
    );

    CREATE TABLE IF NOT EXISTS data_quality_issues (
        symbol VARCHAR NOT NULL,
        trade_date DATE NOT NULL,
        issue_type VARCHAR NOT NULL,
        raw_close DOUBLE,
        prev_close DOUBLE,
        change_pct DOUBLE,
        notes VARCHAR,
        PRIMARY KEY (symbol, trade_date, issue_type)
    );
    """)


def ingest_fred_series(
    conn: duckdb.DuckDBPyConnection,
    series_id: str,
    symbol: str,
    currency: str,
    unit: str,
) -> Dict[str, Any]:
    """Ingests a verified FRED series with immutable raw archiving."""
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw_bytes = resp.read()

    ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    source_dir = RAW_DIR / "fred" / symbol
    source_dir.mkdir(parents=True, exist_ok=True)
    raw_path = source_dir / f"{ts_str}.csv"
    raw_path.write_bytes(raw_bytes)

    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    download_id = f"fred_{symbol}_{ts_str}"

    # Parse CSV
    lines = raw_bytes.decode("utf-8").strip().split("\n")
    rows = []
    for line in lines[1:]:
        parts = line.split(",")
        if len(parts) == 2:
            val_str = parts[1].strip()
            if val_str and val_str != ".":
                try:
                    val = float(val_str)
                    d_str = parts[0].strip()
                    rows.append((d_str, val))
                except ValueError:
                    continue

    # Insert raw download registry
    conn.execute(
        "INSERT OR REPLACE INTO raw_downloads VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (download_id, symbol, "fred", url, datetime.now(timezone.utc), str(raw_path), sha256, len(rows)),
    )

    # Insert price rows
    for d_str, val in rows:
        t_date = datetime.strptime(d_str, "%Y-%m-%d").date()
        conn.execute(
            """
            INSERT OR REPLACE INTO market_prices 
            (symbol, trade_date, open_raw, high_raw, low_raw, close_raw, adj_close, volume, frequency, currency, unit, source_series_id, data_source, download_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (symbol, t_date, val, val, val, val, val, 0, "daily", currency, unit, series_id, "fred", download_id),
        )

    return {
        "symbol": symbol,
        "rows": len(rows),
        "first_date": rows[0][0] if rows else None,
        "last_date": rows[-1][0] if rows else None,
    }


def ingest_yfinance_series(
    conn: duckdb.DuckDBPyConnection,
    ticker_sym: str,
    symbol: str,
    currency: str,
    unit: str,
) -> Dict[str, Any]:
    """Ingests a verified ticker from yfinance with raw storage."""
    t = yf.Ticker(ticker_sym)
    df = t.history(period="max")
    if df.empty:
        raise ValueError(f"No data returned for {ticker_sym}")

    ts_str = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    source_dir = RAW_DIR / "yfinance" / symbol
    source_dir.mkdir(parents=True, exist_ok=True)
    raw_path = source_dir / f"{ts_str}.csv"
    df.to_csv(raw_path)

    raw_bytes = raw_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    download_id = f"yf_{symbol}_{ts_str}"

    conn.execute(
        "INSERT OR REPLACE INTO raw_downloads VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (download_id, symbol, "yfinance", ticker_sym, datetime.now(timezone.utc), str(raw_path), sha256, len(df)),
    )

    for idx, row in df.iterrows():
        t_date = idx.date()
        o = float(row["Open"]) if not pd.isna(row["Open"]) else None
        h = float(row["High"]) if not pd.isna(row["High"]) else None
        l = float(row["Low"]) if not pd.isna(row["Low"]) else None
        c = float(row["Close"])
        v = int(row["Volume"]) if not pd.isna(row["Volume"]) else 0
        conn.execute(
            """
            INSERT OR REPLACE INTO market_prices 
            (symbol, trade_date, open_raw, high_raw, low_raw, close_raw, adj_close, volume, frequency, currency, unit, source_series_id, data_source, download_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (symbol, t_date, o, h, l, c, c, v, "daily", currency, unit, ticker_sym, "yfinance", download_id),
        )

    return {
        "symbol": symbol,
        "rows": len(df),
        "first_date": str(df.index[0])[:10],
        "last_date": str(df.index[-1])[:10],
    }


def compute_market_astro_join(
    conn: duckdb.DuckDBPyConnection,
    symbol: str,
    market: str,
    snapshot_type: str = "utc_00",
) -> Tuple[int, int]:
    """Generates astrological snapshot coordinates for trading dates."""
    engine = AstroEngine()
    dates_res = conn.execute(
        "SELECT trade_date FROM market_prices WHERE symbol = ? ORDER BY trade_date",
        (symbol,),
    ).fetchall()
    
    matched = 0
    ny_tz = pytz.timezone("America/New_York")
    utc_tz = pytz.utc

    for (t_date,) in dates_res:
        if snapshot_type == "comex_settle":
            # 13:30 New York (DST-aware: 17:30 UTC EDT / 18:30 UTC EST)
            dt_ny = ny_tz.localize(datetime(t_date.year, t_date.month, t_date.day, 13, 30, 0))
            dt = dt_ny.astimezone(utc_tz)
        elif snapshot_type in ("nyse_close", "us_close"):
            # 16:00 New York (DST-aware: 20:00 UTC EDT / 21:00 UTC EST)
            dt_ny = ny_tz.localize(datetime(t_date.year, t_date.month, t_date.day, 16, 0, 0))
            dt = dt_ny.astimezone(utc_tz)
        elif snapshot_type == "nse_close":
            # 15:30 IST = 10:00:00 UTC year-round
            dt = datetime(t_date.year, t_date.month, t_date.day, 10, 0, 0, tzinfo=timezone.utc)
        elif snapshot_type == "nse_open":
            # 09:15 IST = 03:45:00 UTC year-round
            dt = datetime(t_date.year, t_date.month, t_date.day, 3, 45, 0, tzinfo=timezone.utc)
        else:
            dt = datetime(t_date.year, t_date.month, t_date.day, 0, 0, 0, tzinfo=timezone.utc)

        state = engine.get_state(dt, lat=23.8, lon=86.45, ayanamsa_id="lahiri", node_calc="mean_node")
        grahas = state.grahas
        conn.execute(
            """
            INSERT OR REPLACE INTO market_calendar_astro_join
            (trade_date, market, is_trading_day, snapshot_type, snapshot_timestamp, sun_lon, moon_lon, mars_lon, mercury_lon, jupiter_lon, venus_lon, saturn_lon, rahu_lon, ketu_lon)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                t_date,
                market,
                True,
                snapshot_type,
                dt,
                grahas["sun"].sidereal_lon,
                grahas["moon"].sidereal_lon,
                grahas["mars"].sidereal_lon,
                grahas["mercury"].sidereal_lon,
                grahas["jupiter"].sidereal_lon,
                grahas["venus"].sidereal_lon,
                grahas["saturn"].sidereal_lon,
                grahas["rahu"].sidereal_lon,
                grahas["ketu"].sidereal_lon,
            ),
        )
        matched += 1

    return matched, 0
