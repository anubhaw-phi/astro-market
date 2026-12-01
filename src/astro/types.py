"""Data types and schemas for the Vedic Astrology Engine."""

from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field

class GrahaState(BaseModel):
    """Calculated astrological state for a single celestial body."""
    planet: str = Field(..., description="Normalized lowercase planet identifier")
    tropical_lon: float = Field(..., description="Tropical ecliptic longitude in degrees [0, 360)")
    ayanamsa_value: float = Field(..., description="Ayanamsa value in degrees [0, 360)")
    sidereal_lon: float = Field(..., description="Derived sidereal ecliptic longitude [0, 360)")
    rashi: int = Field(..., ge=1, le=12, description="Rashi index (1=Mesha/Aries .. 12=Meena/Pisces)")
    degree: float = Field(..., ge=0.0, lt=30.0, description="Degree within rashi [0, 30)")
    deg_dms: str = Field(..., description="Formatted string as DD° MM' SS\"")
    nakshatra: int = Field(..., ge=1, le=27, description="Nakshatra index (1=Ashwini .. 27=Revati)")
    pada: int = Field(..., ge=1, le=4, description="Nakshatra pada (1 to 4)")
    speed: float = Field(..., description="Daily speed in degrees per day")
    retrograde: bool = Field(..., description="True if speed < 0 (mean node always true)")
    combust: bool = Field(..., description="True if within combustion orb of Sun (never for Rahu/Ketu)")
    vargottama: bool = Field(..., description="True if occupying identical sign in D1 and D9 Navamsha")
    declination: float = Field(..., description="Equatorial declination in degrees [-90, +90]")
    latitude: float = Field(..., description="Ecliptic latitude in degrees [-90, +90]")
    sun_elongation: float = Field(..., description="Angular distance from Sun in degrees [0, 180]")
    moon_illumination: float = Field(..., description="Illuminated fraction [0.0, 1.0]")
    rashi_lord: str = Field(..., description="Planetary lord of occupying rashi")
    nakshatra_lord: str = Field(..., description="Vimshottari lord of occupying nakshatra")
    house: int = Field(..., ge=1, le=12, description="Whole-sign house from Ascendant (1 to 12)")
    house_from_lagna_refs: Dict[str, int] = Field(
        default_factory=dict,
        description="House from natal Lagna for reference charts (e.g. {'nse': 10, 'bse': 4, 'india_independence': 1})"
    )
    house_from_moon_refs: Dict[str, int] = Field(
        default_factory=dict,
        description="House from natal Moon for reference charts"
    )

class BhavaState(BaseModel):
    """Calculated state for an astrological house (Bhava)."""
    house: int = Field(..., ge=1, le=12, description="House number (1 to 12)")
    rashi: int = Field(..., ge=1, le=12, description="Rashi occupying the house cusp")
    degree: float = Field(..., ge=0.0, lt=30.0, description="Cusp degree within rashi")
    lord: str = Field(..., description="Ruling planet of the house rashi")
    occupants: List[str] = Field(default_factory=list, description="Planets situated in this house")

class PanchangaState(BaseModel):
    """Vedic 5-limb calendar snapshot (Panchanga)."""
    vara_idx: int = Field(..., ge=0, le=6, description="0=Ravivara .. 6=Shanivara")
    vara_name: str = Field(..., description="Vara name (e.g. 'ravivara')")
    tithi_idx: int = Field(..., ge=1, le=30, description="Tithi number (1 to 30)")
    tithi_name: str = Field(..., description="Tithi name (e.g. 'shukla_pratipat')")
    tithi_paksha: str = Field(..., description="'shukla' or 'krishna'")
    tithi_fraction: float = Field(..., description="Elapsed fraction within the current tithi [0.0, 1.0]")
    yoga_idx: int = Field(..., ge=1, le=27, description="Yoga index (1 to 27)")
    yoga_name: str = Field(..., description="Yoga name (e.g. 'vishkambha')")
    karana_idx: int = Field(..., ge=1, le=60, description="Karana index (1 to 60)")
    karana_name: str = Field(..., description="Karana name (e.g. 'kimstughna', 'bava')")

