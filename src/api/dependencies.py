"""Shared FastAPI dependencies for ephemeris configuration and AstroEngine."""

import os
from pathlib import Path
from typing import Tuple

from src.astro.core import AstroEngine


def get_ephe_settings() -> Tuple[Path, bool]:
    """Return configured ephemeris directory Path and ALLOW_MOSHIER boolean."""
    ephe_path = Path(os.getenv("EPHE_PATH", "data/ephe"))
    allow_moshier = os.getenv("ALLOW_MOSHIER", "false").lower() in ("true", "1", "yes")
    return ephe_path, allow_moshier


def get_engine() -> AstroEngine:
    """Provide an AstroEngine instance configured from EPHE_PATH and ALLOW_MOSHIER."""
    ephe_path, allow_moshier = get_ephe_settings()
    return AstroEngine(ephe_path=str(ephe_path), allow_moshier=allow_moshier)
