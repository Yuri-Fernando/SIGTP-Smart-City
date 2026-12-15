"""Acceptance tests of Entrega 1 (v0.2): C07 distances, C09 dated instances, C11/C27 executions,
provenance, migrations. Each test names the rule it protects."""
import csv
import io
import sqlite3
import zipfile
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sigtp.api import app
from sigtp.db import connection
from sigtp.execution import ExecutionError, find_instance, ingest_execution, ingest_passage
from sigtp.gtfs import GTFSImportError, import_archive
from sigtp.indicators import operations_summary
from sigtp.itinerary import occurrence_distances, project_stops, shape_profile, unit_check
from sigtp.materialize import MaterializationError, materialize
from sigtp.migrate import MIGRATIONS_DIR, migrate
from sigtp.seed import DEMO_V02_EXEC_SOURCE, DEMO_V02_FEED_ID, seed
from sigtp.timeutil import TimeSemanticsError, normalize_instant, parse_gtfs_time, service_instant

FEED = DEMO_V02_FEED_ID
M_LAT = 111194.93  # metres per degree of latitude (R = 6 371 000 m)


def occurrences(con, route_id, variant_prefix="V1"):
    return [dict(r) for r in con.execute(
        """SELECT o.* FROM itinerary_stops o JOIN itinerary_versions i USING(itinerary_version_id)
           WHERE i.feed_id=? AND i.route_id=? AND i.variant_label LIKE ? ORDER BY o.sequence""",
        (FEED, route_id, variant_prefix + "%"))]


# ------------------------------------------------------------------ C07 distance
def test_c07_first_stop_zero_monotonic_and_segment_equals_delta(demo_db):
    with connection(demo_db) as con:
        rows = occurrences(con, "E55")
    assert rows[0]["cumulative_distance_m"] == 0 and rows[0]["segment_distance_m"] == 0
    cumulative = [r["cumulative_distance_m"] for r in rows]
    assert cumulative == sorted(cumulative)
    for previous, current in zip(rows, rows[1:]):
        assert current["segment_distance_m"] == pytest.approx(current["cumulative_distance_m"] - previous["cumulative_distance_m"], abs=0.11)
    assert cumulative == pytest.approx([0, 600, 1400, 2000, 2800], abs=1.0)
    assert {r["distance_method"] for r in rows} == {"shape_projection_spherical"}


def test_c07_loop_repeated_stop_identified_by_sequence(demo_db):
    with connection(demo_db) as con:
        rows = occurrences(con, "C01")
        assert [r["stop_id"] for r in rows] == ["PA", "PB", "PC", "PD", "PA"]
        assert rows[0]["cumulative_distance_m"] == 0
        assert rows[-1]["cumulative_distance_m"] == pytest.approx(2200, abs=1.0)
        assert rows[0]["drop_off_type"] == 1 and rows[-1]["pickup_type"] == 1  # regras preservadas, não booleanas
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("""INSERT INTO itinerary_stops (itinerary_version_id, sequence, feed_id, stop_id, distance_method,
                           distance_quality) VALUES (?,1,?,?,'unavailable','no_shape')""",
                        (rows[0]["itinerary_version_id"], FEED, "PB"))


def test_c07_without_shape_is_null_and_approximation_is_separate(demo_db):
    with connection(demo_db) as con:
        rows = occurrences(con, "X77")
        length = con.execute("SELECT length_m, length_method FROM itinerary_versions WHERE feed_id=? AND route_id='X77'",
                             (FEED,)).fetchone()
    assert all(r["cumulative_distance_m"] is None and r["segment_distance_m"] is None for r in rows)
    assert {r["distance_method"] for r in rows} == {"unavailable"} and {r["distance_quality"] for r in rows} == {"no_shape"}
    assert rows[0]["approx_straight_line_m"] is None and rows[1]["approx_straight_line_m"] > 0
    assert tuple(length) == (None, "unavailable")


