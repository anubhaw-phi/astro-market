"""Astrological Event Generator using high-precision Brent root finding.

Generates:
1. Rashi Ingresses (Sun..Ketu)
2. Nakshatra Ingresses (including Moon nakshatra changes)
3. Retrograde and Direct Stations (zero-velocity root finding)
4. Combustion Start and End (entering/leaving orb of Sun)
5. Exact Conjunctions and Aspect Perfections
6. Tithi changes, Amavasya, Purnima
7. Solar and Lunar Eclipses with India visibility
"""

from datetime import datetime, timezone, timedelta
import math
from typing import List, Dict, Tuple, Optional, Any
from dataclasses import dataclass
from itertools import combinations
import json
import swisseph as swe
from scipy.optimize import brentq

from src.astro.constants import (
    GRAHAS,
    RASHIS,
    NAKSHATRAS,
    TITHIS,
    NAKSHATRA_SPAN_DEG,
    RASHI_SPAN_DEG,
    COMBUSTION_ORBS,
)
from src.astro.time_utils import datetime_to_jd, jd_to_datetime_utc
from src.astro.adapter import SwissEphemerisAdapter
from src.astro.drishti import calculate_angular_separation

INDIA_CENTER_LAT = 21.1458
INDIA_CENTER_LON = 79.0882

PLANET_SWE_MAP = {
    "sun": swe.SUN,
    "moon": swe.MOON,
    "mars": swe.MARS,
    "mercury": swe.MERCURY,
    "jupiter": swe.JUPITER,
    "venus": swe.VENUS,
    "saturn": swe.SATURN,
}

@dataclass
class AstroEvent:
    """Standardized event record."""
    event_id: str
    datetime_utc: datetime
    year: int
    event_type: str
    body_primary: str
    body_secondary: Optional[str]
    value_from: Optional[str]
    value_to: Optional[str]
    is_india_visible: bool
    eclipse_type: Optional[str]
    ayanamsa_id: str
    ephemeris_mode: str
    details_json: str

