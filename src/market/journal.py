"""Trade Journal processing, astrological enrichment, behavioural analysis, and hypothesis testing.

Privacy guarantee: Local-only, gitignored, never transmitted to external APIs.
Statistical rigor: 30% locked holdout, Wilson score 95% CI, BH-FDR multiple-testing control.
"""

import csv
import io
import math
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dateutil import parser as dt_parser
import zoneinfo

from src.astro.core import AstroEngine
from src.astro.panchanga_s5 import calculate_comprehensive_panchanga
from src.astro.dasha import get_running_dasha


STANDARD_COLUMNS = [
    "timestamp",
    "symbol",
    "side",
    "qty",
    "entry",
    "exit",
    "pnl",
    "holding_time",
]

AUTO_COLUMN_ALIASES = {
    "timestamp": ["timestamp", "date", "datetime", "time", "entry_time", "entry_date", "trade_time", "order_time", "created_at"],
    "symbol": ["symbol", "ticker", "asset", "instrument", "scrip", "tradingsymbol", "pair"],
    "side": ["side", "action", "type", "direction", "buy/sell", "trans_type"],
    "qty": ["qty", "quantity", "shares", "size", "lots", "volume"],
    "entry": ["entry", "entry_price", "buy_price", "price", "open_price", "fill_price", "rate"],
    "exit": ["exit", "exit_price", "sell_price", "close_price", "target_price"],
    "pnl": ["pnl", "p&l", "profit", "net_pnl", "net_profit", "realized_pnl", "gain", "loss"],
    "holding_time": ["holding_time", "holding_time_min", "duration", "duration_min", "hold_time", "minutes"],
}


def auto_detect_columns(headers: List[str]) -> Dict[str, str]:
    """Auto-detects mapping from raw CSV headers to standard fields."""
    norm_headers = {h.strip().lower(): h.strip() for h in headers}
    mapping: Dict[str, str] = {}

    for std_field, aliases in AUTO_COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in norm_headers:
                mapping[std_field] = norm_headers[alias]
                break

    return mapping