def test_c07_ambiguous_projection_is_not_invented():
    # shape goes east 1 km and comes back on the same street: a mid stop could be on either leg
    lat0, lon0 = -23.0, -46.0
    east = 1000 / (M_LAT * 0.92050485)
    profile = shape_profile([(lat0, lon0), (lat0, lon0 + east), (lat0, lon0)])
    stops = [(lat0 - 10 / M_LAT, lon0), (lat0 - 10 / M_LAT, lon0 + east / 2)]
    result = project_stops(stops, profile)
    assert result[0]["quality"] == "measured_on_shape"
    assert result[1]["quality"] == "ambiguous_projection" and result[1]["along_m"] is None
    rows, origin = occurrence_distances(result)
    assert origin == 1 and rows[1]["cumulative_distance_m"] is None and rows[1]["segment_distance_m"] is None


def test_c07_origin_is_first_valid_occurrence():
    rows, origin = occurrence_distances([{"along_m": None}, {"along_m": 120.0}, {"along_m": 470.0}])
    assert origin == 2
    assert [r["cumulative_distance_m"] for r in rows] == [None, 0.0, 350.0]
    assert [r["segment_distance_m"] for r in rows] == [None, None, 350.0]


def test_c07_producer_unit_is_checked_not_assumed(demo_db):
    with connection(demo_db) as con:
        checks = {r[0] for r in con.execute("SELECT distance_unit_check FROM itinerary_versions WHERE feed_id=?", (FEED,))}
    assert checks == {"producer_values_consistent_with_meters", "no_shape"}
    profile = {"length_m": 1000.0}
    assert unit_check([{"shape_dist_traveled": 0.0}, {"shape_dist_traveled": 1.0}], profile) == "producer_values_consistent_with_kilometers"
    assert unit_check([{"shape_dist_traveled": 0.0}, {"shape_dist_traveled": 37.0}], profile) == "producer_unit_inconsistent_or_unknown"
    assert unit_check([{"shape_dist_traveled": None}], profile) == "producer_values_absent"


# ------------------------------------------------------------------ C09 dated instances
def test_c09_same_model_on_two_dates_is_unique_per_date(demo_db):
    with connection(demo_db) as con:
        rows = con.execute("""SELECT i.service_date, i.instance_id, i.trip_model_id FROM scheduled_trip_instances i
                              JOIN trip_models m USING(trip_model_id) WHERE m.feed_id=? AND m.trip_id='C01-0700'
                              AND i.service_date IN ('2026-12-01','2026-12-02') ORDER BY 1""", (FEED,)).fetchall()
        assert [r[0] for r in rows] == ["2026-12-01", "2026-12-02"] and rows[0][1] != rows[1][1]
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("""INSERT INTO scheduled_trip_instances (trip_model_id, service_date, timezone, schedule_version)
                           VALUES (?, '2026-12-01', 'America/Sao_Paulo', 'x')""", (rows[0][2],))


def test_c09_2510_belongs_to_service_date_and_happens_next_civil_day(demo_db):
    assert parse_gtfs_time("25:10:00") == 90600
    moment = service_instant(date(2026, 12, 1), 90600, "America/Sao_Paulo")
    assert moment == {"utc": "2026-12-02T04:10:00Z", "local": "2026-12-02T01:10:00-03:00",
                      "civil_date": "2026-12-02", "after_midnight_of_service_date": True}
    with connection(demo_db) as con:
        row = con.execute("""SELECT i.service_date, i.scheduled_end_local, i.end_civil_date FROM scheduled_trip_instances i
                             JOIN trip_models m USING(trip_model_id) WHERE m.trip_id='E55-N2440' AND i.service_date='2026-12-01'""").fetchone()
    assert tuple(row) == ("2026-12-01", "2026-12-02T01:10:00-03:00", "2026-12-02")


def test_c09_calendar_exceptions_remove_and_add(demo_db):
    with connection(demo_db) as con:
        def trips_on(day):
            return {r[0] for r in con.execute("""SELECT m.trip_id FROM scheduled_trip_instances i JOIN trip_models m
                    USING(trip_model_id) WHERE m.feed_id=? AND i.service_date=?""", (FEED, day))}
        assert trips_on("2026-12-25") == set()                     # WD removido (exceção tipo 2)
        assert "E55-EVT-1000" in trips_on("2026-12-09")            # EVT apenas em calendar_dates (tipo 1)
        assert "E55-EVT-1000" not in trips_on("2026-12-10")
        assert trips_on("2026-12-05") == {"C01-SAB-0900"}


