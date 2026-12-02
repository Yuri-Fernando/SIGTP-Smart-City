"""Bounded, transactional importer for fixed-schedule bus GTFS (ZIP or directory).

v0.2 additions: agency.txt (agency_timezone), feed_info.txt, shapes.txt, pickup/drop-off rules,
timepoint, producer shape_dist_traveled, location_type/parent_station validation, monotonic stop times,
total uncompressed limit, C19 source registration and derivation of the C05/C07/C25/C26 domain in the
same transaction (any failure rolls back the whole snapshot).
"""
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
from .itinerary import build_domain
from .schedule import WEEKDAY
from .timeutil import TimeSemanticsError, parse_gtfs_time, zone

REQUIRED = {"routes", "stops", "trips", "stop_times"}
FIELDS = {
    "agency": {"agency_name", "agency_timezone"},
    "feed_info": {"feed_publisher_name", "feed_publisher_url", "feed_lang"},
    "routes": {"route_id", "route_type"},
    "stops": {"stop_id", "stop_name"},
    "trips": {"route_id", "trip_id", "service_id"},
    "stop_times": {"trip_id", "stop_id", "stop_sequence"},
    "calendar": {"service_id", *WEEKDAY, "start_date", "end_date"},
    "calendar_dates": {"service_id", "date", "exception_type"},
    "frequencies": {"trip_id"},
    "shapes": {"shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"},
}
LICENSE_STATUSES = {"not_assessed", "confirmed_redistributable", "internal_only"}
MAX_TOTAL_UNCOMPRESSED_MB = 600
MAX_COMPRESSION_RATIO = 200


class GTFSImportError(ValueError):
    pass


def _read_rows(name, text_stream, fields, budget):
    reader = csv.DictReader(text_stream, strict=True)
    header = reader.fieldnames or []
    if fields - set(header) or len(set(header)) != len(header) or "" in header:
        raise GTFSImportError(f"Invalid header in {name}; missing: {', '.join(sorted(fields - set(header)))}")
    rows = []
    for row in reader:
        budget[0] -= 1
        if budget[0] < 0:
            raise GTFSImportError("Too many rows for prototype importer")
        if None in row or None in row.values():
            raise GTFSImportError(f"Incorrect field count in {name}, line {reader.line_num}")
        rows.append(row)
    return rows


def _read_archive(stream, max_rows, max_file_mb):
    with zipfile.ZipFile(stream) as archive:
        members, total = {}, 0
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
            total += member.file_size
            if member.compress_size and member.file_size / member.compress_size > MAX_COMPRESSION_RATIO \
                    and member.file_size > 1024 * 1024:
                raise GTFSImportError(f"{member.filename} has a suspicious compression ratio")
            members[filename] = member
        if total > MAX_TOTAL_UNCOMPRESSED_MB * 1024 * 1024:
            raise GTFSImportError("Archive exceeds total uncompressed limit")

        data, budget = {}, [max_rows]
        for table, fields in FIELDS.items():
            data[table] = []
            member = members.pop(f"{table}.txt", None)
            if member is None:
                continue
            if member.file_size > max_file_mb * 1024 * 1024:
                raise GTFSImportError(f"{member.filename} exceeds maximum uncompressed bytes")
            with archive.open(member) as entry:
                text = io.TextIOWrapper(entry, encoding="utf-8-sig", newline="")
                data[table] = _read_rows(member.filename, text, fields, budget)
    return data, sorted(members)


def _read_directory(folder: Path, max_rows):
    data, budget = {}, [max_rows]
    for table, fields in FIELDS.items():
        path = folder / f"{table}.txt"
        data[table] = []
        if path.is_file():
            with path.open(encoding="utf-8-sig", newline="") as text:
                data[table] = _read_rows(path.name, text, fields, budget)
    ignored = sorted(p.name for p in folder.glob("*.txt") if p.stem not in FIELDS)
    return data, ignored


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


def _enum(value, allowed, field, optional=False, default=None):
    if not value:
        if default is not None:
            return default
        if optional:
            return None
    if value not in allowed:
        raise GTFSImportError(f"Invalid {field}: {value!r}")
    return int(value)


