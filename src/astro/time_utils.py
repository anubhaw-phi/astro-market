"""Timezone handling and Julian Day calculation utilities.

Handles modern IANA timezones and historical pre-1945/1955 Indian local time offsets.

Authoritative Historical Sources:
1. Madras Time (+05:21:00): John Goldingham, Madras Observatory (1802). Adopted 1870
   by Indian Railways & Telegraphs as railway standard time until 1905-12-31 23:59:59.
2. Indian Standard Time (+05:30:00): PWD Resolution No. 246-262 (Sep 1905), effective 1906-01-01.
   Based on 82.5° E meridian (Allahabad/Mirzapur).
3. Indian War Time (+06:30:00): Defence of India Rules Order No. 44-W/42 (Aug 1942).
   Effective 1942-09-01 00:00:00 to 1945-10-15 00:00:00 across British India.
   Repealed by Home Dept Notification No. 12/4/45-Public.
4. Calcutta Local Time (+05:53:20): Calcutta Observatory (88° 24' E). Observed by Calcutta
   Corporation until 1947-12-31 23:59:59. Unified with IST on 1948-01-01 (Gazette of India, Dec 1947).
5. Bombay Local Time (+04:51:16): Colaba Observatory (72° 49' 42" E). BMC retained Bombay Time
   until midnight 1955-10-27 23:59:59 (The Times of India, 28 Oct 1955).
"""

from datetime import datetime, timezone, timedelta
from typing import Tuple, Optional, Union
import math
from zoneinfo import ZoneInfo
import swisseph as swe

# Historical Offsets for Indian Subcontinent with cited dates
HISTORICAL_OFFSETS = {
    "bombay": timedelta(hours=4, minutes=51, seconds=16),
    "madras": timedelta(hours=5, minutes=21, seconds=0),
    "calcutta": timedelta(hours=5, minutes=53, seconds=20),
    "war_time": timedelta(hours=6, minutes=30, seconds=0),  # 1942-09-01 to 1945-10-15
    "ist": timedelta(hours=5, minutes=30, seconds=0),        # Standard IST since 1906-01-01
}