def test_c09_materialization_is_idempotent(demo_db):
    with connection(demo_db) as con:
        before = con.execute("SELECT COUNT(*) FROM scheduled_trip_instances").fetchone()[0]
        again = materialize(con, FEED, "2026-12-01", "2026-12-31")
        assert again["created"] == 0 and again["already_present"] > 0
        assert con.execute("SELECT COUNT(*) FROM scheduled_trip_instances").fetchone()[0] == before
        with pytest.raises(MaterializationError):
            materialize(con, FEED, "2026-12-31", "2026-12-01")
        with pytest.raises(MaterializationError):
            materialize(con, FEED, "2026-01-01", "2026-12-31")


@pytest.mark.parametrize("day,seconds,utc,local", [
    (date(2026, 3, 8), 8 * 3600, "2026-03-08T12:00:00Z", "2026-03-08T08:00:00-04:00"),   # DST begins (US)
    (date(2026, 3, 8), 0, "2026-03-08T04:00:00Z", "2026-03-07T23:00:00-05:00"),          # noon−12h rule
    (date(2026, 11, 1), 0, "2026-11-01T05:00:00Z", "2026-11-01T01:00:00-04:00"),         # DST ends (US)
    (date(2026, 7, 1), 26 * 3600, "2026-07-02T06:00:00Z", "2026-07-02T02:00:00-04:00"),
])
def test_timezone_and_dst_follow_gtfs_reference(day, seconds, utc, local):
    moment = service_instant(day, seconds, "America/New_York")
    assert (moment["utc"], moment["local"]) == (utc, local)


def test_naive_instants_and_bad_times_are_refused():
    with pytest.raises(TimeSemanticsError):
        normalize_instant("2026-12-01T10:00:00")
    assert normalize_instant("2026-12-01T07:00:00-03:00") == "2026-12-01T10:00:00Z"
    with pytest.raises(TimeSemanticsError):
        parse_gtfs_time("7:61:00")


# ------------------------------------------------------------------ C11 / C27 execution
def test_c11_revisions_keep_history_with_one_current(demo_db):
    with connection(demo_db) as con:
        instance = find_instance(con, FEED, "C01-0700", "2026-12-01")
        rows = con.execute("SELECT revision, state, is_current FROM trip_executions WHERE instance_id=? ORDER BY revision",
                           (instance,)).fetchall()
        assert [tuple(r) for r in rows] == [(1, "INDETERMINATE", 0), (2, "COMPLETED", 1)]
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("UPDATE trip_executions SET is_current=1 WHERE instance_id=? AND revision=1", (instance,))


def test_c11_duplicate_ingestion_is_idempotent_and_conflicts_rejected(demo_db):
    with connection(demo_db) as con:
        instance = find_instance(con, FEED, "C01-0730", "2026-12-01")
        same = ingest_execution(con, instance_id=instance, state="CANCELLED_CONFIRMED", ingest_key="DEMO-EX-003",
                                source_id=DEMO_V02_EXEC_SOURCE, evidence="simulador:ordem-cancelamento-ficticia#003")
        assert same["duplicate"] is True
        assert con.execute("SELECT COUNT(*) FROM trip_executions WHERE instance_id=?", (instance,)).fetchone()[0] == 1
        with pytest.raises(ExecutionError):
            ingest_execution(con, instance_id=instance, state="COMPLETED", ingest_key="DEMO-EX-003",
                             source_id=DEMO_V02_EXEC_SOURCE, evidence="outro")


def test_absence_of_evidence_is_not_cancellation(demo_db):
    with connection(demo_db) as con:
        instance = find_instance(con, FEED, "C01-0800", "2026-12-01")
        with pytest.raises(ExecutionError):
            ingest_execution(con, instance_id=instance, state="CANCELLED_CONFIRMED", ingest_key="k-no-evidence",
                             source_id=DEMO_V02_EXEC_SOURCE)
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("""INSERT INTO trip_executions (instance_id, revision, is_current, state, received_at, source_id,
                           ingest_key) VALUES (?,1,1,'CANCELLED_CONFIRMED','2026-12-01T00:00:00Z',?, 'raw')""",
                        (instance, DEMO_V02_EXEC_SOURCE))
        summary = operations_summary(con, FEED, "2026-12-01")
    assert summary["counts"] == {"COMPLETED": 2, "PARTIAL": 1, "CANCELLED_CONFIRMED": 1, "INDETERMINATE": 0, "NO_EVIDENCE": 4}
    assert (summary["O1"]["numerator"], summary["O1"]["denominator"], summary["O1"]["value"]) == (2, 8, 25.0)
    assert (summary["Q2"]["numerator"], summary["Q2"]["value"]) == (4, 50.0)
    assert summary["O1"]["execution_natures"] == ["SINTETICO"]


