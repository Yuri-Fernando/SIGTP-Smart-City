"""Reference stops and CADASTRAL access (v0.7): access to registered bus stops WITHOUT service information.

A1 needs a departure on the date, which only a loaded GTFS gives. With only the stop register (e.g. GeoSampa
`ponto_onibus`), two different measures are possible, both labelled PROXY_DERIVADO and never stored as A1:

  A1C = 100 × residents reaching a registered stop by a WALK path ≤ threshold (walkable network) / residents
  L1R = same population, STRAIGHT-LINE distance ≤ threshold (a reproduction of the SPTrans IPTC idea; its
        population is the sector centroid, not the 200 m grid, and the stops are today's register)

Reporting per group (district) keeps Parelheiros and Marsilac separate from the rest. Residents whose zone
does not snap to the network are NOT allocable and stay in the denominator; below 80 % evaluated coverage the
result is NOT_CALCULABLE. The comparison with the published L1 values is informative, not a validation by equality.
"""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .db import connection, init_db
from .etl import already_curated, finish_run, sha256_file, start_run, store_raw
from .geo import haversine_m
from .walknet import WalkGraph

SNAP_ZONE_M = 150.0
SNAP_STOP_M = 150.0
MIN_COVERAGE = 0.8
CELL = 0.002  # ≈ 222 m grid for the straight-line stop index
METHODS = {"walk_network": ("A1C", "A1C_SIGTP_v1", "acesso a pé (rede) a ponto cadastrado, sem oferta"),
           "straight_line": ("L1R", "L1R_SIGTP_v1", "reprodução do IPTC: linha reta até ponto cadastrado")}


class CadastralError(ValueError):
    pass


def load_reference_stops(path, *, source_id: str, name_field: str = "nm_ponto_onibus", id_field: str = "cd_identificador_ponto_onibus",
                         db=None) -> dict:
    path = Path(path)
    init_db(db)
    sha = sha256_file(path)
    if already_curated("stops_geojson", sha, db):
        return {"status": "ALREADY_CURATED", "sha256": sha}
    run = start_run("stops_geojson", path.name, sha, store_raw(path, sha, db), db)
    rows, problems, seen = [], [], set()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        for index, f in enumerate(data["features"], start=1):
            props, geom = f.get("properties") or {}, f.get("geometry") or {}
            ref = str(props.get(id_field, "")).strip()
            try:
                lon, lat = geom["coordinates"]
                if geom.get("type") != "Point" or not ref or ref in seen or not (-90 <= lat <= 90 and -180 <= lon <= 180):
                    raise ValueError("ponto inválido, sem id ou duplicado")
            except (KeyError, TypeError, ValueError) as exc:
                problems.append((path.name, index, "ponto_invalido", str(exc)))
                continue
            seen.add(ref)
            rows.append((source_id, ref, props.get(name_field), lat, lon))
    except (json.JSONDecodeError, KeyError) as exc:
        problems.append((path.name, None, "arquivo_invalido", str(exc)))
    if problems:
        finish_run(run, "QUARANTINED", received=len(rows) + len(problems), valid=len(rows), quarantine=problems[:500], db=db)
        return {"status": "QUARANTINED", "run_id": run, "problems": len(problems)}
    with connection(db) as con:
        con.execute("BEGIN IMMEDIATE")
        con.executemany("INSERT INTO reference_stops VALUES (?,?,?,?,?)", rows)
    finish_run(run, "CURATED", received=len(rows), valid=len(rows), manifest={"sha256": sha, "stops": len(rows)}, db=db)
    return {"status": "CURATED", "run_id": run, "stops": len(rows), "sha256": sha}


