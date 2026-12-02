"""Idempotent bootstrap: published indicators (REAL_PUBLICADO), the v0.1 synthetic lab, the v0.2 synthetic
operational demo (C07/C09/C11/C27) and backfill of the v0.2 domain for snapshots imported before it."""
from __future__ import annotations
import csv
import json
from datetime import datetime, timezone
from pathlib import Path

from .db import connection, init_db
from .execution import find_instance, ingest_execution, ingest_passage
from .gtfs import load_directory
from .indicators import ensure_registry
from .itinerary import build_domain
from .materialize import materialize

ROOT = Path(__file__).resolve().parents[2]
DEMO_FEED_ID = "DEMO_2026_FAKE"
DEMO_V02_FEED_ID = "DEMO_V02_SINTETICO"
DEMO_V02_EXEC_SOURCE = "SRC_DEMO_V02_EXEC_SIM"
DEMO_V02_WINDOW = ("2026-12-01", "2026-12-31")
DEMO_TERRITORY, DEMO_ZONE_VERSION, DEMO_NETWORK = "DEMO", "demo-v0.4", "DEMO_WALK_V04"


def _seed_v01_lab(con, now):
    con.execute("""INSERT INTO feeds (feed_id, source_type, source_name, source_url, imported_at, license_status, note,
                   timezone, timezone_origin) VALUES (?,?,?,?,?,?,?,?,?)""",
                (DEMO_FEED_ID, "synthetic", "Cidade Exemplo - rede inventada", None, now, "original_demo",
                 "Dados totalmente fictícios: não representam linhas, pontos ou população de São Paulo",
                 "America/Sao_Paulo", "synthetic_fixture"))
    for table in ("routes", "stops", "trips", "stop_times", "calendar", "calendar_dates", "zones"):
        with (ROOT / "datasets" / "demo" / f"{table}.csv").open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                row["feed_id"] = DEMO_FEED_ID
                cols = list(row)
                con.execute(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join(['?'] * len(cols))})",
                            tuple(row.values()))


def _ensure_feed_sources(con):
    """C19 for every feed (backfill for snapshots imported by v0.1/v0.2.0)."""
    for feed in con.execute("""SELECT f.* FROM feeds f WHERE NOT EXISTS
                               (SELECT 1 FROM data_sources d WHERE d.feed_id=f.feed_id AND d.source_id='SRC_'||f.feed_id)""").fetchall():
        nature = "SINTETICO" if feed["source_type"] == "synthetic" else "PLANEJADO"
        con.execute("""INSERT INTO data_sources (source_id, producer, title, origin, collected_at, version, license,
                       evidence_nature, coverage, feed_id, note) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                    (f"SRC_{feed['feed_id']}", feed["source_name"], f"GTFS Schedule — {feed['source_name']}",
                     "snapshot local", feed["imported_at"], feed["feed_id"], feed["license_status"], nature,
                     "snapshot completo", feed["feed_id"], "Registro criado na migração v0.2 a partir de feeds"))


def _seed_v02_demo(con, now):
    load_directory(con, ROOT / "datasets" / "demo_v02", DEMO_V02_FEED_ID,
                   "SIGTP demo v0.2 — rede e operação inventadas", synthetic=True, license_status="original_demo",
                   note="Demonstração offline determinística (C07/C09/C11/C27). Totalmente sintética.")
    con.execute("""INSERT INTO data_sources (source_id, producer, title, origin, collected_at, license, evidence_nature,
                   coverage, feed_id, note) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (DEMO_V02_EXEC_SOURCE, "SIGTP (simulador)", "Execuções e passagens simuladas — namespace demo",
                 "datasets/demo_v02/simulated_*.csv", now, "original_projeto", "SINTETICO",
                 "dia de serviço 2026-12-01", DEMO_V02_FEED_ID, "Simulador explícito; nunca aplicado a feed real"))
    for vehicle in ("VDEMO-01", "VDEMO-02"):
        con.execute("INSERT INTO vehicles VALUES (?,?,?,?,?,?)",
                    (vehicle, DEMO_V02_FEED_ID, vehicle, None, None, DEMO_V02_EXEC_SOURCE))
    materialize(con, DEMO_V02_FEED_ID, *DEMO_V02_WINDOW, actor="seed")
    keys = {}
    folder = ROOT / "datasets" / "demo_v02"
    with (folder / "simulated_executions.csv").open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            instance = find_instance(con, DEMO_V02_FEED_ID, row["trip_id"], row["service_date"])
            result = ingest_execution(con, instance_id=instance, state=row["state"], ingest_key=row["ingest_key"],
                                      source_id=DEMO_V02_EXEC_SOURCE, actual_start=row["actual_start"] or None,
                                      actual_end=row["actual_end"] or None, vehicle_id=row["vehicle_id"] or None,
                                      reason=row["reason"] or None, evidence=row["evidence"] or None,
                                      received_at=row["received_at"], quality="simulated", actor="seed")
            keys[row["ingest_key"]] = result["execution_id"]
    with (folder / "simulated_passages.csv").open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            ingest_passage(con, execution_id=keys[row["execution_ingest_key"]], ingest_key=row["ingest_key"],
                           source_id=DEMO_V02_EXEC_SOURCE, method="simulated_manual_log", sequence=int(row["sequence"]),
                           actual_arrival=row["actual_arrival"] or None, actual_departure=row["actual_departure"] or None,
                           precision_s=int(row["precision_s"]), received_at="2026-12-02T05:00:00Z", quality="simulated")


