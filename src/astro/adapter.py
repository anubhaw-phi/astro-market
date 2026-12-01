"""Ephemeris Adapter layer encapsulating Swiss Ephemeris calculations."""

import os
import math
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any

import swisseph as swe

from src.astro.constants import (
    GRAHAS,
    RASHIS,
    RASHI_LORDS,
    NAKSHATRAS,
    NAKSHATRA_SPAN_DEG,
    PADA_SPAN_DEG,
    COMBUSTION_ORBS,
    get_nakshatra_lord,
)
from src.astro.types import GrahaState, BhavaState
from src.astro.varga import get_rashi, is_vargottama
from src.astro.time_utils import datetime_to_jd, format_dms
from src.astro.drishti import calculate_angular_separation

# Swiss Ephemeris body mappings
SWE_PLANET_MAP = {
    "sun": swe.SUN,
    "moon": swe.MOON,
    "mars": swe.MARS,
    "mercury": swe.MERCURY,
    "jupiter": swe.JUPITER,
    "venus": swe.VENUS,
    "saturn": swe.SATURN,
}

# Ayanamsa Mapping
AYANAMSA_MAP = {
    "lahiri_chitra_paksha": swe.SIDM_LAHIRI,
    "lahiri": swe.SIDM_LAHIRI,
    "raman": swe.SIDM_RAMAN,
    "krishnamurti": swe.SIDM_KRISHNAMURTI,
    "fagan_bradley": swe.SIDM_FAGAN_BRADLEY,
    "true_chitra": swe.SIDM_TRUE_CITRA,
    "jhora": swe.SIDM_USER,
    "jhora_lahiri": swe.SIDM_USER,
    "lahiri_jhora": swe.SIDM_USER,
    "traditional_lahiri": swe.SIDM_USER,
}

class EphemerisMissingError(RuntimeError):
    """Raised when Swiss Ephemeris data files are missing and Moshier is not allowed."""
    pass

class EphemerisAdapter(ABC):
    """Abstract interface for astronomical ephemeris providers."""

    @abstractmethod
    def compute_all(
        self,
        dt_utc: datetime,
        lat: float,
        lon: float,
        alt: float = 0.0,
        ayanamsa_id: str = "lahiri_chitra_paksha",
        node_calc: str = "mean_node",
        ref_charts_natal: Optional[Dict[str, Dict[str, int]]] = None,
    ) -> Tuple[Dict[str, GrahaState], List[BhavaState], float, float, str, str]:
        """Calculates all 9 grahas, 12 bhavas, and ascendant coordinates."""
        pass

