"""Territory loaders (v0.3): versioned analysis zones (C03) from GeoJSON and population strata (C28) from CSV.

Only EPSG:4326 GeoJSON (lon, lat) is accepted; the CRS and the grid year are recorded. Loading is
all-or-nothing: an invalid feature or row quarantines the run, because a partial territory would bias
every denominator. Overlapping strata (sexo, idade, deficiência) are stored per dimension and never summed.
"""
from __future__ import annotations

import json
from math import cos, radians
from pathlib import Path

from .db import connection, init_db
from .etl import already_curated, finish_run, read_csv_rows, sha256_file, start_run, store_raw

EARTH_R = 6371008.8
LEVELS = {"municipio", "distrito", "setor", "grid", "zona_demo"}
DIMENSIONS = {"total", "sexo", "idade", "deficiencia"}


class TerritoryError(ValueError):
    pass


def ring_metrics(ring: list[list[float]]) -> tuple[float, float, float]:
    """Area (m²) and centroid (lat, lon) of a closed lon/lat ring, local equirectangular projection."""
    if len(ring) < 4 or ring[0] != ring[-1]:
        raise TerritoryError("anel de polígono precisa de ≥ 4 posições e ser fechado")
    lon0, lat0 = ring[0]
    k = cos(radians(lat0))
    pts = [(radians(lon - lon0) * EARTH_R * k, radians(lat - lat0) * EARTH_R) for lon, lat in ring]
    area2 = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        cross = x1 * y2 - x2 * y1
        area2 += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    if abs(area2) < 1e-6:
        raise TerritoryError("polígono com área nula")
    cx, cy = cx / (3 * area2), cy / (3 * area2)
    lat = lat0 + cy / EARTH_R * 180 / 3.141592653589793
    lon = lon0 + cx / (EARTH_R * k) * 180 / 3.141592653589793
    return abs(area2) / 2, lat, lon


def feature_metrics(geometry: dict) -> tuple[float, float, float]:
    kind = geometry.get("type")
    polygons = [geometry["coordinates"]] if kind == "Polygon" else geometry["coordinates"] if kind == "MultiPolygon" else None
    if not polygons:
        raise TerritoryError(f"geometria {kind!r} não suportada (use Polygon/MultiPolygon)")
    total = wlat = wlon = 0.0
    for polygon in polygons:
        area, lat, lon = ring_metrics(polygon[0])
        holes = sum(ring_metrics(hole)[0] for hole in polygon[1:])
        net = area - holes
        total += net
        wlat += lat * net
        wlon += lon * net
    return total, wlat / total, wlon / total


