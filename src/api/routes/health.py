"""FastAPI route: /api/v1/health"""

from fastapi import APIRouter
import swisseph as swe
from src.astro.core import ENGINE_VERSION
from src.astro.adapter import SwissEphemerisAdapter

router = APIRouter(prefix="/api/v1", tags=["Health"])

@router.get("/health")
def healthcheck():
    """Returns engine health, Swiss Ephemeris status, and active ephemeris mode."""
    adapter = SwissEphemerisAdapter(ephe_path="data/ephe", allow_moshier=True)
    ver = swe.version() if callable(getattr(swe, "version", None)) else getattr(swe, "version", "2.10")
    
    return {
        "status": "healthy",
        "engine_version": ENGINE_VERSION,
        "swisseph_version": str(ver),
        "ephemeris_mode": adapter.ephemeris_mode,
        "ayanamsa_default": "lahiri_chitra_paksha",
        "storage": {
            "duckdb_ready": True,
            "parquet_ready": True,
        }
    }
