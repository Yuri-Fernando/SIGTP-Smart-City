"""Acceptance tests of v0.3 (ETL, territory, Olho Vivo), v0.4 (walk network, access, metrics),
v0.5 (governance, RBAC) and v0.6 (scenario, forecast harness)."""
import csv
import io
import json
import sqlite3
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sigtp import access, governance as gov, opsmetrics
from sigtp.api import app
from sigtp.db import connection
from sigtp.etl import q1_completeness, run_gtfs_etl
from sigtp.forecast import ForecastError, evaluate_baselines
from sigtp.olhovivo import OlhoVivoClient, OlhoVivoError, parse_positions, store_positions
from sigtp.scenario import frequency_scenario
from sigtp.territory import TerritoryError, load_population, load_zones, ring_metrics
from sigtp.walknet import WalkGraph

ROOT = Path(__file__).resolve().parents[2]
BASE = dict(territory="DEMO", zone_version="demo-v0.4", network_id="DEMO_WALK_V04", feed_id="DEMO_V02_SINTETICO")
DEMO_ZIP = ROOT / "datasets" / "demo" / "demo_v02_gtfs_sintetico.zip"


# ------------------------------------------------------------------ v0.3 ETL
def test_etl_raw_manifest_curated_and_idempotent(demo_db):
    first = run_gtfs_etl(DEMO_ZIP, "ZIP demo v0.2", "confirmed_redistributable", synthetic=True, db=demo_db)
    assert first["status"] == "CURATED" and first["feed_id"].startswith("GTFS_")
    raw = demo_db.parent / "raw" / f"{first['sha256']}.zip"
    assert raw.exists() and (demo_db.parent / "manifests" / f"{first['sha256']}.json").exists()
    again = run_gtfs_etl(DEMO_ZIP, "ZIP demo v0.2", "confirmed_redistributable", synthetic=True, db=demo_db)
    assert again["status"] == "ALREADY_CURATED" and again["feed_id"] == first["feed_id"]
    with connection(demo_db) as con:
        manifest = json.loads(con.execute("SELECT manifest_json FROM etl_runs WHERE run_id=?", (first["run_id"],)).fetchone()[0])
        assert manifest["files"]["stops.txt"]["rows"] == 8 and len(manifest["files"]["stops.txt"]["sha256"]) == 64
        q1 = [r for r in q1_completeness(con) if r["run_id"] == first["run_id"]][0]
    assert q1["value"] == 100.0 and q1["result_status"] == "CALCULATED"


def test_etl_quarantines_invalid_snapshot_without_curating(tmp_path, demo_db):
    bad = tmp_path / "bad.zip"
    with zipfile.ZipFile(DEMO_ZIP) as src, zipfile.ZipFile(bad, "w") as dst:
        for name in src.namelist():
            data = src.read(name)
            if name == "trips.txt":
                data = data.replace(b"SH_E550", b"SH_INEXISTENTE")
            dst.writestr(name, data)
    with connection(demo_db) as con:
        feeds = con.execute("SELECT COUNT(*) FROM feeds").fetchone()[0]
    out = run_gtfs_etl(bad, "inválido", db=demo_db)
    assert out["status"] == "QUARANTINED" and "shape_id" in out["reason"]
    with connection(demo_db) as con:
        assert con.execute("SELECT COUNT(*) FROM feeds").fetchone()[0] == feeds
        assert con.execute("SELECT COUNT(*) FROM etl_quarantine WHERE run_id=?", (out["run_id"],)).fetchone()[0] == 1