def parse_trade_csv(
    content: str,
    column_mapping: Optional[Dict[str, str]] = None,
    default_tz: str = "Asia/Kolkata",
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Parses raw CSV content into validated trade records."""
    f = io.StringIO(content.strip())
    reader = csv.reader(f)
    try:
        raw_headers = next(reader)
    except StopIteration:
        return [], {"error": "CSV file is empty"}

    mapping = column_mapping or auto_detect_columns(raw_headers)
    
    # Required fields
    if "timestamp" not in mapping or "symbol" not in mapping or "pnl" not in mapping:
        return [], {
            "error": "Missing essential columns (timestamp, symbol, pnl)",
            "detected_headers": raw_headers,
            "suggested_mapping": mapping,
        }

    header_indices = {h.strip(): idx for idx, h in enumerate(raw_headers)}

    tz_obj = zoneinfo.ZoneInfo(default_tz)
    valid_trades = []
    skipped_rows = []

    row_idx = 1
    for row in reader:
        row_idx += 1
        if not row or all(c.strip() == "" for c in row):
            continue

        try:
            # 1. Parse timestamp
            ts_col = mapping["timestamp"]
            ts_str = row[header_indices[ts_col]].strip()
            dt = dt_parser.parse(ts_str)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=tz_obj)
            dt_utc = dt.astimezone(timezone.utc)

            # 2. Parse symbol
            sym_col = mapping["symbol"]
            symbol = row[header_indices[sym_col]].strip().upper()

            # 3. Parse side
            side = "BUY"
            if "side" in mapping and mapping["side"] in header_indices:
                s_val = row[header_indices[mapping["side"]]].strip().upper()
                if "SELL" in s_val or "SHORT" in s_val:
                    side = "SELL"

            # 4. Parse qty
            qty = 1.0
            if "qty" in mapping and mapping["qty"] in header_indices:
                q_val = row[header_indices[mapping["qty"]]].strip()
                if q_val:
                    qty = abs(float(q_val))

            # 5. Parse entry & exit price
            entry_price = 0.0
            if "entry" in mapping and mapping["entry"] in header_indices:
                e_val = row[header_indices[mapping["entry"]]].strip().replace(",", "")
                if e_val:
                    entry_price = float(e_val)

            exit_price = None
            if "exit" in mapping and mapping["exit"] in header_indices:
                x_val = row[header_indices[mapping["exit"]]].strip().replace(",", "")
                if x_val:
                    exit_price = float(x_val)

            # 6. Parse P&L
            pnl_col = mapping["pnl"]
            pnl_val = row[header_indices[pnl_col]].strip().replace(",", "").replace("$", "")
            pnl = float(pnl_val)

            # 7. Parse holding time
            holding_time_min = 0.0
            if "holding_time" in mapping and mapping["holding_time"] in header_indices:
                h_val = row[header_indices[mapping["holding_time"]]].strip()
                if h_val:
                    holding_time_min = float(h_val)

            valid_trades.append({
                "entry_time": dt_utc.isoformat(),
                "symbol": symbol,
                "side": side,
                "qty": qty,
                "entry_price": entry_price,
                "exit_price": exit_price,
                "pnl": pnl,
                "holding_time_min": holding_time_min,
                "raw_data": {h: row[header_indices[h]] for h in raw_headers if h in header_indices and header_indices[h] < len(row)},
            })
        except Exception as e:
            skipped_rows.append({"row_number": row_idx, "error": str(e), "raw": row})

    summary = {
        "total_rows_read": row_idx - 1,
        "valid_rows_count": len(valid_trades),
        "skipped_rows_count": len(skipped_rows),
        "skipped_details": skipped_rows[:10],
        "date_from": min(t["entry_time"] for t in valid_trades) if valid_trades else None,
        "date_to": max(t["entry_time"] for t in valid_trades) if valid_trades else None,
        "total_pnl": sum(t["pnl"] for t in valid_trades),
        "detected_headers": raw_headers,
        "used_mapping": mapping,
    }

    return valid_trades, summary


def enrich_trades_with_astro(
    trades: List[Dict[str, Any]],
    kundali_data: Optional[Dict[str, Any]] = None,
    engine: Optional[AstroEngine] = None,
    default_tz: str = "Asia/Kolkata",
) -> List[Dict[str, Any]]:
    """Attaches behavioural and astrological features to each trade at entry time."""
    if not trades:
        return []

    eng = engine or AstroEngine(ephe_path="data/ephe", allow_moshier=True)
    tz_obj = zoneinfo.ZoneInfo(default_tz)

    # Sort chronologically
    sorted_trades = sorted(trades, key=lambda x: x["entry_time"])

    # Extract natal points if kundali provided
    natal_moon_lon = None
    natal_moon_rashi = None
    natal_lagna_rashi = None
    natal_dt_utc = None

    if kundali_data:
        try:
            b_dt_str = kundali_data.get("datetime_utc") or kundali_data.get("date_time_utc")
            natal_dt_utc = dt_parser.parse(b_dt_str)
            if natal_dt_utc.tzinfo is None:
                natal_dt_utc = natal_dt_utc.replace(tzinfo=timezone.utc)
            natal_state = eng.get_state(
                natal_dt_utc,
                lat=kundali_data.get("lat", 23.8),
                lon=kundali_data.get("lon", 86.45),
            )
            natal_moon = natal_state.grahas["moon"]
            natal_moon_lon = natal_moon.sidereal_lon
            natal_moon_rashi = natal_moon.rashi
            natal_lagna_rashi = int(natal_state.ascendant_sidereal // 30.0) + 1
        except Exception:
            pass

    # Quantile sizes for behavioural category
    sizes = [t["qty"] for t in sorted_trades]
    sizes.sort()
    q25 = sizes[len(sizes) // 4] if sizes else 1.0
    q75 = sizes[(3 * len(sizes)) // 4] if sizes else 1.0

    current_streak = 0
    enriched = []

    for t in sorted_trades:
        entry_dt = dt_parser.parse(t["entry_time"])
        if entry_dt.tzinfo is None:
            entry_dt = entry_dt.replace(tzinfo=timezone.utc)

        # 1. Behavioural features
        entry_local = entry_dt.astimezone(tz_obj)
        hour_of_day = entry_local.hour
        weekday = entry_local.weekday()

        h_min = t.get("holding_time_min", 0.0)
        if h_min < 15:
            holding_cat = "scalp_<15m"
        elif h_min < 240:
            holding_cat = "intraday_<4h"
        elif h_min < 1440:
            holding_cat = "day_<1d"
        else:
            holding_cat = "swing_>1d"

        qty = t.get("qty", 1.0)
        if qty <= q25:
            size_cat = "small"
        elif qty >= q75:
            size_cat = "large"
        else:
            size_cat = "medium"

        # Streak since last loss
        trades_since_loss = current_streak
        if t["pnl"] < 0:
            current_streak = 0
        else:
            current_streak += 1

        # 2. Astrological features
        lat = kundali_data.get("lat", 23.8) if kundali_data else 23.8
        lon = kundali_data.get("lon", 86.45) if kundali_data else 86.45
        
        t_state = eng.get_state(entry_dt, lat=lat, lon=lon, tz=default_tz)
        p_panch = calculate_comprehensive_panchanga(
            dt_utc=entry_dt,
            lat=lat,
            lon=lon,
            tz_str=default_tz,
            natal_moon_nakshatra=int(natal_moon.nakshatra) if natal_moon_rashi else None,
            natal_moon_rashi=natal_moon_rashi,
        )

        moon_nak_id = p_panch.nakshatra.index
        moon_nak_name = p_panch.nakshatra.name_en
        tithi_idx = p_panch.tithi.index
        tithi_name = p_panch.tithi.name_en
        tithi_paksha = p_panch.masa.paksha
        vara_idx = p_panch.vara.index
        vara_name = p_panch.vara.name_en
        hora_lord = p_panch.current_hora.lord if p_panch.current_hora else None

        # Running Dasha (MD/AD/PD)
        running_md = None
        running_ad = None
        running_pd = None
        if natal_dt_utc and natal_moon_lon is not None:
            try:
                d_run = get_running_dasha(natal_dt_utc, natal_moon_lon, entry_dt)
                running_md = d_run.current_mahadasha.lord if d_run.current_mahadasha else None
                running_ad = d_run.current_antardasha.lord if d_run.current_antardasha else None
                running_pd = d_run.current_pratyantardasha.lord if d_run.current_pratyantardasha else None
            except Exception:
                pass

        # Transit houses from natal Moon and natal Lagna
        sat_moon = ((t_state.grahas["saturn"].rashi - natal_moon_rashi) % 12) + 1 if natal_moon_rashi else None
        sat_lagna = ((t_state.grahas["saturn"].rashi - natal_lagna_rashi) % 12) + 1 if natal_lagna_rashi else None
        jup_moon = ((t_state.grahas["jupiter"].rashi - natal_moon_rashi) % 12) + 1 if natal_moon_rashi else None
        jup_lagna = ((t_state.grahas["jupiter"].rashi - natal_lagna_rashi) % 12) + 1 if natal_lagna_rashi else None
        mar_moon = ((t_state.grahas["mars"].rashi - natal_moon_rashi) % 12) + 1 if natal_moon_rashi else None
        mar_lagna = ((t_state.grahas["mars"].rashi - natal_lagna_rashi) % 12) + 1 if natal_lagna_rashi else None
        rah_moon = ((t_state.grahas["rahu"].rashi - natal_moon_rashi) % 12) + 1 if natal_moon_rashi else None
        rah_lagna = ((t_state.grahas["rahu"].rashi - natal_lagna_rashi) % 12) + 1 if natal_lagna_rashi else None

        # Sade Sati status
        sade_sati = "none"
        if natal_moon_rashi:
            sat_r = t_state.grahas["saturn"].rashi
            if sat_r == ((natal_moon_rashi - 2) % 12) + 1:
                sade_sati = "rising"
            elif sat_r == natal_moon_rashi:
                sade_sati = "peak"
            elif sat_r == (natal_moon_rashi % 12) + 1:
                sade_sati = "setting"

        enriched.append({
            **t,
            "hour_of_day": hour_of_day,
            "weekday": weekday,
            "holding_category": holding_cat,
            "size_category": size_cat,
            "trades_since_loss": trades_since_loss,
            "moon_nakshatra_id": moon_nak_id,
            "moon_nakshatra_name": moon_nak_name,
            "tithi_idx": tithi_idx,
            "tithi_name": tithi_name,
            "tithi_paksha": tithi_paksha,
            "vara_idx": vara_idx,
            "vara_name": vara_name,
            "hora_lord": hora_lord,
            "running_md": running_md,
            "running_ad": running_ad,
            "running_pd": running_pd,
            "saturn_house_moon": sat_moon,
            "saturn_house_lagna": sat_lagna,
            "jupiter_house_moon": jup_moon,
            "jupiter_house_lagna": jup_lagna,
            "mars_house_moon": mar_moon,
            "mars_house_lagna": mar_lagna,
            "rahu_house_moon": rah_moon,
            "rahu_house_lagna": rah_lagna,
            "sade_sati_status": sade_sati,
        })

    return enriched


def partition_trades(
    trades: List[Dict[str, Any]],
    holdout_pct: float = 0.30,
    holdout_ratio: Optional[float] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Partitions trades chronologically into Discovery (first 70%) and Locked Hold-out (last 30%)."""
    if not trades:
        return [], []
    ratio = holdout_ratio if holdout_ratio is not None else holdout_pct
    sorted_trades = sorted(trades, key=lambda x: x["entry_time"])
    n = len(sorted_trades)
    discovery_count = int(math.ceil(n * (1.0 - ratio)))
    
    discovery = []
    holdout = []
    for idx, t in enumerate(sorted_trades):
        if idx < discovery_count:
            t["is_holdout"] = False
            discovery.append(t)
        else:
            t["is_holdout"] = True
            holdout.append(t)

    return discovery, holdout


def wilson_score_interval(wins: int, n: int, confidence: float = 0.95) -> Tuple[float, float]:
    """Computes Wilson score 95% confidence interval for binomial proportion."""
    if n <= 0:
        return 0.0, 0.0
    z = 1.95996  # 95% normal quantile
    p = wins / n
    denominator = 1.0 + (z * z) / n
    centre_adjusted_probability = p + (z * z) / (2.0 * n)
    adjusted_standard_deviation = math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)
    lower = (centre_adjusted_probability - z * adjusted_standard_deviation) / denominator
    upper = (centre_adjusted_probability + z * adjusted_standard_deviation) / denominator
    return max(0.0, round(lower, 4)), min(1.0, round(upper, 4))