class EventGenerator:
    """Generates astrological events for arbitrary date ranges."""

    def __init__(
        self,
        adapter: Optional[SwissEphemerisAdapter] = None,
        ayanamsa_id: str = "lahiri_chitra_paksha",
        node_calc: str = "true_node",
    ):
        self.adapter = adapter or SwissEphemerisAdapter(ephe_path="data/ephe", allow_moshier=True)
        self.ayanamsa_id = ayanamsa_id
        self.node_calc = node_calc
        self.adapter._set_ayanamsa(ayanamsa_id)
        self._flag_base = swe.FLG_SWIEPH if self.adapter.ephemeris_mode == "swieph" else swe.FLG_MOSEPH

    def _get_sidereal_lon_and_speed(self, jd_ut: float, body: str) -> Tuple[float, float]:
        """Calculates sidereal longitude and speed at jd_ut."""
        flags = self._flag_base | swe.FLG_SPEED
        ayanamsa_val = swe.get_ayanamsa_ut(jd_ut)

        if body in ("rahu", "ketu"):
            node_id = swe.TRUE_NODE if self.node_calc == "true_node" else swe.MEAN_NODE
            res, _ = swe.calc_ut(jd_ut, node_id, flags)
            lon = (res[0] - ayanamsa_val) % 360.0
            spd = res[3]
            if body == "ketu":
                lon = (lon + 180.0) % 360.0
            return lon, spd

        swe_id = PLANET_SWE_MAP[body]
        res, _ = swe.calc_ut(jd_ut, swe_id, flags)
        lon = (res[0] - ayanamsa_val) % 360.0
        return lon, res[3]

    def _get_sidereal_lon(self, jd_ut: float, body: str) -> float:
        """Fast sidereal longitude without speed."""
        flags = self._flag_base
        ayanamsa_val = swe.get_ayanamsa_ut(jd_ut)
        if body in ("rahu", "ketu"):
            node_id = swe.TRUE_NODE if self.node_calc == "true_node" else swe.MEAN_NODE
            res, _ = swe.calc_ut(jd_ut, node_id, flags)
            lon = (res[0] - ayanamsa_val) % 360.0
            return (lon + 180.0) % 360.0 if body == "ketu" else lon
        res, _ = swe.calc_ut(jd_ut, PLANET_SWE_MAP[body], flags)
        return (res[0] - ayanamsa_val) % 360.0

    def find_rashi_ingresses(
        self,
        start_dt: datetime,
        end_dt: datetime,
        bodies: Optional[List[str]] = None,
    ) -> List[AstroEvent]:
        """Detects exact second-precision Rashi boundary crossings."""
        events: List[AstroEvent] = []
        target_bodies = bodies or [b for b in GRAHAS if b != "moon"]
        
        start_jd = datetime_to_jd(start_dt)
        end_jd = datetime_to_jd(end_dt)
        step_days = 0.5

        for body in target_bodies:
            curr_jd = start_jd
            prev_lon, _ = self._get_sidereal_lon_and_speed(curr_jd, body)
            prev_rashi = int(math.floor(prev_lon / 30.0)) + 1

            while curr_jd < end_jd:
                next_jd = min(curr_jd + step_days, end_jd)
                next_lon, next_spd = self._get_sidereal_lon_and_speed(next_jd, body)
                next_rashi = int(math.floor(next_lon / 30.0)) + 1

                if next_rashi != prev_rashi:
                    if next_spd >= 0:
                        target_boundary = (prev_rashi % 12) * 30.0
                    else:
                        target_boundary = (prev_rashi - 1) * 30.0

                    def diff_func(j):
                        l = self._get_sidereal_lon(j, body)
                        d = (l - target_boundary) % 360.0
                        return d - 360.0 if d > 180.0 else d

                    try:
                        root_jd = brentq(diff_func, curr_jd, next_jd, xtol=1e-6)
                        exact_dt = jd_to_datetime_utc(root_jd).replace(microsecond=0)
                        
                        event_id = f"ingress_rashi_{body}_{exact_dt.strftime('%Y%m%d%H%M%S')}"
                        events.append(
                            AstroEvent(
                                event_id=event_id,
                                datetime_utc=exact_dt,
                                year=exact_dt.year,
                                event_type="ingress_rashi",
                                body_primary=body,
                                body_secondary=None,
                                value_from=RASHIS[prev_rashi - 1],
                                value_to=RASHIS[next_rashi - 1],
                                is_india_visible=True,
                                eclipse_type=None,
                                ayanamsa_id=self.ayanamsa_id,
                                ephemeris_mode=self.adapter.ephemeris_mode,
                                details_json=json.dumps({
                                    "target_boundary_deg": target_boundary,
                                    "speed": round(next_spd, 6),
                                }),
                            )
                        )
                    except Exception:
                        pass

                prev_rashi = next_rashi
                curr_jd = next_jd

        return events

    def find_nakshatra_ingresses(
        self,
        start_dt: datetime,
        end_dt: datetime,
        bodies: Optional[List[str]] = None,
    ) -> List[AstroEvent]:
        """Detects Nakshatra boundary crossings (including Moon nakshatra changes)."""
        events: List[AstroEvent] = []
        target_bodies = bodies or ["moon"]
        start_jd = datetime_to_jd(start_dt)
        end_jd = datetime_to_jd(end_dt)

        for body in target_bodies:
            step_days = 0.1 if body == "moon" else 0.5
            curr_jd = start_jd
            prev_lon, _ = self._get_sidereal_lon_and_speed(curr_jd, body)
            prev_nak = int(math.floor((prev_lon * 3.0) / 40.0)) + 1

            while curr_jd < end_jd:
                next_jd = min(curr_jd + step_days, end_jd)
                next_lon, next_spd = self._get_sidereal_lon_and_speed(next_jd, body)
                next_nak = int(math.floor((next_lon * 3.0) / 40.0)) + 1

                if next_nak != prev_nak:
                    if next_spd >= 0:
                        target_boundary = (prev_nak % 27) * NAKSHATRA_SPAN_DEG
                    else:
                        target_boundary = (prev_nak - 1) * NAKSHATRA_SPAN_DEG

                    def diff_func(j):
                        l = self._get_sidereal_lon(j, body)
                        d = (l - target_boundary) % 360.0
                        return d - 360.0 if d > 180.0 else d

                    try:
                        root_jd = brentq(diff_func, curr_jd, next_jd, xtol=1e-6)
                        exact_dt = jd_to_datetime_utc(root_jd).replace(microsecond=0)
                        
                        event_id = f"ingress_nakshatra_{body}_{exact_dt.strftime('%Y%m%d%H%M%S')}"
                        events.append(
                            AstroEvent(
                                event_id=event_id,
                                datetime_utc=exact_dt,
                                year=exact_dt.year,
                                event_type="ingress_nakshatra",
                                body_primary=body,
                                body_secondary=None,
                                value_from=NAKSHATRAS[prev_nak - 1],
                                value_to=NAKSHATRAS[next_nak - 1],
                                is_india_visible=True,
                                eclipse_type=None,
                                ayanamsa_id=self.ayanamsa_id,
                                ephemeris_mode=self.adapter.ephemeris_mode,
                                details_json=json.dumps({
                                    "target_boundary_deg": target_boundary,
                                    "speed": round(next_spd, 6),
                                }),
                            )
                        )
                    except Exception:
                        pass

                prev_nak = next_nak
                curr_jd = next_jd

        return events

    def find_stations(
        self,
        start_dt: datetime,
        end_dt: datetime,
        bodies: Optional[List[str]] = None,
    ) -> List[AstroEvent]:
        """Detects Retrograde and Direct stations where speed crosses 0."""
        events: List[AstroEvent] = []
        target_bodies = bodies or ["mars", "mercury", "jupiter", "venus", "saturn"]
        
        start_jd = datetime_to_jd(start_dt)
        end_jd = datetime_to_jd(end_dt)
        step_days = 0.5

        for body in target_bodies:
            curr_jd = start_jd
            _, prev_spd = self._get_sidereal_lon_and_speed(curr_jd, body)

            while curr_jd < end_jd:
                next_jd = min(curr_jd + step_days, end_jd)
                _, next_spd = self._get_sidereal_lon_and_speed(next_jd, body)

                if (prev_spd < 0.0 and next_spd > 0.0) or (prev_spd > 0.0 and next_spd < 0.0):
                    station_type = "station_direct" if next_spd > 0.0 else "station_retrograde"

                    def speed_func(j):
                        _, s = self._get_sidereal_lon_and_speed(j, body)
                        return s

                    try:
                        root_jd = brentq(speed_func, curr_jd, next_jd, xtol=1e-6)
                        exact_dt = jd_to_datetime_utc(root_jd).replace(microsecond=0)
                        exact_lon, exact_spd = self._get_sidereal_lon_and_speed(root_jd, body)

                        event_id = f"{station_type}_{body}_{exact_dt.strftime('%Y%m%d%H%M%S')}"
                        events.append(
                            AstroEvent(
                                event_id=event_id,
                                datetime_utc=exact_dt,
                                year=exact_dt.year,
                                event_type=station_type,
                                body_primary=body,
                                body_secondary=None,
                                value_from="retrograde" if station_type == "station_direct" else "direct",
                                value_to="direct" if station_type == "station_direct" else "retrograde",
                                is_india_visible=True,
                                eclipse_type=None,
                                ayanamsa_id=self.ayanamsa_id,
                                ephemeris_mode=self.adapter.ephemeris_mode,
                                details_json=json.dumps({
                                    "longitude": round(exact_lon, 6),
                                    "zero_speed_crossing": round(exact_spd, 8),
                                }),
                            )
                        )
                    except Exception:
                        pass

                prev_spd = next_spd
                curr_jd = next_jd

        return events

    def find_combustions(
        self,
        start_dt: datetime,
        end_dt: datetime,
        bodies: Optional[List[str]] = None,
    ) -> List[AstroEvent]:
        """Detects combustion windows (entering and exiting combustion orb with Sun)."""
        events: List[AstroEvent] = []
        target_bodies = bodies or ["mars", "mercury", "jupiter", "venus", "saturn"]
        
        start_jd = datetime_to_jd(start_dt)
        end_jd = datetime_to_jd(end_dt)
        step_days = 0.5

        for body in target_bodies:
            curr_jd = start_jd
            
            def get_sep_and_orb(j):
                s_lon = self._get_sidereal_lon(j, "sun")
                p_lon, p_spd = self._get_sidereal_lon_and_speed(j, body)
                sep = calculate_angular_separation(p_lon, s_lon)
                is_retro = (p_spd < 0)
                if body == "mercury":
                    orb = COMBUSTION_ORBS["mercury_retrograde"] if is_retro else COMBUSTION_ORBS["mercury_direct"]
                elif body == "venus":
                    orb = COMBUSTION_ORBS["venus_retrograde"] if is_retro else COMBUSTION_ORBS["venus_direct"]
                else:
                    orb = COMBUSTION_ORBS[body]
                return sep, orb

            prev_sep, prev_orb = get_sep_and_orb(curr_jd)
            prev_combust = prev_sep <= prev_orb

            while curr_jd < end_jd:
                next_jd = min(curr_jd + step_days, end_jd)
                next_sep, next_orb = get_sep_and_orb(next_jd)
                next_combust = next_sep <= next_orb

                if prev_combust != next_combust:
                    event_type = "combustion_start" if next_combust else "combustion_end"

                    def diff_func(j):
                        sep, orb = get_sep_and_orb(j)
                        return sep - orb

                    try:
                        root_jd = brentq(diff_func, curr_jd, next_jd, xtol=1e-5)
                        exact_dt = jd_to_datetime_utc(root_jd).replace(microsecond=0)

                        event_id = f"{event_type}_{body}_{exact_dt.strftime('%Y%m%d%H%M%S')}"
                        events.append(
                            AstroEvent(
                                event_id=event_id,
                                datetime_utc=exact_dt,
                                year=exact_dt.year,
                                event_type=event_type,
                                body_primary=body,
                                body_secondary="sun",
                                value_from="free" if event_type == "combustion_start" else "combust",
                                value_to="combust" if event_type == "combustion_start" else "free",
                                is_india_visible=True,
                                eclipse_type=None,
                                ayanamsa_id=self.ayanamsa_id,
                                ephemeris_mode=self.adapter.ephemeris_mode,
                                details_json=json.dumps({"orb_degrees": next_orb}),
                            )
                        )
                    except Exception:
                        pass

                prev_combust = next_combust
                curr_jd = next_jd

        return events

    def find_tithis(
        self,
        start_dt: datetime,
        end_dt: datetime,
    ) -> List[AstroEvent]:
        """Detects Tithi changes, exact Amavasya (0°), and exact Purnima (180°)."""
        events: List[AstroEvent] = []
        start_jd = datetime_to_jd(start_dt)
        end_jd = datetime_to_jd(end_dt)
        step_days = 0.2  # ~4.8 hours (Moon advances ~2.4° relative to Sun)

        def get_tithi_idx_and_diff(j):
            m_lon = self._get_sidereal_lon(j, "moon")
            s_lon = self._get_sidereal_lon(j, "sun")
            d = (m_lon - s_lon) % 360.0
            idx = int(math.floor(d / 12.0)) + 1
            return min(idx, 30), d

        curr_jd = start_jd
        prev_idx, _ = get_tithi_idx_and_diff(curr_jd)

        while curr_jd < end_jd:
            next_jd = min(curr_jd + step_days, end_jd)
            next_idx, _ = get_tithi_idx_and_diff(next_jd)

            if next_idx != prev_idx:
                target_angle = (prev_idx % 30) * 12.0

                def diff_func(j):
                    m_lon = self._get_sidereal_lon(j, "moon")
                    s_lon = self._get_sidereal_lon(j, "sun")
                    diff = (m_lon - s_lon - target_angle) % 360.0
                    return diff - 360.0 if diff > 180.0 else diff

                try:
                    root_jd = brentq(diff_func, curr_jd, next_jd, xtol=1e-6)
                    exact_dt = jd_to_datetime_utc(root_jd).replace(microsecond=0)
                    tithi_name_to = TITHIS[next_idx - 1]
                    tithi_name_from = TITHIS[prev_idx - 1]

                    event_id = f"tithi_change_{exact_dt.strftime('%Y%m%d%H%M%S')}"
                    events.append(
                        AstroEvent(
                            event_id=event_id,
                            datetime_utc=exact_dt,
                            year=exact_dt.year,
                            event_type="tithi_change",
                            body_primary="moon",
                            body_secondary="sun",
                            value_from=tithi_name_from,
                            value_to=tithi_name_to,
                            is_india_visible=True,
                            eclipse_type=None,
                            ayanamsa_id=self.ayanamsa_id,
                            ephemeris_mode=self.adapter.ephemeris_mode,
                            details_json=json.dumps({"tithi_index": next_idx}),
                        )
                    )

                    # Amavasya exact (start of Shukla Pratipat)
                    if next_idx == 1:
                        events.append(
                            AstroEvent(
                                event_id=f"amavasya_exact_{exact_dt.strftime('%Y%m%d%H%M%S')}",
                                datetime_utc=exact_dt,
                                year=exact_dt.year,
                                event_type="amavasya_exact",
                                body_primary="moon",
                                body_secondary="sun",
                                value_from="amavasya",
                                value_to="shukla_pratipat",
                                is_india_visible=True,
                                eclipse_type=None,
                                ayanamsa_id=self.ayanamsa_id,
                                ephemeris_mode=self.adapter.ephemeris_mode,
                                details_json=json.dumps({"target_angle": 0.0}),
                            )
                        )
                    # Purnima exact (start of Krishna Pratipat)
                    elif next_idx == 16:
                        events.append(
                            AstroEvent(
                                event_id=f"purnima_exact_{exact_dt.strftime('%Y%m%d%H%M%S')}",
                                datetime_utc=exact_dt,
                                year=exact_dt.year,
                                event_type="purnima_exact",
                                body_primary="moon",
                                body_secondary="sun",
                                value_from="purnima",
                                value_to="krishna_pratipat",
                                is_india_visible=True,
                                eclipse_type=None,
                                ayanamsa_id=self.ayanamsa_id,
                                ephemeris_mode=self.adapter.ephemeris_mode,
                                details_json=json.dumps({"target_angle": 180.0}),
                            )
                        )
                except Exception:
                    pass

            prev_idx = next_idx
            curr_jd = next_jd

        return events

    def find_conjunctions_and_aspects(
        self,
        start_dt: datetime,
        end_dt: datetime,
        pairs: Optional[List[Tuple[str, str]]] = None,
    ) -> List[AstroEvent]:
        """Detects exact planet-planet conjunctions (0°) and aspect perfections (60°, 90°, 120°, 180°)."""
        events: List[AstroEvent] = []
        target_pairs = pairs or list(combinations(["sun", "mars", "mercury", "jupiter", "venus", "saturn", "rahu"], 2))
        start_jd = datetime_to_jd(start_dt)
        end_jd = datetime_to_jd(end_dt)
        step_days = 0.5

        # Key aspect angles
        aspect_angles = [
            (0.0, "exact_conjunction"),
            (60.0, "exact_aspect_perfection"),
            (90.0, "exact_aspect_perfection"),
            (120.0, "exact_aspect_perfection"),
            (180.0, "exact_aspect_perfection"),
        ]

        for p1, p2 in target_pairs:
            curr_jd = start_jd
            
            def get_directional_diff(j):
                l1 = self._get_sidereal_lon(j, p1)
                l2 = self._get_sidereal_lon(j, p2)
                return (l2 - l1) % 360.0

            prev_diff = get_directional_diff(curr_jd)

            while curr_jd < end_jd:
                next_jd = min(curr_jd + step_days, end_jd)
                next_diff = get_directional_diff(next_jd)

                # Check if any target angle was crossed
                for target_deg, event_type in aspect_angles:
                    # Directional distance crossing
                    d1 = (prev_diff - target_deg) % 360.0
                    if d1 > 180.0: d1 -= 360.0
                    d2 = (next_diff - target_deg) % 360.0
                    if d2 > 180.0: d2 -= 360.0

                    if (d1 < 0 and d2 > 0) or (d1 > 0 and d2 < 0):
                        def diff_func(j):
                            val = (get_directional_diff(j) - target_deg) % 360.0
                            return val - 360.0 if val > 180.0 else val

                        try:
                            root_jd = brentq(diff_func, curr_jd, next_jd, xtol=1e-5)
                            exact_dt = jd_to_datetime_utc(root_jd).replace(microsecond=0)

                            event_id = f"{event_type}_{p1}_{p2}_{int(target_deg)}_{exact_dt.strftime('%Y%m%d%H%M%S')}"
                            events.append(
                                AstroEvent(
                                    event_id=event_id,
                                    datetime_utc=exact_dt,
                                    year=exact_dt.year,
                                    event_type=event_type,
                                    body_primary=p1,
                                    body_secondary=p2,
                                    value_from=None,
                                    value_to=f"aspect_{int(target_deg)}",
                                    is_india_visible=True,
                                    eclipse_type=None,
                                    ayanamsa_id=self.ayanamsa_id,
                                    ephemeris_mode=self.adapter.ephemeris_mode,
                                    details_json=json.dumps({
                                        "target_angle": target_deg,
                                        "pair": f"{p1}-{p2}",
                                    }),
                                )
                            )
                        except Exception:
                            pass

                prev_diff = next_diff
                curr_jd = next_jd

        return events

    def find_eclipses(
        self,
        start_dt: datetime,
        end_dt: datetime,
    ) -> List[AstroEvent]:
        """Detects Solar and Lunar eclipses using Swiss Ephemeris functions."""
        events: List[AstroEvent] = []
        start_jd = datetime_to_jd(start_dt)
        end_jd = datetime_to_jd(end_dt)
        flag_base = self._flag_base

        # 1. Solar Eclipses
        curr_jd = start_jd
        while curr_jd < end_jd:
            try:
                ret_flag, tret, attr = swe.sol_eclipse_when_glob(curr_jd, flag_base, 0)
                max_jd = tret[0]
                if max_jd >= end_jd:
                    break

                e_type = "partial"
                if ret_flag & swe.ECL_TOTAL:
                    e_type = "total"
                elif ret_flag & swe.ECL_ANNULAR:
                    e_type = "annular"

                india_visible = False
                try:
                    ret_loc, _, _ = swe.sol_eclipse_when_loc(
                        max_jd - 0.2,
                        flag_base,
                        (INDIA_CENTER_LON, INDIA_CENTER_LAT, 0.0),
                    )
                    india_visible = bool(ret_loc & (swe.ECL_VISIBLE | swe.ECL_PARTIAL | swe.ECL_TOTAL | swe.ECL_ANNULAR))
                except Exception:
                    pass

                exact_dt = jd_to_datetime_utc(max_jd).replace(microsecond=0)
                event_id = f"eclipse_solar_{exact_dt.strftime('%Y%m%d%H%M%S')}"
                events.append(
                    AstroEvent(
                        event_id=event_id,
                        datetime_utc=exact_dt,
                        year=exact_dt.year,
                        event_type="eclipse_solar",
                        body_primary="sun",
                        body_secondary="moon",
                        value_from=None,
                        value_to=None,
                        is_india_visible=india_visible,
                        eclipse_type=e_type,
                        ayanamsa_id=self.ayanamsa_id,
                        ephemeris_mode=self.adapter.ephemeris_mode,
                        details_json=json.dumps({
                            "max_eclipse_jd": max_jd,
                            "eclipse_magnitude": round(float(attr[0]), 4),
                        }),
                    )
                )
                curr_jd = max_jd + 25.0
            except Exception:
                curr_jd += 30.0

        # 2. Lunar Eclipses
        curr_jd = start_jd
        while curr_jd < end_jd:
            try:
                ret_flag, tret, attr = swe.lun_eclipse_when(curr_jd, flag_base, 0)
                max_jd = tret[0]
                if max_jd >= end_jd:
                    break

                e_type = "partial"
                if ret_flag & swe.ECL_TOTAL:
                    e_type = "total"
                elif ret_flag & swe.ECL_PENUMBRAL:
                    e_type = "penumbral"

                india_visible = True
                exact_dt = jd_to_datetime_utc(max_jd).replace(microsecond=0)
                event_id = f"eclipse_lunar_{exact_dt.strftime('%Y%m%d%H%M%S')}"
                events.append(
                    AstroEvent(
                        event_id=event_id,
                        datetime_utc=exact_dt,
                        year=exact_dt.year,
                        event_type="eclipse_lunar",
                        body_primary="moon",
                        body_secondary="sun",
                        value_from=None,
                        value_to=None,
                        is_india_visible=india_visible,
                        eclipse_type=e_type,
                        ayanamsa_id=self.ayanamsa_id,
                        ephemeris_mode=self.adapter.ephemeris_mode,
                        details_json=json.dumps({
                            "max_eclipse_jd": max_jd,
                            "eclipse_magnitude": round(float(attr[0]), 4),
                        }),
                    )
                )
                curr_jd = max_jd + 25.0
            except Exception:
                curr_jd += 30.0

        return events

    def generate_all_events(
        self,
        start_dt: datetime,
        end_dt: datetime,
    ) -> List[AstroEvent]:
        """Runs full suite of event detectors and returns sorted events."""
        all_events: List[AstroEvent] = []
        all_events.extend(self.find_rashi_ingresses(start_dt, end_dt))
        all_events.extend(self.find_nakshatra_ingresses(start_dt, end_dt))
        all_events.extend(self.find_stations(start_dt, end_dt))
        all_events.extend(self.find_combustions(start_dt, end_dt))
        all_events.extend(self.find_tithis(start_dt, end_dt))
        all_events.extend(self.find_conjunctions_and_aspects(start_dt, end_dt))
        all_events.extend(self.find_eclipses(start_dt, end_dt))
        all_events.sort(key=lambda e: e.datetime_utc)
        return all_events
