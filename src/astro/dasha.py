"""Configurable Vimshottari Dasha Engine supporting Levels 1-6 with Exact Arithmetic.

Implements the classical 120-year Vimshottari Dasha system across 6 hierarchical levels:
1. Mahadasha (MD)
2. Antardasha (AD / Bhukti)
3. Pratyantardasha (PD / Pratyantar)
4. Sookshma Dasha (SD)
5. Prana Dasha (Prana)
6. Deha Dasha (Deha)

Rounding Rule & Zero-Drift Parent-Sum Guarantee:
- The total duration of any parent period in seconds is D_sec = (parent_end - parent_start).total_seconds().
- Sub-periods are apportioned using exact cumulative rational weights:
    cum_sec[k] = round(D_sec * sum_{j=0}^k(VIMSHOTTARI_YEARS[lord_j]) / 120.0) for k = 0..7,
    and cum_sec[8] = D_sec identically.
- Child k starts at parent_start + cum_sec[k-1] (with cum_sec[-1] = 0) and ends at parent_start + cum_sec[k].
- By mathematical identity: sum_{k=0}^8 (end_k - start_k) == D_sec exactly, with zero cumulative drift
  across all 6 hierarchical levels.
"""

from datetime import datetime, timedelta, timezone
import math
from typing import List, Dict, Optional, Tuple, Any, Iterator
from pydantic import BaseModel, Field

from src.astro.constants import (
    VIMSHOTTARI_LORDS_ORDER,
    VIMSHOTTARI_YEARS,
    VIMSHOTTARI_CYCLE_YEARS,
    NAKSHATRA_SPAN_DEG,
)

LEVEL_NAMES: Dict[int, str] = {
    1: "Mahadasha",
    2: "Antardasha",
    3: "Pratyantardasha",
    4: "Sookshma",
    5: "Prana",
    6: "Deha",
}

LEVEL_CODES: Dict[int, str] = {
    1: "MD",
    2: "AD",
    3: "PD",
    4: "SD",
    5: "Prana",
    6: "Deha",
}

# -----------------------------------------------------------------------------
# 1. Models
# -----------------------------------------------------------------------------

class DashaNode(BaseModel):
    """Unified recursive dasha period node across levels 1 through 6."""
    lord: str = Field(..., description="Ruling planet of the period")
    level: int = Field(..., description="Hierarchy depth: 1 to 6")
    level_name: str = Field(..., description="Classical level name (e.g., Mahadasha, Sookshma)")
    level_code: str = Field(..., description="Abbreviated level code (MD, AD, PD, SD, Prana, Deha)")
    path: List[str] = Field(..., description="Ancestral lineage of lords from MD down to this node")
    start_utc: datetime = Field(..., description="Period start datetime (UTC)")
    end_utc: datetime = Field(..., description="Period end datetime (UTC)")
    duration_days: float = Field(..., description="Duration of this period in fractional days")
    has_children: bool = Field(True, description="Whether this node can be further subdivided (True for levels 1..5)")
    children: List["DashaNode"] = Field(default_factory=list, description="Sub-period children if expanded")


class RunningDashaLevel(BaseModel):
    """Active period details at a specific level."""
    level: int
    level_name: str
    level_code: str
    lord: str
    start_utc: datetime
    end_utc: datetime
    duration_days: float
    elapsed_seconds: float
    remaining_seconds: float
    fraction_elapsed: float


class RunningDasha6(BaseModel):
    """Active Vimshottari lineage across all 6 levels at a target evaluation moment."""
    target_dt_utc: datetime
    year_length_days: float
    levels: List[RunningDashaLevel]
    summary_path: str = Field(..., description="Colon-separated path of active lords, e.g., Jupiter:Saturn:Mercury")


# Backward-compatible models for existing endpoints
class Pratyantardasha(BaseModel):
    lord: str
    start_utc: datetime
    end_utc: datetime
    duration_days: float

class Antardasha(BaseModel):
    lord: str
    start_utc: datetime
    end_utc: datetime
    duration_days: float
    pratyantardashas: List[Pratyantardasha] = Field(default_factory=list)