def test_c27_passage_references_occurrence_of_the_right_itinerary(demo_db):
    with connection(demo_db) as con:
        execution = con.execute("SELECT execution_id FROM trip_executions WHERE ingest_key='DEMO-EX-001-r2'").fetchone()[0]
        seqs = [r[0] for r in con.execute("""SELECT o.sequence FROM observed_stop_passages p JOIN itinerary_stops o
                USING(itinerary_stop_id) WHERE p.execution_id=? ORDER BY o.sequence""", (execution,))]
        assert seqs == [1, 2, 3, 4, 5]  # PA aparece duas vezes, como ocorrências 1 e 5
        with pytest.raises(ExecutionError, match="repeats"):
            ingest_passage(con, execution_id=execution, ingest_key="x1", source_id=DEMO_V02_EXEC_SOURCE,
                           method="manual", stop_id="PA", actual_arrival="2026-12-01T10:16:40Z")
        other = con.execute("""SELECT o.itinerary_stop_id FROM itinerary_stops o JOIN itinerary_versions i
                               USING(itinerary_version_id) WHERE i.route_id='E55' AND i.feed_id=? LIMIT 1""", (FEED,)).fetchone()[0]
        with pytest.raises(sqlite3.IntegrityError, match="C27"):
            con.execute("""INSERT INTO observed_stop_passages (execution_id, itinerary_stop_id, actual_arrival_utc, method,
                           received_at, source_id, ingest_key) VALUES (?,?,?,?,?,?,?)""",
                        (execution, other, "2026-12-01T10:00:00Z", "manual", "2026-12-01T10:00:00Z", DEMO_V02_EXEC_SOURCE, "fk"))
        model = con.execute("SELECT trip_model_id FROM trip_models WHERE trip_id='C01-0700'").fetchone()[0]
        with pytest.raises(sqlite3.IntegrityError, match="C26"):
            con.execute("INSERT INTO scheduled_stop_times (trip_model_id, itinerary_stop_id, time_kind) VALUES (?,?, 'not_provided')",
                        (model, other))


def test_vehicle_cannot_overlap_two_current_executions(demo_db):
    with connection(demo_db) as con:
        instance = find_instance(con, FEED, "E55-0715", "2026-12-01")
        with pytest.raises(ExecutionError, match="overlaps"):
            ingest_execution(con, instance_id=instance, state="COMPLETED", ingest_key="overlap",
                             source_id=DEMO_V02_EXEC_SOURCE, evidence="sim", vehicle_id="VDEMO-01",
                             actual_start="2026-12-01T10:10:00Z", actual_end="2026-12-01T10:30:00Z")


# ------------------------------------------------------------------ GTFS import (v0.2 fields)
def pack(path, tables):
    with zipfile.ZipFile(path, "w") as archive:
        for name, rows in tables.items():
            buffer = io.StringIO()
            csv.writer(buffer).writerows(rows)
            archive.writestr(name + ".txt", buffer.getvalue())


