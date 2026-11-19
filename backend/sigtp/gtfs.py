"""Bounded, transactional importer for fixed-schedule bus GTFS ZIPs."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sqlite3
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path, PureWindowsPath

from .db import connection, init_db
from .schedule import WEEKDAY

REQUIRED = {"routes", "stops", "trips", "stop_times"}
FIELDS = {
    "routes": {"route_id", "route_type"},
    "stops": {"stop_id", "stop_name", "stop_lat", "stop_lon"},
    "trips": {"route_id", "trip_id", "service_id"},
    "stop_times": {"trip_id", "stop_id", "stop_sequence"},
    "calendar": {"service_id", *WEEKDAY, "start_date", "end_date"},
    "calendar_dates": {"service_id", "date", "exception_type"},
    "frequencies": {"trip_id"},
}
LICENSE_STATUSES = {"not_assessed", "confirmed_redistributable", "internal_only"}


class GTFSImportError(ValueError):
    pass


def _read_archive(stream, max_rows, max_file_mb):
    with zipfile.ZipFile(stream) as archive:
        members = {}
        for member in archive.infolist():
            path = PureWindowsPath(member.filename)
            if path.anchor or ".." in path.parts:
                raise GTFSImportError("Unsafe ZIP path")
            if member.flag_bits & 1:
                raise GTFSImportError("Encrypted ZIP not supported")
            if member.is_dir() or len(path.parts) != 1:
                continue
            filename = member.filename.lower()
            if filename in members:
                raise GTFSImportError(f"Duplicate ZIP member: {filename}")
            members[filename] = member

        data = {}
        remaining = max_rows
        for table, fields in FIELDS.items():
            rows = data[table] = []
            member = members.pop(f"{table}.txt", None)
            if member is None:
                continue
            if member.file_size > max_file_mb * 1024 * 1024:
                raise GTFSImportError(f"{member.filename} exceeds maximum uncompressed bytes")
            with archive.open(member) as entry:
                reader = csv.DictReader(io.TextIOWrapper(entry, encoding="utf-8-sig", newline=""), strict=True)
                header = reader.fieldnames or []
                if fields - set(header) or len(set(header)) != len(header) or "" in header:
                    raise GTFSImportError(f"Invalid header in {member.filename}; missing: {', '.join(sorted(fields - set(header)))}")
                for row in reader:
                    remaining -= 1
                    if remaining < 0:
                        raise GTFSImportError("Too many rows for prototype importer")
                    if None in row or None in row.values():
                        raise GTFSImportError(f"Incorrect field count in {member.filename}, line {reader.line_num}")
                    rows.append(row)
    return data, sorted(members)


def _index(records, field):
    result = {}
    for record in records:
        key = record[field]
        if not key.strip() or key in result:
            raise GTFSImportError(f"Empty or duplicate {field}: {key!r}")
        result[key] = record
    return result


def _time(value):
    if not value:
        return None
    if not re.fullmatch(r"[0-9]{1,2}:[0-5][0-9]:[0-5][0-9]", value):
        raise GTFSImportError(f"Invalid GTFS time {value!r}")
    return value.zfill(8)


def _date(value):
    if re.fullmatch(r"[0-9]{8}", value):
        try:
            return date(int(value[:4]), int(value[4:6]), int(value[6:]))
        except ValueError:
            pass
    raise GTFSImportError(f"Invalid GTFS date {value!r}; use YYYYMMDD")


def _enum(value, allowed, field, optional=False):
    if optional and not value:
        return None
    if value not in allowed:
        raise GTFSImportError(f"Invalid {field}: {value!r}")
    return int(value)


def _prepare(data):
    if any(not data[table] for table in REQUIRED):
        raise GTFSImportError("Missing required routes/stops/trips/stop_times records")
    if not (data["calendar"] or data["calendar_dates"]):
        raise GTFSImportError("Provide calendar.txt or calendar_dates.txt")

    route_index = _index(data["routes"], "route_id")
    routes = {}
    for route_id, row in route_index.items():
        mode = int(row["route_type"])
        if mode == 3 or 700 <= mode <= 799:
            routes[route_id] = (route_id, row.get("route_short_name") or route_id, row.get("route_long_name"), mode)
    trips = _index(data["trips"], "trip_id")
    if any(row["route_id"] not in route_index for row in trips.values()):
        raise GTFSImportError("A trip references an unknown route_id")
    bus_trips = {key: row for key, row in trips.items() if row["route_id"] in routes}
    for row in data["frequencies"]:
        if row["trip_id"] not in trips:
            raise GTFSImportError("Unknown trip_id in frequencies.txt")
        if row["trip_id"] in bus_trips:
            raise GTFSImportError("Bus frequencies.txt is unsupported; template times are not scheduled departures")

    times = []
    served_trips = set()
    served_stops = set()
    for row in data["stop_times"]:
        trip_id, stop_id = row["trip_id"], row["stop_id"]
        if trip_id not in trips:
            raise GTFSImportError(f"Unknown trip_id in stop_times: {trip_id}")
        if trip_id not in bus_trips:
            continue
        if not stop_id.strip():
            raise GTFSImportError("Missing stop_id in bus stop_times; GTFS Flex locations are unsupported")
        if not re.fullmatch(r"[0-9]+", row["stop_sequence"]):
            raise GTFSImportError(f"Invalid stop_sequence on trip {trip_id}")
        arrival, departure = (_time(row.get(field, "")) for field in ("arrival_time", "departure_time"))
        if arrival and departure and departure < arrival:
            raise GTFSImportError(f"Departure precedes arrival on trip {trip_id}")
        times.append((trip_id, int(row["stop_sequence"]), stop_id, arrival, departure))
        served_stops.add(stop_id)
        served_trips.add(trip_id)
    if not times or served_trips != bus_trips.keys():
        raise GTFSImportError("No valid bus schedule or bus trips without stop times")

    stop_index = _index(data["stops"], "stop_id")
    if served_stops - stop_index.keys():
        raise GTFSImportError("Bus stop_times reference unknown stops")
    stops = []
    for stop_id in sorted(served_stops):
        row = stop_index[stop_id]
        lat, lon = float(row["stop_lat"]), float(row["stop_lon"])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise GTFSImportError(f"Invalid coordinates for stop {stop_id}")
        wheelchair = _enum(row.get("wheelchair_boarding", ""), {"0", "1", "2"}, "wheelchair_boarding", optional=True)
        stops.append((stop_id, row["stop_name"], lat, lon, wheelchair))

    calendar, exceptions = [], []
    services = set()
    for row in data["calendar"]:
        service = row["service_id"]
        start, end = row["start_date"], row["end_date"]
        if not service.strip() or _date(start) > _date(end):
            raise GTFSImportError(f"Invalid calendar service or date interval: {service!r}")
        week = [_enum(row[day], {"0", "1"}, day) for day in WEEKDAY]
        calendar.append((service, *week, start, end))
        services.add(service)
    for row in data["calendar_dates"]:
        service = row["service_id"]
        if not service.strip():
            raise GTFSImportError("Missing calendar_dates.service_id")
        _date(row["date"])
        kind = _enum(row["exception_type"], {"1", "2"}, "exception_type")
        exceptions.append((service, row["date"], kind))
        if kind == 1:
            services.add(service)

    trip_rows = []
    for trip_id, row in bus_trips.items():
        if row["service_id"] not in services:
            raise GTFSImportError(f"Trip {trip_id} references a service without a calendar or addition")
        direction = _enum(row.get("direction_id", ""), {"0", "1"}, "direction_id", optional=True)
        trip_rows.append((trip_id, row["route_id"], row["service_id"], row.get("trip_headsign"), direction))
    return {"routes": list(routes.values()), "stops": stops, "trips": trip_rows,
            "stop_times": times, "calendar": calendar, "calendar_dates": exceptions}


def import_archive(path: str | Path, source_name: str, license_status: str = "not_assessed",
                   max_rows: int = 300000, max_file_mb: int = 70, db_path=None, *,
                   synthetic: bool = False) -> dict:
    source_name = source_name.strip()
    if not source_name or license_status not in LICENSE_STATUSES:
        raise GTFSImportError("Provide a source name and a valid license status")
    path = Path(path)
    if not path.is_file():
        raise GTFSImportError("GTFS ZIP not found")
    try:
        with path.open("rb") as stream:
            if path.stat().st_size > 150_000_000:
                raise GTFSImportError("Archive exceeds 150 MB prototype limit")
            digest = hashlib.sha256()
            while chunk := stream.read(1024 * 1024):
                digest.update(chunk)
            stream.seek(0)
            data, ignored = _read_archive(stream, max_rows, max_file_mb)
        tables = _prepare(data)
    except GTFSImportError:
        raise
    except (ValueError, OSError, OverflowError, csv.Error, zipfile.BadZipFile, NotImplementedError) as exc:
        raise GTFSImportError(f"Unable to read GTFS ZIP: {exc}") from exc

    sha256 = digest.hexdigest()
    feed_id = "GTFS_" + sha256[:16]
    source_type = "synthetic" if synthetic else "gtfs_external"
    note = f"Imported local GTFS ZIP SHA256={sha256}"
    now = datetime.now(timezone.utc).isoformat()
    try:
        init_db(db_path)
        with connection(db_path) as con:
            con.execute("BEGIN IMMEDIATE")
            existing = con.execute("SELECT source_type, note FROM feeds WHERE feed_id=?", (feed_id,)).fetchone()
            if existing:
                if existing["note"] != note:
                    raise GTFSImportError("Feed ID collision with a different archive")
                if existing["source_type"] != source_type:
                    raise GTFSImportError("Archive already imported with a different source classification")
                return {"feed_id": feed_id, "already_imported": True, "sha256": sha256}
            con.execute("INSERT INTO feeds VALUES(?,?,?,?,?,?,?)",
                        (feed_id, source_type, source_name, None, now, license_status, note))
            con.execute("INSERT INTO gtfs_imports VALUES(?,?,?)", (feed_id, sha256, json.dumps(ignored)))
            for table, records in tables.items():
                if records:
                    marks = ",".join("?" for _ in range(len(records[0]) + 1))
                    con.executemany(f"INSERT INTO {table} VALUES({marks})", ((feed_id, *record) for record in records))
            con.execute("INSERT INTO audit_log(event,target,happened_at,actor,detail) VALUES(?,?,?,?,?)",
                        ("gtfs_import", feed_id, now, "local_import_cli", source_name))
    except (sqlite3.Error, OverflowError) as exc:
        raise GTFSImportError(f"GTFS database error: {exc}") from exc
    return {"feed_id": feed_id, "already_imported": False, "sha256": sha256,
            **{table: len(tables[table]) for table in REQUIRED}}