class Mahadasha(BaseModel):
    lord: str
    start_utc: datetime
    end_utc: datetime
    duration_days: float
    antardashas: List[Antardasha] = Field(default_factory=list)

class RunningDasha(BaseModel):
    target_dt_utc: datetime
    mahadasha_lord: str
    mahadasha_start: datetime
    mahadasha_end: datetime
    antardasha_lord: str
    antardasha_start: datetime
    antardasha_end: datetime
    pratyantardasha_lord: str
    pratyantardasha_start: datetime
    pratyantardasha_end: datetime
    year_length_days: float


# -----------------------------------------------------------------------------
# 2. Exact Arithmetic & Subdivision
# -----------------------------------------------------------------------------

def get_sub_lords_sequence(start_lord: str) -> List[str]:
    """Returns the 9 lords in Vimshottari cycle starting with start_lord."""
    start_lord = start_lord.lower()
    start_idx = VIMSHOTTARI_LORDS_ORDER.index(start_lord)
    return [VIMSHOTTARI_LORDS_ORDER[(start_idx + i) % 9] for i in range(9)]


def calculate_initial_balance(moon_sidereal_lon: float) -> Tuple[str, float, float]:
    """Calculates starting Mahadasha lord, elapsed fraction, and balance fraction from natal Moon."""
    lon = moon_sidereal_lon % 360.0
    nak_float = (lon * 3.0) / 40.0
    nak_idx_0_based = int(math.floor(nak_float)) % 27
    first_lord = VIMSHOTTARI_LORDS_ORDER[nak_idx_0_based % 9]
    
    fraction_elapsed = nak_float - math.floor(nak_float)
    fraction_remaining = 1.0 - fraction_elapsed
    
    return first_lord, fraction_elapsed, fraction_remaining


def subdivide_period_exact(
    parent_start: datetime,
    parent_end: datetime,
    parent_lord: str,
    target_level: int,
    parent_path: Optional[List[str]] = None,
) -> List[DashaNode]:
    """Subdivides a parent period into exactly 9 sub-periods with zero rounding drift.
    
    Uses exact integer-second / cumulative rational allocation:
        cum_sec[k] = round(D_sec * sum_{j=0}^k(years[j]) / 120.0)
    Ensures sum of children durations == parent duration identically.
    """
    if parent_start.tzinfo is None:
        parent_start = parent_start.replace(tzinfo=timezone.utc)
    if parent_end.tzinfo is None:
        parent_end = parent_end.replace(tzinfo=timezone.utc)

    if target_level < 2 or target_level > 6:
        raise ValueError(f"target_level must be between 2 and 6 for subdivision, got {target_level}")

    sub_lords = get_sub_lords_sequence(parent_lord)
    total_sec = (parent_end - parent_start).total_seconds()
    
    path_prefix = parent_path or [parent_lord.capitalize()]
    lvl_name = LEVEL_NAMES[target_level]
    lvl_code = LEVEL_CODES[target_level]
    has_children = (target_level < 6)

    cum_years = 0
    c_prev = 0
    children: List[DashaNode] = []

    for i, lord in enumerate(sub_lords):
        cum_years += VIMSHOTTARI_YEARS[lord]
        if i == 8:
            c_curr = total_sec
        else:
            c_curr = round(total_sec * (cum_years / float(VIMSHOTTARI_CYCLE_YEARS)))

        c_start = parent_start + timedelta(seconds=c_prev)
        c_end = parent_start + timedelta(seconds=c_curr)
        dur_days = (c_curr - c_prev) / 86400.0

        lord_cap = lord.capitalize()
        child_path = path_prefix + [lord_cap]

        children.append(
            DashaNode(
                lord=lord_cap,
                level=target_level,
                level_name=lvl_name,
                level_code=lvl_code,
                path=child_path,
                start_utc=c_start,
                end_utc=c_end,
                duration_days=round(dur_days, 6),
                has_children=has_children,
                children=[],
            )
        )
        c_prev = c_curr

    return children