def test_territory_loaders_quarantine_and_metrics(tmp_path, demo_db):
    lat0, lon0 = -23.0, -46.0
    d = 200 / 111194.93
    dl = d / 0.92050485
    square = [[lon0, lat0], [lon0 + dl, lat0], [lon0 + dl, lat0 + d], [lon0, lat0 + d], [lon0, lat0]]
    area, lat, lon = ring_metrics(square)
    assert area == pytest.approx(40000, rel=0.01) and lat == pytest.approx(lat0 + d / 2, abs=1e-6)
    with pytest.raises(TerritoryError):
        ring_metrics(square[:-1])
    bad = tmp_path / "zones.geojson"
    bad.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"code": "A", "name": "ok"}, "geometry": {"type": "Polygon", "coordinates": [square]}},
        {"type": "Feature", "properties": {"code": "B", "name": "aberta"}, "geometry": {"type": "Polygon", "coordinates": [square[:-1]]}}]}))
    with connection(demo_db) as con:
        con.execute("INSERT INTO data_sources (source_id, producer, title, evidence_nature) VALUES ('SRC_T','t','t','SINTETICO')")
    assert load_zones(bad, territory="T", level="grid", version="1", source_id="SRC_T", db=demo_db)["status"] == "QUARANTINED"
    good = tmp_path / "good.geojson"
    good.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"code": "A", "name": "ok"}, "geometry": {"type": "Polygon", "coordinates": [square]}}]}))
    assert load_zones(good, territory="T", level="grid", version="1", source_id="SRC_T", db=demo_db)["status"] == "CURATED"
    pop = tmp_path / "pop.csv"
    pop.write_text("zone_code,dimension,category,eligible_population,allocation_method\nA,total,feminino,10,x\n", encoding="utf-8")
    assert load_population(pop, territory="T", version="1", source_id="SRC_T", reference_year=2026, db=demo_db)["status"] == "QUARANTINED"
    pop.write_text("zone_code,dimension,category,eligible_population,allocation_method\nA,total,total,10,x\nA,sexo,feminino,5,x\n", encoding="utf-8")
    assert load_population(pop, territory="T", version="1", source_id="SRC_T", reference_year=2026, db=demo_db)["rows"] == 2


class FakeTransport:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def request(self, method, url):
        self.calls.append((method, url))
        return self.responses.pop(0)


PAYLOAD = {"hr": "10:00", "l": [{"c": "8000-10", "vs": [
    {"p": 11111, "a": True, "ta": "2026-12-01T13:00:00Z", "py": -23.55, "px": -46.63},
    {"p": 22222, "a": False, "ta": "2026-12-01T13:00:05Z", "py": 999, "px": -46.63}]}]}


def test_olhovivo_blocked_without_token_and_robust_with_fake_transport(demo_db):
    blocked = OlhoVivoClient(token="", transport=FakeTransport([]))
    assert blocked.status() == "BLOCKED_BY_CONFIGURATION"
    with pytest.raises(OlhoVivoError, match="BLOCKED_BY_CONFIGURATION"):
        blocked.positions()
    sleeps = []
    transport = FakeTransport([(200, b"true"), (500, b""), (200, json.dumps(PAYLOAD).encode())])
    client = OlhoVivoClient(token="t0k", transport=transport, sleep=sleeps.append, clock=lambda: 1000.0, min_interval_s=0)
    payload = client.positions()
    assert client.status() == "AUTHENTICATED" and sleeps == [1] and transport.calls[0][0] == "POST"
    assert client.positions() is payload and len(transport.calls) == 3  # cache
    records = parse_positions(payload)
    assert len(records) == 1 and records[0]["vehicle_ref"] == "11111"  # invalid latitude discarded
    with connection(demo_db) as con:
        with pytest.raises(OlhoVivoError):
            store_positions(con, records, "SRC_DEMO_V02_EXEC_SIM")
        con.execute("INSERT INTO data_sources (source_id, producer, title, evidence_nature) VALUES ('SRC_AVL','x','x','REAL_OBSERVADO')")
        assert store_positions(con, records, "SRC_AVL")["inserted"] == 1
        assert store_positions(con, records, "SRC_AVL")["duplicates"] == 1
    with pytest.raises(OlhoVivoError, match="negado"):
        OlhoVivoClient(token="x", transport=FakeTransport([(401, b"")]), sleep=lambda s: None).authenticate()


