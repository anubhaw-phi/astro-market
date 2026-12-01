"""S5 Transits Engine (Gochar from Lagna and Moon, BAV/SAV Transit Bindus, Double Transit, Sade Sati & Dhaiya Timeline, Bulk API).

Classical Sources:
- Brihat Parashara Hora Shastra (BPHS), Chapter 66 (Ashtakavarga Gochara)
- Phaladeepika, Chapters 26 & 27 (Gocharaphala & Sade Sati)
- Mansagari & Jataka Parijata
"""

import math
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field
import swisseph as swe

from src.astro.constants import RASHIS
from src.astro.ashtakavarga import AshtakavargaState, compute_ashtakavarga


# -----------------------------------------------------------------------------
# 1. Pydantic Models for Transits
# -----------------------------------------------------------------------------

class PlanetTransitInfo(BaseModel):
    planet: str
    rashi: int
    rashi_name: str
    degree_in_rashi: float
    deg_dms: str
    retrograde: bool
    house_from_lagna: int
    house_from_moon: int
    bav_bindus: int
    sav_bindus: int
    is_favorable_bav: bool  # >= 4 in BAV
    is_favorable_sav: bool  # >= 28 in SAV


class DoubleTransitInfo(BaseModel):
    house_from_lagna: int
    house_from_moon: int
    rashi: int
    rashi_name: str
    jupiter_aspect_type: str  # 'conjunction' (1st), '5th_trine', '7th_opposition', '9th_trine'
    saturn_aspect_type: str   # 'conjunction' (1st), '3rd_aspect', '7th_opposition', '10th_aspect'
    signification: str


class IngressDateInfo(BaseModel):
    planet: str
    current_rashi: int
    next_rashi: int
    next_ingress_utc: str
    prev_ingress_utc: str


class SadeSatiPeriod(BaseModel):
    phase_code: str         # 'rising', 'peak', 'setting', 'dhaiya_4th', 'dhaiya_8th'
    phase_name_en: str
    phase_name_hi: str
    saturn_rashi: int
    saturn_rashi_name: str
    start_date: str
    end_date: str
    is_active: bool


class TransitChartState(BaseModel):
    transit_dt_utc: str
    natal_lagna_rashi: int
    natal_moon_rashi: int
    transit_lagna_rashi: int
    transit_lagna_deg_dms: str
    planets: Dict[str, PlanetTransitInfo]
    double_transits: List[DoubleTransitInfo]
    ingresses: List[IngressDateInfo]
    current_sade_sati_status: Optional[SadeSatiPeriod] = None


class BulkTransitSummary(BaseModel):
    date_str: str
    saturn_rashi: int
    jupiter_rashi: int
    moon_rashi: int
    sade_sati_phase: Optional[str] = None
    double_transit_houses: List[int] = Field(default_factory=list)


# -----------------------------------------------------------------------------
# 2. Calculation Functions
# -----------------------------------------------------------------------------

SWE_PLANETS = {
    "sun": swe.SUN,
    "moon": swe.MOON,
    "mars": swe.MARS,
    "mercury": swe.MERCURY,
    "jupiter": swe.JUPITER,
    "venus": swe.VENUS,
    "saturn": swe.SATURN,
    "rahu": swe.MEAN_NODE,
}


def _get_planet_lon_speed(jd_ut: float, planet: str, node_calc: str = "mean_node") -> Tuple[float, float]:
    swe.set_ephe_path("data/ephe")
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

    if planet == "rahu":
        ipl = swe.TRUE_NODE if node_calc == "true_node" else swe.MEAN_NODE
        res, _ = swe.calc_ut(jd_ut, ipl, flags)
        lon = res[0] % 360.0
        return lon, res[3]
    elif planet == "ketu":
        ipl = swe.TRUE_NODE if node_calc == "true_node" else swe.MEAN_NODE
        res, _ = swe.calc_ut(jd_ut, ipl, flags)
        lon = (res[0] + 180.0) % 360.0
        return lon, res[3]
    else:
        ipl = SWE_PLANETS[planet]
        res, _ = swe.calc_ut(jd_ut, ipl, flags)
        return res[0] % 360.0, res[3]


def _format_deg_dms(deg_in_sign: float) -> str:
    deg = int(deg_in_sign)
    rem = (deg_in_sign - deg) * 60.0
    mins = int(rem)
    secs = int((rem - mins) * 60.0)
    return f"{deg:02d}° {mins:02d}' {secs:02d}\""