def real_like_feed(**changes):
    tables = {
        "agency": [["agency_id", "agency_name", "agency_url", "agency_timezone"], ["A", "Agência teste", "https://example.org", "America/New_York"]],
        "routes": [["route_id", "agency_id", "route_short_name", "route_type"], ["r1", "A", "R1", "3"]],
        "stops": [["stop_id", "stop_name", "stop_lat", "stop_lon", "location_type", "parent_station"],
                  ["st", "Estação", "40.0", "-74.0", "1", ""], ["s1", "Um", "40.0", "-74.0", "0", "st"],
                  ["s2", "Dois", "40.009", "-74.0", "0", ""]],
        "shapes": [["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence"], ["sh", "40.0", "-74.0", "1"], ["sh", "40.009", "-74.0", "2"]],
        "trips": [["route_id", "service_id", "trip_id", "shape_id"], ["r1", "wd", "t1", "sh"]],
        "stop_times": [["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence", "pickup_type", "drop_off_type"],
                       ["t1", "23:50:00", "23:50:00", "s1", "1", "0", "1"], ["t1", "24:20:00", "24:20:00", "s2", "2", "1", "0"]],
        "calendar": [["service_id", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "start_date", "end_date"],
                     ["wd", "1", "1", "1", "1", "1", "1", "1", "20260301", "20260331"]],
    }
    tables.update(changes)
    return tables


def test_import_v02_fields_build_domain_and_refuse_synthetic_execution(tmp_path, demo_db):
    archive = tmp_path / "real_like.zip"
    pack(archive, real_like_feed())
    result = import_archive(archive, "feed externo de teste", db_path=demo_db)
    assert result["timezone"] == "America/New_York" and result["itineraries"] == 1 and result["shapes"] == 1
    feed = result["feed_id"]
    with connection(demo_db) as con:
        assert con.execute("SELECT location_type FROM stops WHERE feed_id=? AND stop_id='st'", (feed,)).fetchone()[0] == 1
        rows = con.execute("SELECT cumulative_distance_m FROM itinerary_stops WHERE feed_id=? ORDER BY sequence", (feed,)).fetchall()
        assert rows[0][0] == 0 and rows[1][0] == pytest.approx(1000.75, abs=1.0)
        assert con.execute("SELECT evidence_nature FROM data_sources WHERE feed_id=?", (feed,)).fetchone()[0] == "PLANEJADO"
        out = materialize(con, feed, "2026-03-07", "2026-03-08")
        assert out["created"] == 2
        start, end = con.execute("""SELECT scheduled_start_local, scheduled_end_local FROM scheduled_trip_instances i
                                    JOIN trip_models m USING(trip_model_id) WHERE m.feed_id=? AND service_date='2026-03-07'""",
                                 (feed,)).fetchone()
        assert (start, end) == ("2026-03-07T23:50:00-05:00", "2026-03-08T00:20:00-05:00")
        instance = find_instance(con, feed, "t1", "2026-03-07")
        with pytest.raises(ExecutionError, match="Synthetic execution refused"):
            ingest_execution(con, instance_id=instance, state="COMPLETED", ingest_key="fake-on-real",
                             source_id=DEMO_V02_EXEC_SOURCE, evidence="sim")


@pytest.mark.parametrize("problem", ["parent", "decreasing", "shape", "timezone"])
def test_import_v02_validation_rolls_back(tmp_path, demo_db, problem):
    tables = real_like_feed()
    if problem == "parent":
        tables["stops"][2][5] = "s2"
    elif problem == "decreasing":
        tables["stop_times"][2][1] = tables["stop_times"][2][2] = "23:00:00"
    elif problem == "shape":
        tables["trips"][1][3] = "missing"
    elif problem == "timezone":
        tables["agency"][1][3] = "Mars/Olympus"
    archive = tmp_path / "bad.zip"
    pack(archive, tables)
    with connection(demo_db) as con:
        before = con.execute("SELECT COUNT(*) FROM feeds").fetchone()[0]
    with pytest.raises(GTFSImportError):
        import_archive(archive, "invalid", db_path=demo_db)
    with connection(demo_db) as con:
        assert con.execute("SELECT COUNT(*) FROM feeds").fetchone()[0] == before
        assert con.execute("SELECT COUNT(*) FROM itinerary_versions WHERE feed_id LIKE 'GTFS_%'").fetchone()[0] == 0


def test_feed_without_timezone_cannot_materialize(tmp_path, demo_db):
    tables = real_like_feed()
    del tables["agency"]
    tables["routes"] = [["route_id", "route_short_name", "route_type"], ["r1", "R1", "3"]]
    archive = tmp_path / "no_tz.zip"
    pack(archive, tables)
    feed = import_archive(archive, "sem agency", db_path=demo_db)["feed_id"]
    with connection(demo_db) as con:
        with pytest.raises(MaterializationError, match="fuso"):
            materialize(con, feed, "2026-03-07", "2026-03-07")
        summary = operations_summary(con, feed, "2026-03-07")
    assert summary["O1"]["status"] == "NOT_CALCULABLE" and summary["O1"]["value"] is None


