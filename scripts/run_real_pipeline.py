#!/usr/bin/env python3
"""Reproducible REAL-data run for the focal districts (Parelheiros and Marsilac), from downloaded inputs to results.

Order: register sources (C19) → districts and sectors (C03/C28) → OSM walk network (C21/C29) → GeoSampa stops
→ cadastral access (A1C walk, L1R straight line 300 m and the same threshold) → Markdown report.
Refuses to run on an existing database unless --fresh (the real-data DB lives OUTSIDE the repository, in a
folder of your choice, never in the synced Drive). Prepare the inputs first:
  python scripts/prepare_ibge_sp.py  --out <dir>
  python scripts/prepare_focal_sp.py --dir <dir>
Usage: python scripts/run_real_pipeline.py --dir "D:/Cache Drive/Claude Temp/staging/sigtp-real" \
           --db "D:/Cache Drive/Claude Temp/sigtp-real/sigtp_real.sqlite3" --fresh
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = [sys.executable, str(ROOT / "scripts" / "sigtp_cli.py")]
SOURCES = [
    ("SRC_IBGE_CENSO2022_DIST", "IBGE", "Censo Demográfico 2022 — agregados por distrito e malha de distritos (SP)", "dados_abertos_IBGE_citar_fonte", "REAL_PUBLICADO"),
    ("SRC_IBGE_CENSO2022_SETOR", "IBGE", "Censo 2022 — setores censitários (Parelheiros e Marsilac)", "dados_abertos_IBGE_citar_fonte", "REAL_PUBLICADO"),
    ("SRC_OSM_PEDESTRE", "OpenStreetMap contributors", "Vias caminháveis (Overpass) — caixa de Parelheiros/Marsilac", "ODbL © OpenStreetMap contributors", "REAL_PUBLICADO"),
    ("SRC_GEOSAMPA_PONTOS", "Prefeitura de São Paulo — GeoSampa", "Pontos de ônibus (camada ponto_onibus, base GTFS SPTrans)", "GeoSampa dados abertos (conferir termos)", "REAL_PUBLICADO"),
]


def run(*args):
    result = subprocess.run([*CLI, *map(str, args)], capture_output=True, text=True, encoding="utf-8", env=os.environ)
    if result.returncode:
        raise SystemExit(f"FALHOU: {' '.join(map(str, args))}\n{result.stdout}\n{result.stderr}")
    print(f"ok  {args[0]}", result.stdout.strip().splitlines()[-1] if result.stdout.strip() else "")
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", type=Path, required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--fresh", action="store_true", help="apaga o banco de dados reais anterior antes de rodar")
    args = parser.parse_args()
    if args.db.exists():
        if not args.fresh:
            raise SystemExit("O banco já existe; use --fresh para recriá-lo do zero.")
        args.db.unlink()
    if ROOT in args.db.resolve().parents:
        raise SystemExit("O banco de dados reais deve ficar fora do repositório.")
    os.environ["SIGTP_DB"] = str(args.db)
    os.environ["PYTHONIOENCODING"] = "utf-8"
    focal = args.dir / "focal"
    for source_id, producer, title, license_, nature in SOURCES:
        run("register-source", source_id, "--producer", producer, "--title", title, "--license", license_, "--nature", nature)
    run("load-zones", args.dir / "sp_distritos.geojson", "--territory", "SP", "--level", "distrito", "--version", "censo2022",
        "--source-id", "SRC_IBGE_CENSO2022_DIST", "--grid-year", 2022)
    run("load-population", args.dir / "sp_distritos_populacao.csv", "--territory", "SP", "--version", "censo2022",
        "--source-id", "SRC_IBGE_CENSO2022_DIST", "--year", 2022)
    run("load-zones", focal / "setores_focais.geojson", "--territory", "SP", "--level", "setor", "--version", "censo2022-setor",
        "--source-id", "SRC_IBGE_CENSO2022_SETOR", "--grid-year", 2022)
    run("load-population", focal / "setores_focais_populacao.csv", "--territory", "SP", "--version", "censo2022-setor",
        "--source-id", "SRC_IBGE_CENSO2022_SETOR", "--year", 2022)
    run("load-walk", focal / "rede_pedestre_osm.geojson", "--network-id", "OSM_PARELHEIROS_MARSILAC_2026", "--territory", "SP",
        "--version", "osm-2026-12", "--source-id", "SRC_OSM_PEDESTRE")
    run("load-stops", focal / "pontos_onibus_focais.geojson", "--source-id", "SRC_GEOSAMPA_PONTOS")
    report = args.dir / "relatorio_acesso_real.md"
    print(run("access-cadastral", "--territory", "SP", "--zone-version", "censo2022-setor", "--network-id", "OSM_PARELHEIROS_MARSILAC_2026",
              "--stops-source", "SRC_GEOSAMPA_PONTOS", "--threshold", 500, "--report", report))
    print(f"Relatório: {report}")


if __name__ == "__main__":
    main()