def _float(value, field, minimum=None):
    if value is None or not str(value).strip():
        return None
    try:
        number = float(value)
    except ValueError as exc:
        raise GTFSImportError(f"Invalid {field}: {value!r}") from exc
    if number != number or (minimum is not None and number < minimum):
        raise GTFSImportError(f"Invalid {field}: {value!r}")
    return number


def _coordinates(row, label):
    lat, lon = _float(row.get("stop_lat", ""), "stop_lat"), _float(row.get("stop_lon", ""), "stop_lon")
    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise GTFSImportError(f"Invalid coordinates for stop {label}")
    return lat, lon


def _prepare(data, declared_timezone=None):
    if any(not data[table] for table in REQUIRED):
        raise GTFSImportError("Missing required routes/stops/trips/stop_times records")
    if not (data["calendar"] or data["calendar_dates"]):
        raise GTFSImportError("Provide calendar.txt or calendar_dates.txt")

    agencies, zones = [], set()
    for row in data["agency"]:
        agency_id = row.get("agency_id") or "__single__"
        try:
            zone(row["agency_timezone"])
        except TimeSemanticsError as exc:
            raise GTFSImportError(f"Invalid agency_timezone: {row['agency_timezone']!r}") from exc
        zones.add(row["agency_timezone"])
        agencies.append((agency_id, row["agency_name"], row.get("agency_url"), row["agency_timezone"], row.get("agency_lang")))
    if len({a[0] for a in agencies}) != len(agencies):
        raise GTFSImportError("Duplicate agency_id")
    if len(zones) > 1:
        raise GTFSImportError("All agencies of a GTFS feed must share the same agency_timezone")
    if zones:
        feed_tz, tz_origin = zones.pop(), "agency_timezone"
        if declared_timezone and declared_timezone != feed_tz:
            raise GTFSImportError("Declared timezone differs from agency_timezone")
    elif declared_timezone:
        try:
            zone(declared_timezone)
        except TimeSemanticsError as exc:
            raise GTFSImportError(str(exc)) from exc
        feed_tz, tz_origin = declared_timezone, "declared_at_import"
    else:
        feed_tz, tz_origin = None, None
    agency_ids = {a[0] for a in agencies}

    route_index = _index(data["routes"], "route_id")
    routes = {}
    for route_id, row in route_index.items():
        mode = int(row["route_type"])
        if mode == 3 or 700 <= mode <= 799:
            agency_id = row.get("agency_id") or ("__single__" if len(agencies) == 1 else None)
            if agency_id and agencies and agency_id not in agency_ids:
                raise GTFSImportError(f"Route {route_id} references unknown agency_id")
            routes[route_id] = (route_id, row.get("route_short_name") or route_id, row.get("route_long_name"), mode, agency_id)
    trips = _index(data["trips"], "trip_id")
    if any(row["route_id"] not in route_index for row in trips.values()):
        raise GTFSImportError("A trip references an unknown route_id")
    bus_trips = {key: row for key, row in trips.items() if row["route_id"] in routes}
    for row in data["frequencies"]:
        if row["trip_id"] not in trips:
            raise GTFSImportError("Unknown trip_id in frequencies.txt")
        if row["trip_id"] in bus_trips:
            raise GTFSImportError("Bus frequencies.txt is unsupported; template times are not scheduled departures")

    times, served_trips, served_stops, by_trip = [], set(), set(), {}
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
        record = (trip_id, int(row["stop_sequence"]), stop_id, arrival, departure,
                  _enum(row.get("pickup_type", ""), {"0", "1", "2", "3"}, "pickup_type", default=0),
                  _enum(row.get("drop_off_type", ""), {"0", "1", "2", "3"}, "drop_off_type", default=0),
                  _float(row.get("shape_dist_traveled", ""), "shape_dist_traveled", minimum=0),
                  _enum(row.get("timepoint", ""), {"0", "1"}, "timepoint", optional=True))
        times.append(record)
        by_trip.setdefault(trip_id, []).append(record)
        served_stops.add(stop_id)
        served_trips.add(trip_id)
    if not times or served_trips != bus_trips.keys():
        raise GTFSImportError("No valid bus schedule or bus trips without stop times")
    for trip_id, records in by_trip.items():
        last = -1
        for record in sorted(records, key=lambda r: r[1]):
            for value in (record[3], record[4]):
                seconds = parse_gtfs_time(value)
                if seconds is not None:
                    if seconds < last:
                        raise GTFSImportError(f"Stop times decrease along trip {trip_id}")
                    last = seconds

    stop_index = _index(data["stops"], "stop_id")
    if served_stops - stop_index.keys():
        raise GTFSImportError("Bus stop_times reference unknown stops")
    stops, parents = [], set()
    for stop_id in sorted(served_stops):
        row = stop_index[stop_id]
        location_type = _enum(row.get("location_type", ""), {"0", "1", "2", "3", "4"}, "location_type", default=0)
        if location_type != 0:
            raise GTFSImportError(f"stop_times must reference boarding locations (location_type 0): {stop_id}")
        parent = row.get("parent_station") or None
        if parent:
            if parent not in stop_index or stop_index[parent].get("location_type") != "1":
                raise GTFSImportError(f"parent_station of {stop_id} must reference a station (location_type 1)")
            parents.add(parent)
        lat, lon = _coordinates(row, stop_id)
        wheelchair = _enum(row.get("wheelchair_boarding", ""), {"0", "1", "2"}, "wheelchair_boarding", optional=True)
        stops.append((stop_id, row["stop_name"], lat, lon, wheelchair, location_type, parent))
    for parent in sorted(parents):
        row = stop_index[parent]
        lat, lon = _coordinates(row, parent)
        stops.append((parent, row["stop_name"], lat, lon,
                      _enum(row.get("wheelchair_boarding", ""), {"0", "1", "2"}, "wheelchair_boarding", optional=True),
                      1, None))

    shapes, shape_ids = [], set()
    for row in data["shapes"]:
        if not row["shape_id"].strip() or not re.fullmatch(r"[0-9]+", row["shape_pt_sequence"]):
            raise GTFSImportError("Invalid shape_id or shape_pt_sequence")
        lat, lon = _float(row["shape_pt_lat"], "shape_pt_lat"), _float(row["shape_pt_lon"], "shape_pt_lon")
        if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise GTFSImportError(f"Invalid shape coordinates in {row['shape_id']}")
        shapes.append((row["shape_id"], int(row["shape_pt_sequence"]), lat, lon,
                       _float(row.get("shape_dist_traveled", ""), "shape_dist_traveled", minimum=0)))
        shape_ids.add(row["shape_id"])

    calendar, exceptions, services = [], [], set()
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
        shape_id = row.get("shape_id") or None
        if shape_id and shape_id not in shape_ids:
            raise GTFSImportError(f"Trip {trip_id} references unknown shape_id {shape_id!r}")
        direction = _enum(row.get("direction_id", ""), {"0", "1"}, "direction_id", optional=True)
        trip_rows.append((trip_id, row["route_id"], row["service_id"], row.get("trip_headsign"), direction, shape_id))

    info = None
    if data["feed_info"]:
        row = data["feed_info"][0]
        for field in ("feed_start_date", "feed_end_date"):
            if row.get(field):
                _date(row[field])
        info = (row["feed_publisher_name"], row["feed_publisher_url"], row["feed_lang"],
                row.get("feed_start_date"), row.get("feed_end_date"), row.get("feed_version"))
    return {"agencies": agencies, "feed_info": info, "routes": list(routes.values()), "stops": stops,
            "trips": trip_rows, "stop_times": times, "calendar": calendar, "calendar_dates": exceptions,
            "shapes": shapes, "timezone": feed_tz, "timezone_origin": tz_origin}


