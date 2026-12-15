#!/usr/bin/env python3
"""Prepare REAL inputs for the focal districts of the study (Parelheiros and Marsilac, São Paulo/SP).

Inputs already downloaded in <dir>:
  ibge/SP_setores_CD2022.zip, ibge/Agregados_por_setores_demografia_BR.zip   (IBGE, Censo 2022, open data)
  geosampa_ponto_onibus.geojson                                              (GeoSampa WFS, layer ponto_onibus)
  osm_parelheiros_marsilac_ways.json                                         (OpenStreetMap via Overpass, ODbL)
Outputs in <dir>/focal:
  setores_focais.geojson + setores_focais_populacao.csv   531 census sectors, total and sex strata
  rede_pedestre_osm.geojson                               walkable ways as LineStrings (EPSG:4326)
  pontos_onibus_focais.geojson                            GeoSampa stops inside the study box (+1 km)
  focal_manifest.json                                     counts, sums and SHA-256 of every input

Honest limits recorded in the manifest: the OSM network has no barrier layer (rivers, rails and walls are
only represented through missing connectivity); stops are CADASTRAL (no schedule); sector population is the
IBGE "Quantidade de moradores" (V01006).
Usage: python scripts/prepare_focal_sp.py --dir "D:/Cache Drive/Claude Temp/staging/sigtp-real"
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import zipfile
from pathlib import Path

FOCAL = {"355030855": "Parelheiros", "355030852": "Marsilac"}
EXCLUDED_HIGHWAYS = {"motorway", "motorway_link", "trunk_link", "construction", "proposed", "raceway", "bus_guideway", "busway", "platform", "elevator", "corridor", "bus_stop", "rest_area", "services", "escape", "emergency_bay"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def num(value: str) -> float:
    return 0.0 if value in ("", ".", "X") else float(value.replace(".", "").replace(",", "."))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", type=Path, required=True)
    args = parser.parse_args()
    import shapefile  # pyshp
    from shapely.geometry import mapping, shape

    out = args.dir / "focal"
    out.mkdir(exist_ok=True)
    manifest = {"inputs": {}}
    for rel in ("ibge/SP_setores_CD2022.zip", "ibge/Agregados_por_setores_demografia_BR.zip",
                "geosampa_ponto_onibus.geojson", "osm_parelheiros_marsilac_ways.json"):
        manifest["inputs"][rel] = {"bytes": (args.dir / rel).stat().st_size, "sha256": sha(args.dir / rel)}

    # --- population by sector -------------------------------------------------------------------
    with zipfile.ZipFile(args.dir / "ibge/Agregados_por_setores_demografia_BR.zip") as z:
        raw = z.read(z.namelist()[0])
    text = raw.decode("utf-8-sig") if raw[:3] == b"\xef\xbb\xbf" else raw.decode("latin-1")
    pop = {r["CD_setor"]: r for r in csv.DictReader(io.StringIO(text), delimiter=";")}

    z = zipfile.ZipFile(args.dir / "ibge/SP_setores_CD2022.zip")
    base = "SP_setores_CD2022"
    reader = shapefile.Reader(shp=io.BytesIO(z.read(base + ".shp")), dbf=io.BytesIO(z.read(base + ".dbf")),
                              shx=io.BytesIO(z.read(base + ".shx")), encoding="utf-8")
    features, rows, missing, bounds = [], [], [], [180.0, 90.0, -180.0, -90.0]
    for sr in reader.iterShapeRecords():
        rec = sr.record.as_dict()
        if str(rec["CD_DIST"]) not in FOCAL:
            continue
        code = str(rec["CD_SETOR"])
        row = pop.get(code)
        if row is None:
            missing.append(code)
            continue
        geom = shape(sr.shape.__geo_interface__)
        minx, miny, maxx, maxy = geom.bounds
        bounds = [min(bounds[0], minx), min(bounds[1], miny), max(bounds[2], maxx), max(bounds[3], maxy)]
        features.append({"type": "Feature", "geometry": mapping(geom.simplify(0.00002, preserve_topology=True)),
                         "properties": {"code": code, "name": f"Setor {code}", "group": FOCAL[str(rec["CD_DIST"])]}})
        total, male, female = num(row["V01006"]), num(row["V01007"]), num(row["V01008"])
        gap = total - male - female
        if gap < 0 or gap > 0.02 * max(total, 1):
            raise SystemExit(f"{code}: diferença de sexo fora do aceitável ({gap} de {total})")
        method = "censo_2022_agregado_setor"
        rows.append([code, "total", "total", total, 0, method])
        rows += [[code, "sexo", "masculino", male, 0, method], [code, "sexo", "feminino", female, 0, method]]
        if gap > 0:
            rows.append([code, "sexo", "nao_classificado", gap, 0, "derivado_total_menos_classes_informadas"])
    (out / "setores_focais.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                                           ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    with (out / "setores_focais_populacao.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["zone_code", "dimension", "category", "eligible_population", "not_allocable", "allocation_method"])
        w.writerows(rows)
    by_group = {}
    for r in rows:
        if r[1] == "total":
            group = next(f["properties"]["group"] for f in features if f["properties"]["code"] == r[0])
            by_group[group] = by_group.get(group, 0) + r[3]
    manifest["setores"] = {"count": len(features), "sem_linha_de_demografia": missing, "populacao_por_distrito": by_group}

    # --- OSM walkable network ---------------------------------------------------------------------
    pad = 0.012  # ≈ 1.3 km around the sectors
    box = (bounds[0] - pad, bounds[1] - pad, bounds[2] + pad, bounds[3] + pad)
    ways = json.loads((args.dir / "osm_parelheiros_marsilac_ways.json").read_text(encoding="utf-8"))["elements"]
    lines, kinds = [], {}
    for way in ways:
        tags = way.get("tags", {})
        highway = tags.get("highway")
        if highway in EXCLUDED_HIGHWAYS or tags.get("foot") == "no" or "geometry" not in way:
            continue
        coords = [[p["lon"], p["lat"]] for p in way["geometry"]]
        if len(coords) < 2:
            continue
        kinds[highway] = kinds.get(highway, 0) + 1
        props = {"osm_way": way["id"], "highway": highway}
        if tags.get("oneway") in ("yes", "true", "1") and highway not in ("footway", "path", "pedestrian", "steps"):
            props["oneway"] = False  # pedestrians may walk against vehicle one-way streets
        lines.append({"type": "Feature", "properties": props, "geometry": {"type": "LineString", "coordinates": coords}})
    (out / "rede_pedestre_osm.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": lines}, separators=(",", ":")), encoding="utf-8")
    manifest["osm"] = {"ways_downloaded": len(ways), "ways_used": len(lines), "by_highway": dict(sorted(kinds.items(), key=lambda kv: -kv[1])),
                       "note": "sem camada de barreiras; calçadas só quando mapeadas no OSM"}

    # --- GeoSampa stops inside the study box (+1 km) ---------------------------------------------
    stops = json.loads((args.dir / "geosampa_ponto_onibus.geojson").read_text(encoding="utf-8"))["features"]
    kept = [s for s in stops if box[0] <= s["geometry"]["coordinates"][0] <= box[2] and box[1] <= s["geometry"]["coordinates"][1] <= box[3]]
    (out / "pontos_onibus_focais.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": kept}, ensure_ascii=False,
                                                                 separators=(",", ":")), encoding="utf-8")
    manifest["pontos"] = {"total_sp": len(stops), "na_caixa_do_estudo": len(kept), "caixa": [round(v, 5) for v in box],
                          "note": "cadastro de pontos (GeoSampa, derivado do GTFS da SPTrans); sem horários"}
    (out / "focal_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: manifest[k] for k in ("setores", "pontos")}, ensure_ascii=False, indent=1))
    print("osm:", manifest["osm"]["ways_used"], "vias;", list(manifest["osm"]["by_highway"].items())[:6])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
