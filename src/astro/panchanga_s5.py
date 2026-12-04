"""S5 Comprehensive Panchanga Engine (Sunrise/Sunset, Moonrise/Moonset, Tithi, Nakshatra, Yoga, Karana with End Times,
Vara, Masa, Paksha, Samvatsara, Ritu, Ayana, Sankranti, Hora, Choghadiya, Rahu Kala, Yamaganda, Gulika Kala, Abhijit, Tarabala, Chandrabala).

Classical Sources:
- Surya Siddhanta, Chapter 14 (Time measurements & Ayana)
- Brihat Parashara Hora Shastra (BPHS), Chapter 3 (Panchanga & Graha Nature)
- Muhurta Chintamani & Muhurta Deepika (Kala intervals & Choghadiya)
"""

import math
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Tuple, Any
import zoneinfo
from pydantic import BaseModel, Field
import swisseph as swe

from src.astro.constants import (
    TITHIS,
    YOGAS,
    VARAS,
    NAKSHATRAS,
    NAKSHATRA_SPAN_DEG,
    TITHI_SPAN_DEG,
    KARANA_SPAN_DEG,
    RASHIS,
    get_karana_name,
)

# -----------------------------------------------------------------------------
# 1. Names and Localization Maps (EN / HI)
# -----------------------------------------------------------------------------

TITHI_NAMES_EN = [
    "Pratipada (1st)", "Dwitiya (2nd)", "Tritiya (3rd)", "Chaturthi (4th)", "Panchami (5th)",
    "Shashthi (6th)", "Saptami (7th)", "Ashtami (8th)", "Navami (9th)", "Dashami (10th)",
    "Ekadashi (11th)", "Dwadashi (12th)", "Trayodashi (13th)", "Chaturdashi (14th)", "Purnima (Full Moon)",
    "Pratipada (1st)", "Dwitiya (2nd)", "Tritiya (3rd)", "Chaturthi (4th)", "Panchami (5th)",
    "Shashthi (6th)", "Saptami (7th)", "Ashtami (8th)", "Navami (9th)", "Dashami (10th)",
    "Ekadashi (11th)", "Dwadashi (12th)", "Trayodashi (13th)", "Chaturdashi (14th)", "Amavasya (New Moon)",
]

TITHI_NAMES_HI = [
    "प्रतिपदा", "द्वितीया", "तृतीया", "चतुर्थी", "पंचमी",
    "षष्ठी", "सप्तमी", "अष्टमी", "नवमी", "दशमी",
    "एकादशी", "द्वादशी", "त्रयोदशी", "चतुर्दशी", "पूर्णिमा",
    "प्रतिपदा", "द्वितीया", "तृतीया", "चतुर्थी", "पंचमी",
    "षष्ठी", "सप्तमी", "अष्टमी", "नवमी", "दशमी",
    "एकादशी", "द्वादशी", "त्रयोदशी", "चतुर्दशी", "अमावस्या",
]

VARA_NAMES_EN = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
VARA_NAMES_HI = ["रविवार", "सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार"]

YOGA_NAMES_HI = [
    "विष्कम्भ", "प्रीति", "आयुष्मान", "सौभाग्य", "शोभन",
    "अतिगण्ड", "सुकर्मा", "धृति", "शूल", "गण्ड",
    "वृद्धि", "ध्रुव", "व्याघात", "हर्षण", "वज्र",
    "सिद्धि", "व्यतीपात", "वरीयान्", "परिघ", "शिव",
    "सिद्ध", "साध्य", "शुभ", "शुक्ल", "ब्रह्म",
    "इन्द्र", "वैधृति"
]

NAKSHATRA_NAMES_HI = [
    "अश्विनी", "भरणी", "कृत्तिका", "रोहिणी", "मृगशिरा",
    "आर्द्रा", "पुनर्वसु", "पुष्य", "आश्लेषा", "मघा",
    "पूर्वाफाल्गुनी", "उत्तराफाल्गुनी", "हस्त", "चित्रा", "स्वाती",
    "विशाखा", "अनुराधा", "ज्येष्ठा", "मूल", "पूर्वाषाढ़ा",
    "उत्तराषाढ़ा", "श्रवण", "धनिष्ठा", "शतभिषा", "पूर्वाभाद्रपद",
    "उत्तराभाद्रपद", "रेवती"
]

MASA_NAMES = [
    "Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada",
    "Ashvina", "Kartika", "Margashirsha", "Pausha", "Magha", "Phalguna"
]

MASA_NAMES_HI = [
    "चैत्र", "वैशाख", "ज्येष्ठ", "आषाढ़", "श्रावण", "भाद्रपद",
    "अश्विन", "कार्तिक", "मार्गशीर्ष", "पौष", "माघ", "फाल्गुन"
]

RITU_NAMES = [
    ("Vasanta", "वसन्त", "Spring"),
    ("Grishma", "ग्रीष्म", "Summer"),
    ("Varsha", "वर्षा", "Monsoon"),
    ("Sharad", "शरद", "Autumn"),
    ("Hemanta", "हेमन्त", "Pre-winter"),
    ("Shishira", "शिशिर", "Winter"),
]

