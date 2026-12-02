"""Generate the deterministic, offline SIGTP v0.2 demonstration (100% SYNTHETIC).

Covers the acceptance cases of the final academic phase:
- circular itinerary with a repeated stop (CIRC-01: PA → PB → PC → PD → PA);
- two variants of the same route/direction (EX-550 V1 full, V2 short-turn) sharing one shape;
- a night trip that ends at 25:10:00 of the service day (civil date = next day);
- calendar exceptions: WD removed on 2026-12-25, EVT added only via calendar_dates on 2026-12-09;
- a route without shape (EX-777) → C07 distance NULL, straight-line approximation kept apart;
- an intermediate stop without times (time_kind not_provided) and an approximate timepoint;
- simulated executions: completed (with a prior INDETERMINATE revision), partial, cancelled-confirmed,
  a completed night trip, and trips with no evidence.

Coordinates are an abstract grid placed in São Paulo only to exercise geodesic code. Nothing here is a
real stop, line, trip or operator.

Usage: python scripts/build_demo_v02.py   (writes datasets/demo_v02/ and its deterministic ZIP)
"""
from __future__ import annotations

import csv
import io
import zipfile
from math import cos, pi, radians
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "datasets" / "demo_v02"
LAT0, LON0 = -23.5600, -46.6500
M_PER_DEG_LAT = 6371000 * pi / 180
M_PER_DEG_LON = M_PER_DEG_LAT * cos(radians(LAT0))


def ll(x_m: float, y_m: float) -> tuple[str, str]:
    return f"{LAT0 + y_m / M_PER_DEG_LAT:.7f}", f"{LON0 + x_m / M_PER_DEG_LON:.7f}"


STOPS = {  # id: (name, x east m, y north m)
    "PA": ("Ponto Fictício Alfa (terminal)", -10, -10),
    "PB": ("Ponto Fictício Bravo", 600, -12),
    "PC": ("Ponto Fictício Charlie", 610, 510),
    "PD": ("Ponto Fictício Delta", -10, 510),
    "PE": ("Ponto Fictício Echo", 1400, 12),
    "PF": ("Ponto Fictício Foxtrot", 1388, -612),
    "PG": ("Ponto Fictício Golf", 2200, -612),
    "PH": ("Ponto Fictício Hotel", 2210, -1200),
}
SHAPES = {
    "SH_CIRC": [(0, 0), (600, 0), (600, 500), (0, 500), (0, 0)],
    "SH_E550": [(0, 0), (600, 0), (1400, 0), (1400, -600), (2200, -600)],
}


def hhmmss(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}:00"


def trip_rows(trip_id, stops, start_min, offsets, approx=(), missing=()):
    rows = []
    for index, (stop, offset) in enumerate(zip(stops, offsets), start=1):
        time = "" if stop in missing and index not in (1, len(stops)) else hhmmss(start_min + offset)
        rows.append([trip_id, time, time, stop, index,
                     0 if index < len(stops) else 1,          # pickup_type: none at the last occurrence
                     1 if index == 1 else 0,                  # drop_off_type: none at the first occurrence
                     "0" if stop in approx or not time else ""])
    return rows


