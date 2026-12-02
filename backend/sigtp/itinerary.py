"""GTFS → domain mapping (ADR-002): itineraries (C05), stop occurrences with distances (C07),
recurring trip models (C25) and scheduled stop times (C26).

Distance rules (parecer final, C07):
- distance is measured ALONG THE BUS ITINERARY GEOMETRY (shape), never walking distance nor radius;
- stops are projected onto the shape in order; loops and repeated stops are resolved by a global
  ordered assignment (dynamic programming). When two placements are almost equally good and far apart,
  the projection is AMBIGUOUS and the distance stays NULL (nothing is invented);
- origin 0 m = first valid occurrence; cumulative is non-decreasing; segment = cumulative delta;
- without shape → distances NULL, method 'unavailable'. A straight-line (Haversine) value between
  consecutive stops is kept ONLY in ``approx_straight_line_m`` and labelled as approximation;
- GTFS shape_dist_traveled is stored as producer value and only used to CHECK the unit; it is never
  assumed to be metres.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from math import cos, radians

from .geo import haversine_m
from .timeutil import parse_gtfs_time

EARTH_RADIUS_M = 6371008.8
SNAP_TOLERANCE_M = 60.0
AMBIGUITY_MARGIN_M = 5.0
SKIP_PENALTY_M = 10_000.0
CRS_LABEL = "EPSG:4326 lat/lon; comprimento esférico (R=6.371.008,8 m) e projeção local equiretangular"
PICKUP_LABELS = {0: "regular", 1: "não permitido", 2: "agendar com a agência", 3: "combinar com o motorista",
                 None: "não informado (importação v0.1)"}


# ---------------------------------------------------------------- geometry
def _xy(lat, lon, lat0, lon0):
    return (radians(lon - lon0) * EARTH_RADIUS_M * cos(radians(lat0)), radians(lat - lat0) * EARTH_RADIUS_M)


def shape_profile(points: list[tuple[float, float]]) -> dict:
    """Cumulative spherical length of a polyline."""
    cumulative = [0.0]
    for (a_lat, a_lon), (b_lat, b_lon) in zip(points, points[1:]):
        cumulative.append(cumulative[-1] + haversine_m(a_lat, a_lon, b_lat, b_lon))
    return {"points": points, "cumulative": cumulative, "length_m": cumulative[-1]}


def _candidates(stop, profile, tolerance):
    """Projections of a stop on every shape segment within tolerance, clustered along the line."""
    points, cumulative = profile["points"], profile["cumulative"]
    lat0, lon0 = stop
    px, py = 0.0, 0.0
    raw = []
    for j in range(len(points) - 1):
        ax, ay = _xy(*points[j], lat0, lon0)
        bx, by = _xy(*points[j + 1], lat0, lon0)
        dx, dy = bx - ax, by - ay
        length2 = dx * dx + dy * dy
        t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / length2))
        qx, qy = ax + t * dx, ay + t * dy
        offset = ((px - qx) ** 2 + (py - qy) ** 2) ** 0.5
        if offset <= tolerance:
            raw.append((cumulative[j] + t * (cumulative[j + 1] - cumulative[j]), offset))
    raw.sort()
    clusters = []
    for along, offset in raw:
        if clusters and along - clusters[-1]["last"] <= 2 * tolerance:
            cluster = clusters[-1]
            cluster["last"] = along
            if offset < cluster["offset"]:
                cluster["offset"], cluster["along"] = offset, along
        else:
            clusters.append({"along": along, "offset": offset, "last": along})
    return [(c["along"], c["offset"]) for c in clusters]


def project_stops(stops: list[tuple[float, float]], profile: dict,
                  tolerance: float = SNAP_TOLERANCE_M, margin: float = AMBIGUITY_MARGIN_M) -> list[dict]:
    """Ordered projection of stops onto a shape. Returns per stop: along_m, offset_m, quality."""
    n = len(stops)
    cand = [_candidates(stop, profile, tolerance) for stop in stops]
    inf = float("inf")
    # forward: f[i][c] = best cost of stops 0..i with stop i placed at candidate c
    f = [[inf] * len(cand[i]) for i in range(n)]
    back = [[None] * len(cand[i]) for i in range(n)]
    for i in range(n):
        for c, (along, offset) in enumerate(cand[i]):
            best, arg = SKIP_PENALTY_M * i, None
            for k in range(i):
                for c2, (along2, _) in enumerate(cand[k]):
                    if along2 <= along + 1.0 and f[k][c2] < inf:
                        value = f[k][c2] + SKIP_PENALTY_M * (i - k - 1)
                        if value < best:
                            best, arg = value, (k, c2)
            f[i][c], back[i][c] = best + offset, arg
    # backward: g[i][c] = best cost of stops i..n-1 with stop i placed at c (includes own offset)
    g = [[inf] * len(cand[i]) for i in range(n)]
    for i in range(n - 1, -1, -1):
        for c, (along, offset) in enumerate(cand[i]):
            best = SKIP_PENALTY_M * (n - 1 - i)
            for k in range(i + 1, n):
                for c2, (along2, _) in enumerate(cand[k]):
                    if along2 + 1.0 >= along and g[k][c2] < inf:
                        best = min(best, g[k][c2] + SKIP_PENALTY_M * (k - i - 1))
            g[i][c] = best + offset
    optimum, end = SKIP_PENALTY_M * n, None
    for i in range(n):
        for c in range(len(cand[i])):
            value = f[i][c] + SKIP_PENALTY_M * (n - 1 - i)
            if value < optimum:
                optimum, end = value, (i, c)
    chosen = {}
    while end is not None:
        i, c = end
        chosen[i] = c
        end = back[i][c]
    result = []
    for i in range(n):
        if not cand[i]:
            result.append({"along_m": None, "offset_m": None, "quality": "off_shape"})
            continue
        if i not in chosen:
            result.append({"along_m": None, "offset_m": None, "quality": "ambiguous_projection"})
            continue
        c = chosen[i]
        along, offset = cand[i][c]
        ambiguous = any(
            c2 != c and abs(a2 - along) > 2 * tolerance
            and f[i][c2] + g[i][c2] - o2 - optimum <= margin
            for c2, (a2, o2) in enumerate(cand[i])
        )
        if ambiguous:
            result.append({"along_m": None, "offset_m": None, "quality": "ambiguous_projection"})
        else:
            result.append({"along_m": along, "offset_m": offset, "quality": "measured_on_shape"})
    return result


def occurrence_distances(projection: list[dict]) -> tuple[list[dict], int | None]:
    """C07 distances: origin = first valid occurrence (0 m); segment = delta to previous occurrence."""
    origin_index = next((i for i, p in enumerate(projection) if p["along_m"] is not None), None)
    rows, previous_cumulative = [], None
    for i, p in enumerate(projection):
        cumulative = segment = None
        if p["along_m"] is not None and origin_index is not None:
            cumulative = round(max(0.0, p["along_m"] - projection[origin_index]["along_m"]), 1)
            if i == 0:
                segment = 0.0
            elif previous_cumulative is not None:
                segment = round(cumulative - previous_cumulative, 1)
        rows.append({"cumulative_distance_m": cumulative, "segment_distance_m": segment})
        previous_cumulative = cumulative
    return rows, (origin_index + 1 if origin_index is not None else None)


def unit_check(shape_rows: list[dict], profile: dict | None) -> str:
    """Compare producer shape_dist_traveled range with measured geometry; report, never convert."""
    if not profile or not shape_rows:
        return "no_shape"
    values = [row["shape_dist_traveled"] for row in shape_rows if row["shape_dist_traveled"] is not None]
    if len(values) < 2 or profile["length_m"] <= 0:
        return "producer_values_absent"
    ratio = (max(values) - min(values)) / profile["length_m"]
    if 0.9 <= ratio <= 1.1:
        return "producer_values_consistent_with_meters"
    if 0.0009 <= ratio <= 0.0011:
        return "producer_values_consistent_with_kilometers"
    return "producer_unit_inconsistent_or_unknown"


# ---------------------------------------------------------------- domain build
def _pattern_key(route_id, direction_id, shape_id, occurrences):
    payload = json.dumps([route_id, direction_id, shape_id, occurrences], separators=(",", ":"))
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()


def build_domain(con, feed_id: str, source_id: str | None = None) -> dict:
    """Derive C05/C07/C25/C26 for one feed snapshot. Idempotent: skips if already built."""
    if con.execute("SELECT 1 FROM itinerary_versions WHERE feed_id=? LIMIT 1", (feed_id,)).fetchone():
        return {"feed_id": feed_id, "already_built": True}
    now = datetime.now(timezone.utc).isoformat()
    stops = {r["stop_id"]: (r["lat"], r["lon"]) for r in con.execute(
        "SELECT stop_id, lat, lon FROM stops WHERE feed_id=?", (feed_id,))}
    shapes = defaultdict(list)
    for r in con.execute("""SELECT shape_id, lat, lon, shape_dist_traveled FROM shapes WHERE feed_id=?
                            ORDER BY shape_id, shape_pt_sequence""", (feed_id,)):
        shapes[r["shape_id"]].append(dict(r))
    times = defaultdict(list)
    for r in con.execute("""SELECT trip_id, stop_sequence, stop_id, arrival_time, departure_time, pickup_type,
                                   drop_off_type, shape_dist_traveled, timepoint
                            FROM stop_times WHERE feed_id=? ORDER BY trip_id, stop_sequence""", (feed_id,)):
        times[r["trip_id"]].append(dict(r))
    trips = [dict(r) for r in con.execute(
        "SELECT trip_id, route_id, service_id, direction_id, shape_id FROM trips WHERE feed_id=? ORDER BY trip_id",
        (feed_id,))]

    patterns, skipped = {}, []
    for trip in trips:
        rows = times.get(trip["trip_id"], [])
        if len(rows) < 2:
            skipped.append(trip["trip_id"])
            continue
        shape_id = trip["shape_id"] if trip["shape_id"] in shapes and len(shapes[trip["shape_id"]]) >= 2 else None
        occurrences = [[r["stop_id"], r["pickup_type"], r["drop_off_type"]] for r in rows]
        key = _pattern_key(trip["route_id"], trip["direction_id"], shape_id, occurrences)
        pattern = patterns.setdefault(key, {"route_id": trip["route_id"], "direction_id": trip["direction_id"],
                                            "shape_id": shape_id, "rows": rows, "trips": []})
        pattern["trips"].append(trip)

    by_route_direction = defaultdict(list)
    for key, pattern in patterns.items():
        by_route_direction[(pattern["route_id"], pattern["direction_id"])].append(key)

    summary = {"feed_id": feed_id, "itineraries": 0, "stop_occurrences": 0, "trip_models": 0,
               "scheduled_stop_times": 0, "trips_without_valid_itinerary": skipped}
    for (route_id, direction_id), keys in sorted(by_route_direction.items(), key=lambda item: (item[0][0], str(item[0][1]))):
        keys.sort(key=lambda k: (-len(patterns[k]["trips"]), k))
        for number, key in enumerate(keys, start=1):
            pattern = patterns[key]
            rows = pattern["rows"]
            first, last = rows[0]["stop_id"], rows[-1]["stop_id"]
            itinerary_id = f"{feed_id}:IT:{route_id}:{'x' if direction_id is None else direction_id}:{key[:10]}"
            label = f"V{number}: {first} → {last} ({len(rows)} ocorrências)"
            profile = None
            if pattern["shape_id"]:
                profile = shape_profile([(p["lat"], p["lon"]) for p in shapes[pattern["shape_id"]]])
                projection = project_stops([stops[r["stop_id"]] for r in rows], profile)
                method = "shape_projection_spherical"
            else:
                projection = [{"along_m": None, "offset_m": None, "quality": "no_shape"} for _ in rows]
                method = "unavailable"
            distances, origin_sequence = occurrence_distances(projection)
            valid_last = distances[-1]["cumulative_distance_m"]
            con.execute("""INSERT INTO itinerary_versions (itinerary_version_id, feed_id, route_id, direction_id,
                    pattern_key, shape_id, variant_label, stop_count, length_m, length_method, crs, origin_sequence,
                    distance_unit_check, version, valid_from, valid_to, source_id, built_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (itinerary_id, feed_id, route_id, direction_id, key, pattern["shape_id"], label, len(rows),
                         valid_last if origin_sequence == 1 else None,
                         method if origin_sequence == 1 and valid_last is not None else "unavailable",
                         CRS_LABEL, origin_sequence,
                         unit_check(shapes.get(pattern["shape_id"]) or [], profile), feed_id, None, None,
                         source_id, now))
            occurrence_ids = []
            for sequence, (row, proj, dist) in enumerate(zip(rows, projection, distances), start=1):
                previous = stops[rows[sequence - 2]["stop_id"]] if sequence > 1 else None
                approx = round(haversine_m(*previous, *stops[row["stop_id"]]), 1) if previous else None
                valid = dist["cumulative_distance_m"] is not None
                cur = con.execute("""INSERT INTO itinerary_stops (itinerary_version_id, sequence, feed_id, stop_id,
                        segment_distance_m, cumulative_distance_m, distance_method, distance_quality, snap_offset_m,
                        approx_straight_line_m, producer_shape_dist_traveled, pickup_type, drop_off_type)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                                  (itinerary_id, sequence, feed_id, row["stop_id"], dist["segment_distance_m"],
                                   dist["cumulative_distance_m"], method if valid else "unavailable",
                                   proj["quality"], None if proj["offset_m"] is None else round(proj["offset_m"], 1),
                                   approx, row["shape_dist_traveled"], row["pickup_type"], row["drop_off_type"]))
                occurrence_ids.append(cur.lastrowid)
            summary["itineraries"] += 1
            summary["stop_occurrences"] += len(rows)
            for trip in pattern["trips"]:
                summary["scheduled_stop_times"] += _insert_trip_model(con, feed_id, trip, times[trip["trip_id"]],
                                                                      itinerary_id, occurrence_ids, source_id)
                summary["trip_models"] += 1
    return summary


def _insert_trip_model(con, feed_id, trip, rows, itinerary_id, occurrence_ids, source_id) -> int:
    parsed = []
    for row in rows:
        arrival, departure = parse_gtfs_time(row["arrival_time"]), parse_gtfs_time(row["departure_time"])
        if arrival is None and departure is not None:
            arrival = departure
        if departure is None and arrival is not None:
            departure = arrival
        if arrival is None:
            kind = "not_provided"
        elif row["timepoint"] == 0:
            kind = "approximate"
        else:
            kind = "exact"
        parsed.append((arrival, departure, kind))
    known = [p for p in parsed if p[0] is not None]
    start = known[0][1] if known else None
    end = known[-1][0] if known else None
    model_id = f"{feed_id}:TM:{trip['trip_id']}"
    con.execute("""INSERT INTO trip_models (trip_model_id, feed_id, trip_id, itinerary_version_id, service_id,
            start_service_s, end_service_s, schedule_version, source_id) VALUES (?,?,?,?,?,?,?,?,?)""",
                (model_id, feed_id, trip["trip_id"], itinerary_id, trip["service_id"], start, end, feed_id, source_id))
    con.executemany("""INSERT INTO scheduled_stop_times (trip_model_id, itinerary_stop_id, arrival_s, departure_s,
            time_kind) VALUES (?,?,?,?,?)""",
                    [(model_id, occurrence, a, d, k) for occurrence, (a, d, k) in zip(occurrence_ids, parsed)])
    return len(parsed)