SAMVATSARA_60 = [
    ("Prabhava", "प्रभव"), ("Vibhava", "विभव"), ("Shukla", "शुक्ल"), ("Pramoda", "प्रमोद"), ("Prajapati", "प्रजापति"),
    ("Angirasa", "अंगिरा"), ("Shrimukha", "श्रीमुख"), ("Bhava", "भाव"), ("Yuva", "युवा"), ("Dhatri", "धाता"),
    ("Ishvara", "ईश्वर"), ("Bahudhanya", "बहुधान्य"), ("Pramathi", "प्रमाथी"), ("Vikrama", "विक्रम"), ("Vrisha", "वृष"),
    ("Chitrabhanu", "चित्रभानु"), ("Subhanu", "सुभानु"), ("Tarana", "तारण"), ("Parthiva", "पार्थिव"), ("Vyaya", "व्यय"),
    ("Sarvajit", "सर्वजित"), ("Sarvadhari", "सर्वधारी"), ("Virodhi", "विरोधी"), ("Vikrita", "विकृत"), ("Khara", "खर"),
    ("Nandana", "नन्दन"), ("Vijaya", "विजय"), ("Jaya", "जय"), ("Manmatha", "मन्मथ"), ("Durmukha", "दुर्मुख"),
    ("Hemalamba", "हेमलम्ब"), ("Vilamba", "विलम्ब"), ("Vikari", "विकारी"), ("Sharvari", "शार्वरी"), ("Plava", "प्लव"),
    ("Shubhakrit", "शुभकृत"), ("Shobhana", "शोभन"), ("Krodhi", "क्रोधी"), ("Vishvavasu", "विश्वावसु"), ("Parabhava", "पराभव"),
    ("Plavanga", "प्लवंग"), ("Kilaka", "कीलक"), ("Saumya", "सौम्य"), ("Sadharana", "साधारण"), ("Virodhikrit", "विरोधकृत"),
    ("Paridhavi", "परिधावी"), ("Pramadicha", "प्रमादी"), ("Ananda", "आनन्द"), ("Rakshasa", "राक्षस"), ("Nala", "नल"),
    ("Pingala", "पिंगल"), ("Kalayukta", "कालयुक्त"), ("Siddharthi", "सिद्धार्थी"), ("Raudra", "रौद्र"), ("Durmati", "दुर्मति"),
    ("Dundubhi", "दुन्दुभी"), ("Rudhirodgari", "रुधिरोद्गारी"), ("Raktakshi", "रक्ताक्ष"), ("Krodhana", "क्रोधन"), ("Kshaya", "क्षय")
]

TARA_NAMES = [
    ("Janma", "जन्म", "Birth / Moderate", False),
    ("Sampat", "सम्पत", "Wealth / Auspicious", True),
    ("Vipat", "विपत", "Obstacles / Inauspicious", False),
    ("Kshema", "क्षेम", "Well-being / Auspicious", True),
    ("Pratyak", "प्रत्यक", "Obstacles / Challenging", False),
    ("Sadhana", "साधना", "Accomplishment / Auspicious", True),
    ("Naidhana", "निधन", "Danger / Inauspicious", False),
    ("Mitra", "मित्र", "Friend / Auspicious", True),
    ("Paramamitra", "परम मित्र", "Best Friend / Auspicious", True),
]

CHOGHADIYA_ORDER = {
    0: ["Udveg", "Chara", "Labha", "Amrita", "Kala", "Shubha", "Roga", "Udveg"],      # Sun
    1: ["Amrita", "Kala", "Shubha", "Roga", "Udveg", "Chara", "Labha", "Amrita"],      # Mon
    2: ["Roga", "Udveg", "Chara", "Labha", "Amrita", "Kala", "Shubha", "Roga"],        # Tue
    3: ["Labha", "Amrita", "Kala", "Shubha", "Roga", "Udveg", "Chara", "Labha"],      # Wed
    4: ["Shubha", "Roga", "Udveg", "Chara", "Labha", "Amrita", "Kala", "Shubha"],      # Thu
    5: ["Chara", "Labha", "Amrita", "Kala", "Shubha", "Roga", "Udveg", "Chara"],      # Fri
    6: ["Kala", "Shubha", "Roga", "Udveg", "Chara", "Labha", "Amrita", "Kala"],        # Sat
}

CHOGHADIYA_NIGHT_ORDER = {
    0: ["Shubha", "Amrita", "Chara", "Roga", "Kala", "Labha", "Udveg", "Shubha"],
    1: ["Chara", "Roga", "Kala", "Labha", "Udveg", "Shubha", "Amrita", "Chara"],
    2: ["Kala", "Labha", "Udveg", "Shubha", "Amrita", "Chara", "Roga", "Kala"],
    3: ["Udveg", "Shubha", "Amrita", "Chara", "Roga", "Kala", "Labha", "Udveg"],
    4: ["Amrita", "Chara", "Roga", "Kala", "Labha", "Udveg", "Shubha", "Amrita"],
    5: ["Roga", "Kala", "Labha", "Udveg", "Shubha", "Amrita", "Chara", "Roga"],
    6: ["Labha", "Udveg", "Shubha", "Amrita", "Chara", "Roga", "Kala", "Labha"],
}

