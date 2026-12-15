"""v0.7: spatial index, reference stops, cadastral access (A1C / L1R) — with synthetic fixtures only.
Real-data runs are reproduced by scripts/prepare_*.py + sigtp_cli.py and documented in docs/17_DADOS_REAIS.md."""
import json
import random

import pytest

from sigtp import cadastral
from sigtp.db import connection
from sigtp.geo import haversine_m
from sigtp.walknet import WalkGraph

BASE = dict(territory="DEMO", zone_version="demo-v0.4")
NETWORK = "DEMO_WALK_V04"
SRC = "SRC_TEST_STOPS"
STOPS = {"PA": (-23.5601, -46.6501), "PE": (-23.5600, -46.6377), "FAR": (-23.5000, -46.6000)}


def brute_snap(graph, lat, lon, tol):
    best = None
    for node_id, (nlat, nlon, _) in graph.nodes.items():
        d = haversine_m(lat, lon, nlat, nlon)
        if d <= tol and (best is None or d < best[1]):
            best = (node_id, d)
    return best


def test_spatial_index_matches_brute_force(demo_db):
    random.seed(7)
    with connection(demo_db) as con:
        graph = WalkGraph(con, NETWORK)
    lats = [v[0] for v in graph.nodes.values()]
    lons = [v[1] for v in graph.nodes.values()]
    for _ in range(80):
        lat = random.uniform(min(lats) - 0.001, max(lats) + 0.001)
        lon = random.uniform(min(lons) - 0.001, max(lons) + 0.001)
        for tol in (30.0, 100.0, 250.0):
            fast, slow = graph.snap(lat, lon, tol), brute_snap(graph, lat, lon, tol)
            assert (fast is None) == (slow is None)
            if fast:
                assert fast[0] == slow[0] and fast[1] == pytest.approx(slow[1], abs=1e-6)


@pytest.fixture
def stops_db(demo_db, tmp_path):
    with connection(demo_db) as con:
        con.execute("INSERT INTO data_sources (source_id, producer, title, evidence_nature) VALUES (?,?,?,'SINTETICO')",
                    (SRC, "teste", "pontos de teste"))
        con.executemany("INSERT INTO reference_stops VALUES (?,?,?,?,?)", [(SRC, k, k, la, lo) for k, (la, lo) in STOPS.items()])
    return demo_db


def test_cadastral_walk_never_exceeds_straight_line_and_keeps_denominator(stops_db):
    with connection(stops_db) as con:
        walk = cadastral.evaluate(con, stops_source_id=SRC, threshold_m=500, mode="walk_network", network_id=NETWORK, **BASE)
        line = cadastral.evaluate(con, stops_source_id=SRC, threshold_m=500, mode="straight_line", **BASE)
    total_walk = next(g for g in walk["groups"] if g["group"] == "TOTAL")
    total_line = next(g for g in line["groups"] if g["group"] == "TOTAL")
    assert total_walk["denominator"] == total_line["denominator"] == 71590
    assert total_walk["numerator"] <= total_line["numerator"] and total_walk["numerator"] > 0
    assert total_walk["not_allocable"] >= 500                      # zona ZFAR sem malha
    assert walk["evidence_nature"] == "PROXY_DERIVADO" and walk["indicator_code"] == "A1C" and line["indicator_code"] == "L1R"
    groups = {g["group"] for g in walk["groups"]}
    assert {"periferia", "referencia", "TOTAL"} <= groups
    assert sum(g["numerator"] for g in walk["groups"] if g["group"] != "TOTAL") == pytest.approx(total_walk["numerator"], abs=0.5)