# ------------------------------------------------------------------ provenance and IPTC series
def test_iptc_series_preserved_without_invented_numerators(demo_db):
    with TestClient(app) as client:
        results = client.get("/api/v2/indicators").json()["results"]
    series = {(r["indicator_code"], r["zone_label"], r["period_label"]): r for r in results}
    expected = {("L1", "Sao Paulo municipio", "2023-11"): 95.7, ("L1", "Sao Paulo municipio", "2024-11"): 95.2,
                ("L2", "Sao Paulo municipio", "2023-11"): 65.1, ("L2", "Sao Paulo municipio", "2024-11"): 65.9,
                ("L1", "Parelheiros (distrito)", "2023-11"): 78, ("L1", "Parelheiros (distrito)", "2024-11"): 79,
                ("L1", "Marsilac (distrito)", "2023-11"): 31, ("L1", "Marsilac (distrito)", "2024-11"): 31}
    for key, value in expected.items():
        row = series[key]
        assert row["value"] == value and row["status"] == "PUBLISHED_SECONDARY" and row["evidence_nature"] == "REAL_PUBLICADO"
        assert row["numerator"] is None and row["denominator"] is None and row["sources"]
        assert row["method_parameters"]["comparability_group"] == "IPTC_2023_2024"
    assert series[("L1", "Sao Paulo municipio", "2025-11")]["method_parameters"]["comparability_group"] == "IPTC_2025_metodo_atualizado"
    with connection(demo_db) as con:
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("UPDATE indicator_results SET numerator=1 WHERE status='PUBLISHED_SECONDARY'")


# ------------------------------------------------------------------ migrations
def test_migration_from_v01_database_keeps_data_and_marks_legacy_events(tmp_path):
    db = tmp_path / "v01.sqlite3"
    con = sqlite3.connect(db)
    con.executescript((MIGRATIONS_DIR / "0001_baseline_v01.sql").read_text(encoding="utf-8"))
    con.execute("INSERT INTO feeds VALUES ('OLD','synthetic','antigo',NULL,'2026-11-18','not_assessed','')")
    con.execute("INSERT INTO operational_events (feed_id, trip_id, type, event_at, status, source) VALUES ('OLD',NULL,'note','2026-11-18T10:00:00Z','unknown','manual')")
    con.commit()
    con.close()
    report = migrate(db)
    assert report["baseline_detected"] and report["applied"] == ["0002_v02_dominio.sql", "0003_v03_etl_territorio.sql", "0004_v04_rede_caminhavel_acesso.sql", "0005_v05_governanca.sql", "0006_v07_dados_reais_pontos.sql"]  # v0.2.1→v0.6: migrations aditivas
    assert report["backup"] and Path(report["backup"]).exists()
    backup = sqlite3.connect(report["backup"])
    assert backup.execute("SELECT COUNT(*) FROM operational_events").fetchone()[0] == 1
    backup.close()
    seed(db)
    with connection(db) as con:
        row = con.execute("SELECT reconciliation_status, instance_id FROM operational_events").fetchone()
        assert tuple(row) == ("LEGACY_UNRECONCILED", None)
        assert con.execute("SELECT COUNT(*) FROM data_sources WHERE feed_id='OLD'").fetchone()[0] == 1
        assert {r[0] for r in con.execute("SELECT version FROM schema_migrations")} == {"0001", "0002", "0003", "0004", "0005", "0006"}
    assert migrate(db)["applied"] == []


def test_fresh_database_applies_all_migrations(tmp_path):
    report = migrate(tmp_path / "new.sqlite3")
    assert report["applied"] == ["0001_baseline_v01.sql", *["0002_v02_dominio.sql", "0003_v03_etl_territorio.sql", "0004_v04_rede_caminhavel_acesso.sql", "0005_v05_governanca.sql", "0006_v07_dados_reais_pontos.sql"]]
    assert report["backup"] is None and not report["baseline_detected"]