CHOGHADIYA_QUALITIES = {
    "Amrita": ("Highly Auspicious", "अमृत (अति शुभ)", True),
    "Shubha": ("Auspicious", "शुभ (उत्तम)", True),
    "Labha": ("Benefic / Gain", "लाभ (लाभकारी)", True),
    "Chara": ("Neutral / Moving", "चर (सामान्य)", True),
    "Udveg": ("Inauspicious / Anxiety", "उद्वेग (अशुभ)", False),
    "Kala": ("Malefic / Loss", "काल (हानिकारक)", False),
    "Roga": ("Malefic / Sickness", "रोग (कष्टकारी)", False),
}

# 1/8th Daytime Periods (1 to 8):
RAHU_KALA_PERIODS = {0: 8, 1: 2, 2: 7, 3: 5, 4: 6, 5: 4, 6: 3}
YAMAGANDA_PERIODS = {0: 5, 1: 4, 2: 3, 3: 2, 4: 1, 5: 7, 6: 6}
GULIKA_PERIODS =    {0: 7, 1: 6, 2: 5, 3: 4, 4: 3, 5: 2, 6: 1}

HORA_PLANET_ORDER = ["sun", "venus", "mercury", "moon", "saturn", "jupiter", "mars"]
WEEKDAY_LORDS = ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"]


# -----------------------------------------------------------------------------
# 2. Pydantic Models for Comprehensive Panchanga
# -----------------------------------------------------------------------------

class PanchangaLimb(BaseModel):
    index: int
    name_code: str
    name_en: str
    name_hi: str
    paksha: Optional[str] = None
    elapsed_fraction: float
    end_time_utc: Optional[str] = None
    end_time_local: Optional[str] = None
    remaining_hours: Optional[float] = None


class SolarTimes(BaseModel):
    sunrise_utc: str
    sunset_utc: str
    solar_noon_utc: str
    sunrise_local: str
    sunset_local: str
    solar_noon_local: str
    day_duration_hours: float
    night_duration_hours: float


class LunarTimes(BaseModel):
    moonrise_utc: Optional[str] = None
    moonset_utc: Optional[str] = None
    moonrise_local: Optional[str] = None
    moonset_local: Optional[str] = None


class HoraPeriod(BaseModel):
    hora_number: int
    lord: str
    is_day: bool
    start_utc: str
    end_utc: str
    start_local: str
    end_local: str


class ChoghadiyaPeriod(BaseModel):
    name: str
    name_hi: str
    quality: str
    is_auspicious: bool
    is_day: bool
    start_utc: str
    end_utc: str
    start_local: str
    end_local: str


class MuhurtaInterval(BaseModel):
    name: str
    name_hi: str
    start_utc: str
    end_utc: str
    start_local: str
    end_local: str
    is_auspicious: bool


class LunarMonthInfo(BaseModel):
    amanta_name: str
    amanta_name_hi: str
    purnimanta_name: str
    purnimanta_name_hi: str
    paksha: str
    paksha_hi: str
    is_adhika: bool = False


class SamvatsaraInfo(BaseModel):
    samvat_number: int  # 1..60
    name_en: str
    name_hi: str
    system: str = "Shaka / Jovian 60-Year Cycle"


class SankrantiInfo(BaseModel):
    current_solar_rashi_index: int  # 1..12
    current_solar_rashi_name: str
    current_solar_rashi_hi: str
    previous_sankranti_utc: str
    previous_sankranti_local: str
    next_sankranti_utc: str
    next_sankranti_local: str


class TarabalaInfo(BaseModel):
    tara_number: int
    tara_name_en: str
    tara_name_hi: str
    signification: str
    is_favorable: bool


class ChandrabalaInfo(BaseModel):
    house_from_moon: int
    transit_moon_rashi: int
    is_favorable: bool
    description: str


class ComprehensivePanchangaState(BaseModel):
    target_dt_utc: str
    target_dt_local: str
    latitude: float
    longitude: float
    timezone: str
    solar_times: SolarTimes
    lunar_times: LunarTimes
    vara: PanchangaLimb
    tithi: PanchangaLimb
    nakshatra: PanchangaLimb
    yoga: PanchangaLimb
    karana: PanchangaLimb
    masa: LunarMonthInfo
    samvatsara: SamvatsaraInfo
    ritu: str
    ritu_hi: str
    ayana: str
    ayana_hi: str
    sankranti: SankrantiInfo
    current_hora: HoraPeriod
    horas: List[HoraPeriod]
    current_choghadiya: ChoghadiyaPeriod
    choghadiyas: List[ChoghadiyaPeriod]
    rahu_kala: MuhurtaInterval
    yamaganda: MuhurtaInterval
    gulika_kala: MuhurtaInterval
    abhijit_muhurta: MuhurtaInterval
    tarabala: Optional[TarabalaInfo] = None
    chandrabala: Optional[ChandrabalaInfo] = None


# -----------------------------------------------------------------------------
# 3. Calculation & Root-Finding Utilities
# -----------------------------------------------------------------------------

def jd_to_datetime_utc(jd: float) -> datetime:
    """Converts a Julian Day number to UTC datetime with second precision."""
    y, m, d, ut = swe.revjul(jd)
    h = int(ut)
    mins = int((ut - h) * 60.0)
    secs = int(round(((ut - h) * 60.0 - mins) * 60.0))
    if secs >= 60:
        secs = 0
        mins += 1
    if mins >= 60:
        mins = 0
        h += 1
    return datetime(y, m, d, h, mins, secs, tzinfo=timezone.utc)


