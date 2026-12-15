#!/usr/bin/env python3
"""Prepare the WHOLE municipality of São Paulo (IBGE 2022 census sectors) for the straight-line L1R reproduction.

Needs only files fetched by download_real_inputs.py (sector mesh + sector demographics). No OSM is required:
L1R is straight-line, so it uses just sector centroids and the stop register. Output in <dir>/municipio:
  setores_sp.geojson (simplified ~5 m) and setores_sp_populacao.csv (total only), grouped by district name.
Usage: python scripts/prepare_municipio_sp.py --dir "D:/Cache Drive/Claude Temp/staging/sigtp-real"
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import zipfile
from pathlib import Path

MUN_SP = "3550308"


def num(value: str) -> float:
    return 0.0 if value in ("", ".", "X") else float(value.replace(".", "").replace(",", "."))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", type=Path, required=True)
    args = parser.parse_args()
    import shapefile
    from shapely.geometry import mapping, shape

    out = args.dir / "municipio"
    out.mkdir(exist_ok=True)
    with zipfile.ZipFile(args.dir / "ibge/Agregados_por_setores_demografia_BR.zip") as z:
        raw = z.read(z.namelist()[0])
    text = raw.decode("utf-8-sig") if raw[:3] == b"\xef\xbb\xbf" else raw.decode("latin-1")
    pop = {r["CD_setor"]: num(r["V01006"]) for r in csv.DictReader(io.StringIO(text), delimiter=";") if r["CD_setor"].startswith(MUN_SP)}
    z = zipfile.ZipFile(args.dir / "ibge/SP_setores_CD2022.zip")
    reader = shapefile.Reader(shp=io.BytesIO(z.read("SP_setores_CD2022.shp")), dbf=io.BytesIO(z.read("SP_setores_CD2022.dbf")),
                              shx=io.BytesIO(z.read("SP_setores_CD2022.shx")), encoding="utf-8")
    features, rows, no_pop = [], [], 0
    for sr in reader.iterShapeRecords():
        rec = sr.record.as_dict()
        if str(rec["CD_MUN"]) != MUN_SP:
            continue
        code = str(rec["CD_SETOR"])
        if code not in pop:
            no_pop += 1
            continue
        geom = shape(sr.shape.__geo_interface__).simplify(0.00005, preserve_topology=True)
        features.append({"type": "Feature", "geometry": mapping(geom), "properties": {"code": code, "name": f"Setor {code}", "group": rec["NM_DIST"]}})
        rows.append([code, "total", "total", pop[code], 0, "censo_2022_agregado_setor"])
    (out / "setores_sp.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    with (out / "setores_sp_populacao.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["zone_code", "dimension", "category", "eligible_population", "not_allocable", "allocation_method"])
        w.writerows(rows)
    print(f"setores com população: {len(features)}; sem linha de demografia (sem moradores): {no_pop}; população: {sum(r[3] for r in rows):,.0f}".replace(",", "."))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
