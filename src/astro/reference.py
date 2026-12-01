"""Reference Charts manager and historical timezone parser."""

from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field
import yaml

CONFIG_PATH = Path(__file__).resolve().parent.parent.parent / "config" / "reference_charts.yaml"

class ReferenceChartModel(BaseModel):
    """Reference chart definition from YAML."""
    id: str = Field(..., description="Unique chart identifier (e.g. nse, bse, india_independence)")
    name: str = Field(..., description="Human readable name")
    datetime_utc: str = Field(..., description="ISO UTC timestamp (source of truth)")
    datetime_local_doc: str = Field(..., description="Local documentation time string")
    timezone_doc: str = Field(..., description="Timezone documentation name")
    latitude: float = Field(..., description="Geographic latitude")
    longitude: float = Field(..., description="Geographic longitude")
    time_confidence: str = Field(..., description="'high', 'medium', or 'low'")
    source: str = Field(..., description="Historical citations and source notes")
    historical_tz_notes: str = Field(..., description="Timezone history explanation")

    @property
    def utc_datetime(self) -> datetime:
        return datetime.fromisoformat(self.datetime_utc.replace("Z", "+00:00"))

def load_reference_charts(config_file: Optional[str] = None) -> List[ReferenceChartModel]:
    """Loads all reference charts from YAML configuration."""
    target_path = Path(config_file) if config_file else CONFIG_PATH
    if not target_path.exists():
        return []

    with open(target_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
        charts_data = data.get("charts", [])
        return [ReferenceChartModel(**c) for c in charts_data]

def get_reference_chart_by_id(chart_id: str, config_file: Optional[str] = None) -> Optional[ReferenceChartModel]:
    """Retrieves a single reference chart by ID."""
    charts = load_reference_charts(config_file)
    for c in charts:
        if c.id == chart_id:
            return c
    return None