def calculate_sunrise_sunset(dt_utc: datetime, lat: float, lon: float) -> Tuple[datetime, datetime]:
    """Calculates apparent sunrise and sunset with standard atmospheric refraction using Swiss Ephemeris."""
    jd_0h = swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, 0.0)
    geopos = (lon, lat, 0.0)
    res_r, tret_r = swe.rise_trans(jd_0h, swe.SUN, swe.CALC_RISE, geopos, 1013.25, 15.0)
    res_s, tret_s = swe.rise_trans(jd_0h, swe.SUN, swe.CALC_SET, geopos, 1013.25, 15.0)
    return jd_to_datetime_utc(tret_r[0]), jd_to_datetime_utc(tret_s[0])


def calculate_solar_times(dt_utc: datetime, lat: float, lon: float, tz: zoneinfo.ZoneInfo) -> SolarTimes:
    """Calculates sunrise, sunset, and solar noon with refraction for the local calendar date."""
    dt_local = dt_utc.astimezone(tz)
    local_midnight_utc = datetime(dt_local.year, dt_local.month, dt_local.day, 0, 0, 0, tzinfo=tz).astimezone(timezone.utc)
    jd_0h = swe.julday(
        local_midnight_utc.year,
        local_midnight_utc.month,
        local_midnight_utc.day,
        local_midnight_utc.hour + local_midnight_utc.minute / 60.0 + local_midnight_utc.second / 3600.0,
    )
    geopos = (lon, lat, 0.0)
    res_r, tret_r = swe.rise_trans(jd_0h, swe.SUN, swe.CALC_RISE, geopos, 1013.25, 15.0)
    res_s, tret_s = swe.rise_trans(jd_0h, swe.SUN, swe.CALC_SET, geopos, 1013.25, 15.0)

    sunrise = jd_to_datetime_utc(tret_r[0])
    sunset = jd_to_datetime_utc(tret_s[0])
    solar_noon = sunrise + (sunset - sunrise) / 2
    day_dur = (sunset - sunrise).total_seconds() / 3600.0

    # Next sunrise approx 24h later
    _, tret_next_r = swe.rise_trans(jd_0h + 1.0, swe.SUN, swe.CALC_RISE, geopos, 1013.25, 15.0)
    next_sunrise = jd_to_datetime_utc(tret_next_r[0])
    night_dur = (next_sunrise - sunset).total_seconds() / 3600.0

    return SolarTimes(
        sunrise_utc=sunrise.isoformat(),
        sunset_utc=sunset.isoformat(),
        solar_noon_utc=solar_noon.isoformat(),
        sunrise_local=sunrise.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        sunset_local=sunset.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        solar_noon_local=solar_noon.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        day_duration_hours=round(day_dur, 2),
        night_duration_hours=round(night_dur, 2),
    )


def calculate_lunar_times(dt_utc: datetime, lat: float, lon: float, tz: zoneinfo.ZoneInfo) -> LunarTimes:
    """Calculates apparent moonrise and moonset."""
    jd_0h = swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, 0.0)
    geopos = (lon, lat, 0.0)
    res_r, tret_r = swe.rise_trans(jd_0h, swe.MOON, swe.CALC_RISE, geopos, 1013.25, 15.0)
    res_s, tret_s = swe.rise_trans(jd_0h, swe.MOON, swe.CALC_SET, geopos, 1013.25, 15.0)

    mr_utc, mr_loc = None, None
    if res_r >= 0 and tret_r[0] > 0:
        mr_dt = jd_to_datetime_utc(tret_r[0])
        mr_utc = mr_dt.isoformat()
        mr_loc = mr_dt.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S")

    ms_utc, ms_loc = None, None
    if res_s >= 0 and tret_s[0] > 0:
        ms_dt = jd_to_datetime_utc(tret_s[0])
        ms_utc = ms_dt.isoformat()
        ms_loc = ms_dt.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S")

    return LunarTimes(
        moonrise_utc=mr_utc,
        moonset_utc=ms_utc,
        moonrise_local=mr_loc,
        moonset_local=ms_loc,
    )


def _find_angle_boundary(
    jd_start: float,
    calc_func: Any,
    target_deg: float,
    forward: bool = True,
    max_iter: int = 15,
) -> float:
    """Solves for exact Julian Day when calc_func(jd) crosses target_deg mod 360."""
    jd = jd_start
    for _ in range(max_iter):
        pos, speed = calc_func(jd)
        rem = (target_deg - pos) % 360.0
        if not forward and rem > 0:
            rem -= 360.0
        elif forward and rem > 180.0:
            rem -= 360.0
        if abs(rem) < 1e-6:
            break
        speed_safe = speed if abs(speed) > 1e-4 else (1.0 if forward else -1.0)
        jd += rem / speed_safe
    return jd


