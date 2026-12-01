"""Core types for planetary positions and coordinates."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Planet:
    """Calculated position for a single planet or node."""
    name: str
    longitude: float
    speed: float = 0.0
    retrograde: bool = False
    latitude: float = 0.0
    declination: float = 0.0