def load_zones(path, *, territory: str, level: str, version: str, source_id: str, crs: str = "EPSG:4326",
               grid_year: int | None = None, db=None) -> dict:
    path = Path(path)
    init_db(db)
    if level not in LEVELS or crs != "EPSG:4326":
        raise TerritoryError("nível inválido ou CRS diferente de EPSG:4326 (reprojete antes de carregar)")
    sha = sha256_file(path)
    if already_curated("zones_geojson", sha, db):
        return {"status": "ALREADY_CURATED", "sha256": sha}
    run = start_run("zones_geojson", path.name, sha, store_raw(path, sha, db), db)
    quarantine, rows = [], []
    try:
        collection = json.loads(path.read_text(encoding="utf-8"))
        features = collection.get("features") or []
        if collection.get("type") != "FeatureCollection" or not features:
            raise TerritoryError("esperado FeatureCollection não vazio")
        codes = set()
        for index, feature in enumerate(features, start=1):
            props = feature.get("properties") or {}
            code, name = str(props.get("code", "")).strip(), str(props.get("name", "")).strip()
            try:
                if not code or not name or code in codes:
                    raise TerritoryError("code/name ausente ou code duplicado")
                area, lat, lon = feature_metrics(feature.get("geometry") or {})
            except (TerritoryError, KeyError, TypeError, ZeroDivisionError) as exc:
                quarantine.append((path.name, index, "feature_invalida", str(exc)))
                continue
            codes.add(code)
            rows.append((f"{territory}:{level}:{code}:{version}", territory, code, name, level, props.get("group"),
                         json.dumps(feature["geometry"], separators=(",", ":")), crs, grid_year, version,
                         round(lat, 7), round(lon, 7), round(area, 1), source_id))
    except (TerritoryError, json.JSONDecodeError) as exc:
        quarantine.append((path.name, None, "arquivo_invalido", str(exc)))
    if quarantine:
        finish_run(run, "QUARANTINED", received=len(rows) + len(quarantine), valid=len(rows), quarantine=quarantine, db=db)
        return {"status": "QUARANTINED", "run_id": run, "problems": len(quarantine)}
    with connection(db) as con:
        con.execute("BEGIN IMMEDIATE")
        con.executemany("""INSERT INTO zone_versions (zone_version_id, territory, code, name, level, group_label,
                           geometry_geojson, crs, grid_year, version, centroid_lat, centroid_lon, area_m2, source_id)
                           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", rows)
    finish_run(run, "CURATED", received=len(rows), valid=len(rows), manifest={"sha256": sha, "zones": len(rows),
               "territory": territory, "level": level, "version": version, "crs": crs}, db=db)
    return {"status": "CURATED", "run_id": run, "zones": len(rows), "sha256": sha}


def load_population(path, *, territory: str, version: str, source_id: str, reference_year: int, db=None) -> dict:
    path = Path(path)
    init_db(db)
    sha = sha256_file(path)
    if already_curated("population_csv", sha, db):
        return {"status": "ALREADY_CURATED", "sha256": sha}
    run = start_run("population_csv", path.name, sha, store_raw(path, sha, db), db)
    quarantine, rows = [], []
    with connection(db) as con:
        zones = {r["code"]: r["zone_version_id"] for r in con.execute(
            "SELECT code, zone_version_id FROM zone_versions WHERE territory=? AND version=?", (territory, version))}
    try:
        records = read_csv_rows(path, {"zone_code", "dimension", "category", "eligible_population", "allocation_method"})
    except ValueError as exc:
        records, quarantine = [], [(path.name, None, "cabecalho", str(exc))]
    seen = set()
    for row in records:
        line = row["__line__"]
        try:
            zone = zones.get(row["zone_code"])
            dimension, category = row["dimension"].strip(), row["category"].strip()
            population = float(row["eligible_population"])
            not_alloc = float(row.get("not_allocable") or 0)
            if zone is None:
                raise TerritoryError("zone_code sem zona carregada")
            if dimension not in DIMENSIONS or (dimension == "total" and category != "total"):
                raise TerritoryError("dimensão/categoria inválida")
            if population < 0 or not_alloc < 0 or population != population:
                raise TerritoryError("população negativa ou inválida")
            key = (zone, dimension, category)
            if key in seen:
                raise TerritoryError("estrato duplicado")
            seen.add(key)
            rows.append((zone, source_id, reference_year, dimension, category, population, not_alloc,
                         row["allocation_method"].strip(), None, row.get("uncertainty") or None))
        except (TerritoryError, ValueError) as exc:
            quarantine.append((path.name, line, "linha_invalida", str(exc)))
    if quarantine:
        finish_run(run, "QUARANTINED", received=len(records), valid=len(rows), quarantine=quarantine, db=db)
        return {"status": "QUARANTINED", "run_id": run, "problems": len(quarantine)}
    with connection(db) as con:
        con.execute("BEGIN IMMEDIATE")
        con.executemany("""INSERT INTO population_strata (zone_version_id, source_id, reference_year, dimension, category,
                           eligible_population, not_allocable, allocation_method, coverage, uncertainty)
                           VALUES (?,?,?,?,?,?,?,?,?,?)""", rows)
    finish_run(run, "CURATED", received=len(records), valid=len(rows), manifest={"sha256": sha, "rows": len(rows)}, db=db)
    return {"status": "CURATED", "run_id": run, "rows": len(rows), "sha256": sha}


def zones_geojson(con, territory: str, version: str | None = None) -> dict:
    sql = """SELECT z.*, (SELECT eligible_population FROM population_strata p WHERE p.zone_version_id=z.zone_version_id
             AND p.dimension='total') AS population, d.evidence_nature FROM zone_versions z
             JOIN data_sources d ON d.source_id=z.source_id WHERE z.territory=?"""
    args = [territory]
    if version:
        sql += " AND z.version=?"
        args.append(version)
    features = []
    for row in con.execute(sql + " ORDER BY z.code", args):
        features.append({"type": "Feature", "geometry": json.loads(row["geometry_geojson"]),
                         "properties": {k: row[k] for k in ("zone_version_id", "code", "name", "level", "group_label",
                                                            "version", "crs", "area_m2", "population", "evidence_nature")}})
    return {"type": "FeatureCollection", "features": features}