def test_cadastral_validation_and_not_calculable(stops_db):
    with connection(stops_db) as con:
        with pytest.raises(cadastral.CadastralError):
            cadastral.evaluate(con, stops_source_id=SRC, threshold_m=500, mode="walk_network", **BASE)
        with pytest.raises(cadastral.CadastralError):
            cadastral.evaluate(con, stops_source_id=SRC, threshold_m=500, mode="straight_line", network_id=NETWORK, **BASE)
        with pytest.raises(cadastral.CadastralError):
            cadastral.evaluate(con, stops_source_id=SRC, threshold_m=5000, mode="straight_line", **BASE)
        with pytest.raises(cadastral.CadastralError):
            cadastral.evaluate(con, stops_source_id="SEM_PONTOS", threshold_m=500, mode="straight_line", **BASE)
        con.execute("DELETE FROM reference_stops WHERE source_id=?", (SRC,))
        con.execute("INSERT INTO reference_stops VALUES (?,?,?,?,?)", (SRC, "LONGE", "x", -10.0, -40.0))
        far = cadastral.evaluate(con, stops_source_id=SRC, threshold_m=300, mode="straight_line", **BASE)
    zero = next(g for g in far["groups"] if g["group"] == "TOTAL")
    assert zero["value"] == 0.0 and zero["status"] == "CALCULATED"   # zero observado, não N/C


def test_persist_is_idempotent_and_never_stored_as_a1(stops_db):
    with connection(stops_db) as con:
        result = cadastral.evaluate(con, stops_source_id=SRC, threshold_m=500, mode="walk_network", network_id=NETWORK, **BASE)
        ids = cadastral.persist(con, result)
        assert cadastral.persist(con, result) == ids
        rows = con.execute("SELECT DISTINCT indicator_code, evidence_nature FROM indicator_results WHERE result_id IN (%s)" % ",".join("?" * len(ids)), ids).fetchall()
        assert [tuple(r) for r in rows] == [("A1C", "PROXY_DERIVADO")]
        assert con.execute("SELECT COUNT(*) FROM cadastral_access_measurements").fetchone()[0] == len(ids)
        roles = {r[0] for r in con.execute("SELECT role FROM indicator_result_sources WHERE result_id=?", (ids[0],))}
        assert "pontos (cadastro)" in roles


def test_load_reference_stops_etl(demo_db, tmp_path):
    good = tmp_path / "stops.geojson"
    feats = [{"type": "Feature", "properties": {"cd_identificador_ponto_onibus": i, "nm_ponto_onibus": f"P{i}"},
              "geometry": {"type": "Point", "coordinates": [-46.6 + i * 0.001, -23.5]}} for i in range(1, 4)]
    good.write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    with connection(demo_db) as con:
        con.execute("INSERT INTO data_sources (source_id, producer, title, evidence_nature) VALUES ('SRC_X','t','t','REAL_PUBLICADO')")
    first = cadastral.load_reference_stops(good, source_id="SRC_X", db=demo_db)
    assert first["status"] == "CURATED" and first["stops"] == 3
    assert cadastral.load_reference_stops(good, source_id="SRC_X", db=demo_db)["status"] == "ALREADY_CURATED"
    bad = tmp_path / "bad.geojson"
    feats[1]["geometry"]["coordinates"] = [-46.6, 123.0]
    bad.write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    out = cadastral.load_reference_stops(bad, source_id="SRC_X", db=demo_db)
    assert out["status"] == "QUARANTINED" and out["problems"] == 1
    with connection(demo_db) as con:
        assert con.execute("SELECT COUNT(*) FROM reference_stops WHERE source_id='SRC_X'").fetchone()[0] == 3


def test_cadastral_api_lists_persisted_measurements(stops_db):
    from fastapi.testclient import TestClient
    from sigtp.api import app
    with connection(stops_db) as con:
        cadastral.persist(con, cadastral.evaluate(con, stops_source_id=SRC, threshold_m=500, mode="straight_line", **BASE))
    with TestClient(app) as client:
        body = client.get("/api/v2/cadastral-access", params={"territory": "DEMO"}).json()
        assert body["evidence_nature"] == "PROXY_DERIVADO" and {i["mode"] for i in body["items"]} == {"straight_line"}
        assert all(i["parameters"]["stops"] == 3 for i in body["items"])
        assert client.get("/api/v2/cadastral-access", params={"territory": "NAO_EXISTE"}).json()["items"] == []