# ------------------------------------------------------------------ v0.4 walk network and access
def test_walk_network_topology_and_hand_calculated_path(demo_db):
    with connection(demo_db) as con:
        net = con.execute("SELECT * FROM walk_networks WHERE network_id='DEMO_WALK_V04'").fetchone()
        assert net["components"] == 2 and json.loads(net["topology_report"])["barrier_segments"] == 30
        graph = WalkGraph(con, "DEMO_WALK_V04")
        origin, _ = graph.snap(-23.56, -46.65, 5)
        dist = graph.distances({origin: 0.0}, 450)
        far = max(dist.values())
        assert far <= 450 and len(dist) > 10


def test_a1_walk_vs_straight_line_with_hand_checked_zones(demo_db):
    with connection(demo_db) as con:
        weekday = access.evaluate(con, service_date="2026-12-01", **BASE)
        saturday = access.evaluate(con, service_date="2026-12-05", **BASE)
    zones = {z["code"]: z for z in weekday["zones"]}
    assert zones["Z0602"]["status"] == "REACHED" and zones["Z0602"]["walk_m"] == pytest.approx(414.1, abs=1.0)
    assert zones["Z0504"]["status"] == "NOT_REACHED" and zones["Z0504"]["straight_line_within"] is True  # rio fictício
    assert zones["ZFAR"]["status"] == "NOT_ALLOCABLE"
    assert weekday["status"] == "CALCULATED" and weekday["evidence_nature"] == "SINTETICO"
    assert weekday["value"] < weekday["straight_line_comparison"]["value"]
    assert saturday["value"] < weekday["value"] and saturday["stops_with_service"] == 4
    assert weekday["numerator"] <= weekday["denominator"] and weekday["not_allocable"] == 500
    assert weekday["value"] == pytest.approx(100 * weekday["numerator"] / weekday["denominator"], abs=0.01)


def test_a2_a3_strata_sensitivity_and_persistence(demo_db):
    with connection(demo_db) as con:
        a1 = access.evaluate(con, service_date="2026-12-01", **BASE)
        a2 = access.evaluate(con, service_date="2026-12-01", hour_from=7, hour_to=9, **BASE)
        a3 = access.equity_gap(con, group="periferia", reference="referencia", service_date="2026-12-01", **BASE)
        female = access.evaluate(con, service_date="2026-12-01", dimension="sexo", category="feminino", **BASE)
        missing = access.evaluate(con, service_date="2026-12-01", dimension="idade", category="0-14", **BASE)
        sens = access.sensitivity(con, service_date="2026-12-01", **BASE)
        rid = access.persist(con, a1)
        assert access.persist(con, a1) == rid
        roles = {r[0] for r in con.execute("SELECT role FROM indicator_result_sources WHERE result_id=?", (rid,))}
    assert a2["indicator_code"] == "A2" and a2["value"] <= a1["value"]
    assert a3["value"] == pytest.approx(a3["group"]["A1"] - a3["reference"]["A1"], abs=0.01) and a3["value"] < 0
    assert female["denominator"] == pytest.approx(0.52 * a1["denominator"], rel=0.01)
    assert missing["status"] == "NOT_CALCULABLE" and missing["value"] is None
    assert [s["value"] for s in sens] == sorted(s["value"] for s in sens)
    assert {"oferta", "rede", "população/território"} <= roles


