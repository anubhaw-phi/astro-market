"""Kota Chakra (Fortress Chart) Calculation Engine.

Classical Sources:
- Mansagari (Adhyaya 5, Kota Chakra Adhyaya)
- Narapati Jayacharya Swarodaya

4 Concentric Quadrangles:
- Stambha (Central Pillar / Sanctum): 4 nakshatras
- Durgantara (Inner Fort / Moat): 8 nakshatras
- Prakaara (Fort Wall / Ramparts): 8 nakshatras
- Baahya (Outer Encampment): 8 nakshatras

Rulers:
- Kota Adhipati (Fort Lord): Lord of natal Moon rashi
- Kota Paala (Fort Guard): Lord of Janma nakshatra pada
Directional Paths:
- Pravesha (Entry): Cardinal directions (N, E, S, W)
- Nirgamana (Exit): Ordinal directions (NE, SE, SW, NW)
"""

from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime

from src.core.ephemeris import calculate_planet_positions
from src.astro.chakra.sarvatobhadra import (
    longitude_to_28_nakshatra,
    NAKSHATRAS_28,
    NAKSHATRA_BY_ID,
)

# 28-star offsets from Janma Nakshatra (1-indexed)
# Row 0: Baahya, Row 1: Prakaara, Row 2: Durgantara, Row 3: Stambha
KOTA_OFFSETS_BY_LAYER = {
    "baahya": [1, 7, 8, 14, 15, 21, 22, 28],
    "prakaara": [2, 6, 9, 13, 16, 20, 23, 27],
    "durgantara": [3, 5, 10, 12, 17, 19, 24, 26],
    "stambha": [4, 11, 18, 25],
}

# Rashi Lord Mapping (1=Mesha, 2=Vrishabha, ... 12=Meena)
RASHI_LORDS = {
    1: "mars",
    2: "venus",
    3: "mercury",
    4: "moon",
    5: "sun",
    6: "mercury",
    7: "venus",
    8: "mars",
    9: "jupiter",
    10: "saturn",
    11: "saturn",
    12: "jupiter",
}

# Classical Kota Paala Lord table by Nakshatra (1..28) and Pada (1..4)
# Source: jhora.const / Mansagari
KOTA_PAALA_TABLE = [
    ["mercury", "mercury", "mercury", "sun"],      # 1 Ashwini
    ["sun", "sun", "sun", "sun"],                  # 2 Bharani
    ["mars", "mars", "mars", "mars"],              # 3 Krittika
    ["mars", "sun", "sun", "sun"],                 # 4 Rohini
    ["sun", "sun", "moon", "moon"],                # 5 Mrigashira
    ["moon", "moon", "mars", "mars"],              # 6 Ardra
    ["mars", "mars", "mercury", "mercury"],        # 7 Punarvasu
    ["mercury", "mercury", "jupiter", "jupiter"],  # 8 Pushya
    ["jupiter", "jupiter", "venus", "venus"],      # 9 Ashlesha
    ["venus", "venus", "saturn", "saturn"],        # 10 Magha
    ["saturn", "saturn", "saturn", "saturn"],      # 11 Purva Phalguni
    ["mars", "mars", "mars", "mars"],              # 12 Uttara Phalguni
    ["mars", "sun", "sun", "sun"],                 # 13 Hasta
    ["sun", "sun", "moon", "moon"],                # 14 Chitra
    ["moon", "moon", "mars", "mars"],              # 15 Swati
    ["mars", "mars", "mercury", "mercury"],        # 16 Vishakha
    ["mercury", "mercury", "jupiter", "jupiter"],  # 17 Anuradha
    ["jupiter", "jupiter", "venus", "venus"],      # 18 Jyeshtha
    ["venus", "venus", "saturn", "saturn"],        # 19 Moola
    ["saturn", "saturn", "saturn", "saturn"],      # 20 Purva Ashadha
    ["mars", "mars", "mars", "mars"],              # 21 Uttara Ashadha
    ["sun", "sun", "moon", "moon"],                # 22 Shravana
    ["moon", "moon", "mars", "mars"],              # 23 Dhanishta
    ["mars", "mars", "mercury", "mercury"],        # 24 Shatabhisha
    ["mercury", "mercury", "jupiter", "jupiter"],  # 25 Purva Bhadrapada
    ["jupiter", "jupiter", "venus", "venus"],      # 26 Uttara Bhadrapada
    ["venus", "venus", "saturn", "saturn"],        # 27 Revati
    ["mars", "sun", "sun", "sun"],                 # 28 Abhijit
]