class DrishtiAspect(BaseModel):
    """Graha Drishti aspect representation."""
    aspecting_graha: str = Field(..., description="Planet casting the aspect")
    target_type: str = Field(..., description="'graha' or 'house'")
    target: str = Field(..., description="Target planet name or house number as string")
    aspect_type_sign: str = Field(..., description="Sign-based aspect type (e.g. '7th_full', 'mars_4th')")
    aspect_type_degree: Optional[str] = Field(None, description="Degree-based aspect (e.g. 'opposition', 'trine')")
    angular_separation: float = Field(..., description="Exact angular separation in degrees [0, 180]")
    orb_degrees: float = Field(..., description="Difference from exact aspect perfection")
    is_applying: bool = Field(..., description="True if planets are moving toward exact perfection")

class PairState(BaseModel):
    """Celestial state for one of the 36 unique planet pairs."""
    planet1: str = Field(..., description="First planet in pair (alphabetically sorted)")
    planet2: str = Field(..., description="Second planet in pair")
    angular_separation: float = Field(..., description="Smallest angular distance [0, 180]")
    same_rashi: bool = Field(..., description="True if both occupy the same rashi")
    same_nakshatra: bool = Field(..., description="True if both occupy the same nakshatra")
    house_distance: int = Field(..., ge=1, le=12, description="Whole-sign house distance from planet1 to planet2")
    aspect_type_sign: str = Field(..., description="Sign-based aspect name or 'none'")
    aspect_type_degree: str = Field(..., description="Degree-based aspect name or 'none'")
    is_applying: bool = Field(..., description="True if separation is decreasing")

class AstroState(BaseModel):
    """Complete celestial and astrological snapshot."""
    datetime_utc: datetime = Field(..., description="UTC calculation timestamp")
    datetime_local: str = Field(..., description="Local timestamp as ISO string")
    utc_offset_used: str = Field("+00:00", description="Local UTC offset string (e.g. +05:30)")
    latitude: float = Field(..., description="Geographic latitude in degrees")
    longitude: float = Field(..., description="Geographic longitude in degrees")
    altitude: float = Field(0.0, description="Elevation in meters")
    timezone: str = Field(..., description="Timezone name")
    ayanamsa_id: str = Field(..., description="Ayanamsa identifier")
    ayanamsa_value: float = Field(..., description="Ayanamsa angle in degrees")
    ephemeris_mode: str = Field(..., description="'swieph' (files) or 'moshier' (analytical)")
    engine_version: str = Field(..., description="Software engine version")
    ascendant_tropical: float = Field(..., description="Tropical ascendant longitude [0, 360)")
    ascendant_sidereal: float = Field(..., description="Sidereal ascendant longitude [0, 360)")
    ascendant_rashi: int = Field(..., ge=1, le=12, description="Ascendant rashi index")
    ascendant_degree: float = Field(..., description="Ascendant degree in rashi [0, 30)")
    ascendant_deg_dms: str = Field(..., description="Ascendant DMS string")
    ascendant_nakshatra: int = Field(..., ge=1, le=27, description="Ascendant nakshatra index")
    ascendant_pada: int = Field(..., ge=1, le=4, description="Ascendant pada (1 to 4)")
    grahas: Dict[str, GrahaState] = Field(..., description="Map of all 9 grahas")
    bhavas: List[BhavaState] = Field(..., description="List of 12 Bhavas")
    panchanga: PanchangaState = Field(..., description="5-limb calendar snapshot")
    drishtis: List[DrishtiAspect] = Field(..., description="Active graha drishti aspects")
    pairs: List[PairState] = Field(..., description="All 36 planet pairs")
