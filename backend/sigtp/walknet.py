"""Walkable network (C21/C29, v0.4): GeoJSON LineStrings → nodes/segments, components, barriers, snapping
and multi-source Dijkstra. Pure Python on SQLite (ADR-003); lengths in metres along each line.

- Nodes are line vertices identified by coordinates rounded to 1e-7°; shared vertices connect lines.
- Segments with a ``barrier`` property are stored (traceability) but excluded from routing and components.
- Connected components are reported (count and share of the largest); disconnected parts are not hidden.
- Snapping uses the nearest node within a tolerance; the straight connector offset is added to the walk
  distance and is reported, never used alone as the access distance.
"""
from __future__ import annotations

import heapq
import json
from math import cos, radians
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from .db import connection, init_db
from .etl import already_curated, finish_run, sha256_file, start_run, store_raw
from .geo import haversine_m


GRID_DEG = 0.001  # ≈ 111 m: cell of the spatial index used by WalkGraph.snap


class WalkNetworkError(ValueError):
    pass


def _find(parent, x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def load_walk_network(path, *, network_id: str, territory: str, version: str, source_id: str,
                      reference_date: str | None = None, db=None) -> dict:
    path = Path(path)
    init_db(db)
    sha = sha256_file(path)
    if already_curated("walk_geojson", sha, db):
        return {"status": "ALREADY_CURATED", "network_id": network_id}
    run = start_run("walk_geojson", path.name, sha, store_raw(path, sha, db), db)
    try:
        collection = json.loads(path.read_text(encoding="utf-8"))
        features = collection.get("features") or []
        if collection.get("type") != "FeatureCollection" or not features:
            raise WalkNetworkError("esperado FeatureCollection de LineString")
    except (json.JSONDecodeError, WalkNetworkError) as exc:
        finish_run(run, "QUARANTINED", received=0, valid=0, quarantine=[(path.name, None, "arquivo_invalido", str(exc))], db=db)
        return {"status": "QUARANTINED", "run_id": run}
    node_ids, nodes, segments, quarantine = {}, [], [], []

    def node(lon, lat):
        key = (round(lat, 7), round(lon, 7))
        if key not in node_ids:
            node_ids[key] = len(nodes)
            nodes.append(key)
        return node_ids[key]

    for index, feature in enumerate(features, start=1):
        geometry = feature.get("geometry") or {}
        coords = geometry.get("coordinates") or []
        if geometry.get("type") != "LineString" or len(coords) < 2:
            quarantine.append((path.name, index, "geometria_invalida", "esperado LineString com ≥ 2 posições"))
            continue
        props = feature.get("properties") or {}
        barrier = props.get("barrier") or None
        oneway = 0 if props.get("oneway") in (True, "yes", 1) else 1
        for (lon1, lat1), (lon2, lat2) in zip(coords, coords[1:]):
            a, b = node(lon1, lat1), node(lon2, lat2)
            if a == b:
                continue
            length = haversine_m(lat1, lon1, lat2, lon2)
            segments.append((a, b, round(length, 2), oneway, barrier, props.get("quality")))
    if quarantine or not segments:
        finish_run(run, "QUARANTINED", received=len(features), valid=len(features) - len(quarantine),
                   quarantine=quarantine or [(path.name, None, "sem_segmentos", "nenhum segmento válido")], db=db)
        return {"status": "QUARANTINED", "run_id": run, "problems": len(quarantine)}
    parent = list(range(len(nodes)))
    for a, b, _, _, barrier, _ in segments:
        if not barrier:
            ra, rb = _find(parent, a), _find(parent, b)
            if ra != rb:
                parent[ra] = rb
    roots = [_find(parent, i) for i in range(len(nodes))]
    sizes = defaultdict(int)
    for r in roots:
        sizes[r] += 1
    ordered = sorted(sizes, key=lambda r: -sizes[r])
    component_of = {r: i for i, r in enumerate(ordered)}
    report = {"components": len(sizes), "component_sizes": [sizes[r] for r in ordered],
              "barrier_segments": sum(1 for s in segments if s[4]), "isolated_nodes": sum(1 for r in ordered if sizes[r] == 1)}
    with connection(db) as con:
        con.execute("BEGIN IMMEDIATE")
        con.execute("""INSERT INTO walk_networks (network_id, territory, crs, version, reference_date, source_id, build_method,
                       nodes, segments, components, largest_component_share, topology_report, built_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (network_id, territory, "EPSG:4326 (comprimento esférico em metros)", version, reference_date, source_id,
                     "vértices de LineString unificados por coordenada (1e-7°); barreiras excluídas do roteamento",
                     len(nodes), len(segments), len(sizes), round(sizes[ordered[0]] / len(nodes), 4), json.dumps(report),
                     datetime.now(timezone.utc).isoformat()))
        con.executemany("INSERT INTO walk_nodes VALUES (?,?,?,?,?)",
                        [(network_id, i, lat, lon, component_of[roots[i]]) for i, (lat, lon) in enumerate(nodes)])
        con.executemany("""INSERT INTO walk_segments (network_id, from_node, to_node, length_m, bidirectional, barrier, quality)
                           VALUES (?,?,?,?,?,?,?)""", [(network_id, *s) for s in segments])
    finish_run(run, "CURATED", received=len(features), valid=len(features),
               manifest={"sha256": sha, "network_id": network_id, **report}, db=db)
    return {"status": "CURATED", "network_id": network_id, "nodes": len(nodes), "segments": len(segments), **report}


class WalkGraph:
    def __init__(self, con, network_id: str):
        self.network_id = network_id
        self._grid = None
        self.nodes = {r["node_id"]: (r["lat"], r["lon"], r["component"]) for r in con.execute(
            "SELECT node_id, lat, lon, component FROM walk_nodes WHERE network_id=?", (network_id,))}
        if not self.nodes:
            raise WalkNetworkError(f"Rede caminhável desconhecida: {network_id}")
        self.adj = defaultdict(list)
        for r in con.execute("""SELECT from_node, to_node, length_m, bidirectional FROM walk_segments
                                WHERE network_id=? AND barrier IS NULL""", (network_id,)):
            self.adj[r["from_node"]].append((r["to_node"], r["length_m"]))
            if r["bidirectional"]:
                self.adj[r["to_node"]].append((r["from_node"], r["length_m"]))

    def snap(self, lat: float, lon: float, tolerance_m: float) -> tuple[int, float] | None:
        """Nearest node within tolerance, through a uniform grid index (cell ≈ 111 m): O(nodes in nearby cells)."""
        if self._grid is None:
            self._grid = defaultdict(list)
            for node_id, (nlat, nlon, _) in self.nodes.items():
                self._grid[(int(nlat // GRID_DEG), int(nlon // GRID_DEG))].append(node_id)
        dlat = tolerance_m / 111_000
        dlon = dlat / max(0.2, abs(cos(radians(lat))))
        best = None
        for i in range(int((lat - dlat) // GRID_DEG), int((lat + dlat) // GRID_DEG) + 1):
            for j in range(int((lon - dlon) // GRID_DEG), int((lon + dlon) // GRID_DEG) + 1):
                for node_id in self._grid.get((i, j), ()):
                    nlat, nlon, _ = self.nodes[node_id]
                    d = haversine_m(lat, lon, nlat, nlon)
                    if d <= tolerance_m and (best is None or d < best[1]):
                        best = (node_id, d)
        return best

    def distances(self, sources: dict[int, float], cutoff_m: float) -> dict[int, float]:
        """Multi-source Dijkstra: shortest walk distance from any source (with initial offsets) up to cutoff."""
        dist = {}
        heap = [(d, n) for n, d in sources.items() if d <= cutoff_m]
        heapq.heapify(heap)
        while heap:
            d, n = heapq.heappop(heap)
            if n in dist:
                continue
            dist[n] = d
            for m, length in self.adj.get(n, ()):
                nd = d + length
                if nd <= cutoff_m and m not in dist:
                    heapq.heappush(heap, (nd, m))
        return dist
