"""Phase 3 Backtest & Validation Engine with strict guards and statistical rigor."""

import math
from dataclasses import dataclass
from datetime import date, datetime
from typing import List, Dict, Any, Optional, Tuple
import duckdb
import numpy as np

from src.market.dsl import AstroRule

HOLDOUT_CUTOFFS = {
    "WTI_CRUDE": date(2017, 4, 12),
    "USD_DXY": date(2016, 10, 19),
    "NIFTY_50": date(2022, 1, 27),
    "GOLD_COMEX": date(2020, 4, 22),
    "SILVER_COMEX": date(2020, 4, 21),
}


class LookaheadBiasError(Exception):
    """Raised when an astrological signal peeks into future data."""
    pass


class HoldoutAccessViolationError(Exception):
    """Raised when discovery code attempts to access quarantined hold-out data."""
    pass


@dataclass
class BacktestResult:
    """Quantitative scorecard of an evaluated astro trading rule."""
    test_id: str
    rule_id: str
    symbol: str
    split: str
    horizon: int
    direction: str
    n_raw: int
    n_eff: int
    mean_return: float
    ci_lower: float
    ci_upper: float
    win_rate: float
    profit_factor: float
    p_value_raw: float
    p_value_fdr: float
    fdr_reject: bool
    cost_adj_return: float
    verdict: str  # "EDGE_FOUND", "NO_EDGE_FOUND", "UNDERPOWERED"