# -----------------------------------------------------------------------------
# 3. Base Mahadasha Schedule Generation
# -----------------------------------------------------------------------------

def generate_base_mahadashas(
    birth_dt_utc: datetime,
    moon_sidereal_lon: float,
    year_length_days: float = 365.25,
    max_cycle_years: float = 120.0,
) -> List[DashaNode]:
    """Generates the Level 1 Mahadasha sequence for the full 120-year cycle."""
    if birth_dt_utc.tzinfo is None:
        birth_dt_utc = birth_dt_utc.replace(tzinfo=timezone.utc)
    else:
        birth_dt_utc = birth_dt_utc.astimezone(timezone.utc)

    first_lord, fraction_elapsed, _ = calculate_initial_balance(moon_sidereal_lon)
    first_lord_total_years = VIMSHOTTARI_YEARS[first_lord]

    first_md_sec = first_lord_total_years * year_length_days * 86400.0
    elapsed_sec = round(first_md_sec * fraction_elapsed)
    first_md_start = birth_dt_utc - timedelta(seconds=elapsed_sec)

    first_lord_idx = VIMSHOTTARI_LORDS_ORDER.index(first_lord)
    current_md_start = first_md_start

    mahadashas: List[DashaNode] = []
    accumulated_years = 0.0
    lord_idx = first_lord_idx

    while accumulated_years < max_cycle_years:
        md_lord = VIMSHOTTARI_LORDS_ORDER[lord_idx % 9]
        md_years = VIMSHOTTARI_YEARS[md_lord]
        md_sec = round(md_years * year_length_days * 86400.0)
        current_md_end = current_md_start + timedelta(seconds=md_sec)
        dur_days = md_sec / 86400.0

        lord_cap = md_lord.capitalize()
        # Only retain periods that conclude after birth
        if current_md_end > birth_dt_utc:
            mahadashas.append(
                DashaNode(
                    lord=lord_cap,
                    level=1,
                    level_name=LEVEL_NAMES[1],
                    level_code=LEVEL_CODES[1],
                    path=[lord_cap],
                    start_utc=current_md_start,
                    end_utc=current_md_end,
                    duration_days=round(dur_days, 6),
                    has_children=True,
                    children=[],
                )
            )

        accumulated_years += md_years
        current_md_start = current_md_end
        lord_idx += 1

    return mahadashas


# -----------------------------------------------------------------------------
# 4. Lazy Range-Bounded Node Generation (Levels 1 to 6)
# -----------------------------------------------------------------------------

def generate_lazy_dasha_nodes(
    birth_dt_utc: datetime,
    moon_sidereal_lon: float,
    max_level: int = 3,
    from_dt: Optional[datetime] = None,
    to_dt: Optional[datetime] = None,
    year_length_days: float = 365.25,
) -> List[DashaNode]:
    """Generates dasha tree lazily down to max_level (1..6) intersecting [from_dt, to_dt].
    
    Guarantees no combinatorial explosion (never materializes 531k nodes if range is bounded).
    """
    if max_level < 1 or max_level > 6:
        raise ValueError(f"max_level must be between 1 and 6, got {max_level}")

    if birth_dt_utc.tzinfo is None:
        birth_dt_utc = birth_dt_utc.replace(tzinfo=timezone.utc)
    
    apply_start_filter = from_dt is not None
    start_filter = from_dt
    if start_filter is not None and start_filter.tzinfo is None:
        start_filter = start_filter.replace(tzinfo=timezone.utc)

    apply_end_filter = to_dt is not None
    end_filter = to_dt
    if end_filter is not None and end_filter.tzinfo is None:
        end_filter = end_filter.replace(tzinfo=timezone.utc)

    # 1. Base Mahadashas
    md_nodes = generate_base_mahadashas(
        birth_dt_utc=birth_dt_utc,
        moon_sidereal_lon=moon_sidereal_lon,
        year_length_days=year_length_days,
    )

    def expand_node(node: DashaNode, target_depth: int) -> DashaNode:
        if node.level >= target_depth:
            return node
        
        # Subdivide
        children = subdivide_period_exact(
            parent_start=node.start_utc,
            parent_end=node.end_utc,
            parent_lord=node.lord,
            target_level=node.level + 1,
            parent_path=node.path,
        )
        
        filtered_children: List[DashaNode] = []
        for ch in children:
            if apply_start_filter and ch.end_utc <= start_filter:
                continue
            if apply_end_filter and ch.start_utc >= end_filter:
                continue
            filtered_children.append(expand_node(ch, target_depth))
        
        node.children = filtered_children
        return node

    result: List[DashaNode] = []
    for md in md_nodes:
        if apply_start_filter and md.end_utc <= start_filter:
            continue
        if apply_end_filter and md.start_utc >= end_filter:
            continue
        result.append(expand_node(md, max_level))

    return result


