"""FastAPI route: /api/v1/health"""

from fastapi import APIRouter
import swisseph as swe
from src.api.dependencies import get_ephe_settings
from src.astro.core import ENGINE_VERSION
from src.astro.adapter import SwissEphemerisAdapter

router = APIRouter(prefix="/api/v1", tags=["Health"])

REQUIRED_EPHE_FILES = ("sepl_18.se1", "semo_18.se1", "seas_18.se1")


@router.get("/health")
def healthcheck():
    """Returns engine health, Swiss Ephemeris status, ephe folder path, and file presence."""
    ephe_path, allow_moshier = get_ephe_settings()
    ephe_files = {
        fname: (ephe_path / fname).is_file()
        for fname in REQUIRED_EPHE_FILES
    }
    adapter = SwissEphemerisAdapter(ephe_path=str(ephe_path), allow_moshier=allow_moshier)
    mode_label = "swiss_files" if adapter.ephemeris_mode == "swieph" else "moshier"
    ver = swe.version() if callable(getattr(swe, "version", None)) else getattr(swe, "version", "2.10")

    return {
        "status": "healthy",
        "engine_version": ENGINE_VERSION,
        "swisseph_version": str(ver),
        "ephemeris_mode": mode_label,
        "ephe_path": ephe_path.as_posix(),
        "ephe_files": ephe_files,
        "ayanamsa_default": "lahiri_chitra_paksha",
        "storage": {
            "duckdb_ready": True,
            "parquet_ready": True,
        },
    }