def tables():
    agency = [["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang"],
              ["DEMO", "Operadora Fictícia SIGTP (demonstração)", "https://example.org/sigtp-demo", "America/Sao_Paulo", "pt"]]
    feed_info = [["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date", "feed_end_date", "feed_version"],
                 ["SIGTP — dados sintéticos", "https://example.org/sigtp-demo", "pt", "20261201", "20261231", "demo-v0.2"]]
    routes = [["route_id", "agency_id", "route_short_name", "route_long_name", "route_type"],
              ["C01", "DEMO", "CIRC-01", "Circular Fictícia Alfa", 3],
              ["E55", "DEMO", "EX-550", "Exemplo Alfa–Golf (com variante curta)", 3],
              ["X77", "DEMO", "EX-777", "Exemplo sem geometria (shape ausente)", 3]]
    stops = [["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type", "wheelchair_boarding"]]
    stops += [[sid, name, *ll(x, y), 0, 1 if sid in ("PA", "PB", "PE") else 0] for sid, (name, x, y) in STOPS.items()]
    shapes = [["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence", "shape_dist_traveled"]]
    for shape_id, points in SHAPES.items():
        travelled = 0.0
        for seq, (x, y) in enumerate(points, start=1):
            if seq > 1:
                px, py = points[seq - 2]
                travelled += abs(x - px) + abs(y - py)
            shapes.append([shape_id, *ll(x, y), seq, f"{travelled:.1f}"])
    calendar = [["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"],
                ["WD", 1, 1, 1, 1, 1, 0, 0, "20261201", "20261231"],
                ["SAB", 0, 0, 0, 0, 0, 1, 0, "20261201", "20261231"]]
    calendar_dates = [["service_id", "date", "exception_type"], ["WD", "20261225", 2], ["EVT", "20261209", 1]]
    trips = [["route_id", "service_id", "trip_id", "trip_headsign", "direction_id", "shape_id"]]
    times = [["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "pickup_type", "drop_off_type", "timepoint"]]
    loop, loop_off = ["PA", "PB", "PC", "PD", "PA"], [0, 4, 8, 12, 16]
    full, full_off = ["PA", "PB", "PE", "PF", "PG"], [0, 4, 10, 15, 20]
    for trip_id, service, start in (("C01-0700", "WD", 420), ("C01-0730", "WD", 450), ("C01-0800", "WD", 480),
                                    ("C01-SAB-0900", "SAB", 540)):
        trips.append(["C01", service, trip_id, "Circular Alfa", 0, "SH_CIRC"])
        times += trip_rows(trip_id, loop, start, loop_off)
    for trip_id, service, start in (("E55-0630", "WD", 390), ("E55-0715", "WD", 435), ("E55-EVT-1000", "EVT", 600)):
        trips.append(["E55", service, trip_id, "Golf", 0, "SH_E550"])
        times += trip_rows(trip_id, full, start, full_off)
    trips.append(["E55", "WD", "E55-N2440", "Golf (noturna)", 0, "SH_E550"])
    times += trip_rows("E55-N2440", full, 24 * 60 + 40, [0, 4, 12, 20, 30], approx=("PE",))
    trips.append(["E55", "WD", "E55-0800-CURTA", "Foxtrot (variante curta)", 0, "SH_E550"])
    times += trip_rows("E55-0800-CURTA", ["PA", "PB", "PE", "PF"], 480, [0, 4, 9, 15], missing=("PE",))
    trips.append(["X77", "WD", "X77-0900", "Hotel", 1, ""])
    times += trip_rows("X77-0900", ["PF", "PG", "PH"], 540, [0, 6, 12])
    return {"agency": agency, "feed_info": feed_info, "routes": routes, "stops": stops, "shapes": shapes,
            "calendar": calendar, "calendar_dates": calendar_dates, "trips": trips, "stop_times": times}


EXECUTIONS = [
    ["ingest_key", "trip_id", "service_date", "state", "actual_start", "actual_end", "vehicle_id", "reason", "evidence", "received_at"],
    ["DEMO-EX-001-r1", "C01-0700", "2026-12-01", "INDETERMINATE", "", "", "", "registro recebido antes da conciliação (fictício)", "", "2026-12-01T10:20:00Z"],
    ["DEMO-EX-001-r2", "C01-0700", "2026-12-01", "COMPLETED", "2026-12-01T10:00:30Z", "2026-12-01T10:16:40Z", "VDEMO-01", "", "simulador:despacho-ficticio#001", "2026-12-01T11:00:00Z"],
    ["DEMO-EX-002", "E55-0630", "2026-12-01", "PARTIAL", "2026-12-01T09:30:20Z", "", "VDEMO-02", "interrupção fictícia após PE", "simulador:relato-ficticio#002", "2026-12-01T10:05:00Z"],
    ["DEMO-EX-003", "C01-0730", "2026-12-01", "CANCELLED_CONFIRMED", "", "", "", "cancelamento confirmado fictício", "simulador:ordem-cancelamento-ficticia#003", "2026-12-01T10:00:00Z"],
    ["DEMO-EX-004", "E55-N2440", "2026-12-01", "COMPLETED", "2026-12-02T03:40:00Z", "2026-12-02T04:11:30Z", "VDEMO-01", "", "simulador:despacho-ficticio#004", "2026-12-02T04:30:00Z"],
]
PASSAGES = [
    ["ingest_key", "execution_ingest_key", "sequence", "actual_arrival", "actual_departure", "precision_s"],
    ["DEMO-PS-001-1", "DEMO-EX-001-r2", 1, "", "2026-12-01T10:00:30Z", 30],
    ["DEMO-PS-001-2", "DEMO-EX-001-r2", 2, "2026-12-01T10:04:10Z", "2026-12-01T10:04:30Z", 30],
    ["DEMO-PS-001-3", "DEMO-EX-001-r2", 3, "2026-12-01T10:08:20Z", "2026-12-01T10:08:40Z", 30],
    ["DEMO-PS-001-4", "DEMO-EX-001-r2", 4, "2026-12-01T10:12:50Z", "2026-12-01T10:13:10Z", 30],
    ["DEMO-PS-001-5", "DEMO-EX-001-r2", 5, "2026-12-01T10:16:40Z", "", 30],
    ["DEMO-PS-002-1", "DEMO-EX-002", 1, "", "2026-12-01T09:30:20Z", 30],
    ["DEMO-PS-002-2", "DEMO-EX-002", 2, "2026-12-01T09:34:30Z", "2026-12-01T09:34:50Z", 30],
    ["DEMO-PS-002-3", "DEMO-EX-002", 3, "2026-12-01T09:41:00Z", "", 30],
    ["DEMO-PS-004-1", "DEMO-EX-004", 1, "", "2026-12-02T03:40:00Z", 30],
    ["DEMO-PS-004-5", "DEMO-EX-004", 5, "2026-12-02T04:11:30Z", "", 30],
]


def _csv(rows) -> str:
    buffer = io.StringIO()
    csv.writer(buffer, lineterminator="\n").writerows(rows)
    return buffer.getvalue()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    data = tables()
    for name, rows in data.items():
        (OUT / f"{name}.txt").write_text(_csv(rows), encoding="utf-8", newline="")
    (OUT / "simulated_executions.csv").write_text(_csv(EXECUTIONS), encoding="utf-8", newline="")
    (OUT / "simulated_passages.csv").write_text(_csv(PASSAGES), encoding="utf-8", newline="")
    archive = ROOT / "datasets" / "demo" / "demo_v02_gtfs_sintetico.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(data):
            info = zipfile.ZipInfo(f"{name}.txt", date_time=(2026, 12, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, _csv(data[name]))
    print(f"Wrote {len(data)} GTFS tables to {OUT} and {archive.name} (synthetic)")


if __name__ == "__main__":
    main()