COLUMNS = {
    "agencies": "agency_id,agency_name,agency_url,agency_timezone,agency_lang",
    "routes": "route_id,route_short_name,route_long_name,route_type,agency_id",
    "stops": "stop_id,stop_name,lat,lon,wheelchair_boarding,location_type,parent_station",
    "trips": "trip_id,route_id,service_id,trip_headsign,direction_id,shape_id",
    "stop_times": "trip_id,stop_sequence,stop_id,arrival_time,departure_time,pickup_type,drop_off_type,shape_dist_traveled,timepoint",
    "calendar": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date",
    "calendar_dates": "service_id,date,exception_type",
    "shapes": "shape_id,shape_pt_sequence,lat,lon,shape_dist_traveled",
}


def persist_snapshot(con, feed_id, tables, *, source_type, source_name, license_status, note, now,
                     sha256=None, ignored=None, actor="local_import_cli") -> dict:
    """Insert one validated snapshot, register its C19 source and derive the domain (same transaction)."""
    con.execute("""INSERT INTO feeds (feed_id, source_type, source_name, source_url, imported_at, license_status, note,
                   timezone, timezone_origin) VALUES (?,?,?,?,?,?,?,?,?)""",
                (feed_id, source_type, source_name, None, now, license_status, note,
                 tables["timezone"], tables["timezone_origin"]))
    if sha256 is not None:
        con.execute("INSERT INTO gtfs_imports VALUES(?,?,?)", (feed_id, sha256, json.dumps(ignored or [])))
    for table, columns in COLUMNS.items():
        records = tables[table]
        if records:
            marks = ",".join("?" for _ in range(len(records[0]) + 1))
            con.executemany(f"INSERT INTO {table} (feed_id,{columns}) VALUES({marks})",
                            ((feed_id, *record) for record in records))
    if tables["feed_info"]:
        con.execute("INSERT INTO feed_info VALUES(?,?,?,?,?,?,?)", (feed_id, *tables["feed_info"]))
    source_id = f"SRC_{feed_id}"
    nature = "SINTETICO" if source_type == "synthetic" else "PLANEJADO"
    con.execute("""INSERT INTO data_sources (source_id, producer, title, origin, reference_period, collected_at, version,
                   checksum, license, evidence_nature, coverage, quality, access_restriction, feed_id, note)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (source_id, source_name, f"GTFS Schedule — {source_name}", "local GTFS snapshot", None, now, feed_id,
                 sha256, license_status, nature, "rede de ônibus contida no snapshot", None,
                 "public" if license_status == "confirmed_redistributable" else "restricted_until_license_review",
                 feed_id, "Oferta programada (planejado); não comprova execução"))
    domain = build_domain(con, feed_id, source_id)
    con.execute("INSERT INTO audit_log(event,target,happened_at,actor,detail) VALUES(?,?,?,?,?)",
                ("gtfs_import", feed_id, now, actor, json.dumps({"source": source_name, "domain": {
                    k: v for k, v in domain.items() if k != "trips_without_valid_itinerary"}})))
    return domain


def import_archive(path: str | Path, source_name: str, license_status: str = "not_assessed",
                   max_rows: int = 300000, max_file_mb: int = 70, db_path=None, *,
                   synthetic: bool = False, timezone_name: str | None = None) -> dict:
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
        tables = _prepare(data, timezone_name)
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
            domain = persist_snapshot(con, feed_id, tables, source_type=source_type, source_name=source_name,
                                      license_status=license_status, note=note, now=now, sha256=sha256, ignored=ignored)
    except (sqlite3.Error, OverflowError) as exc:
        raise GTFSImportError(f"GTFS database error: {exc}") from exc
    return {"feed_id": feed_id, "already_imported": False, "sha256": sha256, "timezone": tables["timezone"],
            **{table: len(tables[table]) for table in REQUIRED},
            "shapes": len({s[0] for s in tables["shapes"]}), "itineraries": domain.get("itineraries", 0),
            "trip_models": domain.get("trip_models", 0)}


def load_directory(con, folder: str | Path, feed_id: str, source_name: str, *, synthetic: bool,
                   license_status: str, note: str, timezone_name: str | None = None) -> dict:
    """Validate a GTFS directory with the same rules as ZIPs and persist it under a fixed feed_id."""
    data, ignored = _read_directory(Path(folder), 300000)
    tables = _prepare(data, timezone_name)
    return persist_snapshot(con, feed_id, tables, source_type="synthetic" if synthetic else "gtfs_external",
                            source_name=source_name, license_status=license_status, note=note,
                            now=datetime.now(timezone.utc).isoformat(), actor="seed")
