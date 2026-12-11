"""Pydantic schemas for FastAPI endpoints."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator, ConfigDict

class ChartRequest(BaseModel):
    """Input parameters for computing a chart."""
    datetime_str: str = Field(..., description="ISO datetime string (e.g. '1947-08-15 00:00:00' or '1947-08-14T18:30:00Z')")
    latitude: float = Field(..., ge=-90.0, le=90.0, description="Geographic latitude")
    longitude: float = Field(..., ge=-180.0, le=180.0, description="Geographic longitude")
    timezone: str = Field("UTC", description="Timezone name or offset (e.g. 'Asia/Kolkata', 'UTC')")
    altitude: float = Field(0.0, description="Elevation in meters")
    ayanamsa_id: str = Field("lahiri_chitra_paksha", description="Ayanamsa identifier")
    node_calc: str = Field("mean_node", description="'true_node' or 'mean_node'")
    rahu_ketu_drishti: bool = Field(False, description="Enable Rahu/Ketu 5th and 9th drishti")
    karaka_scheme: str = Field("7_karakas", description="'7_karakas' or '8_karakas'")
    gulika_mandi_mode: str = Field("middle", description="'middle', 'start', or 'end'")
    hora_lagna_mode: str = Field("continuous", description="'continuous' or 'discrete'")
    rahu_ketu_exaltation: str = Field("none", description="'none', 'taurus_scorpio', or 'gemini_sagittarius'")
    as_of_datetime: Optional[str] = Field(None, description="Target datetime for running dasha calculation (default: now)")
    pre_1906_setting: str = Field("local_mean_time", description="'local_mean_time' (lon * 4 min/deg default) or 'railway_time' (+05:21:00)")
    time_source: Optional[str] = Field(None, description="Optional time source citation")


class ExportMarkdownRequest(ChartRequest):
    """Input parameters for exporting markdown."""
    name: Optional[str] = Field(None, description="Native's name for report header")
    place_name: Optional[str] = Field(None, description="Birth location name")
    sex: Optional[str] = Field(None, description="Gender / sex ('male', 'female', 'other')")
    lang: str = Field("en", description="'en' or 'hi'")
    dasha_level: int = Field(2, description="Dasha depth level (1..5)")
    profile: str = Field("full", description="'full' or 'share'")
    preset: str = Field("standard", description="'standard' or 'llm_context'")
    include_validation_tags: bool = Field(
        False,
        description="Include internal [?] validation tags in exported Markdown (debug/research mode only)",
    )


class DailyFeaturesQuery(BaseModel):
    """Query parameters for DuckDB daily features."""
    start_date: str = Field(..., description="Start date (YYYY-MM-DD)")
    end_date: str = Field(..., description="End date (YYYY-MM-DD)")
    snapshot_type: Optional[str] = Field(None, description="Filter by snapshot type")
    limit: int = Field(100, ge=1, le=1000, description="Max rows to return")

class EventsQuery(BaseModel):
    """Query parameters for partitioned Parquet events."""
    start_date: str = Field(..., description="Start date (YYYY-MM-DD)")
    end_date: str = Field(..., description="End date (YYYY-MM-DD)")
    event_type: Optional[str] = Field(None, description="Filter by event type")
    body: Optional[str] = Field(None, description="Filter by planet or body")

# -------------------------------------------------------------
# Kundali Workbench Schemas (Phase 1.5)
# -------------------------------------------------------------

class TagBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=64)
    color: str = Field("#6366f1", max_length=32)

class TagCreate(TagBase):
    pass

class TagResponse(TagBase):
    id: str

class FolderBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    parent_id: Optional[str] = None

class FolderCreate(FolderBase):
    pass

class FolderResponse(FolderBase):
    id: str
    created_at: str

class KundaliBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    local_datetime: str = Field(..., description="Local formatted datetime string (YYYY-MM-DD HH:MM:SS or ISO)")
    timezone: str = Field(..., description="IANA timezone or historical offset")
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    place_name: str = Field(..., min_length=1, max_length=255)
    datetime_utc: Optional[str] = Field(None, description="ISO UTC timestamp; if provided, server validates drift <= 1s")
    utc_offset_used: Optional[str] = Field(None, description="UTC offset applied (±HH:MM:SS)")
    offset_source: Optional[str] = Field(None, description="'iana', 'historical_table', or 'manual'")
    tz_rule_version: Optional[str] = Field("tzdata_2024b_v1", description="Timezone rule version (e.g. 'tzdata_2024b_v1')")
    pre_1906_setting: Optional[str] = Field("local_mean_time", description="'local_mean_time' (lon * 4 min/deg default) or 'railway_time' (+05:21:00)")
    time_source: Optional[str] = Field(None, description="Optional time source citation")
    time_known: bool = Field(True, description="False if birth time is approximate or unknown")
    gender: str = Field("unspecified", description="'male', 'female', or 'unspecified'")
    notes: Optional[str] = Field("", description="User notes or background facts")
    ayanamsa_id: str = Field("lahiri_chitra_paksha")
    node_calc: str = Field("mean_node")
    folder_id: Optional[str] = None

    @field_validator("local_datetime")
    @classmethod
    def validate_date_range(cls, v: str) -> str:
        try:
            dt = datetime.fromisoformat(v.replace(" ", "T"))
            if not (1800 <= dt.year <= 2400):
                raise ValueError(f"Year {dt.year} is outside allowable range [1800, 2400].")
        except Exception as e:
            if "outside allowable range" in str(e):
                raise
            raise ValueError(f"Invalid local_datetime format '{v}': {e}")
        return v

class KundaliCreate(KundaliBase):
    tag_ids: Optional[List[str]] = Field(default_factory=list)

class KundaliUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    local_datetime: Optional[str] = None
    timezone: Optional[str] = None
    lat: Optional[float] = Field(None, ge=-90.0, le=90.0)
    lon: Optional[float] = Field(None, ge=-180.0, le=180.0)
    place_name: Optional[str] = None
    tz_rule_version: Optional[str] = None
    pre_1906_setting: Optional[str] = None
    time_source: Optional[str] = None
    time_known: Optional[bool] = None
    gender: Optional[str] = None
    notes: Optional[str] = None
    ayanamsa_id: Optional[str] = None
    node_calc: Optional[str] = None
    folder_id: Optional[str] = None
    tag_ids: Optional[List[str]] = None

    @field_validator("local_datetime")
    @classmethod
    def validate_date_range(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            try:
                dt = datetime.fromisoformat(v.replace(" ", "T"))
                if not (1800 <= dt.year <= 2400):
                    raise ValueError(f"Year {dt.year} is outside allowable range [1800, 2400].")
            except Exception as e:
                if "outside allowable range" in str(e):
                    raise
                raise ValueError(f"Invalid local_datetime format '{v}': {e}")
        return v

class KundaliResponse(KundaliBase):
    id: str
    datetime_utc: str
    utc_offset_used: str
    offset_source: str
    tz_rule_version: str = "tzdata_2024b_v1"
    pre_1906_setting: str = "local_mean_time"
    time_source: Optional[str] = None
    created_at: str
    updated_at: str
    tags: List[TagResponse] = Field(default_factory=list)

class DuplicateKundaliRequest(BaseModel):
    new_name: Optional[str] = None

class JSONImportResponse(BaseModel):
    folders_imported: int
    tags_imported: int
    kundalis_imported: int
    kundalis_created: int = 0
    kundalis_updated: int = 0

class PlaceResponse(BaseModel):
    geonameid: Optional[int] = None
    name: str
    asciiname: str
    admin1: Optional[str] = None
    admin2: Optional[str] = None
    block_name: Optional[str] = None
    country_code: str
    latitude: float
    longitude: float
    timezone: str
    population: int
    display_name: str
    source: str = "local"

class TimezoneLookupResponse(BaseModel):
    latitude: float
    longitude: float
    timezone: str