# -----------------------------------------------------------------------------
# 5. Fast Point-in-Time Active Dasha Across All 6 Levels
# -----------------------------------------------------------------------------

def get_running_dasha_6_levels(
    birth_dt_utc: datetime,
    moon_sidereal_lon: float,
    target_dt_utc: datetime,
    year_length_days: float = 365.25,
) -> RunningDasha6:
    """Computes the exact active Vimshottari lineage across all 6 levels in O(6 x 9) = 54 steps."""
    if birth_dt_utc.tzinfo is None:
        birth_dt_utc = birth_dt_utc.replace(tzinfo=timezone.utc)
    if target_dt_utc.tzinfo is None:
        target_dt_utc = target_dt_utc.replace(tzinfo=timezone.utc)

    delta_years = (target_dt_utc - birth_dt_utc).total_seconds() / (86400.0 * year_length_days)
    max_years = max(120.0, (math.ceil(delta_years / 120.0) + 1) * 120.0)

    md_nodes = generate_base_mahadashas(
        birth_dt_utc=birth_dt_utc,
        moon_sidereal_lon=moon_sidereal_lon,
        year_length_days=year_length_days,
        max_cycle_years=max_years,
    )

    # Find active Mahadasha
    active_md = None
    for md in md_nodes:
        if md.start_utc <= target_dt_utc < md.end_utc:
            active_md = md
            break
    if not active_md:
        active_md = md_nodes[0] if target_dt_utc < md_nodes[0].start_utc else md_nodes[-1]

    current_node = active_md
    levels_info: List[RunningDashaLevel] = []

    def make_level_info(node: DashaNode) -> RunningDashaLevel:
        total_sec = max(1.0, (node.end_utc - node.start_utc).total_seconds())
        elapsed = max(0.0, min(total_sec, (target_dt_utc - node.start_utc).total_seconds()))
        remaining = max(0.0, (node.end_utc - target_dt_utc).total_seconds())
        return RunningDashaLevel(
            level=node.level,
            level_name=node.level_name,
            level_code=node.level_code,
            lord=node.lord,
            start_utc=node.start_utc,
            end_utc=node.end_utc,
            duration_days=node.duration_days,
            elapsed_seconds=round(elapsed, 1),
            remaining_seconds=round(remaining, 1),
            fraction_elapsed=round(elapsed / total_sec, 4),
        )

    levels_info.append(make_level_info(current_node))

    # Descend levels 2 through 6
    for lvl in range(2, 7):
        children = subdivide_period_exact(
            parent_start=current_node.start_utc,
            parent_end=current_node.end_utc,
            parent_lord=current_node.lord,
            target_level=lvl,
            parent_path=current_node.path,
        )
        active_child = None
        for ch in children:
            if ch.start_utc <= target_dt_utc < ch.end_utc:
                active_child = ch
                break
        if not active_child:
            active_child = children[0] if target_dt_utc < children[0].start_utc else children[-1]

        levels_info.append(make_level_info(active_child))
        current_node = active_child

    summary = ":".join(lvl.lord for lvl in levels_info)
    return RunningDasha6(
        target_dt_utc=target_dt_utc,
        year_length_days=year_length_days,
        levels=levels_info,
        summary_path=summary,
    )