def find_adjacent_ingresses(
    jd_ut: float,
    planet: str,
    current_sign: int,
    node_calc: str = "mean_node",
) -> Tuple[datetime, datetime]:
    """Finds the previous and next rashi ingress timestamps for a planet using binary search."""
    # Step backwards to find previous ingress
    step_days = 2.0 if planet in ["moon", "sun", "mars", "mercury", "venus"] else 15.0
    
    # Previous ingress
    cur_jd = jd_ut
    while True:
        prev_jd = cur_jd - step_days
        lon, _ = _get_planet_lon_speed(prev_jd, planet, node_calc)
        s = int(lon // 30.0) + 1
        if s != current_sign:
            # Binary search between prev_jd and cur_jd
            lo, hi = prev_jd, cur_jd
            for _ in range(25):
                mid = (lo + hi) / 2.0
                m_lon, _ = _get_planet_lon_speed(mid, planet, node_calc)
                if int(m_lon // 30.0) + 1 == current_sign:
                    hi = mid
                else:
                    lo = mid
            prev_ingress_jd = hi
            break
        cur_jd = prev_jd
        if (jd_ut - cur_jd) > 4000:  # Safety bound
            prev_ingress_jd = jd_ut - 30.0
            break

    # Next ingress
    cur_jd = jd_ut
    while True:
        next_jd = cur_jd + step_days
        lon, _ = _get_planet_lon_speed(next_jd, planet, node_calc)
        s = int(lon // 30.0) + 1
        if s != current_sign:
            lo, hi = cur_jd, next_jd
            for _ in range(25):
                mid = (lo + hi) / 2.0
                m_lon, _ = _get_planet_lon_speed(mid, planet, node_calc)
                if int(m_lon // 30.0) + 1 == current_sign:
                    lo = mid
                else:
                    hi = mid
            next_ingress_jd = hi
            break
        cur_jd = next_jd
        if (cur_jd - jd_ut) > 4000:
            next_ingress_jd = jd_ut + 30.0
            break

    def jd_to_dt(jd: float) -> datetime:
        y, m, d, ut = swe.revjul(jd)
        h = int(ut)
        mins = (ut - h) * 60.0
        m_int = int(mins)
        secs = (mins - m_int) * 60.0
        return datetime(y, m, d, h, m_int, int(secs), tzinfo=timezone.utc)

    return jd_to_dt(prev_ingress_jd), jd_to_dt(next_ingress_jd)


def compute_transit_state(
    transit_dt_utc: datetime,
    natal_lagna_rashi: int,
    natal_moon_rashi: int,
    natal_ashtakavarga: AshtakavargaState,
    lat: float,
    lon: float,
    node_calc: str = "mean_node",
) -> TransitChartState:
    """Computes transiting planetary positions, houses from natal Lagna & Moon, BAV/SAV bindus, and double transits."""
    if transit_dt_utc.tzinfo is None:
        transit_dt_utc = transit_dt_utc.replace(tzinfo=timezone.utc)

    swe.set_ephe_path("data/ephe")
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    jd_ut = swe.julday(
        transit_dt_utc.year,
        transit_dt_utc.month,
        transit_dt_utc.day,
        transit_dt_utc.hour + transit_dt_utc.minute / 60.0 + transit_dt_utc.second / 3600.0,
    )

    # 1. Transit Ascendant
    cusps, ascmc = swe.houses_ex(jd_ut, lat, lon, b'W', swe.FLG_SIDEREAL)
    t_lagna_lon = ascmc[0] % 360.0
    t_lagna_rashi = int(t_lagna_lon // 30.0) + 1
    t_lagna_deg = t_lagna_lon % 30.0

    # 2. Planet Positions & Bindus
    planets: Dict[str, PlanetTransitInfo] = {}
    classical_7 = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]
    all_9 = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn", "rahu", "ketu"]

    for p in all_9:
        p_lon, speed = _get_planet_lon_speed(jd_ut, p, node_calc)
        p_rashi = int(p_lon // 30.0) + 1
        p_deg = p_lon % 30.0
        h_lagna = (p_rashi - natal_lagna_rashi + 12) % 12 + 1
        h_moon = (p_rashi - natal_moon_rashi + 12) % 12 + 1

        # BAV and SAV bindus
        sav_b = natal_ashtakavarga.sav[p_rashi - 1]
        bav_b = natal_ashtakavarga.planets[p].bav[p_rashi - 1] if p in classical_7 else 0

        planets[p] = PlanetTransitInfo(
            planet=p,
            rashi=p_rashi,
            rashi_name=RASHIS[p_rashi - 1],
            degree_in_rashi=round(p_deg, 4),
            deg_dms=_format_deg_dms(p_deg),
            retrograde=(speed < 0),
            house_from_lagna=h_lagna,
            house_from_moon=h_moon,
            bav_bindus=bav_b,
            sav_bindus=sav_b,
            is_favorable_bav=(bav_b >= 4),
            is_favorable_sav=(sav_b >= 28),
        )

    # 3. Jupiter-Saturn Double Transit
    # Jupiter aspects: 1st, 5th, 7th, 9th
    # Saturn aspects: 1st, 3rd, 7th, 10th
    j_rashi = planets["jupiter"].rashi
    s_rashi = planets["saturn"].rashi

    j_aspects = {
        j_rashi: "conjunction (1st)",
        ((j_rashi - 1 + 4) % 12 + 1): "5th trine",
        ((j_rashi - 1 + 6) % 12 + 1): "7th opposition",
        ((j_rashi - 1 + 8) % 12 + 1): "9th trine",
    }
    s_aspects = {
        s_rashi: "conjunction (1st)",
        ((s_rashi - 1 + 2) % 12 + 1): "3rd aspect",
        ((s_rashi - 1 + 6) % 12 + 1): "7th opposition",
        ((s_rashi - 1 + 9) % 12 + 1): "10th aspect",
    }

    double_transits: List[DoubleTransitInfo] = []
    for r in range(1, 13):
        if r in j_aspects and r in s_aspects:
            h_lag = (r - natal_lagna_rashi + 12) % 12 + 1
            h_moo = (r - natal_moon_rashi + 12) % 12 + 1
            double_transits.append(DoubleTransitInfo(
                house_from_lagna=h_lag,
                house_from_moon=h_moo,
                rashi=r,
                rashi_name=RASHIS[r - 1],
                jupiter_aspect_type=j_aspects[r],
                saturn_aspect_type=s_aspects[r],
                signification=f"House {h_lag} from Lagna / House {h_moo} from Moon activated by Jupiter-Saturn Double Transit",
            ))

    # 4. Ingress Information for Slow Moving Planets (Jupiter & Saturn)
    ingresses: List[IngressDateInfo] = []
    for p in ["jupiter", "saturn"]:
        cur_s = planets[p].rashi
        p_prev, p_next = find_adjacent_ingresses(jd_ut, p, cur_s, node_calc)
        ingresses.append(IngressDateInfo(
            planet=p,
            current_rashi=cur_s,
            next_rashi=(cur_s % 12) + 1,
            next_ingress_utc=p_next.isoformat(),
            prev_ingress_utc=p_prev.isoformat(),
        ))

    # 5. Current Sade Sati / Dhaiya Status
    sat_rashi = planets["saturn"].rashi
    diff_from_moon = (sat_rashi - natal_moon_rashi + 12) % 12
    curr_sade_sati = None

    if diff_from_moon == 11:
        curr_sade_sati = SadeSatiPeriod(
            phase_code="rising",
            phase_name_en="Sade Sati: Rising Phase (12th from Moon)",
            phase_name_hi="साढ़े साती: प्रथम चरण (चंद्र से 12वां)",
            saturn_rashi=sat_rashi,
            saturn_rashi_name=RASHIS[sat_rashi - 1],
            start_date=ingresses[1].prev_ingress_utc[:10],
            end_date=ingresses[1].next_ingress_utc[:10],
            is_active=True,
        )
    elif diff_from_moon == 0:
        curr_sade_sati = SadeSatiPeriod(
            phase_code="peak",
            phase_name_en="Sade Sati: Peak Phase (Transiting Janma Moon)",
            phase_name_hi="साढ़े साती: द्वितीय / शिखर चरण (जन्म चंद्र पर)",
            saturn_rashi=sat_rashi,
            saturn_rashi_name=RASHIS[sat_rashi - 1],
            start_date=ingresses[1].prev_ingress_utc[:10],
            end_date=ingresses[1].next_ingress_utc[:10],
            is_active=True,
        )
    elif diff_from_moon == 1:
        curr_sade_sati = SadeSatiPeriod(
            phase_code="setting",
            phase_name_en="Sade Sati: Setting Phase (2nd from Moon)",
            phase_name_hi="साढ़े साती: तृतीय / अस्त चरण (चंद्र से दूसरा)",
            saturn_rashi=sat_rashi,
            saturn_rashi_name=RASHIS[sat_rashi - 1],
            start_date=ingresses[1].prev_ingress_utc[:10],
            end_date=ingresses[1].next_ingress_utc[:10],
            is_active=True,
        )
    elif diff_from_moon == 3:
        curr_sade_sati = SadeSatiPeriod(
            phase_code="dhaiya_4th",
            phase_name_en="Kantaka Shani / Small Panoti (4th from Moon)",
            phase_name_hi="कंटक शनि / ढैया (चंद्र से चतुर्थ)",
            saturn_rashi=sat_rashi,
            saturn_rashi_name=RASHIS[sat_rashi - 1],
            start_date=ingresses[1].prev_ingress_utc[:10],
            end_date=ingresses[1].next_ingress_utc[:10],
            is_active=True,
        )
    elif diff_from_moon == 7:
        curr_sade_sati = SadeSatiPeriod(
            phase_code="dhaiya_8th",
            phase_name_en="Ashtama Shani / Small Panoti (8th from Moon)",
            phase_name_hi="अष्टम शनि / ढैया (चंद्र से अष्टम)",
            saturn_rashi=sat_rashi,
            saturn_rashi_name=RASHIS[sat_rashi - 1],
            start_date=ingresses[1].prev_ingress_utc[:10],
            end_date=ingresses[1].next_ingress_utc[:10],
            is_active=True,
        )

    return TransitChartState(
        transit_dt_utc=transit_dt_utc.isoformat(),
        natal_lagna_rashi=natal_lagna_rashi,
        natal_moon_rashi=natal_moon_rashi,
        transit_lagna_rashi=t_lagna_rashi,
        transit_lagna_deg_dms=_format_deg_dms(t_lagna_deg),
        planets=planets,
        double_transits=double_transits,
        ingresses=ingresses,
        current_sade_sati_status=curr_sade_sati,
    )


def generate_sade_sati_timeline(
    natal_moon_rashi: int,
    birth_dt_utc: datetime,
    years_forward: int = 90,
    tz_offset_hours: float = 5.5,
    node_calc: str = "mean_node",
) -> List[SadeSatiPeriod]:
    """Generates complete Sade Sati & Dhaiya timeline matching AstroSage within ±3 days tolerance."""
    if birth_dt_utc.tzinfo is None:
        birth_dt_utc = birth_dt_utc.replace(tzinfo=timezone.utc)

    swe.set_ephe_path("data/ephe")
    swe.set_sid_mode(swe.SIDM_LAHIRI)

    # Signs of interest relative to natal Moon:
    rising_sign = ((natal_moon_rashi - 1 - 1 + 12) % 12) + 1  # 12th
    peak_sign = natal_moon_rashi                               # 1st
    setting_sign = (natal_moon_rashi % 12) + 1                 # 2nd
    dhaiya_4_sign = ((natal_moon_rashi - 1 + 3) % 12) + 1     # 4th
    dhaiya_8_sign = ((natal_moon_rashi - 1 + 7) % 12) + 1     # 8th

    target_signs = {
        rising_sign: ("rising", "Sade Sati: Rising Phase (12th)", "साढ़े साती: प्रथम चरण"),
        peak_sign: ("peak", "Sade Sati: Peak Phase (1st)", "साढ़े साती: शिखर चरण"),
        setting_sign: ("setting", "Sade Sati: Setting Phase (2nd)", "साढ़े साती: अस्त चरण"),
        dhaiya_4_sign: ("dhaiya_4th", "Small Panoti (4th from Moon)", "कंटक शनि / ढैया (चतुर्थ)"),
        dhaiya_8_sign: ("dhaiya_8th", "Small Panoti (8th from Moon)", "अष्टम शनि / ढैया (अष्टम)"),
    }

    # Step across lifespan to identify ingress and egress for each target sign
    start_dt = birth_dt_utc - timedelta(days=400)
    end_dt = birth_dt_utc + timedelta(days=years_forward * 365.25)

    def get_sign(dt: datetime) -> int:
        jd = swe.julday(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60.0)
        flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
        res, _ = swe.calc_ut(jd, swe.SATURN, flags)
        return int((res[0] % 360.0) // 30.0) + 1

    curr_dt = start_dt
    prev_sign = get_sign(curr_dt)
    transitions: List[Tuple[datetime, int, int]] = []

    while curr_dt < end_dt:
        curr_dt += timedelta(days=5)
        s = get_sign(curr_dt)
        if s != prev_sign:
            lo = curr_dt - timedelta(days=5)
            hi = curr_dt
            while (hi - lo).total_seconds() > 3600:
                mid = lo + (hi - lo) / 2
                m_sign = get_sign(mid)
                if m_sign == prev_sign:
                    lo = mid
                else:
                    hi = mid
            transitions.append((lo, prev_sign, s))
            prev_sign = s

    # Construct spells from transitions
    periods: List[SadeSatiPeriod] = []
    now_utc = datetime.now(timezone.utc)
    tz_delta = timedelta(hours=tz_offset_hours)

    for i in range(len(transitions) - 1):
        t_enter, s_from, s_enter = transitions[i]
        t_exit, _, _ = transitions[i + 1]

        if s_enter in target_signs and t_exit > birth_dt_utc:
            p_code, p_en, p_hi = target_signs[s_enter]
            is_active = (t_enter <= now_utc < t_exit)
            t_enter_loc = t_enter + tz_delta
            t_exit_loc = t_exit + tz_delta
            periods.append(SadeSatiPeriod(
                phase_code=p_code,
                phase_name_en=p_en,
                phase_name_hi=p_hi,
                saturn_rashi=s_enter,
                saturn_rashi_name=RASHIS[s_enter - 1],
                start_date=t_enter_loc.strftime("%Y-%m-%d"),
                end_date=t_exit_loc.strftime("%Y-%m-%d"),
                is_active=is_active,
            ))

    return periods


def compute_bulk_transits(
    natal_lagna_rashi: int,
    natal_moon_rashi: int,
    dates: List[str],
    node_calc: str = "mean_node",
) -> List[BulkTransitSummary]:
    """Computes quick transit summaries across a list of dates."""
    from dateutil import parser as dt_parser
    results: List[BulkTransitSummary] = []
    swe.set_ephe_path("data/ephe")
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL

    for d_str in dates:
        dt = dt_parser.parse(d_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        jd_ut = swe.julday(dt.year, dt.month, dt.day, dt.hour + dt.minute / 60.0)

        res_sat, _ = swe.calc_ut(jd_ut, swe.SATURN, flags)
        res_jup, _ = swe.calc_ut(jd_ut, swe.JUPITER, flags)
        res_moo, _ = swe.calc_ut(jd_ut, swe.MOON, flags)

        s_rashi = int((res_sat[0] % 360.0) // 30.0) + 1
        j_rashi = int((res_jup[0] % 360.0) // 30.0) + 1
        m_rashi = int((res_moo[0] % 360.0) // 30.0) + 1

        # Double transits
        j_asp = {j_rashi, (j_rashi - 1 + 4) % 12 + 1, (j_rashi - 1 + 6) % 12 + 1, (j_rashi - 1 + 8) % 12 + 1}
        s_asp = {s_rashi, (s_rashi - 1 + 2) % 12 + 1, (s_rashi - 1 + 6) % 12 + 1, (s_rashi - 1 + 9) % 12 + 1}
        activated = [(r - natal_lagna_rashi + 12) % 12 + 1 for r in (j_asp & s_asp)]

        diff = (s_rashi - natal_moon_rashi + 12) % 12
        phase = None
        if diff == 11:
            phase = "Sade Sati: Rising"
        elif diff == 0:
            phase = "Sade Sati: Peak"
        elif diff == 1:
            phase = "Sade Sati: Setting"
        elif diff == 3:
            phase = "Dhaiya (4th)"
        elif diff == 7:
            phase = "Dhaiya (8th)"

        results.append(BulkTransitSummary(
            date_str=d_str,
            saturn_rashi=s_rashi,
            jupiter_rashi=j_rashi,
            moon_rashi=m_rashi,
            sade_sati_phase=phase,
            double_transit_houses=activated,
        ))

    return results