def test_operational_metrics_hand_calculated(demo_db):
    assert opsmetrics.nearest_rank([3, 1, 2, 4], 50) == 2 and opsmetrics.nearest_rank([3, 1, 2, 4], 90) == 4
    assert opsmetrics.nearest_rank([], 50) is None
    with connection(demo_db) as con:
        o4 = opsmetrics.duration_o4(con, BASE["feed_id"], "2026-12-01")
        o2 = opsmetrics.punctuality_o2(con, BASE["feed_id"], "2026-12-01")
        o3 = opsmetrics.headway_o3(con, BASE["feed_id"], "2026-12-01")
        a5 = opsmetrics.frequency_a5(con, BASE["feed_id"], "2026-12-01", 6, 9)
        empty = opsmetrics.duration_o4(con, BASE["feed_id"], "2026-12-25")
        q3 = opsmetrics.auditability_q3(con)
    assert (o4["p50"], o4["p90"], o4["n"]) == (16.17, 31.5, 2)
    assert (o2["numerator"], o2["denominator"], o2["delay_p50_min"]) == (3, 3, 0.33)
    assert o2["tolerance_status"] == "PARAMETRO_DE_DEMONSTRACAO_NAO_APROVADO"
    assert o3["status"] == "CALCULATED" and o3["unpaired_pairs"] > 0
    pa = next(i for i in a5["items"] if i["route_id"] == "C01" and i["stop_id"] == "PA")
    assert (pa["planned_departures"], pa["observed_departures"]) == (3, 1)
    assert empty["status"] == "NOT_CALCULABLE"
    assert q3["status"] == "CALCULATED" and q3["value"] == 100.0


def test_analytics_api_and_exports(demo_db):
    q = {**BASE, "service_date": "2026-12-01"}
    with TestClient(app) as client:
        assert client.get("/api/v2/access", params=q).json()["indicator_code"] == "A1"
        geo = client.get("/api/v2/access/export", params=q).json()
        assert len(geo["features"]) == 181 and geo["provenance"]["evidence_nature"] == "SINTETICO"
        text = client.get("/api/v2/access/export", params={**q, "format": "csv"}).text
        assert next(csv.reader(io.StringIO(text)))[:3] == ["code", "status", "walk_m"]
        assert len(client.get("/api/v2/territory/DEMO/zones.geojson").json()["features"]) == 181
        assert client.get("/api/v2/walk-networks/DEMO_WALK_V04.geojson").status_code == 200
        assert client.get("/api/v2/feeds/DEMO_V02_SINTETICO/metrics", params={"service_date": "2026-12-01"}).json()["O4"]["n"] == 2
        assert client.get("/api/v2/integrations/olhovivo").json()["status"] in ("BLOCKED_BY_CONFIGURATION", "CONFIGURED")
        assert client.get("/api/v2/etl/runs").json()["runs"]
        assert client.get("/api/v2/access", params={**q, "threshold_m": 5000}).status_code == 422
        assert client.get("/api/v2/forecast/baselines", params={"feed_id": "DEMO_V02_SINTETICO"}).json()["status"] == "INSUFFICIENT_DATA"


# ------------------------------------------------------------------ v0.5 governance
@pytest.fixture
def actors(demo_db):
    with connection(demo_db) as con:
        return {role: gov.create_actor(con, f"Ator {role}", role) for role in gov.ROLES}


def h(actors, role):
    return {"X-API-Key": actors[role]["api_key"]}


def test_keys_are_hashed_and_revocable(demo_db, actors):
    with connection(demo_db) as con:
        stored = con.execute("SELECT key_hash, key_id FROM api_keys WHERE actor_id=?", (actors["gestor"]["actor_id"],)).fetchone()
        assert actors["gestor"]["api_key"].split("_", 2)[2] not in stored["key_hash"]
        assert gov.authenticate(con, actors["gestor"]["api_key"])["role"] == "gestor"
        assert gov.authenticate(con, actors["gestor"]["api_key"] + "x") is None
        gov.revoke_key(con, stored["key_id"])
        assert gov.authenticate(con, actors["gestor"]["api_key"]) is None


