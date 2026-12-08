"""FastAPI application entry point."""

import os
from contextlib import asynccontextmanager
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.dependencies import get_ephe_settings
from src.astro.adapter import SwissEphemerisAdapter
from src.astro.core import ENGINE_VERSION
from src.api.routes.chart import router as chart_router
from src.api.routes.events import router as events_router
from src.api.routes.daily_features import router as daily_router
from src.api.routes.export import router as export_router
from src.api.routes.reference import router as ref_router
from src.api.routes.health import router as health_router
from src.api.routes.kundalis import router as kundalis_router
from src.api.routes.places import router as places_router
from src.api.routes.dashas import router as dashas_router
from src.api.routes.vargas import router as vargas_router
from src.api.routes.ashtakavarga import router as ashtakavarga_router
from src.api.routes.transits import router as transits_router
from src.api.routes.panchang import router as panchang_router
from src.api.routes.chakras import router as chakras_router
from src.api.routes.mundane import router as mundane_router
from src.api.routes.trades import router as trades_router
from src.api.routes.strength import router as strength_router
from src.api.routes.yogas import router as yogas_router
from src.api.routes.varshaphal import router as varshaphal_router
from src.api.routes.compare import router as compare_router
from src.api.routes.bphs import router as bphs_router
from src.api.routes.workbench import router as workbench_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Verify Swiss Ephemeris files on startup unless ALLOW_MOSHIER is explicitly enabled."""
    ephe_path, allow_moshier = get_ephe_settings()
    SwissEphemerisAdapter(ephe_path=str(ephe_path), allow_moshier=allow_moshier)
    yield


app = FastAPI(
    title="Astro-Market Research Engine API",
    description="High-Precision Deterministic Vedic Astrology Engine & Storage Services",
    version=ENGINE_VERSION,
    lifespan=lifespan,
)

# CORS Middleware (Local-first web app on macOS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(chart_router)
app.include_router(events_router)
app.include_router(daily_router)
app.include_router(export_router)
app.include_router(ref_router)
app.include_router(health_router)
app.include_router(compare_router)
app.include_router(kundalis_router)
app.include_router(places_router)
app.include_router(dashas_router)
app.include_router(vargas_router)
app.include_router(ashtakavarga_router)
app.include_router(transits_router)
app.include_router(panchang_router)
app.include_router(chakras_router)
app.include_router(mundane_router)
app.include_router(trades_router)
app.include_router(strength_router)
app.include_router(yogas_router)
app.include_router(varshaphal_router)
app.include_router(bphs_router)
app.include_router(workbench_router)

@app.get("/")
def root():
    return {
        "engine": "Astro-Market Research Engine",
        "version": ENGINE_VERSION,
        "docs_url": "/docs",
    }
