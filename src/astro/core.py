"""AstroEngine core facade hiding astronomical library specifics."""

import os
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Union

from src.astro.adapter import EphemerisAdapter, SwissEphemerisAdapter
from src.astro.panchang import calculate_panchanga
from src.astro.drishti import calculate_drishti_aspects, calculate_all_planet_pairs
from src.astro.time_utils import to_utc, get_tz_offset, format_dms, format_offset_iso, format_offset_display
from src.astro.varga import get_rashi
from src.astro.constants import NAKSHATRA_SPAN_DEG, PADA_SPAN_DEG
from src.astro.types import AstroState
import math

ENGINE_VERSION = "0.1.0"

class AstroEngine:
    """High-precision deterministic Vedic Astrology Engine facade."""

    def __init__(
        self,
        adapter: Optional[EphemerisAdapter] = None,
        ephe_path: str = "data/ephe",
        allow_moshier: bool = False,
    ):
        if adapter is not None:
            self.adapter = adapter
        else:
            self.adapter = SwissEphemerisAdapter(
                ephe_path=ephe_path,
                allow_moshier=allow_moshier or os.getenv("ALLOW_MOSHIER", "false").lower() in ("true", "1", "yes"),
            )

    def get_state(
        self,
        dt: datetime,
        lat: float,
        lon: float,
        tz: str = "UTC",
        alt: float = 0.0,
        altitude: Optional[float] = None,
        ayanamsa_id: str = "lahiri_chitra_paksha",
        node_calc: str = "mean_node",
        rahu_ketu_drishti: bool = False,
        ref_charts_natal: Optional[Dict[str, Dict[str, int]]] = None,
    ) -> AstroState:
        eff_alt = altitude if altitude is not None else alt
        """Calculates complete astronomical and Vedic astrological state.

        Parameters:
            dt: Target datetime (if naive, interpreted in tz)
            lat: Geographic latitude in decimal degrees (-90 to +90)
            lon: Geographic longitude in decimal degrees (-180 to +180)
            tz: Timezone string or historical offset key
            alt: Altitude above sea level in meters
            ayanamsa_id: Ayanamsa identifier (default 'lahiri_chitra_paksha')
            node_calc: 'true_node' or 'mean_node'
            rahu_ketu_drishti: Enable 5th/9th special drishti for Rahu and Ketu
            ref_charts_natal: Optional dict of natal reference chart lagna & moon rashis
        """
        # 1. Resolve UTC datetime and local datetime representation
        dt_utc = to_utc(dt, tz)
        tz_offset = get_tz_offset(dt if dt.tzinfo is None else dt.replace(tzinfo=None), tz)
        dt_local_dt = dt_utc + tz_offset
        dt_local_str = dt_local_dt.strftime("%Y-%m-%d %H:%M:%S")

        # 2. Ephemeris calculations (Grahas, Bhavas, Ascendant)
        (
            grahas,
            bhavas,
            asc_trop,
            asc_sid,
            ayan_id,
            ephe_mode,
        ) = self.adapter.compute_all(
            dt_utc=dt_utc,
            lat=lat,
            lon=lon,
            alt=eff_alt,
            ayanamsa_id=ayanamsa_id,
            node_calc=node_calc,
            ref_charts_natal=ref_charts_natal,
        )

        ayanamsa_val = grahas["sun"].ayanamsa_value
        asc_rashi, asc_degree = get_rashi(asc_sid)
        asc_nak = int(math.floor(asc_sid / NAKSHATRA_SPAN_DEG)) + 1
        if asc_nak > 27:
            asc_nak = 27
        asc_pada = int(math.floor((asc_sid % NAKSHATRA_SPAN_DEG) / PADA_SPAN_DEG)) + 1
        if asc_pada > 4:
            asc_pada = 4

        # 3. Panchanga
        panchanga = calculate_panchanga(
            moon_lon=grahas["moon"].sidereal_lon,
            sun_lon=grahas["sun"].sidereal_lon,
            dt_local=dt_local_dt,
        )

        # 4. Graha Drishti & Aspects
        drishtis = calculate_drishti_aspects(
            graha_states=grahas,
            rahu_ketu_enabled=rahu_ketu_drishti,
        )

        # 5. All 36 Planet Pairs Matrix
        pairs = calculate_all_planet_pairs(
            graha_states=grahas,
            rahu_ketu_drishti_enabled=rahu_ketu_drishti,
        )

        return AstroState(
            datetime_utc=dt_utc,
            datetime_local=dt_local_str,
            utc_offset_used=format_offset_display(tz_offset),
            latitude=lat,
            longitude=lon,
            altitude=alt,
            timezone=tz,
            ayanamsa_id=ayan_id,
            ayanamsa_value=ayanamsa_val,
            ephemeris_mode=ephe_mode,
            engine_version=ENGINE_VERSION,
            ascendant_tropical=asc_trop,
            ascendant_sidereal=asc_sid,
            ascendant_rashi=asc_rashi,
            ascendant_degree=round(asc_degree, 6),
            ascendant_deg_dms=format_dms(asc_degree),
            ascendant_nakshatra=asc_nak,
            ascendant_pada=asc_pada,
            grahas=grahas,
            bhavas=bhavas,
            panchanga=panchanga,
            drishtis=drishtis,
            pairs=pairs,
        )