def test_full_workflow_p07_to_p10_with_rbac(demo_db, actors):
    with TestClient(app) as c:
        body = {"scope": "Ponto PB", "type": "barreira_acessibilidade", "description": "Rampa obstruída (relato fictício)"}
        assert c.post("/api/v2/occurrences", json=body).status_code == 401
        occ = c.post("/api/v2/occurrences", json=body, headers=h(actors, "cidadao")).json()
        assert occ["protocol"].startswith("OC-")
        assert c.post(f"/api/v2/occurrences/{occ['occurrence_id']}/status", json={"status": "TRIAGED"}, headers=h(actors, "cidadao")).status_code == 403
        assert c.post(f"/api/v2/occurrences/{occ['occurrence_id']}/status", json={"status": "CLOSED"}, headers=h(actors, "atendimento")).status_code == 422
        assert c.post(f"/api/v2/occurrences/{occ['occurrence_id']}/status", json={"status": "TRIAGED"}, headers=h(actors, "atendimento")).status_code == 200
        action = c.post("/api/v2/actions", headers=h(actors, "planejamento"), json={
            "objective": "Desobstruir rampa", "responsible_id": actors["operadora"]["actor_id"], "acceptance_criteria": "Rampa livre e vistoriada",
            "due_date": "2026-12-20", "occurrence_id": occ["occurrence_id"]}).json()
        aid = action["action_id"]
        assert c.post(f"/api/v2/actions/{aid}/decision", json={"decision": "APPROVED", "justification": "ok ok"}, headers=h(actors, "operadora")).status_code == 403
        assert c.post(f"/api/v2/actions/{aid}/start", headers=h(actors, "operadora")).status_code == 422  # ainda não aprovada
        assert c.post(f"/api/v2/actions/{aid}/decision", json={"decision": "APPROVED", "justification": "Risco à acessibilidade"}, headers=h(actors, "gestor")).status_code == 200
        assert c.post(f"/api/v2/actions/{aid}/start", headers=h(actors, "operadora")).status_code == 200
        assert c.post(f"/api/v2/actions/{aid}/complete", headers=h(actors, "operadora")).status_code == 422  # sem evidência
        assert c.post("/api/v2/evidences", headers=h(actors, "operadora"), json={"owner_kind": "action", "owner_id": aid, "kind": "foto",
                                                                              "uri": "local://evidencia-ficticia.jpg"}).status_code == 200
        assert c.post(f"/api/v2/actions/{aid}/complete", headers=h(actors, "operadora")).status_code == 200
        assert c.post(f"/api/v2/actions/{aid}/verify", json={"result": "tentativa indevida"}, headers=h(actors, "operadora")).status_code == 403
        assert c.post(f"/api/v2/actions/{aid}/verify", json={"result": "Critério atendido"}, headers=h(actors, "analista")).json()["status"] == "VERIFIED"
        g1 = c.get("/api/v2/indicators/g1", params={"period_start": "2026-12-01", "period_end": "2026-12-31"}).json()
        assert (g1["numerator"], g1["denominator"]) == (1, 1)
        summary = c.get("/api/v2/occurrences/summary").json()
        assert summary["cells"][0]["count"] == "<3"
        assert c.get("/api/v2/occurrences", headers=h(actors, "cidadao")).status_code == 403
        assert len(c.get("/api/v2/occurrences", headers=h(actors, "gestor")).json()) == 1


def test_separation_of_duties_and_db_checks(demo_db, actors):
    with connection(demo_db) as con:
        analista = gov.authenticate(con, actors["analista"]["api_key"])
        planner = gov.authenticate(con, actors["planejamento"]["api_key"])
        occ = gov.create_occurrence(con, gov.authenticate(con, actors["atendimento"]["api_key"]), scope="x", type="outro", description="teste")
        action = gov.create_action(con, planner, objective="o", responsible_id=planner["actor_id"], acceptance_criteria="c",
                                   due_date="2026-12-31", occurrence_id=occ["occurrence_id"])
        con.execute("UPDATE improvement_actions SET decision='APPROVED', decision_justification='j', decided_by=?, status='DONE', completed_by=? WHERE action_id=?",
                    (actors["gestor"]["actor_id"], analista["actor_id"], action["action_id"]))
        with pytest.raises(gov.GovernanceError, match="separação"):
            gov.verify_action(con, analista, action["action_id"], "r")
        with pytest.raises(sqlite3.IntegrityError):
            con.execute("UPDATE improvement_actions SET decision='REJECTED', decision_justification=NULL WHERE action_id=?", (action["action_id"],))
        with pytest.raises(gov.GovernanceError):
            gov.create_action(con, planner, objective="o", responsible_id="x", acceptance_criteria="c", due_date="2026-12-31")


