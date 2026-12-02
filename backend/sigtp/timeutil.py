"""GTFS service-time semantics (C26 → C09), without naive datetimes or modulo-24 arithmetic.

GTFS Schedule defines stop times relative to "noon minus 12h" of the service date in the agency
timezone. On days without a DST change that equals local midnight; on DST transition days it does not,
and the spec reference is followed literally. Times may exceed 24:00:00 (e.g. 25:10:00 belongs to the
previous service date and happens on the next civil day).
"""
from __future__ import annotations

import re
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

_TIME = re.compile(r"^([0-9]{1,3}):([0-5][0-9]):([0-5][0-9])$")


class TimeSemanticsError(ValueError):
    pass


def parse_gtfs_time(value: str | None) -> int | None:
    """'25:10:00' → 90600 seconds since the service-day reference; empty → None (not provided)."""
    if value is None or not str(value).strip():
        return None
    match = _TIME.match(str(value).strip())
    if not match:
        raise TimeSemanticsError(f"Invalid GTFS time {value!r}")
    hours, minutes, seconds = (int(part) for part in match.groups())
    return hours * 3600 + minutes * 60 + seconds


def format_service_seconds(seconds: int | None) -> str | None:
    if seconds is None:
        return None
    return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def zone(name: str | None) -> ZoneInfo:
    if not name or not str(name).strip():
        raise TimeSemanticsError("Timezone not declared")
    try:
        return ZoneInfo(str(name).strip())
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise TimeSemanticsError(f"Unknown IANA timezone {name!r}") from exc


def parse_service_date(value: str) -> date:
    try:
        day = date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise TimeSemanticsError("Use a valid service date in YYYY-MM-DD format") from exc
    if day.isoformat() != value:
        raise TimeSemanticsError("Use a valid service date in YYYY-MM-DD format")
    return day


def service_reference_utc(service_date: date, tz_name: str) -> datetime:
    """Instant of 'noon minus 12h' of the service date in the given timezone, as aware UTC."""
    noon = datetime.combine(service_date, time(12, 0), tzinfo=zone(tz_name))
    return noon.astimezone(timezone.utc) - timedelta(hours=12)


def service_instant(service_date: date, seconds: int | None, tz_name: str) -> dict | None:
    """Absolute instant of a service-time offset: UTC, local wall clock with offset and civil date."""
    if seconds is None:
        return None
    utc = service_reference_utc(service_date, tz_name) + timedelta(seconds=seconds)
    local = utc.astimezone(zone(tz_name))
    return {"utc": iso_utc(utc), "local": local.isoformat(timespec="seconds"),
            "civil_date": local.date().isoformat(),
            "after_midnight_of_service_date": local.date() != service_date}


def iso_utc(moment: datetime) -> str:
    if moment.tzinfo is None:
        raise TimeSemanticsError("Naive datetime refused; provide an offset or 'Z'")
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize_instant(value: str | None) -> str | None:
    """Accept ISO 8601 with offset or Z and normalise to UTC 'YYYY-MM-DDTHH:MM:SSZ'. Naive is refused."""
    if value is None or not str(value).strip():
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        moment = datetime.fromisoformat(text)
    except ValueError as exc:
        raise TimeSemanticsError(f"Invalid ISO 8601 instant {value!r}") from exc
    return iso_utc(moment)
