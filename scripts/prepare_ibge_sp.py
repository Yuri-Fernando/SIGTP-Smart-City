#!/usr/bin/env python3
"""Prepare REAL territory data for São Paulo from IBGE open data (Censo Demográfico 2022).

Downloads (public FTP, no login): district aggregates (demografia, básico) and the district mesh of SP state.
Outputs, ready for `sigtp_cli.py load-zones` / `load-population`:
  <out>/sp_distritos.geojson   96 districts of the municipality (EPSG:4326 lon/lat; SIRGAS 2000 ≈ WGS84,
                               difference below 1 m, recorded in the manifest), simplified ~3 m
  <out>/sp_distritos_populacao.csv   total, sexo and idade strata (dimensions never summed together); residual
                               people without a classified sex/age are a derived, explicitly labelled category
  <out>/ibge_manifest.json     URLs, access date, SHA-256 and bytes of every downloaded file

The IBGE terms ask for citation of the source; nothing here is redistributed in the repository.
Requires `pyshp` (pure Python): python -m pip install pyshp
Usage: python scripts/prepare_ibge_sp.py --out "D:/Cache Drive/Claude Temp/staging/sigtp-real"
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Agregados_por_Setores_Censitarios/"
FILES = {
    "demografia": BASE + "Agregados_por_Distrito_csv/Agregados_por_distritos_demografia_BR.zip",
    "basico": BASE + "Agregados_por_Distrito_csv/Agregados_por_distritos_basico_BR_20260520.zip",
    "malha": BASE + "malha_com_atributos/distritos/shp/UF/SP/SP_distritos_CD2022.zip",
}
MUN_SP = "3550308"
AGES = ["0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-39", "40-49", "50-59", "60-69", "70+"]
FOCAL = {"Parelheiros", "Marsilac"}


def fetch(url: str, dest: Path) -> dict:
    if not dest.exists():
        req = urllib.request.Request(url, headers={"User-Agent": "SIGTP-research-prototype"})
        dest.write_bytes(urllib.request.urlopen(req, timeout=600).read())
    data = dest.read_bytes()
    return {"url": url, "file": dest.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def read_csv_zip(path: Path) -> list[dict]:
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    text = raw.decode("utf-8-sig") if raw[:3] == b"\xef\xbb\xbf" else raw.decode("latin-1")
    return list(csv.DictReader(io.StringIO(text), delimiter=";"))


def num(value: str) -> float:
    return float(value.replace(".", "").replace(",", ".")) if value not in ("", ".", "X") else 0.0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    import shapefile  # pyshp
    from shapely.geometry import mapping, shape

    raw = args.out / "ibge"
    raw.mkdir(parents=True, exist_ok=True)
    manifest = {"accessed_at": datetime.now(timezone.utc).isoformat(), "source": "IBGE — Censo Demográfico 2022",
                "terms": "dados abertos do IBGE; citar a fonte", "files": [fetch(u, raw / u.rsplit("/", 1)[1]) for u in FILES.values()]}

    demografia = {r["CD_DIST"]: r for r in read_csv_zip(raw / "Agregados_por_distritos_demografia_BR.zip")}
    z = zipfile.ZipFile(raw / "SP_distritos_CD2022.zip")
    reader = shapefile.Reader(shp=io.BytesIO(z.read("SP_distritos_CD2022.shp")), dbf=io.BytesIO(z.read("SP_distritos_CD2022.dbf")),
                              shx=io.BytesIO(z.read("SP_distritos_CD2022.shx")), encoding="utf-8")
    features, rows, problems = [], [], []
    for sr in reader.iterShapeRecords():
        rec = sr.record.as_dict()
        if str(rec["CD_MUN"]) != MUN_SP:
            continue
        code, name = str(rec["CD_DIST"]), rec["NM_DIST"]
        d = demografia.get(code)
        if d is None:
            problems.append(f"{code} {name}: sem linha de demografia")
            continue
        total = num(d["V01006"])
        male, female = num(d["V01007"]), num(d["V01008"])
        age = [num(d[f"V0{1031 + i}"]) for i in range(len(AGES))]
        # O total do IBGE pode superar a soma das classes (moradores sem classe informada). A diferença é
        # registrada como categoria explícita e derivada; negativa ou > 2 % do total é erro.
        sex_gap, age_gap = total - (male + female), total - sum(age)
        for label, gap in (("sexo", sex_gap), ("idade", age_gap)):
            if gap < 0 or gap > 0.02 * total:
                problems.append(f"{code} {name}: diferença de {label} fora do aceitável ({gap} de {total})")
        geom = shape(sr.shape.__geo_interface__).simplify(0.00003, preserve_topology=True)
        features.append({"type": "Feature", "geometry": mapping(geom), "properties": {
            "code": code, "name": name, "group": "estudo_focal" if name in FOCAL else "demais"}})
        method = "censo_2022_agregado_distrito"
        rows.append([code, "total", "total", total, 0, method])
        rows += [[code, "sexo", "masculino", male, 0, method], [code, "sexo", "feminino", female, 0, method]]
        rows += [[code, "idade", label, value, 0, method] for label, value in zip(AGES, age)]
        derived = "derivado_total_menos_classes_informadas"
        if sex_gap > 0:
            rows.append([code, "sexo", "nao_classificado", sex_gap, 0, derived])
        if age_gap > 0:
            rows.append([code, "idade", "nao_classificada", age_gap, 0, derived])
    if problems or len(features) != 96:
        print("PROBLEMAS:", *problems, f"distritos={len(features)}", sep="\n  ")
        return 2
    (args.out / "sp_distritos.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": features},
                                                              ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    with (args.out / "sp_distritos_populacao.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["zone_code", "dimension", "category", "eligible_population", "not_allocable", "allocation_method"])
        writer.writerows(rows)
    manifest.update(districts=len(features), crs_note="SIRGAS 2000 (EPSG:4674) tratado como EPSG:4326; diferença < 1 m",
                    total_population=sum(r[3] for r in rows if r[1] == "total"))
    (args.out / "ibge_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK: {len(features)} distritos, população total {manifest['total_population']:,.0f}".replace(",", "."))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