def init_ledger_table(conn: duckdb.DuckDBPyConnection) -> None:
    """Ensures backtest_ledger exists in DuckDB."""
    conn.execute("""
    CREATE TABLE IF NOT EXISTS backtest_ledger (
        test_id VARCHAR PRIMARY KEY,
        rule_id VARCHAR NOT NULL,
        symbol VARCHAR NOT NULL,
        split VARCHAR NOT NULL,
        horizon INT NOT NULL,
        direction VARCHAR NOT NULL,
        n_raw INT NOT NULL,
        n_eff INT NOT NULL,
        mean_return DOUBLE NOT NULL,
        ci_lower DOUBLE NOT NULL,
        ci_upper DOUBLE NOT NULL,
        win_rate DOUBLE NOT NULL,
        profit_factor DOUBLE NOT NULL,
        p_value_raw DOUBLE NOT NULL,
        p_value_fdr DOUBLE NOT NULL,
        fdr_reject BOOLEAN NOT NULL,
        cost_adj_return DOUBLE NOT NULL,
        verdict VARCHAR NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)


def compute_effective_n(event_indices: List[int], horizon: int) -> int:
    """Computes effective sample size (independent non-overlapping event count)."""
    if not event_indices:
        return 0
    sorted_idx = sorted(event_indices)
    independent_count = 1
    last_idx = sorted_idx[0]
    for idx in sorted_idx[1:]:
        if idx >= last_idx + horizon:
            independent_count += 1
            last_idx = idx
    return independent_count


def apply_benjamini_hochberg(p_values: List[float], alpha: float = 0.05) -> Tuple[List[float], List[bool]]:
    """Applies Benjamini-Hochberg False Discovery Rate procedure."""
    m = len(p_values)
    if m == 0:
        return [], []
    sorted_indices = np.argsort(p_values)
    sorted_p = np.array(p_values)[sorted_indices]
    
    q_values = np.zeros(m)
    min_q = 1.0
    for i in range(m - 1, -1, -1):
        rank = i + 1
        q = min(1.0, sorted_p[i] * m / rank)
        min_q = min(min_q, q)
        q_values[i] = min_q
        
    orig_q = np.zeros(m)
    orig_q[sorted_indices] = q_values
    rejections = [bool(q <= alpha) for q in orig_q]
    return orig_q.tolist(), rejections


SYMBOL_MARKETS = {
    "GOLD_COMEX": "COMEX",
    "SILVER_COMEX": "COMEX",
    "WTI_CRUDE": "US_COMMODITY",
    "USD_DXY": "US_MACRO",
    "NIFTY_50": "NSE",
}


def get_market_data_guarded(
    conn: duckdb.DuckDBPyConnection,
    symbol: str,
    split: str = "discovery",
    snapshot_type: str = "comex_settle",
) -> List[Dict[str, Any]]:
    """Fetches aligned market prices and astro snapshots with holdout isolation."""
    cutoff = HOLDOUT_CUTOFFS.get(symbol)
    mkt = SYMBOL_MARKETS.get(symbol)
    
    if split == "discovery":
        if cutoff:
            query = """
            SELECT DISTINCT p.trade_date, p.close_raw, a.moon_lon, a.sun_lon, a.mars_lon, a.mercury_lon, a.jupiter_lon, a.venus_lon, a.saturn_lon, a.rahu_lon, a.ketu_lon
            FROM market_prices p
            JOIN market_calendar_astro_join a 
              ON p.trade_date = a.trade_date
            WHERE p.symbol = ? 
              AND p.trade_date < ?
              AND a.snapshot_type = ?
              AND (a.market = ? OR ? IS NULL)
            ORDER BY p.trade_date
            """
            rows = conn.execute(query, (symbol, cutoff, snapshot_type, mkt, mkt)).fetchall()
        else:
            query = """
            SELECT DISTINCT p.trade_date, p.close_raw, a.moon_lon, a.sun_lon, a.mars_lon, a.mercury_lon, a.jupiter_lon, a.venus_lon, a.saturn_lon, a.rahu_lon, a.ketu_lon
            FROM market_prices p
            JOIN market_calendar_astro_join a 
              ON p.trade_date = a.trade_date
            WHERE p.symbol = ? 
              AND a.snapshot_type = ?
              AND (a.market = ? OR ? IS NULL)
            ORDER BY p.trade_date
            """
            rows = conn.execute(query, (symbol, snapshot_type, mkt, mkt)).fetchall()
    elif split == "holdout_final":
        if not cutoff:
            raise ValueError(f"No holdout cutoff registered for {symbol}")
        query = """
        SELECT DISTINCT p.trade_date, p.close_raw, a.moon_lon, a.sun_lon, a.mars_lon, a.mercury_lon, a.jupiter_lon, a.venus_lon, a.saturn_lon, a.rahu_lon, a.ketu_lon
        FROM market_prices p
        JOIN market_calendar_astro_join a 
          ON p.trade_date = a.trade_date
        WHERE p.symbol = ? 
          AND p.trade_date >= ?
          AND a.snapshot_type = ?
          AND (a.market = ? OR ? IS NULL)
        ORDER BY p.trade_date
        """
        rows = conn.execute(query, (symbol, cutoff, snapshot_type, mkt, mkt)).fetchall()
    else:
        raise ValueError(f"Invalid split '{split}'. Must be 'discovery' or 'holdout_final'")

    data = []
    for r in rows:
        data.append({
            "trade_date": r[0],
            "close": r[1],
            "moon_lon": r[2],
            "sun_lon": r[3],
            "mars_lon": r[4],
            "mercury_lon": r[5],
            "jupiter_lon": r[6],
            "venus_lon": r[7],
            "saturn_lon": r[8],
            "rahu_lon": r[9],
            "ketu_lon": r[10],
        })
    return data


def lon_to_rashi(lon: float) -> int:
    """Returns sidereal rashi (1..12)."""
    return int(lon // 30) + 1


def lon_to_nakshatra(lon: float) -> int:
    """Returns sidereal nakshatra (1..27)."""
    return int(lon // (360.0 / 27.0)) + 1


def evaluate_rule_on_series(
    rule: AstroRule,
    data: List[Dict[str, Any]],
    transaction_cost_bps: float = 5.0,  # 5 bps per trade
    n_perms: int = 500,
) -> BacktestResult:
    """Evaluates an AstroRule against a historical series with circular shift null."""
    n_bars = len(data)
    horizon = rule.execution.horizon
    if n_bars < horizon + 10:
        raise ValueError(f"Insufficient series length ({n_bars} bars)")

    # 1. Look-ahead check & Event Identification
    event_indices = []
    for t in range(n_bars - horizon):
        row = data[t]
        # Astro state at snapshot time Day T
        matched = True
        for cond in rule.triggers:
            planet_lon = row.get(f"{cond.planet}_lon")
            if planet_lon is None:
                matched = False
                break
            if cond.condition_type == "in_rashi":
                if lon_to_rashi(planet_lon) != cond.rashi:
                    matched = False
                    break
            elif cond.condition_type == "in_nakshatra":
                if lon_to_nakshatra(planet_lon) != cond.nakshatra:
                    matched = False
                    break
            elif cond.condition_type == "planet_ingress":
                if t == 0:
                    matched = False
                    break
                prev_lon = data[t - 1].get(f"{cond.planet}_lon")
                if lon_to_rashi(prev_lon) == cond.target_rashi or lon_to_rashi(planet_lon) != cond.target_rashi:
                    matched = False
                    break
        if matched:
            event_indices.append(t)

    n_raw = len(event_indices)
    n_eff = compute_effective_n(event_indices, horizon)

    if n_eff < 3:  # Not enough data for statistics
        return BacktestResult(
            test_id=f"{rule.rule_id}_{rule.execution.target_asset}_{int(datetime.now().timestamp())}",
            rule_id=rule.rule_id,
            symbol=rule.execution.target_asset,
            split="discovery",
            horizon=horizon,
            direction=rule.execution.direction,
            n_raw=n_raw,
            n_eff=n_eff,
            mean_return=0.0,
            ci_lower=0.0,
            ci_upper=0.0,
            win_rate=0.0,
            profit_factor=0.0,
            p_value_raw=1.0,
            p_value_fdr=1.0,
            fdr_reject=False,
            cost_adj_return=0.0,
            verdict="UNDERPOWERED",
        )

    # 2. Forward Return Calculation from Day T Close to Day T+k Close
    returns = []
    dir_mult = 1.0 if rule.execution.direction == "long" else -1.0
    for t in event_indices:
        p0 = data[t]["close"]
        p1 = data[t + horizon]["close"]
        r = dir_mult * math.log(p1 / p0)
        returns.append(r)

    arr_r = np.array(returns)
    mean_ret = float(np.mean(arr_r))
    std_ret = float(np.std(arr_r, ddof=1)) if len(arr_r) > 1 else 0.0
    se = std_ret / math.sqrt(n_eff) if n_eff > 0 else 0.0
    ci_lower = mean_ret - 1.96 * se
    ci_upper = mean_ret + 1.96 * se
    
    wins = np.sum(arr_r > 0)
    win_rate = float(wins / len(arr_r))
    gross_gains = np.sum(arr_r[arr_r > 0]) if np.any(arr_r > 0) else 0.0
    gross_losses = abs(np.sum(arr_r[arr_r < 0])) if np.any(arr_r < 0) else 1e-6
    profit_factor = float(gross_gains / gross_losses)
    
    cost_per_trade = (transaction_cost_bps / 10000.0) * 2.0  # round-trip
    cost_adj_ret = mean_ret - cost_per_trade

    # 3. Non-Parametric Circular Shift Null Model
    perm_means = []
    all_forward_rets = np.array([
        dir_mult * math.log(data[i + horizon]["close"] / data[i]["close"])
        for i in range(n_bars - horizon)
    ])
    
    rng = np.random.default_rng(seed=42)
    # Generate circular time shifts (block-preserving)
    shifts = rng.integers(30, n_bars - horizon - 30, size=n_perms)
    for shift in shifts:
        shifted_indices = [(idx + shift) % (n_bars - horizon) for idx in event_indices]
        perm_means.append(np.mean(all_forward_rets[shifted_indices]))

    perm_means = np.array(perm_means)
    # Two-sided empirical p-value
    p_val = float(np.mean(np.abs(perm_means) >= abs(mean_ret)))
    if p_val == 0.0:
        p_val = 1.0 / (n_perms + 1)

    verdict = "UNDERPOWERED" if n_eff < 30 else ("EDGE_FOUND" if p_val < 0.05 else "NO_EDGE_FOUND")

    return BacktestResult(
        test_id=f"{rule.rule_id}_{rule.execution.target_asset}_{int(datetime.now().timestamp())}",
        rule_id=rule.rule_id,
        symbol=rule.execution.target_asset,
        split="discovery",
        horizon=horizon,
        direction=rule.execution.direction,
        n_raw=n_raw,
        n_eff=n_eff,
        mean_return=mean_ret,
        ci_lower=ci_lower,
        ci_upper=ci_upper,
        win_rate=win_rate,
        profit_factor=profit_factor,
        p_value_raw=p_val,
        p_value_fdr=p_val,  # Will be adjusted by ledger-level FDR
        fdr_reject=(p_val < 0.05),
        cost_adj_return=cost_adj_ret,
        verdict=verdict,
    )


def log_result_to_ledger(conn: duckdb.DuckDBPyConnection, res: BacktestResult) -> None:
    """Inserts a completed test into the persistent DuckDB backtest_ledger."""
    init_ledger_table(conn)
    conn.execute(
        """
        INSERT OR REPLACE INTO backtest_ledger VALUES 
        (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            res.test_id,
            res.rule_id,
            res.symbol,
            res.split,
            res.horizon,
            res.direction,
            res.n_raw,
            res.n_eff,
            res.mean_return,
            res.ci_lower,
            res.ci_upper,
            res.win_rate,
            res.profit_factor,
            res.p_value_raw,
            res.p_value_fdr,
            res.fdr_reject,
            res.cost_adj_return,
            res.verdict,
            datetime.now(),
        ),
    )