def _zones(con, territory, zone_version):
    rows = con.execute("""SELECT z.code, z.group_label, z.centroid_lat, z.centroid_lon, z.source_id, p.eligible_population,
                                 p.not_allocable, p.source_id AS pop_source FROM zone_versions z
                          JOIN population_strata p ON p.zone_version_id=z.zone_version_id AND p.dimension='total'
                          WHERE z.territory=? AND z.version=?""", (territory, zone_version)).fetchall()
    if not rows:
        raise CadastralError("território/versão sem zonas e população total")
    return [dict(r) for r in rows]


def evaluate(con, *, territory: str, zone_version: str, stops_source_id: str, threshold_m: float, mode: str,
             network_id: str | None = None) -> dict:
    if mode not in METHODS or (mode == "walk_network") != (network_id is not None):
        raise CadastralError("mode walk_network exige network_id; straight_line não o aceita")
    if not 0 < threshold_m <= 2000:
        raise CadastralError("threshold_m deve estar em (0, 2000]")
    zones = _zones(con, territory, zone_version)
    stops = [(r["lat"], r["lon"]) for r in con.execute("SELECT lat, lon FROM reference_stops WHERE source_id=?", (stops_source_id,))]
    if not stops:
        raise CadastralError("fonte de pontos sem registros")
    reached_by_zone, unsnapped_stops = {}, 0
    if mode == "walk_network":
        graph = WalkGraph(con, network_id)
        sources = {}
        for lat, lon in stops:
            snapped = graph.snap(lat, lon, SNAP_STOP_M)
            if snapped is None:
                unsnapped_stops += 1
                continue
            sources[snapped[0]] = min(sources.get(snapped[0], 1e9), snapped[1])
        dist = graph.distances(sources, threshold_m)
        for z in zones:
            snapped = graph.snap(z["centroid_lat"], z["centroid_lon"], SNAP_ZONE_M)
            if snapped is None:
                reached_by_zone[z["code"]] = None
            else:
                d = dist.get(snapped[0])
                reached_by_zone[z["code"]] = d is not None and d + snapped[1] <= threshold_m
    else:
        grid = defaultdict(list)
        for lat, lon in stops:
            grid[(int(lat // CELL), int(lon // CELL))].append((lat, lon))
        span = int(threshold_m / 111_000 / CELL) + 1
        for z in zones:
            ci, cj = int(z["centroid_lat"] // CELL), int(z["centroid_lon"] // CELL)
            hit = any(haversine_m(z["centroid_lat"], z["centroid_lon"], la, lo) <= threshold_m
                      for i in range(ci - span, ci + span + 1) for j in range(cj - span, cj + span + 1)
                      for la, lo in grid.get((i, j), ()))
            reached_by_zone[z["code"]] = hit
    groups = defaultdict(lambda: {"numerator": 0.0, "denominator": 0.0, "not_allocable": 0.0, "zones": 0, "reached_zones": 0})
    for z in zones:
        for label in (z["group_label"] or "sem_grupo", "TOTAL"):
            g = groups[label]
            g["zones"] += 1
            g["denominator"] += z["eligible_population"] + z["not_allocable"]
            g["not_allocable"] += z["not_allocable"]
            hit = reached_by_zone[z["code"]]
            if hit is None:
                g["not_allocable"] += z["eligible_population"]
            elif hit:
                g["numerator"] += z["eligible_population"]
                g["reached_zones"] += 1
    results = []
    for label, g in sorted(groups.items(), key=lambda kv: (kv[0] == "TOTAL", kv[0])):
        coverage = (g["denominator"] - g["not_allocable"]) / g["denominator"] if g["denominator"] else 0.0
        ok = g["denominator"] > 0 and coverage >= MIN_COVERAGE
        results.append({"group": label, **{k: round(v, 1) if isinstance(v, float) else v for k, v in g.items()},
                        "coverage_evaluated": round(coverage, 4), "status": "CALCULATED" if ok else "NOT_CALCULABLE",
                        "value": round(100 * g["numerator"] / g["denominator"], 2) if ok else None})
    code, method_id, label_text = METHODS[mode]
    sources = {stops_source_id} | {z["source_id"] for z in zones} | {z["pop_source"] for z in zones}
    if network_id:
        sources.add(con.execute("SELECT source_id FROM walk_networks WHERE network_id=?", (network_id,)).fetchone()[0])
    return {"indicator_code": code, "method_id": method_id, "description": label_text, "mode": mode, "threshold_m": threshold_m,
            "territory": territory, "zone_version": zone_version, "network_id": network_id, "stops_source_id": stops_source_id,
            "stops": len(stops), "stops_not_snapped": unsnapped_stops, "groups": results, "sources": sorted(sources),
            "evidence_nature": "PROXY_DERIVADO",
            "limitations": ["Cadastro de pontos sem horários: não é A1 (exige oferta) nem o indicador oficial 11.2.1.",
                            "População no centróide do setor censitário, sem desagregação intrasetor.",
                            "Rede do OSM sem camada de barreiras; calçadas só quando mapeadas."]}


def persist(con, result: dict) -> list[int]:
    code, method_id = result["indicator_code"], result["method_id"]
    con.execute("""INSERT OR IGNORE INTO indicator_methods (method_id, indicator_code, version, definition, unit, parameters,
                   limitations, status) VALUES (?,?,?,?,?,?,?,'IMPLEMENTED')""",
                (method_id, code, "v1", result["description"], "%",
                 json.dumps({"min_coverage": MIN_COVERAGE, "snap_zone_m": SNAP_ZONE_M, "snap_stop_m": SNAP_STOP_M}),
                 "Proxy cadastral sem oferta; não é A1 nem 11.2.1"))
    now = datetime.now(timezone.utc).isoformat()
    ids = []
    period = f"{result['stops_source_id']}|{int(result['threshold_m'])}m|{result['mode']}|{result['zone_version']}"
    for g in result["groups"]:
        existing = con.execute("""SELECT result_id FROM indicator_results WHERE indicator_code=? AND method_id=? AND zone_label=?
                                  AND period_label=? AND stratum='total'""", (code, method_id, f"{result['territory']}:{g['group']}", period)).fetchone()
        if existing:
            ids.append(existing[0])
            continue
        ok = g["status"] == "CALCULATED"
        cur = con.execute("""INSERT INTO indicator_results (indicator_code, method_id, zone_label, period_label, stratum, value,
                             unit, numerator, denominator, coverage, status, evidence_nature, quality, calculated_at)
                             VALUES (?,?,?,?, 'total', ?, '%', ?, ?, ?, ?, 'PROXY_DERIVADO', ?, ?)""",
                          (code, method_id, f"{result['territory']}:{g['group']}", period, g["value"],
                           g["numerator"] if ok else None, g["denominator"] if ok else None, g["coverage_evaluated"], g["status"],
                           json.dumps({"not_allocable": g["not_allocable"]}), now))
        rid = cur.lastrowid
        for source in result["sources"]:
            role = "pontos (cadastro)" if source == result["stops_source_id"] else "território/população/rede"
            con.execute("INSERT OR IGNORE INTO indicator_result_sources VALUES (?,?,?,?)", (rid, source, role, result["zone_version"]))
        con.execute("""INSERT INTO cadastral_access_measurements (territory, zone_version, network_id, stops_source_id, mode,
                       threshold_m, group_label, numerator, denominator, not_allocable, value, coverage_evaluated, status,
                       evidence_nature, parameters, calculated_at, result_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (result["territory"], result["zone_version"], result["network_id"], result["stops_source_id"], result["mode"],
                     result["threshold_m"], g["group"], g["numerator"], g["denominator"], g["not_allocable"], g["value"],
                     g["coverage_evaluated"], g["status"], "PROXY_DERIVADO",
                     json.dumps({"snap_zone_m": SNAP_ZONE_M, "snap_stop_m": SNAP_STOP_M, "stops": result["stops"],
                                 "stops_not_snapped": result["stops_not_snapped"]}), now, rid))
        ids.append(rid)
    return ids