def seed(path=None):
    init_db(path)
    now = datetime.now(timezone.utc).isoformat()
    with connection(path) as con:
        con.execute("BEGIN IMMEDIATE")
        created = []
        if not con.execute("SELECT 1 FROM feeds WHERE feed_id=?", (DEMO_FEED_ID,)).fetchone():
            _seed_v01_lab(con, now)
            created.append(DEMO_FEED_ID)
        with (ROOT / "datasets" / "observed" / "sptrans_indicators_2023_2025.csv").open(encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                con.execute("""INSERT OR IGNORE INTO provenance (dataset_id,classification,title,reference_period,producer,
                               source_url,method,limitations,checked_at) VALUES(?,?,?,?,?,?,?,?,?)""",
                            (row["source_id"], "observed_official", row["dataset_title"], row["period"], "SPTrans",
                             row["source_url"], row["method_id"], row["limitations"], now))
                con.execute("""INSERT OR IGNORE INTO published_indicators (code,period,region,value,unit,method_id,
                               source_id,note) VALUES(?,?,?,?,?,?,?,?)""",
                            (row["code"], row["period"], row["region"], float(row["value"]), row["unit"],
                             row["method_id"], row["source_id"], row["note"]))
        _ensure_feed_sources(con)
        ensure_registry(con)
        for feed in con.execute("""SELECT feed_id FROM feeds f WHERE NOT EXISTS
                                   (SELECT 1 FROM itinerary_versions i WHERE i.feed_id=f.feed_id)""").fetchall():
            build_domain(con, feed["feed_id"], f"SRC_{feed['feed_id']}")
        if not con.execute("SELECT 1 FROM feeds WHERE feed_id=?", (DEMO_V02_FEED_ID,)).fetchone():
            _seed_v02_demo(con, now)
            created.append(DEMO_V02_FEED_ID)
        if created:
            con.execute("INSERT INTO audit_log(event,target,happened_at,actor,detail) VALUES(?,?,?,?,?)",
                        ("bootstrap", ",".join(created), now, "seed",
                         json.dumps({"real_indicator_source": "SPTrans RIA 2023-2025 (transcrito)", "demo": "invented"})))
    _seed_v04_territory(path)


def _seed_v04_territory(path):
    """Synthetic territory (C03/C28) and walk network (C21/C29) through the ETL loaders, then A1/A2/A3 results."""
    from .access import evaluate, persist
    from .territory import load_population, load_zones
    from .walknet import load_walk_network
    with connection(path) as con:
        if con.execute("SELECT 1 FROM walk_networks WHERE network_id=?", (DEMO_NETWORK,)).fetchone():
            return
        for source_id, title in (("SRC_DEMO_V04_TERRITORIO", "Zonas e população sintéticas (grade 200 m)"),
                                 ("SRC_DEMO_V04_REDE", "Rede caminhável sintética (grade 100 m, rio fictício)")):
            con.execute("""INSERT OR IGNORE INTO data_sources (source_id, producer, title, origin, license, evidence_nature,
                           coverage, note) VALUES (?,?,?,?,?,'SINTETICO',?,?)""",
                        (source_id, "SIGTP (demonstração)", title, "datasets/demo_v04", "original_projeto",
                         "território fictício DEMO", "Inventado para exercitar C03/C28/C21/C29/C17; não é São Paulo"))
    folder = ROOT / "datasets" / "demo_v04"
    load_zones(folder / "zones.geojson", territory=DEMO_TERRITORY, level="grid", version=DEMO_ZONE_VERSION,
               source_id="SRC_DEMO_V04_TERRITORIO", grid_year=2026, db=path)
    load_population(folder / "population.csv", territory=DEMO_TERRITORY, version=DEMO_ZONE_VERSION,
                    source_id="SRC_DEMO_V04_TERRITORIO", reference_year=2026, db=path)
    load_walk_network(folder / "walk_network.geojson", network_id=DEMO_NETWORK, territory=DEMO_TERRITORY,
                      version="demo-v0.4", source_id="SRC_DEMO_V04_REDE", db=path)
    base = dict(territory=DEMO_TERRITORY, zone_version=DEMO_ZONE_VERSION, network_id=DEMO_NETWORK, feed_id=DEMO_V02_FEED_ID)
    with connection(path) as con:
        con.execute("BEGIN IMMEDIATE")
        for day in ("2026-12-01", "2026-12-05"):
            persist(con, evaluate(con, service_date=day, **base))
        persist(con, evaluate(con, service_date="2026-12-01", hour_from=7, hour_to=9, **base))


if __name__ == "__main__":
    seed()
    print("Database migrated and seeded: published indicators (transcribed) kept apart from synthetic demos.")
