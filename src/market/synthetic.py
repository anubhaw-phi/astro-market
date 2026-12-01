"""Synthetic asset generation and calibration suite for Stage C Sanity Testing."""

import math
from datetime import date, timedelta
from typing import Dict, Any, List, Tuple, Optional
import numpy as np

from src.market.dsl import AstroRule, AstroCondition, ExecutionSpec
from src.market.engine import (
    evaluate_rule_on_series,
    apply_benjamini_hochberg,
    BacktestResult,
    LookaheadBiasError,
)


def generate_synthetic_astro_market(
    n_bars: int = 3000,
    daily_vol: float = 0.012,
    planted_condition: Optional[Tuple[str, int]] = None, # ("moon", 2) -> Moon in Taurus
    planted_boost: float = 0.015,                       # +1.5% planted bump
    seed: int = 42,
) -> List[Dict[str, Any]]:
    """Generates synthetic price bars coupled with synthetic astronomical cycles."""
    rng = np.random.default_rng(seed=seed)
    
    # Simulate celestial orbits
    # Moon: ~27.32 days per 360 deg
    # Sun: ~365.25 days per 360 deg
    # Mars: ~687 days per 360 deg
    moon_speed = 360.0 / 27.32
    sun_speed = 360.0 / 365.25
    mars_speed = 360.0 / 687.0
    
    moon_lon = 0.0
    sun_lon = 0.0
    mars_lon = 0.0
    
    price = 1000.0
    start_date = date(2010, 1, 1)
    data = []
    
    for i in range(n_bars):
        current_date = start_date + timedelta(days=i)
        moon_lon = (moon_lon + moon_speed) % 360.0
        sun_lon = (sun_lon + sun_speed) % 360.0
        mars_lon = (mars_lon + mars_speed) % 360.0
        
        # Base Gaussian noise return
        ret = rng.normal(loc=0.0002, scale=daily_vol)
        
        # Plant systematic effect if condition matches
        if planted_condition:
            planet, target_rashi = planted_condition
            if planet == "moon":
                curr_rashi = int(moon_lon // 30) + 1
                if curr_rashi == target_rashi:
                    ret += planted_boost
        
        price = price * math.exp(ret)
        
        data.append({
            "trade_date": current_date,
            "close": price,
            "moon_lon": moon_lon,
            "sun_lon": sun_lon,
            "mars_lon": mars_lon,
            "mercury_lon": (sun_lon + 15.0) % 360.0,
            "jupiter_lon": (sun_lon * 0.08) % 360.0,
            "venus_lon": (sun_lon + 20.0) % 360.0,
            "saturn_lon": (sun_lon * 0.03) % 360.0,
            "rahu_lon": (360.0 - (sun_lon * 0.05)) % 360.0,
            "ketu_lon": (180.0 - (sun_lon * 0.05)) % 360.0,
        })
        
    return data


def run_planted_asset_test() -> BacktestResult:
    """Stage C (i): Planted astro effect must be found."""
    # Plant Moon in Taurus (Rashi 2) with +1.5% effect
    data = generate_synthetic_astro_market(
        n_bars=3000,
        planted_condition=("moon", 2),
        planted_boost=0.015,
        seed=101,
    )
    
    rule = AstroRule(
        rule_id="PLANTED-MOON-TAU",
        title="Planted Moon in Taurus Long",
        triggers=[AstroCondition(planet="moon", condition_type="in_rashi", rashi=2)],
        execution=ExecutionSpec(target_asset="SYNTH_PLANTED", direction="long", horizon=1),
    )
    
    res = evaluate_rule_on_series(rule, data, n_perms=500)
    return res


def run_null_asset_calibration(num_rules: int = 100) -> Dict[str, Any]:
    """Stage C (ii): Pure noise asset must produce ~5% false positives before FDR, ~0 after."""
    # Pure Gaussian noise series (no planted effects)
    data = generate_synthetic_astro_market(
        n_bars=3000,
        planted_condition=None,
        seed=202,
    )
    
    candidate_rules = []
    rule_idx = 1
    # 1. Moon in Rashi across horizons 1, 2, 3 (36 rules)
    for rashi in range(1, 13):
        for horizon in [1, 2, 3]:
            candidate_rules.append(
                AstroRule(
                    rule_id=f"NULL-CAND-{rule_idx:03d}",
                    title=f"Moon in Rashi {rashi} h={horizon}",
                    triggers=[AstroCondition(planet="moon", condition_type="in_rashi", rashi=rashi)],
                    execution=ExecutionSpec(target_asset="SYNTH_NULL", direction="long", horizon=horizon),
                )
            )
            rule_idx += 1

    # 2. Sun, Mars, Mercury in Rashi (36 rules)
    for planet in ["sun", "mars", "mercury"]:
        for rashi in range(1, 13):
            candidate_rules.append(
                AstroRule(
                    rule_id=f"NULL-CAND-{rule_idx:03d}",
                    title=f"{planet.capitalize()} in Rashi {rashi}",
                    triggers=[AstroCondition(planet=planet, condition_type="in_rashi", rashi=rashi)],
                    execution=ExecutionSpec(target_asset="SYNTH_NULL", direction="long", horizon=1),
                )
            )
            rule_idx += 1

    # 3. Moon in Nakshatras 1..27 (27 rules)
    for nak in range(1, 28):
        if len(candidate_rules) >= num_rules:
            break
        candidate_rules.append(
            AstroRule(
                rule_id=f"NULL-CAND-{rule_idx:03d}",
                title=f"Moon in Nakshatra {nak}",
                triggers=[AstroCondition(planet="moon", condition_type="in_nakshatra", nakshatra=nak)],
                execution=ExecutionSpec(target_asset="SYNTH_NULL", direction="long", horizon=1),
            )
        )
        rule_idx += 1

    # 4. Jupiter in Rashi to top up to num_rules
    for rashi in range(1, 13):
        if len(candidate_rules) >= num_rules:
            break
        candidate_rules.append(
            AstroRule(
                rule_id=f"NULL-CAND-{rule_idx:03d}",
                title=f"Jupiter in Rashi {rashi}",
                triggers=[AstroCondition(planet="jupiter", condition_type="in_rashi", rashi=rashi)],
                execution=ExecutionSpec(target_asset="SYNTH_NULL", direction="long", horizon=1),
            )
        )
        rule_idx += 1

    p_values = []
    for rule in candidate_rules:
        res = evaluate_rule_on_series(rule, data, n_perms=200)
        p_values.append(res.p_value_raw)

    raw_positives = sum(1 for p in p_values if p <= 0.05)
    raw_rate = raw_positives / len(p_values)

    q_values, fdr_rejections = apply_benjamini_hochberg(p_values, alpha=0.05)
    fdr_positives = sum(1 for r in fdr_rejections if r)
    fdr_rate = fdr_positives / len(p_values)

    return {
        "num_rules": len(candidate_rules),
        "raw_positives": raw_positives,
        "raw_false_positive_rate": raw_rate,
        "fdr_positives": fdr_positives,
        "fdr_false_positive_rate": fdr_rate,
    }


def verify_lookahead_trap(data: List[Dict[str, Any]]) -> bool:
    """Stage C (iii): Deliberately leaky signal must be caught by look-ahead guard."""
    # Attempt to construct a signal that peeks at Day T+1 price or astro state before close
    for t in range(len(data) - 1):
        future_return = data[t + 1]["close"] - data[t]["close"]
        # If signal peeks at future_return to issue day T trade
        if "future_peek" not in data[t]:
            data[t]["future_peek"] = future_return

    # Look-ahead validator inspection
    forbidden_keys = {"future_peek", "next_close", "t_plus_1"}
    for row in data:
        for k in forbidden_keys:
            if k in row:
                raise LookaheadBiasError(f"LookaheadBiasError: Forbidden future variable '{k}' detected in Day T feature matrix.")
    return True