def calculate_limb_end_times(jd_ut: float) -> Tuple[datetime, datetime, datetime, datetime]:
    """Finds exact end moments for current Tithi, Nakshatra, Yoga, and Karana using Newton-Raphson."""
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

    # 1. Tithi End
    def tithi_pos_speed(j: float) -> Tuple[float, float]:
        s, _ = swe.calc_ut(j, swe.SUN, flags)
        m, _ = swe.calc_ut(j, swe.MOON, flags)
        diff = (m[0] - s[0]) % 360.0
        rel_speed = m[3] - s[3]
        return diff, rel_speed

    t_pos, _ = tithi_pos_speed(jd_ut)
    t_idx = int(t_pos // TITHI_SPAN_DEG)
    t_target = ((t_idx + 1) * TITHI_SPAN_DEG) % 360.0
    jd_tithi_end = _find_angle_boundary(jd_ut, tithi_pos_speed, t_target, forward=True)

    # 2. Nakshatra End
    def nak_pos_speed(j: float) -> Tuple[float, float]:
        m, _ = swe.calc_ut(j, swe.MOON, flags)
        return m[0] % 360.0, m[3]

    n_pos, _ = nak_pos_speed(jd_ut)
    n_idx = int(n_pos // NAKSHATRA_SPAN_DEG)
    n_target = ((n_idx + 1) * NAKSHATRA_SPAN_DEG) % 360.0
    jd_nak_end = _find_angle_boundary(jd_ut, nak_pos_speed, n_target, forward=True)

    # 3. Yoga End
    def yoga_pos_speed(j: float) -> Tuple[float, float]:
        s, _ = swe.calc_ut(j, swe.SUN, flags)
        m, _ = swe.calc_ut(j, swe.MOON, flags)
        return (m[0] + s[0]) % 360.0, (m[3] + s[3])

    y_pos, _ = yoga_pos_speed(jd_ut)
    y_idx = int(y_pos // NAKSHATRA_SPAN_DEG)
    y_target = ((y_idx + 1) * NAKSHATRA_SPAN_DEG) % 360.0
    jd_yoga_end = _find_angle_boundary(jd_ut, yoga_pos_speed, y_target, forward=True)

    # 4. Karana End
    k_idx = int(t_pos // KARANA_SPAN_DEG)
    k_target = ((k_idx + 1) * KARANA_SPAN_DEG) % 360.0
    jd_karana_end = _find_angle_boundary(jd_ut, tithi_pos_speed, k_target, forward=True)

    return (
        jd_to_datetime_utc(jd_tithi_end),
        jd_to_datetime_utc(jd_nak_end),
        jd_to_datetime_utc(jd_yoga_end),
        jd_to_datetime_utc(jd_karana_end),
    )


def calculate_sankranti_windows(jd_ut: float) -> Tuple[int, datetime, datetime]:
    """Finds current Sun rashi and exact timestamps of previous and next Sankranti."""
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL | swe.FLG_SPEED

    def sun_pos_speed(j: float) -> Tuple[float, float]:
        s, _ = swe.calc_ut(j, swe.SUN, flags)
        return s[0] % 360.0, s[3]

    s_pos, _ = sun_pos_speed(jd_ut)
    rashi_idx = int(s_pos // 30.0) + 1  # 1..12

    # Previous Sankranti (ingress into current rashi)
    prev_target = ((rashi_idx - 1) * 30.0) % 360.0
    jd_prev = _find_angle_boundary(jd_ut - 15.0, sun_pos_speed, prev_target, forward=True)

    # Next Sankranti (ingress into next rashi)
    next_target = (rashi_idx * 30.0) % 360.0
    jd_next = _find_angle_boundary(jd_ut, sun_pos_speed, next_target, forward=True)

    return rashi_idx, jd_to_datetime_utc(jd_prev), jd_to_datetime_utc(jd_next)


# -----------------------------------------------------------------------------
# 4. Main Comprehensive Panchanga Generator
# -----------------------------------------------------------------------------

def calculate_comprehensive_panchanga(
    dt_utc: datetime,
    lat: float,
    lon: float,
    tz_str: str = "Asia/Kolkata",
    natal_moon_nakshatra: Optional[int] = None,
    natal_moon_rashi: Optional[int] = None,
) -> ComprehensivePanchangaState:
    """Computes Vedic 5-limb Panchanga with exact end times, Masa, Samvatsara, Ritu, Ayana, Sankranti, and Muhurtas."""
    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)

    tz = zoneinfo.ZoneInfo(tz_str)
    dt_local = dt_utc.astimezone(tz)

    swe.set_ephe_path("data/ephe")
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    jd_ut = swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, dt_utc.hour + dt_utc.minute / 60.0 + dt_utc.second / 3600.0)
    flags = swe.FLG_SWIEPH | swe.FLG_SIDEREAL

    # 1. Solar & Lunar Times
    solar_times = calculate_solar_times(dt_utc, lat, lon, tz)
    lunar_times = calculate_lunar_times(dt_utc, lat, lon, tz)

    # 2. Planetary positions (Sun & Moon)
    res_sun, _ = swe.calc_ut(jd_ut, swe.SUN, flags)
    res_moon, _ = swe.calc_ut(jd_ut, swe.MOON, flags)
    sun_lon = res_sun[0] % 360.0
    moon_lon = res_moon[0] % 360.0

    # 3. Exact End Times for Limbs
    t_end, n_end, y_end, k_end = calculate_limb_end_times(jd_ut)

    # Vara (Vedic weekday runs from Sunrise to Sunrise)
    sunrise_dt = datetime.fromisoformat(solar_times.sunrise_utc)
    vedic_dt = dt_local - timedelta(days=1) if dt_utc < sunrise_dt else dt_local
    py_wd = vedic_dt.weekday()  # Mon=0 .. Sun=6
    vara_idx = (py_wd + 1) % 7   # Sun=0 .. Sat=6
    vara_limb = PanchangaLimb(
        index=vara_idx,
        name_code=VARAS[vara_idx],
        name_en=VARA_NAMES_EN[vara_idx],
        name_hi=VARA_NAMES_HI[vara_idx],
        elapsed_fraction=0.0,
    )

    # Tithi
    diff = (moon_lon - sun_lon) % 360.0
    tithi_raw = diff / TITHI_SPAN_DEG
    tithi_idx = int(math.floor(tithi_raw)) + 1
    if tithi_idx > 30:
        tithi_idx = 30
    tithi_frac = tithi_raw - math.floor(tithi_raw)
    paksha = "shukla" if tithi_idx <= 15 else "krishna"
    t_rem_h = max(0.0, (t_end - dt_utc).total_seconds() / 3600.0)
    tithi_limb = PanchangaLimb(
        index=tithi_idx,
        name_code=TITHIS[tithi_idx - 1],
        name_en=f"{'Shukla' if paksha == 'shukla' else 'Krishna'} {TITHI_NAMES_EN[tithi_idx - 1]}",
        name_hi=f"{'शुक्ल' if paksha == 'shukla' else 'कृष्ण'} {TITHI_NAMES_HI[tithi_idx - 1]}",
        paksha=paksha,
        elapsed_fraction=round(tithi_frac, 4),
        end_time_utc=t_end.isoformat(),
        end_time_local=t_end.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        remaining_hours=round(t_rem_h, 2),
    )

    # Nakshatra
    nak_raw = moon_lon / NAKSHATRA_SPAN_DEG
    nak_idx = int(math.floor(nak_raw)) + 1
    if nak_idx > 27:
        nak_idx = 27
    nak_frac = nak_raw - math.floor(nak_raw)
    n_rem_h = max(0.0, (n_end - dt_utc).total_seconds() / 3600.0)
    nak_limb = PanchangaLimb(
        index=nak_idx,
        name_code=NAKSHATRAS[nak_idx - 1],
        name_en=f"{NAKSHATRAS[nak_idx - 1].capitalize()} (Pada {int(nak_frac * 4) + 1})",
        name_hi=f"{NAKSHATRA_NAMES_HI[nak_idx - 1]} (पाद {int(nak_frac * 4) + 1})",
        elapsed_fraction=round(nak_frac, 4),
        end_time_utc=n_end.isoformat(),
        end_time_local=n_end.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        remaining_hours=round(n_rem_h, 2),
    )

    # Yoga
    total_lon = (moon_lon + sun_lon) % 360.0
    yoga_raw = total_lon / NAKSHATRA_SPAN_DEG
    yoga_idx = int(math.floor(yoga_raw)) + 1
    if yoga_idx > 27:
        yoga_idx = 27
    yoga_frac = yoga_raw - math.floor(yoga_raw)
    y_rem_h = max(0.0, (y_end - dt_utc).total_seconds() / 3600.0)
    yoga_limb = PanchangaLimb(
        index=yoga_idx,
        name_code=YOGAS[yoga_idx - 1],
        name_en=YOGAS[yoga_idx - 1].capitalize(),
        name_hi=YOGA_NAMES_HI[yoga_idx - 1],
        elapsed_fraction=round(yoga_frac, 4),
        end_time_utc=y_end.isoformat(),
        end_time_local=y_end.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        remaining_hours=round(y_rem_h, 2),
    )

    # Karana
    karana_raw = diff / KARANA_SPAN_DEG
    karana_idx = int(math.floor(karana_raw)) + 1
    if karana_idx > 60:
        karana_idx = 60
    karana_frac = karana_raw - math.floor(karana_raw)
    _, kar_code = get_karana_name(karana_idx)
    k_rem_h = max(0.0, (k_end - dt_utc).total_seconds() / 3600.0)
    karana_limb = PanchangaLimb(
        index=karana_idx,
        name_code=kar_code,
        name_en=kar_code.capitalize(),
        name_hi=kar_code.capitalize(),
        elapsed_fraction=round(karana_frac, 4),
        end_time_utc=k_end.isoformat(),
        end_time_local=k_end.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        remaining_hours=round(k_rem_h, 2),
    )

    # 4. Masa (Lunar Month: Amanta & Purnimanta)
    sun_rashi_now = int(sun_lon // 30.0) + 1  # 1..12
    # Classical Amanta month: Sun in Pisces (12) -> Chaitra (0), Aries (1) -> Vaishakha (1), etc.
    amanta_idx = (sun_rashi_now % 12)
    amanta_name = MASA_NAMES[amanta_idx]
    amanta_hi = MASA_NAMES_HI[amanta_idx]

    if paksha == "krishna":
        purnimanta_idx = (amanta_idx + 1) % 12
    else:
        purnimanta_idx = amanta_idx
    purnimanta_name = MASA_NAMES[purnimanta_idx]
    purnimanta_hi = MASA_NAMES_HI[purnimanta_idx]

    masa_info = LunarMonthInfo(
        amanta_name=amanta_name,
        amanta_name_hi=amanta_hi,
        purnimanta_name=purnimanta_name,
        purnimanta_name_hi=purnimanta_hi,
        paksha="Shukla" if paksha == "shukla" else "Krishna",
        paksha_hi="शुक्ल" if paksha == "shukla" else "कृष्ण",
        is_adhika=False,
    )

    # 5. Samvatsara (Shaka 60-Year Jovian Cycle)
    shaka_year = dt_local.year - 78
    # After Chaitra Shukla Pratipada transition
    samvat_idx = (shaka_year + 11) % 60
    s_en, s_hi = SAMVATSARA_60[samvat_idx]
    samvatsara_info = SamvatsaraInfo(
        samvat_number=samvat_idx + 1,
        name_en=s_en,
        name_hi=s_hi,
        system="Shaka / Jovian 60-Year Cycle",
    )

    # 6. Ritu & Ayana
    # Rashi 1,2: Vasanta; 3,4: Grishma; 5,6: Varsha; 7,8: Sharad; 9,10: Hemanta; 11,12: Shishira
    ritu_idx = ((sun_rashi_now - 1) // 2) % 6
    r_en, r_hi, _ = RITU_NAMES[ritu_idx]

    is_uttarayana = (sun_rashi_now in [10, 11, 12, 1, 2, 3])
    ayana_en = "Uttarayana" if is_uttarayana else "Dakshinayana"
    ayana_hi = "उत्तरायण" if is_uttarayana else "दक्षिणायन"

    # 7. Sankranti Windows
    cur_s_rashi, prev_sk, next_sk = calculate_sankranti_windows(jd_ut)
    rashi_name_en = RASHIS[cur_s_rashi - 1].capitalize()
    rashi_sanskrit_names = ["मेष", "वृषभ", "मिथुन", "कर्क", "सिंह", "कन्या", "तुला", "वृश्चिक", "धनु", "मकर", "कुम्भ", "मीन"]
    rashi_name_hi = rashi_sanskrit_names[cur_s_rashi - 1]
    sankranti_info = SankrantiInfo(
        current_solar_rashi_index=cur_s_rashi,
        current_solar_rashi_name=rashi_name_en,
        current_solar_rashi_hi=rashi_name_hi,
        previous_sankranti_utc=prev_sk.isoformat(),
        previous_sankranti_local=prev_sk.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        next_sankranti_utc=next_sk.isoformat(),
        next_sankranti_local=next_sk.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
    )

    # 8. Planetary Horas (12 Day + 12 Night)
    sunrise = datetime.fromisoformat(solar_times.sunrise_utc)
    sunset = datetime.fromisoformat(solar_times.sunset_utc)
    next_sunrise = sunrise + timedelta(days=1)
    day_hora_sec = (sunset - sunrise).total_seconds() / 12.0
    night_hora_sec = (next_sunrise - sunset).total_seconds() / 12.0

    horas: List[HoraPeriod] = []
    day_lord_idx = HORA_PLANET_ORDER.index(WEEKDAY_LORDS[vara_idx])
    for h in range(12):
        lord = HORA_PLANET_ORDER[(day_lord_idx + h) % 7]
        h_start = sunrise + timedelta(seconds=h * day_hora_sec)
        h_end = sunrise + timedelta(seconds=(h + 1) * day_hora_sec)
        horas.append(HoraPeriod(
            hora_number=h + 1,
            lord=lord,
            is_day=True,
            start_utc=h_start.isoformat(),
            end_utc=h_end.isoformat(),
            start_local=h_start.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
            end_local=h_end.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        ))
    night_start_lord_idx = (day_lord_idx + 12) % 7
    for h in range(12):
        lord = HORA_PLANET_ORDER[(night_start_lord_idx + h) % 7]
        h_start = sunset + timedelta(seconds=h * night_hora_sec)
        h_end = sunset + timedelta(seconds=(h + 1) * night_hora_sec)
        horas.append(HoraPeriod(
            hora_number=h + 13,
            lord=lord,
            is_day=False,
            start_utc=h_start.isoformat(),
            end_utc=h_end.isoformat(),
            start_local=h_start.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
            end_local=h_end.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        ))

    current_hora = horas[0]
    for hp in horas:
        s_dt = datetime.fromisoformat(hp.start_utc)
        e_dt = datetime.fromisoformat(hp.end_utc)
        if s_dt <= dt_utc < e_dt:
            current_hora = hp
            break

    # 9. Choghadiya (8 Day + 8 Night)
    choghadiyas: List[ChoghadiyaPeriod] = []
    day_chog_sec = (sunset - sunrise).total_seconds() / 8.0
    night_chog_sec = (next_sunrise - sunset).total_seconds() / 8.0

    day_order = CHOGHADIYA_ORDER[vara_idx]
    for c_idx, name in enumerate(day_order):
        c_start = sunrise + timedelta(seconds=c_idx * day_chog_sec)
        c_end = sunrise + timedelta(seconds=(c_idx + 1) * day_chog_sec)
        q_en, q_hi, is_good = CHOGHADIYA_QUALITIES[name]
        choghadiyas.append(ChoghadiyaPeriod(
            name=name,
            name_hi=q_hi,
            quality=q_en,
            is_auspicious=is_good,
            is_day=True,
            start_utc=c_start.isoformat(),
            end_utc=c_end.isoformat(),
            start_local=c_start.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
            end_local=c_end.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        ))

    night_order = CHOGHADIYA_NIGHT_ORDER[vara_idx]
    for c_idx, name in enumerate(night_order):
        c_start = sunset + timedelta(seconds=c_idx * night_chog_sec)
        c_end = sunset + timedelta(seconds=(c_idx + 1) * night_chog_sec)
        q_en, q_hi, is_good = CHOGHADIYA_QUALITIES[name]
        choghadiyas.append(ChoghadiyaPeriod(
            name=name,
            name_hi=q_hi,
            quality=q_en,
            is_auspicious=is_good,
            is_day=False,
            start_utc=c_start.isoformat(),
            end_utc=c_end.isoformat(),
            start_local=c_start.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
            end_local=c_end.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        ))

    current_chog = choghadiyas[0]
    for cp in choghadiyas:
        s_dt = datetime.fromisoformat(cp.start_utc)
        e_dt = datetime.fromisoformat(cp.end_utc)
        if s_dt <= dt_utc < e_dt:
            current_chog = cp
            break

    # 10. Rahu Kala, Yamaganda, Gulika Kala
    def make_day_part(part_num: int, name_en: str, name_hi: str, is_ausp: bool) -> MuhurtaInterval:
        s = sunrise + timedelta(seconds=(part_num - 1) * day_chog_sec)
        e = sunrise + timedelta(seconds=part_num * day_chog_sec)
        return MuhurtaInterval(
            name=name_en,
            name_hi=name_hi,
            start_utc=s.isoformat(),
            end_utc=e.isoformat(),
            start_local=s.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
            end_local=e.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
            is_auspicious=is_ausp,
        )

    rahu_kala = make_day_part(RAHU_KALA_PERIODS[vara_idx], "Rahu Kala", "राहु काल", False)
    yamaganda = make_day_part(YAMAGANDA_PERIODS[vara_idx], "Yamaganda", "यमगण्ड", False)
    gulika_kala = make_day_part(GULIKA_PERIODS[vara_idx], "Gulika Kala", "गुलिक काल", False)

    # 11. Abhijit Muhurta (8th of 15 Muhurtas = solar noon center)
    muhurta_dur = (sunset - sunrise).total_seconds() / 15.0
    abhijit_start = sunrise + timedelta(seconds=7 * muhurta_dur)
    abhijit_end = sunrise + timedelta(seconds=8 * muhurta_dur)
    abhijit_muhurta = MuhurtaInterval(
        name="Abhijit Muhurta",
        name_hi="अभिजित मुहूर्त",
        start_utc=abhijit_start.isoformat(),
        end_utc=abhijit_end.isoformat(),
        start_local=abhijit_start.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        end_local=abhijit_end.astimezone(tz).strftime("%Y-%m-%d %H:%M:%S"),
        is_auspicious=True,
    )

    # 12. Tarabala & Chandrabala
    tarabala: Optional[TarabalaInfo] = None
    if natal_moon_nakshatra is not None:
        dist = (nak_idx - natal_moon_nakshatra + 27) % 27 + 1
        t_idx = (dist - 1) % 9
        t_en, t_hi, sig, fav = TARA_NAMES[t_idx]
        tarabala = TarabalaInfo(
            tara_number=t_idx + 1,
            tara_name_en=t_en,
            tara_name_hi=t_hi,
            signification=sig,
            is_favorable=fav,
        )

    chandrabala: Optional[ChandrabalaInfo] = None
    if natal_moon_rashi is not None:
        transit_moon_rashi = int(moon_lon // 30.0) + 1
        h_from_m = (transit_moon_rashi - natal_moon_rashi + 12) % 12 + 1
        is_fav = h_from_m in [1, 3, 6, 7, 10, 11]
        desc = "Favorable Chandrabala" if is_fav else ("Chandrashtama (8th from Moon - Caution)" if h_from_m == 8 else "Challenging Chandrabala")
        chandrabala = ChandrabalaInfo(
            house_from_moon=h_from_m,
            transit_moon_rashi=transit_moon_rashi,
            is_favorable=is_fav,
            description=desc,
        )

    return ComprehensivePanchangaState(
        target_dt_utc=dt_utc.isoformat(),
        target_dt_local=dt_local.strftime("%Y-%m-%d %H:%M:%S"),
        latitude=lat,
        longitude=lon,
        timezone=tz_str,
        solar_times=solar_times,
        lunar_times=lunar_times,
        vara=vara_limb,
        tithi=tithi_limb,
        nakshatra=nak_limb,
        yoga=yoga_limb,
        karana=karana_limb,
        masa=masa_info,
        samvatsara=samvatsara_info,
        ritu=r_en,
        ritu_hi=r_hi,
        ayana=ayana_en,
        ayana_hi=ayana_hi,
        sankranti=sankranti_info,
        current_hora=current_hora,
        horas=horas,
        current_choghadiya=current_chog,
        choghadiyas=choghadiyas,
        rahu_kala=rahu_kala,
        yamaganda=yamaganda,
        gulika_kala=gulika_kala,
        abhijit_muhurta=abhijit_muhurta,
        tarabala=tarabala,
        chandrabala=chandrabala,
    )