class SwissEphemerisAdapter(EphemerisAdapter):
    """Concrete adapter wrapping pyswisseph."""

    def __init__(
        self,
        ephe_path: str = "data/ephe",
        allow_moshier: bool = False,
    ):
        self.ephe_path = Path(ephe_path)
        self.allow_moshier = allow_moshier
        self.ephemeris_mode = self._initialize_ephemeris()

    def _initialize_ephemeris(self) -> str:
        """Configures Swiss Ephemeris data path or verifies Moshier mode."""
        sepl_file = self.ephe_path / "sepl_18.se1"
        semo_file = self.ephe_path / "semo_18.se1"

        if sepl_file.exists() and semo_file.exists():
            swe.set_ephe_path(str(self.ephe_path.resolve()))
            return "swieph"

        if self.allow_moshier or os.getenv("ALLOW_MOSHIER", "false").lower() in ("true", "1", "yes"):
            return "moshier"

        raise EphemerisMissingError(
            f"Swiss Ephemeris data files not found in '{self.ephe_path}'.\n"
            "Run 'uv run python scripts/download_ephemeris.py' to download required .se1 files,\n"
            "or set ALLOW_MOSHIER=true in your .env to allow the analytical fallback model."
        )

    def _set_ayanamsa(self, ayanamsa_id: str):
        """Sets the sidereal ayanamsa mode in Swiss Ephemeris."""
        aid = ayanamsa_id.lower()
        if aid in ("jhora", "jhora_lahiri", "lahiri_jhora", "traditional_lahiri"):
            # JHora native traditional Lahiri calibration (anchored at J2000)
            swe.set_sid_mode(swe.SIDM_USER, 2451545.0, 23.84131238)
        else:
            mode = AYANAMSA_MAP.get(aid, swe.SIDM_LAHIRI)
            swe.set_sid_mode(mode)

    def compute_all(
        self,
        dt_utc: datetime,
        lat: float,
        lon: float,
        alt: float = 0.0,
        ayanamsa_id: str = "lahiri_chitra_paksha",
        node_calc: str = "mean_node",
        ref_charts_natal: Optional[Dict[str, Dict[str, int]]] = None,
    ) -> Tuple[Dict[str, GrahaState], List[BhavaState], float, float, str, str]:
        """Calculates complete planetary, ascendant, and bhava state.
        
        Returns:
            (graha_states, bhava_states, asc_tropical, asc_sidereal, ayanamsa_id, ephemeris_mode)
        """
        self._set_ayanamsa(ayanamsa_id)
        jd_ut = datetime_to_jd(dt_utc)
        
        # Ephemeris flags
        flag_base = swe.FLG_SWIEPH if self.ephemeris_mode == "swieph" else swe.FLG_MOSEPH
        flags_ecliptic = flag_base | swe.FLG_SPEED
        flags_equatorial = flag_base | swe.FLG_EQUATORIAL

        # Calculate Ayanamsa Value
        ayanamsa_val = swe.get_ayanamsa_ut(jd_ut)

        # 1. Calculate Sun first (needed for combustion and elongation)
        sun_res_ecl, _ = swe.calc_ut(jd_ut, swe.SUN, flags_ecliptic)
        sun_trop_lon = sun_res_ecl[0] % 360.0
        sun_sid_lon = (sun_trop_lon - ayanamsa_val) % 360.0

        # 2. Calculate Moon illumination
        try:
            pheno_moon = swe.pheno_ut(jd_ut, swe.MOON, flag_base)
            moon_illum = float(pheno_moon[1])  # phase fraction 0.0 - 1.0
        except Exception:
            moon_illum = 0.5

        # 3. Compute Houses & Ascendant
        # Using Whole Sign system (b'W')
        cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, b'W')
        asc_trop = ascmc[0] % 360.0
        asc_sid = (asc_trop - ayanamsa_val) % 360.0
        asc_rashi, asc_degree = get_rashi(asc_sid)

        # 4. Compute all 9 Grahas
        graha_states: Dict[str, GrahaState] = {}
        
        # Helper for reference charts transit houses
        ref_lagna_map = {}
        ref_moon_map = {}
        if ref_charts_natal:
            for chart_id, natal_pos in ref_charts_natal.items():
                if "lagna_rashi" in natal_pos:
                    ref_lagna_map[chart_id] = natal_pos["lagna_rashi"]
                if "moon_rashi" in natal_pos:
                    ref_moon_map[chart_id] = natal_pos["moon_rashi"]

        # 4a. Physical planets: Sun..Saturn
        for planet in ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]:
            swe_id = SWE_PLANET_MAP[planet]
            res_ecl, _ = swe.calc_ut(jd_ut, swe_id, flags_ecliptic)
            res_eq, _ = swe.calc_ut(jd_ut, swe_id, flags_equatorial)

            trop_lon = res_ecl[0] % 360.0
            lat_ecl = res_ecl[1]
            speed = res_ecl[3]
            decl = res_eq[1]

            # Derive sidereal longitude
            sid_lon = (trop_lon - ayanamsa_val) % 360.0
            rashi, degree = get_rashi(sid_lon)
            
            # Nakshatra and pada
            nak_raw = sid_lon / NAKSHATRA_SPAN_DEG
            nakshatra = int(math.floor(nak_raw)) + 1
            if nakshatra > 27:
                nakshatra = 27
            pada = int(math.floor((sid_lon % NAKSHATRA_SPAN_DEG) / PADA_SPAN_DEG)) + 1
            if pada > 4:
                pada = 4

            # Retrograde
            retro = (speed < 0.0)

            # Combust status
            combust = False
            if planet != "sun":
                sep_from_sun = calculate_angular_separation(sid_lon, sun_sid_lon)
                if planet == "mercury":
                    orb = COMBUSTION_ORBS["mercury_retrograde"] if retro else COMBUSTION_ORBS["mercury_direct"]
                    combust = (sep_from_sun <= orb)
                elif planet == "venus":
                    orb = COMBUSTION_ORBS["venus_retrograde"] if retro else COMBUSTION_ORBS["venus_direct"]
                    combust = (sep_from_sun <= orb)
                elif planet in COMBUSTION_ORBS:
                    combust = (sep_from_sun <= COMBUSTION_ORBS[planet])

            # Whole-sign house from Ascendant (1 to 12)
            house = ((rashi - asc_rashi) % 12) + 1

            # Transit house from natal reference charts
            h_from_lagna_refs = {cid: ((rashi - l_rashi) % 12) + 1 for cid, l_rashi in ref_lagna_map.items()}
            h_from_moon_refs = {cid: ((rashi - m_rashi) % 12) + 1 for cid, m_rashi in ref_moon_map.items()}

            graha_states[planet] = GrahaState(
                planet=planet,
                tropical_lon=round(trop_lon, 6),
                ayanamsa_value=round(ayanamsa_val, 6),
                sidereal_lon=round(sid_lon, 6),
                rashi=rashi,
                degree=round(degree, 6),
                deg_dms=format_dms(degree),
                nakshatra=nakshatra,
                pada=pada,
                speed=round(speed, 6),
                retrograde=retro,
                combust=combust,
                vargottama=is_vargottama(sid_lon),
                declination=round(decl, 6),
                latitude=round(lat_ecl, 6),
                sun_elongation=round(calculate_angular_separation(trop_lon, sun_trop_lon), 6),
                moon_illumination=round(moon_illum, 4),
                rashi_lord=RASHI_LORDS[rashi],
                nakshatra_lord=get_nakshatra_lord(nakshatra),
                house=house,
                house_from_lagna_refs=h_from_lagna_refs,
                house_from_moon_refs=h_from_moon_refs,
            )

        # 4b. Rahu and Ketu
        # Mean vs True node
        is_true_node = (node_calc.lower() == "true_node")
        swe_node_id = swe.TRUE_NODE if is_true_node else swe.MEAN_NODE

        res_node_ecl, _ = swe.calc_ut(jd_ut, swe_node_id, flags_ecliptic)
        res_node_eq, _ = swe.calc_ut(jd_ut, swe_node_id, flags_equatorial)

        rahu_trop = res_node_ecl[0] % 360.0
        rahu_lat = res_node_ecl[1]
        rahu_speed = res_node_ecl[3]
        rahu_decl = res_node_eq[1]

        rahu_sid = (rahu_trop - ayanamsa_val) % 360.0
        rahu_rashi, rahu_degree = get_rashi(rahu_sid)
        rahu_nak = int(math.floor(rahu_sid / NAKSHATRA_SPAN_DEG)) + 1
        if rahu_nak > 27:
            rahu_nak = 27
        rahu_pada = int(math.floor((rahu_sid % NAKSHATRA_SPAN_DEG) / PADA_SPAN_DEG)) + 1
        if rahu_pada > 4:
            rahu_pada = 4

        # Mean node is strictly retrograde; true node can occasionally go direct
        rahu_retro = (rahu_speed < 0.0) if is_true_node else True
        rahu_house = ((rahu_rashi - asc_rashi) % 12) + 1

        graha_states["rahu"] = GrahaState(
            planet="rahu",
            tropical_lon=round(rahu_trop, 6),
            ayanamsa_value=round(ayanamsa_val, 6),
            sidereal_lon=round(rahu_sid, 6),
            rashi=rahu_rashi,
            degree=round(rahu_degree, 6),
            deg_dms=format_dms(rahu_degree),
            nakshatra=rahu_nak,
            pada=rahu_pada,
            speed=round(rahu_speed, 6),
            retrograde=rahu_retro,
            combust=False,  # Rahu cannot be combust
            vargottama=is_vargottama(rahu_sid),
            declination=round(rahu_decl, 6),
            latitude=round(rahu_lat, 6),
            sun_elongation=round(calculate_angular_separation(rahu_trop, sun_trop_lon), 6),
            moon_illumination=round(moon_illum, 4),
            rashi_lord=RASHI_LORDS[rahu_rashi],
            nakshatra_lord=get_nakshatra_lord(rahu_nak),
            house=rahu_house,
            house_from_lagna_refs={cid: ((rahu_rashi - l_r) % 12) + 1 for cid, l_r in ref_lagna_map.items()},
            house_from_moon_refs={cid: ((rahu_rashi - m_r) % 12) + 1 for cid, m_r in ref_moon_map.items()},
        )

        # Ketu = Rahu + 180 exactly, identical speed, opposite declination/lat
        ketu_trop = (rahu_trop + 180.0) % 360.0
        ketu_sid = (rahu_sid + 180.0) % 360.0
        ketu_speed = rahu_speed
        ketu_lat = -rahu_lat
        ketu_decl = -rahu_decl

        ketu_rashi, ketu_degree = get_rashi(ketu_sid)
        ketu_nak = int(math.floor(ketu_sid / NAKSHATRA_SPAN_DEG)) + 1
        if ketu_nak > 27:
            ketu_nak = 27
        ketu_pada = int(math.floor((ketu_sid % NAKSHATRA_SPAN_DEG) / PADA_SPAN_DEG)) + 1
        if ketu_pada > 4:
            ketu_pada = 4

        ketu_retro = rahu_retro
        ketu_house = ((ketu_rashi - asc_rashi) % 12) + 1

        graha_states["ketu"] = GrahaState(
            planet="ketu",
            tropical_lon=round(ketu_trop, 6),
            ayanamsa_value=round(ayanamsa_val, 6),
            sidereal_lon=round(ketu_sid, 6),
            rashi=ketu_rashi,
            degree=round(ketu_degree, 6),
            deg_dms=format_dms(ketu_degree),
            nakshatra=ketu_nak,
            pada=ketu_pada,
            speed=round(ketu_speed, 6),
            retrograde=ketu_retro,
            combust=False,  # Ketu cannot be combust
            vargottama=is_vargottama(ketu_sid),
            declination=round(ketu_decl, 6),
            latitude=round(ketu_lat, 6),
            sun_elongation=round(calculate_angular_separation(ketu_trop, sun_trop_lon), 6),
            moon_illumination=round(moon_illum, 4),
            rashi_lord=RASHI_LORDS[ketu_rashi],
            nakshatra_lord=get_nakshatra_lord(ketu_nak),
            house=ketu_house,
            house_from_lagna_refs={cid: ((ketu_rashi - l_r) % 12) + 1 for cid, l_r in ref_lagna_map.items()},
            house_from_moon_refs={cid: ((ketu_rashi - m_r) % 12) + 1 for cid, m_r in ref_moon_map.items()},
        )

        # 5. Whole Sign Bhavas (1 to 12)
        bhavas: List[BhavaState] = []
        for h in range(1, 13):
            # In whole sign, House 1 is asc_rashi, House 2 is next sign
            h_rashi = ((asc_rashi - 1 + (h - 1)) % 12) + 1
            # Occupants
            occupants = [p for p, g in graha_states.items() if g.house == h]
            bhavas.append(
                BhavaState(
                    house=h,
                    rashi=h_rashi,
                    degree=round(asc_degree, 6),
                    lord=RASHI_LORDS[h_rashi],
                    occupants=sorted(occupants),
                )
            )

        return (
            graha_states,
            bhavas,
            round(asc_trop, 6),
            round(asc_sid, 6),
            ayanamsa_id,
            self.ephemeris_mode,
        )