def format_offset_iso(td: timedelta) -> str:
    """Formats a timedelta offset as ±HH:MM:SS string."""
    total_seconds = int(round(td.total_seconds()))
    sign = "+" if total_seconds >= 0 else "-"
    total_seconds = abs(total_seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    return f"{sign}{hours:02d}:{minutes:02d}:{seconds:02d}"


def format_offset_display(td_or_val: Union[timedelta, str]) -> str:
    """Formats an offset for presentation (UI, PDF, MD, CSV): ±HH:MM if seconds are 0, else ±HH:MM:SS."""
    if isinstance(td_or_val, timedelta):
        total_seconds = int(round(td_or_val.total_seconds()))
        sign = "+" if total_seconds >= 0 else "-"
        total_seconds = abs(total_seconds)
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
    elif isinstance(td_or_val, str):
        val = td_or_val.strip()
        parts = val.split(":")
        sign = "-" if parts[0].startswith("-") else "+"
        hours = abs(int(parts[0]))
        minutes = int(parts[1]) if len(parts) > 1 else 0
        seconds = int(parts[2]) if len(parts) > 2 else 0
    else:
        return "+00:00"

    if seconds == 0:
        return f"{sign}{hours:02d}:{minutes:02d}"
    return f"{sign}{hours:02d}:{minutes:02d}:{seconds:02d}"


def format_utc_offset_hhmm(dt: datetime, fmt: Optional[str] = None) -> str:
    """Portably format a datetime's UTC offset as ±HH:MM (or `strftime(fmt) ±HH:MM` when `fmt` is set)."""
    offset = dt.utcoffset() or timedelta(0)
    total_minutes = int(round(offset.total_seconds() / 60))
    sign = "+" if total_minutes >= 0 else "-"
    total_minutes = abs(total_minutes)
    hours, minutes = divmod(total_minutes, 60)
    offset_str = f"{sign}{hours:02d}:{minutes:02d}"
    if fmt:
        return f"{dt.strftime(fmt)} {offset_str}"
    return offset_str


def resolve_timezone_and_utc(
    dt_naive: datetime,
    tz_name: str,
    place_name: Optional[str] = None,
    pre_1906_setting: str = "local_mean_time",
    lon: Optional[float] = None,
) -> Tuple[datetime, str, str]:
    """Resolves timezone offset, source, and aware UTC datetime.

    Args:
        dt_naive: Naive local datetime.
        tz_name: IANA timezone identifier, historical alias, or numeric offset.
        place_name: Optional place name for historical city-specific resolution.
        pre_1906_setting: 'local_mean_time' (lon * 4 min/deg default) or 'railway_time' (+05:21:00).
        lon: Optional birthplace longitude in decimal degrees (used for local_mean_time).

    Returns:
        Tuple of (dt_utc, utc_offset_used, offset_source)
        where offset_source is one of:
          - 'historical_table'
          - 'iana'
          - 'manual'
    """
    key = tz_name.strip().lower().replace(" ", "_")
    p_lower = (place_name or "").lower()

    # 1. Check manual numeric offset string (e.g. "+05:30", "-04:00")
    if (tz_name.startswith("+") or tz_name.startswith("-")) and ":" in tz_name:
        parts = tz_name.split(":")
        sign = 1 if parts[0].startswith("+") else -1
        hrs = abs(int(parts[0]))
        mins = int(parts[1])
        secs = int(parts[2]) if len(parts) > 2 else 0
        offset = timedelta(seconds=sign * (hrs * 3600 + mins * 60 + secs))
        utc_dt = (dt_naive - offset).replace(tzinfo=timezone.utc)
        return utc_dt, format_offset_iso(offset), "manual"

    # 2. Check explicitly tagged or detected historical Indian locations
    is_indian = (
        key in ("ist", "asia/kolkata", "asia/calcutta", "asia/bombay", "asia/madras", "war_time")
        or "india" in p_lower
        or "bharat" in p_lower
    )

    # 2a. Bombay / Mumbai Historical Time (until 1955-10-27 midnight)
    if "bombay" in key or "bombay" in p_lower or "mumbai" in p_lower:
        if dt_naive < datetime(1955, 10, 28):
            # War Time interval (1942-09-01 to 1945-10-15) applied nationally across British India
            if datetime(1942, 9, 1) <= dt_naive < datetime(1945, 10, 15):
                offset = HISTORICAL_OFFSETS["war_time"]
            else:
                offset = HISTORICAL_OFFSETS["bombay"]
            utc_dt = (dt_naive - offset).replace(tzinfo=timezone.utc)
            return utc_dt, format_offset_iso(offset), "historical_table"

    # 2b. Calcutta / Kolkata Historical Time (until 1947-12-31 midnight)
    if "calcutta" in key or "calcutta" in p_lower or "kolkata" in p_lower:
        if dt_naive < datetime(1948, 1, 1):
            if datetime(1942, 9, 1) <= dt_naive < datetime(1945, 10, 15):
                offset = HISTORICAL_OFFSETS["war_time"]
            else:
                offset = HISTORICAL_OFFSETS["calcutta"]
            utc_dt = (dt_naive - offset).replace(tzinfo=timezone.utc)
            return utc_dt, format_offset_iso(offset), "historical_table"

    # 2c. Indian War Time (1942-09-01 to 1945-10-15)
    if is_indian:
        if datetime(1942, 9, 1) <= dt_naive < datetime(1945, 10, 15):
            offset = HISTORICAL_OFFSETS["war_time"]
            utc_dt = (dt_naive - offset).replace(tzinfo=timezone.utc)
            return utc_dt, format_offset_iso(offset), "historical_table"

        # 2d. Pre-1906 India (Madras Railway Time vs Local Mean Time)
        if dt_naive < datetime(1906, 1, 1):
            if pre_1906_setting == "local_mean_time" and lon is not None:
                offset_sec = int(round(lon * 240.0))
                offset = timedelta(seconds=offset_sec)
            else:
                offset = HISTORICAL_OFFSETS["madras"]
            utc_dt = (dt_naive - offset).replace(tzinfo=timezone.utc)
            return utc_dt, format_offset_iso(offset), "historical_table"

        # 2e. 1906 to 1970 IST historical era
        if dt_naive < datetime(1970, 1, 1):
            offset = HISTORICAL_OFFSETS["ist"]
            utc_dt = (dt_naive - offset).replace(tzinfo=timezone.utc)
            return utc_dt, format_offset_iso(offset), "historical_table"

    # 3. Modern IANA timezone lookup via ZoneInfo
    try:
        zi = ZoneInfo(tz_name)
        aware = dt_naive.replace(tzinfo=zi)
        offset = aware.utcoffset()
        if offset is not None:
            utc_dt = (dt_naive - offset).replace(tzinfo=timezone.utc)
            return utc_dt, format_offset_iso(offset), "iana"
    except Exception:
        pass

    # 4. UTC / GMT direct alias
    if key in ("utc", "gmt", "z"):
        offset = timedelta(0)
        return dt_naive.replace(tzinfo=timezone.utc), "+00:00:00", "iana"

    # Fallback to IST if indicated
    if is_indian:
        offset = HISTORICAL_OFFSETS["ist"]
        utc_dt = (dt_naive - offset).replace(tzinfo=timezone.utc)
        return utc_dt, format_offset_iso(offset), "historical_table"

    # Final fallback: UTC manual
    offset = timedelta(0)
    return dt_naive.replace(tzinfo=timezone.utc), "+00:00:00", "manual"


def get_tz_offset(dt_naive: datetime, tz_name: str, place_name: Optional[str] = None) -> timedelta:
    """Resolves timezone offset for a naive datetime and timezone identifier."""
    _, offset_str, _ = resolve_timezone_and_utc(dt_naive, tz_name, place_name)
    parts = offset_str.split(":")
    sign = 1 if parts[0].startswith("+") else -1
    hrs = abs(int(parts[0]))
    mins = int(parts[1])
    secs = int(parts[2]) if len(parts) > 2 else 0
    return timedelta(seconds=sign * (hrs * 3600 + mins * 60 + secs))


def to_utc(dt: datetime, tz_name: str = "UTC", place_name: Optional[str] = None) -> datetime:
    """Converts any datetime to an aware UTC datetime object."""
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc)
    utc_dt, _, _ = resolve_timezone_and_utc(dt, tz_name, place_name)
    return utc_dt


