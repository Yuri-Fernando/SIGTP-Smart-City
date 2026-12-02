"""Scenario simulation (v0.6): headway allocation per route under a fleet constraint. SIMULATION ONLY.

Nothing here writes to the network: outputs are computed in memory and labelled SIMULACAO. The objective is
transparent and deliberately simple, so a manager can audit it:

  score(route, headway) = Σ_zones reached on foot (≤ threshold) by the route's boarding stops
                          population × weight(group) × min(60/headway, CAP_TRIPS_PER_HOUR) / CAP_TRIPS_PER_HOUR
  vehicles(route, headway) = ceil(cycle_time / headway),  cycle_time = 2 × trip duration + layover
                             (circular routes: trip duration + layover)

The allocation is solved EXACTLY as a multiple-choice knapsack (dynamic programming over fleet), and the
Pareto frontier fleet × score is returned. Demand, operating cost, road capacity and crew are NOT modelled;
results are not recommendations and require a responsible manager (P08/R10).
"""
from __future__ import annotations

from math import ceil

from .access import SNAP_STOP_M, SNAP_ZONE_M, boarding_stops
from .walknet import WalkGraph

HEADWAYS_MIN = (60, 30, 20, 15, 10)
CAP_TRIPS_PER_HOUR = 6
LAYOVER_MIN = 5


def route_profiles(con, feed_id: str, service_date: str) -> list[dict]:
    rows = con.execute("""SELECT t.route_id, r.route_short_name, m.itinerary_version_id, m.start_service_s, m.end_service_s,
                                 i.stop_count, (SELECT stop_id FROM itinerary_stops WHERE itinerary_version_id=i.itinerary_version_id AND sequence=1) AS first_stop,
                                 (SELECT stop_id FROM itinerary_stops WHERE itinerary_version_id=i.itinerary_version_id AND sequence=i.stop_count) AS last_stop
                          FROM trip_models m JOIN trips t ON t.feed_id=m.feed_id AND t.trip_id=m.trip_id
                          JOIN routes r ON r.feed_id=t.feed_id AND r.route_id=t.route_id
                          JOIN itinerary_versions i ON i.itinerary_version_id=m.itinerary_version_id
                          JOIN scheduled_trip_instances s ON s.trip_model_id=m.trip_model_id AND s.service_date=?
                          WHERE m.feed_id=? AND m.start_service_s IS NOT NULL AND m.end_service_s IS NOT NULL""",
                       (service_date, feed_id)).fetchall()
    profiles = {}
    for r in rows:
        duration = (r["end_service_s"] - r["start_service_s"]) / 60
        circular = r["first_stop"] == r["last_stop"]
        cycle = duration + LAYOVER_MIN if circular else 2 * duration + 2 * LAYOVER_MIN
        current = profiles.get(r["route_id"])
        if current is None or cycle > current["cycle_min"]:
            profiles[r["route_id"]] = {"route_id": r["route_id"], "route": r["route_short_name"], "cycle_min": round(cycle, 1),
                                       "circular": circular}
    return sorted(profiles.values(), key=lambda p: p["route_id"])


