"""Access indicators by walkable network (C17 → C18/C30, v0.4).

A1 = 100 × population reached once by a walk path ≤ threshold (default 500 m) to a stop with at least one
     BOARDING departure (pickup_type ≠ 1) on the service date / eligible population.
A2 = same, but the departure must fall inside the hour window [hour_from, hour_to) of the service day.
A3 = A1(group) − A1(reference), in percentage points, same base and method.

Population allocation: each zone's population is placed at its centroid, snapped to the nearest walk node
(≤ 100 m); zones that do not snap are NOT ALLOCABLE and stay in the denominator (coverage reported).
Zones are disjoint, so a resident is counted at most once. Below the minimum evaluated coverage the result
is NOT_CALCULABLE. The output is a local proxy restricted to buses: never the official SDG 11.2.1.
A straight-line comparison is returned for transparency only and is not stored as an indicator.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from .geo import haversine_m
from .timeutil import parse_service_date
from .walknet import WalkGraph

SNAP_ZONE_M = 100.0
SNAP_STOP_M = 100.0
MIN_COVERAGE = 0.8
METHODS = {"A1": "A1_SIGTP_WALK500_v1", "A2": "A2_SIGTP_v1", "A3": "A3_SIGTP_v1"}


class AccessError(ValueError):
    pass


def boarding_stops(con, feed_id: str, service_date: str, hour_from: int | None = None, hour_to: int | None = None) -> dict:
    """Stops with ≥ 1 boarding departure on the date (and window); value = number of departures."""
    sql = """SELECT o.stop_id, COUNT(*) AS departures FROM scheduled_trip_instances i
             JOIN trip_models m ON m.trip_model_id=i.trip_model_id
             JOIN scheduled_stop_times h ON h.trip_model_id=m.trip_model_id
             JOIN itinerary_stops o ON o.itinerary_stop_id=h.itinerary_stop_id
             WHERE m.feed_id=? AND i.service_date=? AND i.state='SCHEDULED' AND COALESCE(o.pickup_type,0)<>1
               AND h.departure_s IS NOT NULL"""
    args = [feed_id, service_date]
    if hour_from is not None:
        sql += " AND h.departure_s >= ? AND h.departure_s < ?"
        args += [hour_from * 3600, hour_to * 3600]
    return {r["stop_id"]: r["departures"] for r in con.execute(sql + " GROUP BY o.stop_id", args)}


def _zones(con, territory, zone_version, dimension, category, group=None):
    sql = """SELECT z.zone_version_id, z.code, z.group_label, z.centroid_lat, z.centroid_lon, z.source_id,
                    p.eligible_population, p.not_allocable, p.source_id AS population_source
             FROM zone_versions z JOIN population_strata p ON p.zone_version_id=z.zone_version_id
             WHERE z.territory=? AND z.version=? AND p.dimension=? AND p.category=?"""
    args = [territory, zone_version, dimension, category]
    if group is not None:
        sql += " AND z.group_label=?"
        args.append(group)
    return [dict(r) for r in con.execute(sql, args)]


def _nature(con, source_ids):
    natures = {r[0] for r in con.execute(
        f"SELECT evidence_nature FROM data_sources WHERE source_id IN ({','.join('?' * len(source_ids))})", list(source_ids))}
    return "SINTETICO" if "SINTETICO" in natures else "PROXY_DERIVADO"


def evaluate(con, *, territory: str, zone_version: str, network_id: str, feed_id: str, service_date: str,
             threshold_m: float = 500.0, hour_from: int | None = None, hour_to: int | None = None,
             dimension: str = "total", category: str = "total", group: str | None = None) -> dict:
    parse_service_date(service_date)
    if not 0 < threshold_m <= 2000:
        raise AccessError("threshold_m deve estar em (0, 2000]")
    if (hour_from is None) != (hour_to is None) or (hour_from is not None and not 0 <= hour_from < hour_to <= 48):
        raise AccessError("janela horária inválida")
    zones = _zones(con, territory, zone_version, dimension, category, group)
    graph = WalkGraph(con, network_id)
    stops_with_service = boarding_stops(con, feed_id, service_date, hour_from, hour_to)
    coords = {r["stop_id"]: (r["lat"], r["lon"]) for r in con.execute("SELECT stop_id, lat, lon FROM stops WHERE feed_id=?", (feed_id,))}
    sources, unsnapped_stops = {}, []
    for stop_id in stops_with_service:
        snapped = graph.snap(*coords[stop_id], SNAP_STOP_M)
        if snapped is None:
            unsnapped_stops.append(stop_id)
            continue
        node, offset = snapped
        sources[node] = min(sources.get(node, float("inf")), offset)
    dist = graph.distances(sources, threshold_m) if sources else {}
    numerator = denominator = not_allocable = straight = 0.0
    per_zone = []
    for zone in zones:
        pop, extra = zone["eligible_population"], zone["not_allocable"]
        denominator += pop + extra
        not_allocable += extra
        snapped = graph.snap(zone["centroid_lat"], zone["centroid_lon"], SNAP_ZONE_M)
        near_line = any(haversine_m(zone["centroid_lat"], zone["centroid_lon"], *coords[s]) <= threshold_m for s in stops_with_service)
        straight += pop if near_line else 0
        if snapped is None:
            not_allocable += pop
            per_zone.append({"code": zone["code"], "status": "NOT_ALLOCABLE", "walk_m": None, "population": pop})
            continue
        node, offset = snapped
        walk = dist.get(node)
        reached = walk is not None and walk + offset <= threshold_m
        numerator += pop if reached else 0
        per_zone.append({"code": zone["code"], "status": "REACHED" if reached else "NOT_REACHED",
                         "walk_m": None if walk is None else round(walk + offset, 1), "population": pop,
                         "straight_line_within": near_line})
    coverage = (denominator - not_allocable) / denominator if denominator else 0.0
    code = "A2" if hour_from is not None else "A1"
    status = "CALCULATED" if denominator and coverage >= MIN_COVERAGE and zones else "NOT_CALCULABLE"
    value = round(100 * numerator / denominator, 2) if status == "CALCULATED" else None
    source_ids = {feed_source(con, feed_id), graph_source(con, network_id), *(z["population_source"] for z in zones), *(z["source_id"] for z in zones)}
    return {"indicator_code": code, "method_id": METHODS[code], "value": value, "unit": "%", "status": status,
            "numerator": round(numerator, 1), "denominator": round(denominator, 1), "not_allocable": round(not_allocable, 1),
            "coverage_evaluated": round(coverage, 4), "threshold_m": threshold_m, "service_date": service_date,
            "hour_from": hour_from, "hour_to": hour_to, "stratum": f"{dimension}:{category}" + (f"|grupo:{group}" if group else ""),
            "territory": territory, "zone_version": zone_version, "network_id": network_id, "feed_id": feed_id,
            "evidence_nature": _nature(con, source_ids), "sources": sorted(source_ids),
            "stops_with_service": len(stops_with_service), "stops_not_snapped": unsnapped_stops, "zones": per_zone,
            "straight_line_comparison": {"value": round(100 * straight / denominator, 2) if denominator else None,
                                         "note": "linha reta centróide–parada, apenas para comparação; NÃO é A1"},
            "reason": None if status == "CALCULATED" else "cobertura avaliada insuficiente ou sem população/zonas",
            "limitations": ["Proxy local restrito a ônibus; não é o indicador oficial 11.2.1.",
                            "População alocada no centróide da zona (sem desagregação intrazona).",
                            "Acessibilidade física das calçadas não é inferida da rede."]}


def feed_source(con, feed_id):
    return f"SRC_{feed_id}"


def graph_source(con, network_id):
    return con.execute("SELECT source_id FROM walk_networks WHERE network_id=?", (network_id,)).fetchone()[0]


def persist(con, result: dict) -> int:
    """Store C17 and the matching C18 result with C30 sources (idempotent on the same parameters)."""
    label = f"{result['service_date']}|{result['hour_from']}-{result['hour_to']}|{int(result['threshold_m'])}m|{result['network_id']}|{result['feed_id']}"
    existing = con.execute("""SELECT result_id FROM indicator_results WHERE indicator_code=? AND method_id=? AND zone_label=?
                              AND period_label=? AND stratum=?""",
                           (result["indicator_code"], result["method_id"], result["territory"], label, result["stratum"])).fetchone()
    if existing:
        return existing[0]
    now = datetime.now(timezone.utc).isoformat()
    cur = con.execute("""INSERT INTO indicator_results (indicator_code, method_id, zone_label, period_label, period_start,
                         period_end, stratum, value, unit, numerator, denominator, coverage, status, evidence_nature, quality,
                         calculated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (result["indicator_code"], result["method_id"], result["territory"], label, result["service_date"],
                       result["service_date"], result["stratum"], result["value"], "%",
                       result["numerator"] if result["status"] == "CALCULATED" else None,
                       result["denominator"] if result["status"] == "CALCULATED" else None,
                       result["coverage_evaluated"], result["status"], result["evidence_nature"],
                       json.dumps({"not_allocable": result["not_allocable"]}), now))
    result_id = cur.lastrowid
    roles = {feed_source(con, result["feed_id"]): "oferta", graph_source(con, result["network_id"]): "rede"}
    for source in result["sources"]:
        con.execute("INSERT OR IGNORE INTO indicator_result_sources VALUES (?,?,?,?)",
                    (result_id, source, roles.get(source, "população/território"), result["zone_version"]))
    con.execute("""INSERT INTO access_measurements (indicator_code, territory, zone_version, network_id, feed_id, method_id,
                   service_date, hour_from, hour_to, threshold_m, stratum, numerator, denominator, value, not_allocable,
                   coverage_evaluated, status, evidence_nature, parameters, calculated_at, result_id)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (result["indicator_code"], result["territory"], result["zone_version"], result["network_id"], result["feed_id"],
                 result["method_id"], result["service_date"], result["hour_from"], result["hour_to"], result["threshold_m"],
                 result["stratum"], result["numerator"], result["denominator"], result["value"], result["not_allocable"],
                 result["coverage_evaluated"], result["status"], result["evidence_nature"],
                 json.dumps({"snap_zone_m": SNAP_ZONE_M, "snap_stop_m": SNAP_STOP_M, "min_coverage": MIN_COVERAGE}), now, result_id))
    return result_id


def equity_gap(con, *, group: str, reference: str, **kwargs) -> dict:
    """A3 = A1(group) − A1(reference) in p.p.; NOT_CALCULABLE if either side is not calculable."""
    a = evaluate(con, group=group, **kwargs)
    b = evaluate(con, group=reference, **kwargs)
    ok = a["status"] == b["status"] == "CALCULATED"
    return {"indicator_code": "A3", "method_id": METHODS["A3"], "unit": "p.p.", "status": "CALCULATED" if ok else "NOT_CALCULABLE",
            "value": round(a["value"] - b["value"], 2) if ok else None, "group": {"label": group, "A1": a["value"], "population": a["denominator"]},
            "reference": {"label": reference, "A1": b["value"], "population": b["denominator"]},
            "evidence_nature": a["evidence_nature"], "note": "Diferença observada; não implica causa."}


def sensitivity(con, thresholds=(400, 500, 600), **kwargs) -> list[dict]:
    return [{"threshold_m": t, **{k: v for k, v in evaluate(con, threshold_m=t, **kwargs).items() if k in ("value", "status", "numerator", "denominator")}}
            for t in thresholds]