def datetime_to_jd(dt_utc: datetime) -> float:
    """Converts a UTC datetime to Julian Day Number using Swiss Ephemeris."""
    if dt_utc.tzinfo is None:
        dt_utc = dt_utc.replace(tzinfo=timezone.utc)
    else:
        dt_utc = dt_utc.astimezone(timezone.utc)

    year = dt_utc.year
    month = dt_utc.month
    day = dt_utc.day
    hour_float = dt_utc.hour + dt_utc.minute / 60.0 + (dt_utc.second + dt_utc.microsecond / 1e6) / 3600.0

    jd_ut = swe.julday(year, month, day, hour_float, swe.GREG_CAL)
    return jd_ut


def jd_to_datetime_utc(jd_ut: float) -> datetime:
    """Converts a Julian Day Number (UT) to an aware UTC datetime object."""
    res = swe.revjul(jd_ut, swe.GREG_CAL)
    year, month, day, hour_float = res

    hours = int(hour_float)
    mins_float = (hour_float - hours) * 60.0
    minutes = int(mins_float)
    secs_float = (mins_float - minutes) * 60.0
    seconds = int(secs_float)
    microsecs = int(round((secs_float - seconds) * 1e6))
    if microsecs >= 1_000_000:
        microsecs -= 1_000_000
        seconds += 1
    if seconds >= 60:
        seconds -= 60
        minutes += 1
    if minutes >= 60:
        minutes -= 60
        hours += 1

    return datetime(year, month, day, hours, minutes, seconds, microsecs, tzinfo=timezone.utc)


def format_dms(degrees: float) -> str:
    """Formats a decimal degree float as a standard DMS string (DD° MM' SS\")."""
    deg = degrees % 30.0
    d = int(math.floor(deg))
    m_full = (deg - d) * 60.0
    m = int(math.floor(m_full))
    s_full = (m_full - m) * 60.0
    s = int(round(s_full))
    if s >= 60:
        s -= 60
        m += 1
    if m >= 60:
        m -= 60
        d += 1
    return f"{d:02d}° {m:02d}' {s:02d}\""