def compute_kota_chakra_state(
    transit_dt_utc: datetime,
    birth_moon_lon: float,
    birth_moon_rashi: int,
    calculation_mode: str = "classical_unequal",
    ayanamsa_id: str = "lahiri_chitra_paksha",
) -> Dict[str, Any]:
    """
    Computes complete Kota Chakra fortress chart for a transit date:
    1. Janma nakshatra in 28-nakshatra order
    2. Placement of all 28 nakshatras in Stambha, Durgantara, Prakaara, Baahya
    3. Kota Adhipati (Fort Lord) and Kota Paala (Fort Guard)
    4. Current transit planetary occupancy in fortress sectors
    5. Classical siege/victory evaluation summary
    """
    janma_nak_id, janma_name, _ = longitude_to_28_nakshatra(birth_moon_lon, calculation_mode)
    
    # Calculate Janma Pada (1..4)
    pada_span = 40.0 / 12.0 # 3°20'
    janma_pada = int((birth_moon_lon % (40.0 / 3.0)) // pada_span) + 1
    if janma_pada > 4:
        janma_pada = 4

    # Kota Adhipati & Kota Paala
    kota_lord = RASHI_LORDS.get(birth_moon_rashi, "moon")
    paala_row = KOTA_PAALA_TABLE[(janma_nak_id - 1) % len(KOTA_PAALA_TABLE)]
    kota_paala = paala_row[(janma_pada - 1) % 4]

    # Map nakshatras into 4 layers
    layers_data: Dict[str, List[Dict[str, Any]]] = {
        "stambha": [],
        "durgantara": [],
        "prakaara": [],
        "baahya": [],
    }
    nak_to_layer: Dict[int, str] = {}

    for layer_name, offsets in KOTA_OFFSETS_BY_LAYER.items():
        for off in offsets:
            nak_id = ((janma_nak_id - 1) + (off - 1)) % 28 + 1
            nak_info = NAKSHATRA_BY_ID[nak_id]
            nak_to_layer[nak_id] = layer_name
            layers_data[layer_name].append({
                "offset": off,
                "nakshatra_id": nak_id,
                "name": nak_info["name"],
                "name_hi": nak_info["name_hi"],
                "planets": [],
            })

    # Fetch transit positions
    transit_planets = calculate_planet_positions(transit_dt_utc, ayanamsa_id=ayanamsa_id)
    planets_in_kota = []

    for p_name, pos in transit_planets.items():
        if p_name in ("rahu", "ketu") and pos.longitude is None:
            continue
        t_lon = pos.longitude
        t_nak_id, t_nak_name, _ = longitude_to_28_nakshatra(t_lon, calculation_mode)
        t_layer = nak_to_layer.get(t_nak_id, "baahya")
        is_malefic = p_name in ("sun", "mars", "saturn", "rahu", "ketu")

        p_obj = {
            "planet": p_name,
            "longitude": t_lon,
            "speed": pos.speed,
            "retrograde": pos.speed < 0,
            "nakshatra_id": t_nak_id,
            "nakshatra_name": t_nak_name,
            "layer": t_layer,
            "is_malefic": is_malefic,
            "is_kota_lord": p_name.lower() == kota_lord.lower(),
            "is_kota_paala": p_name.lower() == kota_paala.lower(),
        }
        planets_in_kota.append(p_obj)

        # Append to layer list
        for entry in layers_data[t_layer]:
            if entry["nakshatra_id"] == t_nak_id:
                entry["planets"].append(p_obj)

    # Fortress status analysis
    stambha_malefics = [p["planet"] for p in planets_in_kota if p["layer"] == "stambha" and p["is_malefic"]]
    stambha_benefics = [p["planet"] for p in planets_in_kota if p["layer"] == "stambha" and not p["is_malefic"]]
    
    if stambha_malefics:
        siege_status = "afflicted"
        siege_desc_en = f"Malefics ({', '.join(stambha_malefics)}) occupy central Stambha (Sanctum) - siege and vulnerability indicated."
        siege_desc_hi = f"अशुभ ग्रह ({', '.join(stambha_malefics)}) स्तम्भ (केन्द्र) में स्थित हैं - संकट व दुर्बलता का संकेत।"
    elif stambha_benefics:
        siege_status = "fortified"
        siege_desc_en = f"Benefics ({', '.join(stambha_benefics)}) occupy central Stambha - stronghold secured, prosperity and protection."
        siege_desc_hi = f"शुभ ग्रह ({', '.join(stambha_benefics)}) स्तम्भ में स्थित हैं - दुर्ग सुरक्षित, विजय और संरक्षण।"
    else:
        siege_status = "neutral"
        siege_desc_en = "Stambha is unoccupied; outer walls actively contested."
        siege_desc_hi = "स्तम्भ रिक्त है; बाहरी भागों में सामान्य गोचर प्रभाव।"

    return {
        "transit_datetime_utc": transit_dt_utc.isoformat(),
        "janma_nakshatra_id": janma_nak_id,
        "janma_nakshatra_name": janma_name,
        "janma_pada": janma_pada,
        "kota_lord": kota_lord,
        "kota_paala": kota_paala,
        "layers": layers_data,
        "planets": planets_in_kota,
        "siege_status": siege_status,
        "siege_desc_en": siege_desc_en,
        "siege_desc_hi": siege_desc_hi,
        "rule_variant": {
            "calculation_mode": calculation_mode,
            "siege_basis": "stambha_occupancy",
        },
        "source_citation": "Mansagari Adhyaya 5 (Kota Chakra) & Narapati Jayacharya",
    }
