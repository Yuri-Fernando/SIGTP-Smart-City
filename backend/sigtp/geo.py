"""Explicitly limited centroid-proxy distance calculations, not SDG 11.2.1."""
from __future__ import annotations
from math import asin, cos, isfinite, radians, sin, sqrt


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    lat1, lon1, lat2, lon2 = map(radians, (lat1, lon1, lat2, lon2))
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    return 2 * 6371000 * asin(min(1.0, sqrt(a)))


def centroid_coverage(zones: list[dict], stops: list[dict], threshold_m: float) -> dict:
    """Demo-only: weighted residents of zone centroids near any point.

    NEVER use this as official population-in-walkable-buffers metric.
    """
    if not isfinite(threshold_m) or not 0 < threshold_m <= 10_000:
        raise ValueError("threshold_m must be between 0 and 10000")
    enriched = []
    total = covered = 0
    for z in zones:
        pop = int(z["population"])
        total += pop
        closest = min((haversine_m(z["representative_lat"], z["representative_lon"],
                                   s["lat"], s["lon"]) for s in stops), default=None)
        yes = closest is not None and closest <= threshold_m
        covered += pop if yes else 0
        enriched.append({**z, "nearest_stop_m": round(closest, 1) if closest is not None else None,
                         "covered_proxy": yes})
    return {"percentage": round(100 * covered / total, 2) if total else None,
            "total_population_demo": total, "population_covered_demo": covered,
            "threshold_m": threshold_m, "zones": enriched,
            "method": "zone_centroid_haversine_proxy_NOT_11_2_1",
            "warning": "DEMONSTRAÇÃO SINTÉTICA: centróides de zonas, não áreas caminháveis. Não é estimativa oficial da SPTrans/ONU."}


def scenario_add_stop(zones: list[dict], stops: list[dict], lat: float, lon: float, radius_m: float) -> dict:
    if not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("Invalid WGS84 coordinates")
    base = centroid_coverage(zones, stops, radius_m)
    proposal = centroid_coverage(zones, [*stops, {"lat": lat, "lon": lon}], radius_m)
    before, after = base["percentage"], proposal["percentage"]
    delta = round(after - before, 2) if before is not None and after is not None else None
    return {"before": base["percentage"], "after": proposal["percentage"],
            "delta_percentage_points": delta, "radius_m": radius_m,
            "status": "geometry_only_counterfactual_synthetic",
            "warning": "Não considera frequência, viabilidade viária, segurança, demanda, integração ou custos; não é recomendação operacional."}