def check_local_time_ambiguity(
    dt_naive: datetime,
    tz_name: str,
    place_name: Optional[str] = None,
) -> dict:
    """Checks whether a local datetime is ambiguous (fall-back fold) or non-existent (spring-forward gap).

    Covers:
    - 1906-01-01 IST switch (+05:21 to +05:30 gap of 9 minutes)
    - 1942-09-01 Indian War Time (+05:30 to +06:30 gap of 60 minutes)
    - 1945-10-15 War Time end (+06:30 to +05:30 fold of 60 minutes)
    - Modern IANA timezone gaps/folds via ZoneInfo
    """
    p_lower = (place_name or "").lower()
    key = tz_name.strip().lower().replace(" ", "_")
    is_indian = (
        key in ("ist", "asia/kolkata", "asia/calcutta", "asia/bombay", "asia/madras", "war_time")
        or "india" in p_lower
        or "bharat" in p_lower
    )

    if is_indian:
        # 1. 1945-10-15 War Time rollback: 00:00 to 01:00 occurred twice (in +06:30 and +05:30)
        if datetime(1945, 10, 15, 0, 0, 0) <= dt_naive < datetime(1945, 10, 15, 1, 0, 0):
            return {
                "is_ambiguous": True,
                "is_non_existent": False,
                "warning": "Ambiguous local time: 1945-10-15 00:00 to 01:00 occurred twice during War Time rollback. Select whether War Time (+06:30) or standard IST (+05:30) applies.",
                "possible_offsets": ["+06:30:00", "+05:30:00"],
                "applied_offset": "+05:30:00",
            }
        # 2. 1942-09-01 War Time advancement: 00:00 to 01:00 skipped (+05:30 to +06:30)
        if datetime(1942, 9, 1, 0, 0, 0) <= dt_naive < datetime(1942, 9, 1, 1, 0, 0):
            return {
                "is_ambiguous": False,
                "is_non_existent": True,
                "warning": "Non-existent local time: clocks jumped forward 60 minutes at midnight on 1942-09-01 for War Time. Specify intended moment.",
                "possible_offsets": ["+05:30:00", "+06:30:00"],
                "applied_offset": "+06:30:00",
            }
        # 3. 1906-01-01 IST adoption: 9-minute gap (+05:21 to +05:30)
        if datetime(1906, 1, 1, 0, 0, 0) <= dt_naive < datetime(1906, 1, 1, 0, 9, 0):
            return {
                "is_ambiguous": False,
                "is_non_existent": True,
                "warning": "Non-existent local time: clocks advanced 9 minutes at midnight on 1906-01-01 from Madras Time (+05:21) to IST (+05:30).",
                "possible_offsets": ["+05:21:00", "+05:30:00"],
                "applied_offset": "+05:30:00",
            }
        # 4. Pre-1906 warning at creation
        if dt_naive < datetime(1906, 1, 1):
            return {
                "is_ambiguous": True,
                "is_non_existent": False,
                "warning": "Confirm the time standard of your source.",
                "possible_offsets": ["local_mean_time", "+05:21:00"],
                "applied_offset": None,
            }

    # Standard ZoneInfo check for other IANA timezones
    try:
        zi = ZoneInfo(tz_name)
        dt_0 = dt_naive.replace(tzinfo=zi, fold=0)
        dt_1 = dt_naive.replace(tzinfo=zi, fold=1)
        off_0 = dt_0.utcoffset()
        off_1 = dt_1.utcoffset()
        if off_0 != off_1:
            return {
                "is_ambiguous": True,
                "is_non_existent": False,
                "warning": f"Ambiguous local time in {tz_name}: clocks turned back, creating overlapping hours.",
                "possible_offsets": [format_offset_iso(off_0), format_offset_iso(off_1)],
                "applied_offset": format_offset_iso(off_0),
            }
    except Exception:
        pass

    return {
        "is_ambiguous": False,
        "is_non_existent": False,
        "warning": None,
        "possible_offsets": [],
        "applied_offset": None,
    }


def get_pre_1906_rule_description(
    pre_1906_setting: str,
    utc_offset_str: str,
    time_source: Optional[str] = None,
) -> str:
    """Returns presentation rule string for pre-1906 Indian charts."""
    if pre_1906_setting == "railway_time":
        rule = "Madras Railway Time (+05:21:00)"
    else:
        rule = f"LMT from longitude ({utc_offset_str})"
    if time_source:
        rule += f" [Source: {time_source}]"
    return rule