def frequency_scenario(con, *, feed_id: str, service_date: str, territory: str, zone_version: str, network_id: str,
                       fleet_max: int, threshold_m: float = 500.0, equity_weight: float = 1.0,
                       equity_group: str = "periferia") -> dict:
    if fleet_max < 0 or fleet_max > 500 or equity_weight < 1:
        raise ValueError("fleet_max em [0, 500] e equity_weight ≥ 1")
    graph = WalkGraph(con, network_id)
    coords = {r["stop_id"]: (r["lat"], r["lon"]) for r in con.execute("SELECT stop_id, lat, lon FROM stops WHERE feed_id=?", (feed_id,))}
    zones = [dict(r) for r in con.execute("""SELECT z.code, z.group_label, z.centroid_lat, z.centroid_lon, p.eligible_population
            FROM zone_versions z JOIN population_strata p ON p.zone_version_id=z.zone_version_id
            WHERE z.territory=? AND z.version=? AND p.dimension='total'""", (territory, zone_version))]
    zone_nodes = [(z, graph.snap(z["centroid_lat"], z["centroid_lon"], SNAP_ZONE_M)) for z in zones]
    boarding = set(boarding_stops(con, feed_id, service_date))
    options = []
    for profile in route_profiles(con, feed_id, service_date):
        stops = {r[0] for r in con.execute("""SELECT DISTINCT o.stop_id FROM itinerary_stops o JOIN itinerary_versions i
                 USING(itinerary_version_id) WHERE i.feed_id=? AND i.route_id=? AND COALESCE(o.pickup_type,0)<>1""",
                                           (feed_id, profile["route_id"]))} & boarding
        sources = {}
        for stop in stops:
            snapped = graph.snap(*coords[stop], SNAP_STOP_M)
            if snapped:
                sources[snapped[0]] = min(sources.get(snapped[0], 1e9), snapped[1])
        dist = graph.distances(sources, threshold_m) if sources else {}
        weighted = sum(z["eligible_population"] * (equity_weight if z["group_label"] == equity_group else 1.0)
                       for z, snap in zone_nodes if snap and snap[0] in dist and dist[snap[0]] + snap[1] <= threshold_m)
        choices = [{"headway_min": None, "vehicles": 0, "score": 0.0}]
        for h in HEADWAYS_MIN:
            choices.append({"headway_min": h, "vehicles": ceil(profile["cycle_min"] / h),
                            "score": round(weighted * min(60 / h, CAP_TRIPS_PER_HOUR) / CAP_TRIPS_PER_HOUR, 1)})
        options.append({**profile, "population_weighted_reached": round(weighted, 1), "choices": choices})

    def solve(fleet):
        best = [(0.0, [])] + [(-1.0, None)] * fleet
        for route in options:
            new = [(-1.0, None)] * (fleet + 1)
            for used, (score, plan) in enumerate(best):
                if plan is None:
                    continue
                for choice in route["choices"]:
                    total = used + choice["vehicles"]
                    if total <= fleet and score + choice["score"] > new[total][0]:
                        new[total] = (score + choice["score"], plan + [(route["route"], choice)])
            best = new
        return max((b for b in best if b[1] is not None), key=lambda b: b[0])

    score, plan = solve(fleet_max)
    frontier, last = [], -1
    for fleet in range(0, fleet_max + 1):
        s, p = solve(fleet)
        if s > last:
            frontier.append({"fleet": fleet, "score": round(s, 1)})
            last = s
    return {"label": "SIMULACAO", "evidence_nature": "PROXY_DERIVADO" if _all_real(con, feed_id, network_id) else "SINTETICO",
            "fleet_max": fleet_max, "score": round(score, 1),
            "allocation": [{"route": r, "headway_min": c["headway_min"], "vehicles": c["vehicles"], "score": c["score"]} for r, c in plan],
            "vehicles_used": sum(c["vehicles"] for _, c in plan), "pareto_frontier": frontier, "routes": options,
            "parameters": {"threshold_m": threshold_m, "headways_min": HEADWAYS_MIN, "cap_trips_per_hour": CAP_TRIPS_PER_HOUR,
                           "layover_min": LAYOVER_MIN, "equity_weight": equity_weight, "equity_group": equity_group},
            "limitations": ["Sem demanda observada, custo operacional, capacidade viária ou escala de condutores.",
                            "Simulação para discussão; não altera a rede e não é recomendação (P08/R10)."]}


def _all_real(con, feed_id, network_id):
    natures = {r[0] for r in con.execute("""SELECT evidence_nature FROM data_sources WHERE source_id IN
               (?, (SELECT source_id FROM walk_networks WHERE network_id=?))""", (f"SRC_{feed_id}", network_id))}
    return "SINTETICO" not in natures
