"""Vertical Slice S1a: Core Chart Completeness Assembler.

Assembles:
1. 12 Detailed Bhavas (Lords, Occupants, Aspects Received, Karakas)
2. Planetary Dignity (Natural, Temporal, and 5-Fold Friendship)
3. Special Lagnas (Hora, Ghati, Sri, Indu, Bhava, Pranapada)
4. Upagrahas (Gulika, Mandi, Dhuma, Vyatipata, Parivesha, Indrachaapa, Upaketu)
5. Jaimini Karakas (7 vs 8 Chara schemes, Sthira, Naisargika)
"""

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

from src.astro.types import AstroState
from src.astro.bhava import DetailedBhava, compute_bhava_table
from src.astro.dignity import GrahaDignity, calculate_planet_dignity
from src.astro.special_lagnas import SpecialLagnasResult, compute_special_lagnas
from src.astro.upagrahas import UpagrahasResult, compute_all_upagrahas
from src.astro.karakas import KarakasResult, compute_charakarakas
from src.astro.arudhas import ArudhasResult, compute_arudhas


class CoreChartState(BaseModel):
    """Aggregated S1a Core Chart State."""
    bhavas: List[DetailedBhava]
    dignities: Dict[str, GrahaDignity]
    special_lagnas: SpecialLagnasResult
    upagrahas: UpagrahasResult
    karakas_7: KarakasResult
    karakas_8: KarakasResult
    arudhas: ArudhasResult
    active_karaka_scheme: str = "7_karakas"
    gulika_mandi_mode: str = "middle"
    hora_lagna_mode: str = "continuous"


def build_core_chart_state(
    dt_utc: datetime,
    lat: float,
    lon: float,
    state: AstroState,
    karaka_scheme: str = "7_karakas",
    gulika_mandi_mode: str = "middle",
    hora_lagna_mode: str = "continuous",
    rahu_ketu_exaltation: str = "none",
) -> CoreChartState:
    """Builds complete S1a core chart analysis from astronomical state."""
    # 1. Graha rashi mappings and degrees
    graha_rashis = {p: g.rashi for p, g in state.grahas.items()}
    graha_degrees = {p: (g.degree, g.deg_dms) for p, g in state.grahas.items()}

    # 2. Detailed Bhavas
    asc_deg = state.grahas["sun"].degree  # fallback
    # ascendant degree from ascendant_sidereal
    asc_deg = state.ascendant_sidereal % 30.0
    asc_rashi = int(state.ascendant_sidereal / 30.0) + 1
    bhavas = compute_bhava_table(asc_rashi, asc_deg, graha_rashis)

    # 3. Dignities
    dignities = {}
    for p, g in state.grahas.items():
        dignities[p] = calculate_planet_dignity(
            planet=p,
            rashi=g.rashi,
            degree=g.degree,
            graha_rashis=graha_rashis,
            rahu_ketu_exaltation=rahu_ketu_exaltation,
        )

    # 4. Special Lagnas
    ayan_val = state.grahas["sun"].ayanamsa_value
    special_lagnas = compute_special_lagnas(
        dt_utc=dt_utc,
        lat=lat,
        lon=lon,
        asc_sidereal=state.ascendant_sidereal,
        moon_sidereal=state.grahas["moon"].sidereal_lon,
        sun_sidereal=state.grahas["sun"].sidereal_lon,
        ayanamsa_val=ayan_val,
        hora_lagna_mode=hora_lagna_mode,
    )

    # 5. Upagrahas
    upagrahas = compute_all_upagrahas(
        dt_utc=dt_utc,
        lat=lat,
        lon=lon,
        sun_sidereal_lon=state.grahas["sun"].sidereal_lon,
        ayanamsa_val=ayan_val,
        gulika_mandi_mode=gulika_mandi_mode,
    )

    # 6. Karakas (Both 7 and 8 computed)
    karakas_7 = compute_charakarakas(graha_degrees, karaka_scheme="7_karakas")
    karakas_8 = compute_charakarakas(graha_degrees, karaka_scheme="8_karakas")

    # 7. Classical Arudha Padas (A1..A12, AL, UL)
    arudhas = compute_arudhas(ascendant_rashi=asc_rashi, graha_rashis=graha_rashis)

    return CoreChartState(
        bhavas=bhavas,
        dignities=dignities,
        special_lagnas=special_lagnas,
        upagrahas=upagrahas,
        karakas_7=karakas_7,
        karakas_8=karakas_8,
        arudhas=arudhas,
        active_karaka_scheme=karaka_scheme,
        gulika_mandi_mode=gulika_mandi_mode,
        hora_lagna_mode=hora_lagna_mode,
    )