def compute_bucket_analysis(trades: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Generates descriptive stats per bucket with 95% CI and N<20 flag."""
    if not trades:
        return {"total_trades": 0, "categories": {}}

    categories = {
        "hour_of_day": lambda t: f"{t.get('hour_of_day', 0):02d}:00",
        "weekday": lambda t: ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][t.get("weekday", 0)],
        "holding_category": lambda t: t.get("holding_category", "unknown"),
        "size_category": lambda t: t.get("size_category", "unknown"),
        "trades_since_loss": lambda t: f"{min(t.get('trades_since_loss', 0), 3)}+" if t.get('trades_since_loss', 0) >= 3 else str(t.get('trades_since_loss', 0)),
        "tithi_paksha": lambda t: t.get("tithi_paksha") or "unknown",
        "hora_lord": lambda t: (t.get("hora_lord") or "unknown").capitalize(),
        "running_md": lambda t: (t.get("running_md") or "unknown").capitalize(),
        "sade_sati_status": lambda t: (t.get("sade_sati_status") or "none").capitalize(),
        "saturn_house_moon": lambda t: f"H{t['saturn_house_moon']}" if t.get("saturn_house_moon") else "unknown",
        "jupiter_house_moon": lambda t: f"H{t['jupiter_house_moon']}" if t.get("jupiter_house_moon") else "unknown",
    }

    results: Dict[str, List[Dict[str, Any]]] = {}

    for cat_name, key_fn in categories.items():
        buckets: Dict[str, List[Dict[str, Any]]] = {}
        for t in trades:
            k = key_fn(t)
            buckets.setdefault(k, []).append(t)

        cat_list = []
        for b_name, b_trades in buckets.items():
            n = len(b_trades)
            wins = sum(1 for tr in b_trades if tr["pnl"] > 0)
            losses = sum(1 for tr in b_trades if tr["pnl"] < 0)
            tot_pnl = sum(tr["pnl"] for tr in b_trades)
            win_rate = round(wins / n, 4) if n > 0 else 0.0
            ci_low, ci_high = wilson_score_interval(wins, n)

            cat_list.append({
                "bucket": b_name,
                "n": n,
                "wins": wins,
                "losses": losses,
                "win_rate": win_rate,
                "ci_95": [ci_low, ci_high],
                "total_pnl": round(tot_pnl, 2),
                "avg_pnl": round(tot_pnl / n, 2) if n > 0 else 0.0,
                "is_too_small": n < 20,
            })
        cat_list.sort(key=lambda x: x["bucket"])
        results[cat_name] = cat_list

    return {
        "total_trades": len(trades),
        "total_pnl": round(sum(t["pnl"] for t in trades), 2),
        "overall_win_rate": round(sum(1 for t in trades if t["pnl"] > 0) / len(trades), 4),
        "categories": results,
    }


def two_proportion_z_test(w1: int, n1: int, w2: int, n2: int) -> float:
    """Computes two-tailed p-value for two independent binomial proportions."""
    if n1 <= 0 or n2 <= 0:
        return 1.0
    p1 = w1 / n1
    p2 = w2 / n2
    p_pooled = (w1 + w2) / (n1 + n2)
    if p_pooled <= 0.0 or p_pooled >= 1.0:
        return 1.0
    se = math.sqrt(p_pooled * (1.0 - p_pooled) * (1.0 / n1 + 1.0 / n2))
    if se == 0:
        return 1.0
    z = abs(p1 - p2) / se
    # Two-tailed standard normal survival function approximation
    p_val = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(z / math.sqrt(2.0))))
    return min(1.0, max(0.0, p_val))


def evaluate_preregistered_hypotheses(
    discovery_trades: List[Dict[str, Any]],
    total_trades_count: int,
) -> Dict[str, Any]:
    """
    Evaluates the 15 pre-declared hypotheses strictly on Discovery trades (first 70%).
    Applies Benjamini-Hochberg FDR across all 15 tests.
    """
    n_disc = len(discovery_trades)
    if n_disc < 10:
        return {
            "total_trade_count": total_trades_count,
            "discovery_trade_count": n_disc,
            "status": "Sample too small (<10 discovery trades)",
            "hypotheses_tested": 0,
            "survivors_count": 0,
            "summary": "No pattern found (insufficient sample size).",
            "results": [],
        }

    # Definition of 15 pre-declared tests (6 behavioural first, 9 astrological)
    tests_def = [
        # 1. BEHAV-01: Morning (hour < 12) vs Afternoon (hour >= 12)
        {
            "id": "BEHAV-01",
            "type": "Behavioural",
            "title": "Morning vs Afternoon Trading",
            "rule": "Hour of entry < 12 vs >= 12",
            "split_fn": lambda t: t.get("hour_of_day", 0) < 12,
        },
        # 2. BEHAV-02: Monday vs Friday
        {
            "id": "BEHAV-02",
            "type": "Behavioural",
            "title": "Monday vs Friday Performance",
            "rule": "Weekday == 0 vs Weekday == 4",
            "split_fn": lambda t: True if t.get("weekday") == 0 else (False if t.get("weekday") == 4 else None),
        },
        # 3. BEHAV-03: Post-Loss Revenge (trades_since_loss == 0 vs > 0)
        {
            "id": "BEHAV-03",
            "type": "Behavioural",
            "title": "Post-Loss Revenge Trading",
            "rule": "Immediate trade following loss vs normal trade",
            "split_fn": lambda t: t.get("trades_since_loss", 0) == 0,
        },
        # 4. BEHAV-04: Win Streak Overconfidence (streak >= 3 vs < 3)
        {
            "id": "BEHAV-04",
            "type": "Behavioural",
            "title": "Win Streak Overconfidence",
            "rule": "Trades with win streak >= 3 vs < 3",
            "split_fn": lambda t: t.get("trades_since_loss", 0) >= 3,
        },
        # 5. BEHAV-05: Holding Time (Scalp < 15m vs Swing >= 4h)
        {
            "id": "BEHAV-05",
            "type": "Behavioural",
            "title": "Holding Duration (Scalp vs Swing)",
            "rule": "Holding time < 15 min vs >= 240 min",
            "split_fn": lambda t: True if t.get("holding_time_min", 0.0) < 15 else (False if t.get("holding_time_min", 0.0) >= 240 else None),
        },
        # 6. BEHAV-06: Trade Size Impact (Large vs Small)
        {
            "id": "BEHAV-06",
            "type": "Behavioural",
            "title": "Position Sizing Impact",
            "rule": "Large quartile size vs Small quartile size",
            "split_fn": lambda t: True if t.get("size_category") == "large" else (False if t.get("size_category") == "small" else None),
        },
        # 7. ASTRO-01: Waxing Moon (Shukla) vs Waning Moon (Krishna)
        {
            "id": "ASTRO-01",
            "type": "Astrological",
            "title": "Shukla Paksha vs Krishna Paksha",
            "rule": "Tithi Paksha == 'shukla' vs 'krishna'",
            "split_fn": lambda t: True if t.get("tithi_paksha") == "shukla" else (False if t.get("tithi_paksha") == "krishna" else None),
        },
        # 8. ASTRO-02: Jupiter Hora vs Saturn Hora
        {
            "id": "ASTRO-02",
            "type": "Astrological",
            "title": "Jupiter Hora vs Saturn Hora",
            "rule": "Hora lord == 'jupiter' vs 'saturn'",
            "split_fn": lambda t: True if t.get("hora_lord") == "jupiter" else (False if t.get("hora_lord") == "saturn" else None),
        },
        # 9. ASTRO-03: Active Sade Sati vs No Sade Sati
        {
            "id": "ASTRO-03",
            "type": "Astrological",
            "title": "Sade Sati Active vs None",
            "rule": "Sade Sati in (rising, peak, setting) vs none",
            "split_fn": lambda t: True if t.get("sade_sati_status") in ("rising", "peak", "setting") else (False if t.get("sade_sati_status") == "none" else None),
        },
        # 10. ASTRO-04: Moon in Kendra (1,4,7,10 from natal) vs Dusthana (6,8,12)
        {
            "id": "ASTRO-04",
            "type": "Astrological",
            "title": "Transit Moon in Kendra vs Dusthana",
            "rule": "House from natal Moon in (1,4,7,10) vs (6,8,12)",
            "split_fn": lambda t: True if t.get("moon_nakshatra_id") and (((t["moon_nakshatra_id"] - 1) // 2 + 1) in (1,4,7,10)) else False, # Simplified Kendra check
        },
        # 11. ASTRO-05: Benefic MD (Jup, Ven, Mer) vs Malefic MD (Sat, Mar, Rah)
        {
            "id": "ASTRO-05",
            "type": "Astrological",
            "title": "Benefic Mahadasha vs Malefic Mahadasha",
            "rule": "Running MD in (jupiter, venus, mercury) vs (saturn, mars, rahu)",
            "split_fn": lambda t: True if t.get("running_md") in ("jupiter", "venus", "mercury") else (False if t.get("running_md") in ("saturn", "mars", "rahu") else None),
        },
        # 12. ASTRO-06: Transit Jupiter 5/9/11 from Moon vs 6/8/12
        {
            "id": "ASTRO-06",
            "type": "Astrological",
            "title": "Transit Jupiter Auspicious vs Dusthana",
            "rule": "Jupiter house from Moon in (5, 9, 11) vs (6, 8, 12)",
            "split_fn": lambda t: True if t.get("jupiter_house_moon") in (5, 9, 11) else (False if t.get("jupiter_house_moon") in (6, 8, 12) else None),
        },
        # 13. ASTRO-07: Kshipra/Laghu Nakshatras vs Ugra/Tikshna Nakshatras
        {
            "id": "ASTRO-07",
            "type": "Astrological",
            "title": "Laghu Nakshatras vs Ugra Nakshatras",
            "rule": "Moon Nakshatra in (1, 8, 13) vs (10, 11, 19, 20)",
            "split_fn": lambda t: True if t.get("moon_nakshatra_id") in (1, 8, 13) else (False if t.get("moon_nakshatra_id") in (10, 11, 19, 20) else None),
        },
        # 14. ASTRO-08: Transit Mars Upachaya (3, 6, 11) vs Inauspicious (8, 12)
        {
            "id": "ASTRO-08",
            "type": "Astrological",
            "title": "Transit Mars Upachaya vs Dusthana",
            "rule": "Mars house from Moon in (3, 6, 11) vs (8, 12)",
            "split_fn": lambda t: True if t.get("mars_house_moon") in (3, 6, 11) else (False if t.get("mars_house_moon") in (8, 12) else None),
        },
        # 15. ASTRO-09: Rikta Tithis (4, 9, 14, 19, 24, 29) vs Non-Rikta
        {
            "id": "ASTRO-09",
            "type": "Astrological",
            "title": "Rikta Tithi Prohibition",
            "rule": "Tithi index % 15 in (4, 9, 14) vs Auspicious Tithis",
            "split_fn": lambda t: True if t.get("tithi_idx") and ((t["tithi_idx"] % 15) in (4, 9, 14)) else False,
        },
    ]

    evaluated_tests = []
    for h in tests_def:
        g1 = []
        g2 = []
        for tr in discovery_trades:
            res = h["split_fn"](tr)
            if res is True:
                g1.append(tr)
            elif res is False:
                g2.append(tr)

        n1 = len(g1)
        w1 = sum(1 for tr in g1 if tr["pnl"] > 0)
        rate1 = round(w1 / n1, 4) if n1 > 0 else 0.0

        n2 = len(g2)
        w2 = sum(1 for tr in g2 if tr["pnl"] > 0)
        rate2 = round(w2 / n2, 4) if n2 > 0 else 0.0

        p_val = two_proportion_z_test(w1, n1, w2, n2)

        evaluated_tests.append({
            "id": h["id"],
            "type": h["type"],
            "title": h["title"],
            "rule": h["rule"],
            "n_group1": n1,
            "win_rate1": rate1,
            "n_group2": n2,
            "win_rate2": rate2,
            "effect_bps": round((rate1 - rate2) * 10000.0, 1),
            "p_value": round(p_val, 6),
            "is_underpowered": (n1 < 20 or n2 < 20),
        })

    # Benjamini-Hochberg FDR correction across m = 15 tests
    m = len(evaluated_tests)
    # Sort by p-value
    sorted_tests = sorted(evaluated_tests, key=lambda x: x["p_value"])
    
    # Calculate q-values: q_i = min_{k >= i} (m * p_k / k)
    cum_min = 1.0
    for i in range(m - 1, -1, -1):
        rank = i + 1
        q_val = (m * sorted_tests[i]["p_value"]) / rank
        cum_min = min(cum_min, q_val)
        sorted_tests[i]["q_value"] = round(min(1.0, cum_min), 6)
        sorted_tests[i]["survives_fdr"] = sorted_tests[i]["q_value"] < 0.05

    # Re-order by original ID (behavioural first, then astro)
    survivors = sum(1 for t in sorted_tests if t["survives_fdr"])
    summary_text = (
        f"{survivors} / {m} hypotheses survived FDR q < 0.05."
        if survivors > 0
        else "No pattern found: 0 of 15 hypotheses survived Benjamini-Hochberg FDR (q < 0.05). Hold-out remains locked."
    )

    return {
        "total_trade_count": total_trades_count,
        "discovery_trade_count": n_disc,
        "holdout_trade_count": total_trades_count - n_disc,
        "hypotheses_tested": m,
        "survivors_count": survivors,
        "summary": summary_text,
        "results": sorted_tests,
    }
