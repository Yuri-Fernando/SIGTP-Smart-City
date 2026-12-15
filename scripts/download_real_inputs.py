#!/usr/bin/env python3
"""Download the public REAL inputs of the focal-district run (no login, no credentials).

  IBGE   Censo 2022: setores censitários de SP (malha) e agregados de demografia por setor       (FTP público)
  GeoSampa  camada ponto_onibus (WFS, paginada, EPSG:4326)                                          (serviço público)
  OSM    vias da caixa de Parelheiros/Marsilac via Overpass (tenta espelhos públicos em ordem)      (ODbL)

Everything goes to <dir> (use a folder OUTSIDE the repository and outside the synced Drive). Existing files are
kept; use --force to download again. The SPTrans GTFS is NOT downloaded here: it requires a developer login.
Be gentle with the public servers: one request at a time, no scraping beyond these files.
Usage: python scripts/download_real_inputs.py --dir "D:/Cache Drive/Claude Temp/staging/sigtp-real"
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

UA = {"User-Agent": "SIGTP-research-prototype"}
IBGE = "https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/"
FILES = {
    "ibge/SP_setores_CD2022.zip": IBGE + "malha_com_atributos/setores/shp/UF/SP/SP_setores_CD2022.zip",
    "ibge/Agregados_por_setores_demografia_BR.zip": IBGE + "Agregados_por_Setor_csv/Agregados_por_setores_demografia_BR.zip",
}
WFS = "https://wfs.geosampa.prefeitura.sp.gov.br/geoserver/geoportal/wfs"
OVERPASS = ["https://overpass.private.coffee/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
            "https://overpass-api.de/api/interpreter"]
BBOX = (-24.05, -46.90, -23.70, -46.45)  # sul, oeste, norte, leste: Parelheiros e Marsilac com folga
QUERY = ('[out:json][timeout:180];way["highway"]["highway"!~"motorway|motorway_link|trunk_link|construction|proposed|raceway|bus_guideway|platform"]'
         '["access"!~"private|no"](%s,%s,%s,%s);out geom;') % BBOX


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=900) as r, dest.open("wb") as out:
        while chunk := r.read(1 << 20):
            out.write(chunk)


def geosampa_stops(dest: Path) -> int:
    hits = urllib.request.urlopen(urllib.request.Request(
        WFS + "?service=WFS&version=2.0.0&request=GetFeature&typeNames=geoportal:ponto_onibus&resultType=hits", headers=UA), timeout=120).read().decode()
    total = int(re.search(r'numberMatched="(\d+)"', hits).group(1))
    features = []
    for start in range(0, total, 5000):
        params = {"service": "WFS", "version": "2.0.0", "outputFormat": "application/json", "srsName": "EPSG:4326", "request": "GetFeature",
                  "typeNames": "geoportal:ponto_onibus", "count": 5000, "startIndex": start, "sortBy": "cd_identificador_ponto_onibus"}
        page = json.loads(urllib.request.urlopen(urllib.request.Request(WFS + "?" + urllib.parse.urlencode(params), headers=UA), timeout=300).read())
        features += page["features"]
        time.sleep(1)
    dest.write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(features)


def osm_ways(dest: Path) -> str:
    for mirror in OVERPASS:
        try:
            request = urllib.request.Request(mirror, data=urllib.parse.urlencode({"data": QUERY}).encode(), headers=UA)
            body = urllib.request.urlopen(request, timeout=300).read()
            if body[:1] == b"{":
                dest.write_bytes(body)
                return mirror
        except OSError as exc:
            print(f"  espelho indisponível: {mirror} ({exc})")
    raise SystemExit("Nenhum espelho do Overpass respondeu; tente novamente mais tarde.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", type=Path, required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    for rel, url in FILES.items():
        dest = args.dir / rel
        if args.force or not dest.exists():
            print("baixando", rel)
            download(url, dest)
    stops = args.dir / "geosampa_ponto_onibus.geojson"
    if args.force or not stops.exists():
        print("GeoSampa: pontos de ônibus:", geosampa_stops(stops))
    ways = args.dir / "osm_parelheiros_marsilac_ways.json"
    if args.force or not ways.exists():
        print("OSM via", osm_ways(ways))
    for path in sorted(p for p in args.dir.rglob("*") if p.is_file() and p.suffix in (".zip", ".geojson", ".json") and "focal" not in p.parts):
        print(f"{path.relative_to(args.dir)}  {path.stat().st_size:>12,} B  sha256={hashlib.sha256(path.read_bytes()).hexdigest()[:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
