"""Generate the deterministic SIGTP v0.4 territorial demo (100% SYNTHETIC), aligned with datasets/demo_v02.

- walk_network.geojson: 100 m street grid; a fictitious river between y = −300 m and −400 m crossed only by
  a bridge at x = 1400 m (the other crossings are kept as segments with barrier="rio_ficticio"), plus an
  isolated block (disconnected component) to exercise topology reporting;
- zones.geojson: 200 m grid cells (group "periferia" south of y = −800 m, "referencia" otherwise) and one far
  zone whose centroid does not snap to the network (not allocable);
- population.csv: synthetic total population per zone plus sexo strata (overlapping dimension, never summed).

Usage: python scripts/build_demo_v04.py
"""
from __future__ import annotations

import csv
import json
from math import cos, pi, radians
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "datasets" / "demo_v04"
LAT0, LON0 = -23.5600, -46.6500
M_LAT = 6371000 * pi / 180
M_LON = M_LAT * cos(radians(LAT0))


def ll(x, y):
    return [round(LON0 + x / M_LON, 7), round(LAT0 + y / M_LAT, 7)]


def line(points, **props):
    return {"type": "Feature", "properties": props, "geometry": {"type": "LineString", "coordinates": [ll(*p) for p in points]}}


def walk_network():
    features = []
    xs, ys = range(-400, 2601, 100), range(-1600, 801, 100)
    for y in ys:
        for x in xs:
            if x + 100 <= 2600:
                features.append(line([(x, y), (x + 100, y)]))
            if y + 100 <= 800:
                crossing_river = y == -400
                if crossing_river and x != 1400:
                    features.append(line([(x, y), (x, y + 100)], barrier="rio_ficticio"))
                else:
                    features.append(line([(x, y), (x, y + 100)]))
    for x in (3000, 3100):
        for y in (0, 100):
            features.append(line([(x, y), (x + 100, y)]))
            features.append(line([(x, y), (x, y + 100)]))
    return {"type": "FeatureCollection", "features": features}


def zones():
    features, population = [], []
    for j, y0 in enumerate(range(-1600, 800, 200)):
        for i, x0 in enumerate(range(-400, 2600, 200)):
            code = f"Z{j:02d}{i:02d}"
            ring = [ll(x0, y0), ll(x0 + 200, y0), ll(x0 + 200, y0 + 200), ll(x0, y0 + 200), ll(x0, y0)]
            group = "periferia" if y0 + 100 < -800 else "referencia"
            features.append({"type": "Feature", "properties": {"code": code, "name": f"Célula fictícia {code}", "group": group},
                             "geometry": {"type": "Polygon", "coordinates": [ring]}})
            total = 200 + (i * 37 + j * 53) % 400
            population.append((code, total))
    far = [ll(4000, 0), ll(4200, 0), ll(4200, 200), ll(4000, 200), ll(4000, 0)]
    features.append({"type": "Feature", "properties": {"code": "ZFAR", "name": "Zona fictícia sem malha", "group": "referencia"},
                     "geometry": {"type": "Polygon", "coordinates": [far]}})
    population.append(("ZFAR", 500))
    return {"type": "FeatureCollection", "features": features}, population


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "walk_network.geojson").write_text(json.dumps(walk_network(), separators=(",", ":")), encoding="utf-8")
    collection, population = zones()
    (OUT / "zones.geojson").write_text(json.dumps(collection, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    with (OUT / "population.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["zone_code", "dimension", "category", "eligible_population", "not_allocable", "allocation_method"])
        for code, total in population:
            writer.writerow([code, "total", "total", total, 0, "sintetico_por_celula"])
            female = round(total * 0.52)
            writer.writerow([code, "sexo", "feminino", female, 0, "sintetico_por_celula"])
            writer.writerow([code, "sexo", "masculino", total - female, 0, "sintetico_por_celula"])
    print(f"Wrote synthetic walk network, {len(population)} zones and population strata to {OUT}")


if __name__ == "__main__":
    main()