def test_assessments_a4_and_authenticated_execution(demo_db, actors):
    with TestClient(app) as c:
        before = c.get("/api/v2/indicators/a4", params={"feed_id": BASE["feed_id"], "on_date": "2026-12-10"}).json()
        assert before["status"] == "NOT_CALCULABLE"
        for stop, ok in (("PA", True), ("PB", False)):
            r = c.post("/api/v2/assessments", headers=h(actors, "analista"), json={"feed_id": BASE["feed_id"], "stop_id": stop,
                       "assessed_on": "2026-12-02", "checklist": {"rampa": True, "piso_tatil": ok}})
            assert r.status_code == 200
        a4 = c.get("/api/v2/indicators/a4", params={"feed_id": BASE["feed_id"], "on_date": "2026-12-10"}).json()
        assert (a4["value"], a4["inspection_rate"]["assessed"], a4["inspection_rate"]["active"]) == (50.0, 2, 8)
        with connection(demo_db) as con:
            instance = con.execute("""SELECT i.instance_id FROM scheduled_trip_instances i JOIN trip_models m USING(trip_model_id)
                                      WHERE m.trip_id='C01-0800' AND i.service_date='2026-12-02'""").fetchone()[0]
        payload = {"instance_id": instance, "state": "COMPLETED", "ingest_key": "api-1", "source_id": "SRC_DEMO_V02_EXEC_SIM",
                   "evidence": "simulador:api"}
        assert c.post("/api/v2/executions", json=payload, headers=h(actors, "atendimento")).status_code == 403
        assert c.post("/api/v2/executions", json=payload, headers=h(actors, "operadora")).json()["revision"] == 1


def test_rate_limiter_sliding_window():
    now = [0.0]
    limiter = gov.RateLimiter(limit=2, window_s=10, clock=lambda: now[0])
    assert limiter.check("k") and limiter.check("k") and not limiter.check("k")
    now[0] = 11
    assert limiter.check("k")


# ------------------------------------------------------------------ v0.6 scenario and forecast
def test_frequency_scenario_is_simulation_within_fleet(demo_db):
    with connection(demo_db) as con:
        before = con.execute("SELECT COUNT(*) FROM scheduled_trip_instances").fetchone()[0]
        out = frequency_scenario(con, fleet_max=8, service_date="2026-12-01", **BASE)
        zero = frequency_scenario(con, fleet_max=0, service_date="2026-12-01", **BASE)
        weighted = frequency_scenario(con, fleet_max=8, service_date="2026-12-01", equity_weight=2.0, **BASE)
        after = con.execute("SELECT COUNT(*) FROM scheduled_trip_instances").fetchone()[0]
    assert out["label"] == "SIMULACAO" and out["vehicles_used"] <= 8 and before == after
    scores = [p["score"] for p in out["pareto_frontier"]]
    assert scores == sorted(scores) and zero["score"] == 0
    assert weighted["score"] >= out["score"]
    with connection(demo_db) as con, pytest.raises(ValueError):
        frequency_scenario(con, fleet_max=-1, service_date="2026-12-01", **BASE)


def test_forecast_harness_only_baselines_and_guards():
    weekly = [(f"2026-{1 + d // 28:02d}-{1 + d % 28:02d}", [10, 12, 14, 16, 18, 6, 4][d % 7]) for d in range(56)]
    with pytest.raises(ForecastError):
        evaluate_baselines(weekly, nature="SINTETICO")
    assert evaluate_baselines(weekly[:10], nature="REAL_OBSERVADO")["status"] == "INSUFFICIENT_DATA"
    out = evaluate_baselines(weekly, nature="SINTETICO", allow_synthetic=True)
    assert out["status"] == "EVALUATED" and out["baselines"]["seasonal_naive"]["mae"] == 0
    assert out["baselines"]["naive"]["mae"] > 0 and out["best_baseline"] == "seasonal_naive"
    with pytest.raises(ForecastError):
        evaluate_baselines(list(reversed(weekly)), nature="REAL_OBSERVADO")