# ------------------------------------------------------------------ API v2
def test_api_v2_contracts(demo_db):
    with TestClient(app) as client:
        its = client.get(f"/api/v2/feeds/{FEED}/itineraries", params={"route_id": "E55"}).json()
        assert len(its["items"]) == 2 and its["evidence_nature"] == "SINTETICO"
        detail = client.get(f"/api/v2/itineraries/{its['items'][0]['itinerary_version_id']}").json()
        assert detail["shape"] and detail["stops"][0]["cumulative_distance_m"] == 0 and detail["unit"] == "m"
        loop = client.get(f"/api/v2/feeds/{FEED}/itineraries", params={"route_id": "C01"}).json()["items"][0]
        assert client.get(f"/api/v2/itineraries/{loop['itinerary_version_id']}").json()["stops"][0]["repeated_stop"] is True
        models = client.get(f"/api/v2/feeds/{FEED}/trip-models", params={"route_id": "E55"}).json()["items"]
        night = next(m for m in models if m["trip_id"] == "E55-N2440")
        assert night["end_service_time"] == "25:10:00"
        times = client.get(f"/api/v2/trip-models/{night['trip_model_id']}/stop-times").json()
        assert [t["time_kind"] for t in times][2] == "approximate"
        day = client.get(f"/api/v2/feeds/{FEED}/instances", params={"service_date": "2026-12-01"}).json()
        assert len(day["items"]) == 8 and day["timezone"] == "America/Sao_Paulo"
        states = {i["trip_id"]: i["execution_state"] for i in day["items"]}
        assert states["C01-0800"] == "NO_EVIDENCE" and states["C01-0730"] == "CANCELLED_CONFIRMED"
        assert next(i for i in day["items"] if i["trip_id"] == "E55-N2440")["crosses_midnight"] is True
        page = client.get(f"/api/v2/feeds/{FEED}/instances", params={"service_date": "2026-12-01", "limit": 3, "offset": 3}).json()
        assert [i["trip_id"] for i in page["items"]] == [i["trip_id"] for i in day["items"]][3:6]
        night_only = client.get(f"/api/v2/feeds/{FEED}/instances", params={"service_date": "2026-12-01", "hour_from": 24}).json()
        assert [i["trip_id"] for i in night_only["items"]] == ["E55-N2440"]
        inst = next(i for i in day["items"] if i["trip_id"] == "C01-0700")
        info = client.get(f"/api/v2/instances/{inst['instance_id']}").json()
        assert len(info["revisions"]) == 2 and info["execution_state"] == "COMPLETED"
        assert info["stops"][4]["observed"]["arrival_utc"] == "2026-12-01T10:16:40Z"
        ops = client.get(f"/api/v2/feeds/{FEED}/operations", params={"service_date": "2026-12-01"}).json()
        assert ops["O1"]["value"] == 25.0
        empty = client.get(f"/api/v2/feeds/{FEED}/operations", params={"service_date": "2027-01-15"}).json()
        assert empty["O1"]["status"] == "NOT_CALCULABLE"
        quality = client.get(f"/api/v2/feeds/{FEED}/quality").json()
        assert quality["stop_occurrences"] == 17 and quality["stop_times_not_provided"] == 1
        assert client.post(f"/api/v2/feeds/{FEED}/materialize", json={"date_from": "2026-12-01", "date_to": "2026-12-02"}).json()["created"] == 0
        assert client.post(f"/api/v2/feeds/{FEED}/materialize", json={"date_from": "2026-12-01", "date_to": "2027-12-02"}).status_code == 422
        assert len(client.get("/api/v2/classes").json()) == 34 and len(client.get("/api/v2/rules").json()) == 16
        assert {s["evidence_nature"] for s in client.get("/api/v2/sources").json()} >= {"REAL_PUBLICADO", "SINTETICO", "PROXY_DERIVADO"}
        for url in [f"/api/v2/feeds/unknown/itineraries", "/api/v2/itineraries/none", "/api/v2/instances/999999",
                    "/api/v2/trip-models/none/stop-times"]:
            assert client.get(url).status_code == 404, url
        assert client.get(f"/api/v2/feeds/{FEED}/instances", params={"service_date": "2026-02-30"}).status_code == 422
