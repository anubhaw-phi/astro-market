"""Domain-Specific Language (DSL) and parser for Financial Astrology Rules."""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import yaml

VALID_PLANETS = {
    "sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"
}
VALID_DIRECTIONS = {"long", "short"}
VALID_CONDITION_TYPES = {"in_rashi", "in_nakshatra", "planet_ingress", "tithi", "aspect"}


@dataclass
class AstroCondition:
    """Represents a single atomic astrological condition."""
    planet: str
    condition_type: str
    rashi: Optional[int] = None       # 1..12
    nakshatra: Optional[int] = None   # 1..27
    target_rashi: Optional[int] = None # 1..12 for ingress
    aspect_planet: Optional[str] = None
    tithi: Optional[int] = None       # 1..30

    def __post_init__(self):
        self.planet = self.planet.lower()
        if self.planet not in VALID_PLANETS:
            raise ValueError(f"Invalid planet '{self.planet}'. Must be one of {VALID_PLANETS}")
        if self.condition_type not in VALID_CONDITION_TYPES:
            raise ValueError(f"Invalid condition_type '{self.condition_type}'. Must be one of {VALID_CONDITION_TYPES}")
        if self.rashi is not None and not (1 <= self.rashi <= 12):
            raise ValueError(f"rashi must be between 1 and 12, got {self.rashi}")
        if self.nakshatra is not None and not (1 <= self.nakshatra <= 27):
            raise ValueError(f"nakshatra must be between 1 and 27, got {self.nakshatra}")
        if self.target_rashi is not None and not (1 <= self.target_rashi <= 12):
            raise ValueError(f"target_rashi must be between 1 and 12, got {self.target_rashi}")
        if self.aspect_planet is not None and self.aspect_planet.lower() not in VALID_PLANETS:
            raise ValueError(f"Invalid aspect_planet '{self.aspect_planet}'")
        if self.tithi is not None and not (1 <= self.tithi <= 30):
            raise ValueError(f"tithi must be between 1 and 30, got {self.tithi}")


@dataclass
class ExecutionSpec:
    """Represents trade execution parameters."""
    target_asset: str
    direction: str = "long"
    horizon: int = 1
    entry_timing: str = "snapshot_day_close" # Day T Close after snapshot
    exit_timing: str = "fixed_holding_period" # T+k sessions

    def __post_init__(self):
        self.direction = self.direction.lower()
        if self.direction not in VALID_DIRECTIONS:
            raise ValueError(f"direction must be 'long' or 'short', got '{self.direction}'")
        if self.horizon < 1:
            raise ValueError(f"horizon must be >= 1, got {self.horizon}")


@dataclass
class AstroRule:
    """Full Astro-Financial Trading Rule Specification."""
    rule_id: str
    title: str
    triggers: List[AstroCondition]
    execution: ExecutionSpec
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.triggers:
            raise ValueError("Rule must contain at least one trigger condition.")
        if len(self.triggers) > 2:
            raise ValueError(
                f"Search space bound exceeded: Rule '{self.rule_id}' has {len(self.triggers)} conditions. "
                "Triples and higher-order combinations (depth > 2) are strictly prohibited in Run 1."
            )


def parse_rule_from_dict(data: Dict[str, Any]) -> AstroRule:
    """Parses an AstroRule from a raw dictionary."""
    rule_id = data.get("rule_id")
    if not rule_id:
        raise ValueError("Missing 'rule_id' in rule specification.")
    title = data.get("title", rule_id)
    
    raw_triggers = data.get("triggers", [])
    if isinstance(raw_triggers, dict):
        raw_triggers = [raw_triggers]
    if not raw_triggers:
        raise ValueError(f"Rule '{rule_id}' has no triggers defined.")
    if len(raw_triggers) > 2:
        raise ValueError(
            f"Search space bound exceeded: Rule '{rule_id}' has {len(raw_triggers)} conditions. "
            "Triples and higher-order combinations (depth > 2) are strictly prohibited in Run 1."
        )

    parsed_conditions = []
    for cond in raw_triggers:
        parsed_conditions.append(
            AstroCondition(
                planet=cond.get("planet", "moon"),
                condition_type=cond.get("type", "in_rashi"),
                rashi=cond.get("rashi"),
                nakshatra=cond.get("nakshatra"),
                target_rashi=cond.get("target_rashi"),
                aspect_planet=cond.get("aspect_planet"),
                tithi=cond.get("tithi"),
            )
        )

    exec_dict = data.get("execution", {})
    execution = ExecutionSpec(
        target_asset=exec_dict.get("symbol") or exec_dict.get("target_asset", "GOLD_COMEX"),
        direction=exec_dict.get("direction", "long"),
        horizon=int(exec_dict.get("horizon", 1)),
        entry_timing=exec_dict.get("entry_timing", "snapshot_day_close"),
        exit_timing=exec_dict.get("exit_timing", "fixed_holding_period"),
    )

    return AstroRule(
        rule_id=rule_id,
        title=title,
        triggers=parsed_conditions,
        execution=execution,
        metadata=data.get("metadata", {}),
    )


def parse_rule_from_yaml(yaml_content: str) -> AstroRule:
    """Parses an AstroRule from a YAML string."""
    data = yaml.safe_load(yaml_content)
    if not isinstance(data, dict):
        raise ValueError("YAML content must define a mapping/dictionary.")
    return parse_rule_from_dict(data)
