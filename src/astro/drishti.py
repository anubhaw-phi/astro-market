"""Graha Drishti (aspects), conjunctions, and 36 planet-pair relationship matrices."""

import math
from itertools import combinations
from typing import List, Dict, Tuple, Optional

from src.astro.constants import GRAHAS, NAKSHATRA_SPAN_DEG
from src.astro.types import DrishtiAspect, PairState, GrahaState

def calculate_angular_separation(lon1: float, lon2: float) -> float:
    """Computes the shortest angular distance on the ecliptic [0.0, 180.0]."""
    diff = abs(lon1 - lon2) % 360.0
    return min(diff, 360.0 - diff)

def is_aspect_applying(lon1: float, speed1: float, lon2: float, speed2: float) -> bool:
    """Determines whether two bodies are moving closer together (applying) or further apart (separating)."""
    # Directional distance from planet 1 to planet 2 [0, 360)
    d = (lon2 - lon1) % 360.0
    rel_speed = speed2 - speed1
    if d <= 180.0:
        rate_of_change = rel_speed
    else:
        rate_of_change = -rel_speed
    return rate_of_change < 0.0

def get_sign_aspects_for_graha(graha: str, rahu_ketu_enabled: bool = False) -> List[Tuple[int, str]]:
    """Returns list of (house_offset_1_based, aspect_name) cast by a graha."""
    aspects = [(7, "7th_full")]  # All grahas cast 7th house aspect
    
    if graha == "mars":
        aspects.extend([(4, "mars_4th"), (8, "mars_8th")])
    elif graha == "jupiter":
        aspects.extend([(5, "jupiter_5th"), (9, "jupiter_9th")])
    elif graha == "saturn":
        aspects.extend([(3, "saturn_3rd"), (10, "saturn_10th")])
    elif graha in ("rahu", "ketu") and rahu_ketu_enabled:
        aspects.extend([(5, f"{graha}_5th"), (9, f"{graha}_9th")])
        
    return aspects

def get_degree_aspect(
    separation: float,
    orb: float = 3.2
) -> Tuple[Optional[str], float]:
    """Identifies degree-based aspect within orb.
    
    Aspect angles:
    - 0°: conjunction
    - 60°: sextile
    - 90°: square
    - 120°: trine
    - 180°: opposition
    """
    aspect_targets = [
        (0.0, "conjunction"),
        (60.0, "sextile"),
        (90.0, "square"),
        (120.0, "trine"),
        (180.0, "opposition"),
    ]
    for target_deg, name in aspect_targets:
        diff = abs(separation - target_deg)
        if diff <= orb:
            return name, diff
    return None, 0.0

def calculate_drishti_aspects(
    graha_states: Dict[str, GrahaState],
    rahu_ketu_enabled: bool = False,
    degree_orb: float = 3.2,
) -> List[DrishtiAspect]:
    """Computes all active sign-based and degree-based aspects between planets."""
    aspect_list: List[DrishtiAspect] = []

    for aspecting_planet, g1 in graha_states.items():
        # Sign-based rules
        rules = get_sign_aspects_for_graha(aspecting_planet, rahu_ketu_enabled)
        
        for target_planet, g2 in graha_states.items():
            if aspecting_planet == target_planet:
                continue

            # House distance from aspecting planet to target planet (1 to 12)
            house_dist = ((g2.rashi - g1.rashi) % 12) + 1
            separation = calculate_angular_separation(g1.sidereal_lon, g2.sidereal_lon)
            applying = is_aspect_applying(g1.sidereal_lon, g1.speed, g2.sidereal_lon, g2.speed)
            
            # Check sign-based aspect match
            sign_aspect_name = None
            for offset, name in rules:
                if house_dist == offset:
                    sign_aspect_name = name
                    break
            
            # Check degree-based aspect match
            deg_aspect_name, deg_diff = get_degree_aspect(separation, degree_orb)

            # If either sign-based or degree-based aspect applies
            if sign_aspect_name or deg_aspect_name:
                aspect_list.append(
                    DrishtiAspect(
                        aspecting_graha=aspecting_planet,
                        target_type="graha",
                        target=target_planet,
                        aspect_type_sign=sign_aspect_name or "none",
                        aspect_type_degree=deg_aspect_name,
                        angular_separation=round(separation, 4),
                        orb_degrees=round(deg_diff if deg_aspect_name else abs(separation - 180.0), 4),
                        is_applying=applying,
                    )
                )

    return aspect_list

def calculate_all_planet_pairs(
    graha_states: Dict[str, GrahaState],
    rahu_ketu_drishti_enabled: bool = False,
    degree_orb: float = 3.2,
) -> List[PairState]:
    """Computes relationship matrix for all 36 unique planet pairs.
    
    Pairs are ordered alphabetically: (planet1, planet2) with planet1 < planet2.
    """
    pair_states: List[PairState] = []
    
    # 36 unique combinations of the 9 grahas
    for p1, p2 in combinations(sorted(GRAHAS), 2):
        g1 = graha_states[p1]
        g2 = graha_states[p2]
        
        separation = calculate_angular_separation(g1.sidereal_lon, g2.sidereal_lon)
        same_rashi = (g1.rashi == g2.rashi)
        same_nakshatra = (g1.nakshatra == g2.nakshatra)
        house_dist = ((g2.rashi - g1.rashi) % 12) + 1
        applying = is_aspect_applying(g1.sidereal_lon, g1.speed, g2.sidereal_lon, g2.speed)
        
        # Check sign aspect
        p1_aspects = dict(get_sign_aspects_for_graha(p1, rahu_ketu_drishti_enabled))
        p2_aspects = dict(get_sign_aspects_for_graha(p2, rahu_ketu_drishti_enabled))
        
        sign_aspect = "none"
        if same_rashi:
            sign_aspect = "conjunction"
        elif house_dist in p1_aspects:
            sign_aspect = f"{p1}_casts_{p1_aspects[house_dist]}"
        elif (((g1.rashi - g2.rashi) % 12) + 1) in p2_aspects:
            h_from_p2 = ((g1.rashi - g2.rashi) % 12) + 1
            sign_aspect = f"{p2}_casts_{p2_aspects[h_from_p2]}"

        deg_aspect, _ = get_degree_aspect(separation, degree_orb)
        
        pair_states.append(
            PairState(
                planet1=p1,
                planet2=p2,
                angular_separation=round(separation, 4),
                same_rashi=same_rashi,
                same_nakshatra=same_nakshatra,
                house_distance=house_dist,
                aspect_type_sign=sign_aspect,
                aspect_type_degree=deg_aspect or "none",
                is_applying=applying,
            )
        )
        
    return pair_states