# -----------------------------------------------------------------------------
# 6. Bulk Running Dasha Evaluation
# -----------------------------------------------------------------------------

def compute_bulk_running_dasha_6(
    birth_dt_utc: datetime,
    moon_sidereal_lon: float,
    dates_utc: List[datetime],
    depth_level: int = 3,
    year_length_days: float = 365.25,
) -> List[Dict[str, Any]]:
    """Evaluates active running path up to depth_level for a list of timestamps."""
    results = []
    for dt in dates_utc:
        running = get_running_dasha_6_levels(
            birth_dt_utc=birth_dt_utc,
            moon_sidereal_lon=moon_sidereal_lon,
            target_dt_utc=dt,
            year_length_days=year_length_days,
        )
        truncated_levels = running.levels[:depth_level]
        results.append({
            "target_dt_utc": dt.isoformat(),
            "summary_path": ":".join(l.lord for l in truncated_levels),
            "levels": [l.model_dump() for l in truncated_levels],
        })
    return results


# -----------------------------------------------------------------------------
# 7. Backward-Compatibility Adapters
# -----------------------------------------------------------------------------

def build_vimshottari_dasha_tree(
    birth_dt_utc: datetime,
    moon_sidereal_lon: float,
    year_length_days: float = 365.25,
    max_cycle_years: float = 120.0,
    include_pratyantardasha: bool = True,
) -> List[Mahadasha]:
    """Preserves legacy 3-level Mahadasha model return for existing routes and tests."""
    depth = 3 if include_pratyantardasha else 2
    nodes = generate_lazy_dasha_nodes(
        birth_dt_utc=birth_dt_utc,
        moon_sidereal_lon=moon_sidereal_lon,
        max_level=depth,
        year_length_days=year_length_days,
    )

    legacy_mds: List[Mahadasha] = []
    for md_node in nodes:
        legacy_ads: List[Antardasha] = []
        for ad_node in md_node.children:
            legacy_pds: List[Pratyantardasha] = []
            for pd_node in ad_node.children:
                legacy_pds.append(
                    Pratyantardasha(
                        lord=pd_node.lord.lower(),
                        start_utc=pd_node.start_utc,
                        end_utc=pd_node.end_utc,
                        duration_days=pd_node.duration_days,
                    )
                )
            legacy_ads.append(
                Antardasha(
                    lord=ad_node.lord.lower(),
                    start_utc=ad_node.start_utc,
                    end_utc=ad_node.end_utc,
                    duration_days=ad_node.duration_days,
                    pratyantardashas=legacy_pds,
                )
            )
        legacy_mds.append(
            Mahadasha(
                lord=md_node.lord.lower(),
                start_utc=md_node.start_utc,
                end_utc=md_node.end_utc,
                duration_days=md_node.duration_days,
                antardashas=legacy_ads,
            )
        )
    return legacy_mds


def get_running_dasha(
    birth_dt_utc: datetime,
    moon_sidereal_lon: float,
    target_dt_utc: datetime,
    year_length_days: float = 365.25,
) -> RunningDasha:
    """Preserves legacy RunningDasha model return for existing routes and tests."""
    run6 = get_running_dasha_6_levels(
        birth_dt_utc=birth_dt_utc,
        moon_sidereal_lon=moon_sidereal_lon,
        target_dt_utc=target_dt_utc,
        year_length_days=year_length_days,
    )
    md = run6.levels[0]
    ad = run6.levels[1]
    pd = run6.levels[2]
    return RunningDasha(
        target_dt_utc=target_dt_utc,
        mahadasha_lord=md.lord.lower(),
        mahadasha_start=md.start_utc,
        mahadasha_end=md.end_utc,
        antardasha_lord=ad.lord.lower(),
        antardasha_start=ad.start_utc,
        antardasha_end=ad.end_utc,
        pratyantardasha_lord=pd.lord.lower(),
        pratyantardasha_start=pd.start_utc,
        pratyantardasha_end=pd.end_utc,
        year_length_days=year_length_days,
    )
