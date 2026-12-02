#!/usr/bin/env python3
"""SIGTP operational CLI (v0.3–v0.6). Every command is local; nothing is published or sent anywhere except the
optional Olho Vivo collection, which needs your own token (SPTRANS_OLHOVIVO_TOKEN) and accepted terms.

  etl-gtfs ZIP --source S [--license L] [--synthetic] [--timezone TZ]    raw → validado → curado (manifest + quarentena)
  load-zones GEOJSON --territory T --level L --version V --source-id S   C03 (cria a fonte C19 se --register)
  load-population CSV --territory T --version V --source-id S --year Y   C28
  load-walk GEOJSON --network-id N --territory T --version V --source-id S   C21/C29
  register-source ID --producer P --title T --nature N [--license L]      C19
  access --territory T --zone-version V --network-id N --feed F --date D [--threshold 500] [--hour-from H --hour-to H]
         [--persist] [--report report.md]                                  A1/A2 + sensibilidade + A3 (relatório reprodutível)
  scenario --territory T --zone-version V --network-id N --feed F --date D --fleet K   SIMULAÇÃO de frota
  olhovivo-collect --source-id S                                           1 snapshot de posições (C12), se configurado
  actor-create NAME --role R [--org O]                                     C32 + chave (exibida uma única vez)
  actor-revoke KEY_ID
  backup                                                                   cópia verificada do banco
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from sigtp import access, governance  # noqa: E402
from sigtp.db import connection, db_path, init_db  # noqa: E402
from sigtp.etl import run_gtfs_etl  # noqa: E402
from sigtp.migrate import backup  # noqa: E402
from sigtp.olhovivo import OlhoVivoClient, OlhoVivoError, parse_positions, store_positions  # noqa: E402
from sigtp.scenario import frequency_scenario  # noqa: E402
from sigtp.territory import load_population, load_zones  # noqa: E402
from sigtp.walknet import load_walk_network  # noqa: E402


def report_markdown(params, result, sens, equity) -> str:
    lines = [f"# Relatório SIGTP — {result['indicator_code']} ({result['evidence_nature']})", "",
             f"Gerado em {datetime.now(timezone.utc).isoformat()} pelo comando `sigtp_cli.py access`.", "",
             "## Parâmetros", "", "```json", json.dumps(params, ensure_ascii=False, indent=2), "```", "",
             "## Resultado", "", "| Campo | Valor |", "|---|---|"]
    for key in ("value", "status", "numerator", "denominator", "not_allocable", "coverage_evaluated", "method_id",
                "stops_with_service", "stops_not_snapped"):
        lines.append(f"| {key} | {result[key]} |")
    lines += ["", f"Comparação em linha reta (não é A1): {result['straight_line_comparison']['value']} %", "",
              "## Sensibilidade ao limiar", "", "| Limiar (m) | Valor (%) |", "|---|---|"]
    lines += [f"| {s['threshold_m']} | {s['value']} |" for s in sens]
    lines += ["", f"## Equidade (A3): {equity['value']} p.p. ({equity['group']['label']} − {equity['reference']['label']})", "",
              "## Fontes", ""] + [f"- {s}" for s in result["sources"]] + ["", "## Limitações", ""] + [f"- {x}" for x in result["limitations"]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("etl-gtfs"); e.add_argument("zip"); e.add_argument("--source", required=True)
    e.add_argument("--license", default="not_assessed"); e.add_argument("--synthetic", action="store_true"); e.add_argument("--timezone")
    z = sub.add_parser("load-zones"); z.add_argument("path")
    for a in ("--territory", "--level", "--version", "--source-id"):
        z.add_argument(a, required=True)
    z.add_argument("--grid-year", type=int)
    pp = sub.add_parser("load-population"); pp.add_argument("path")
    for a in ("--territory", "--version", "--source-id"):
        pp.add_argument(a, required=True)
    pp.add_argument("--year", type=int, required=True)
    w = sub.add_parser("load-walk"); w.add_argument("path")
    for a in ("--network-id", "--territory", "--version", "--source-id"):
        w.add_argument(a, required=True)
    rs = sub.add_parser("register-source"); rs.add_argument("source_id"); rs.add_argument("--producer", required=True)
    rs.add_argument("--title", required=True); rs.add_argument("--license", default="not_assessed")
    rs.add_argument("--nature", required=True, choices=["REAL_PUBLICADO", "REAL_OBSERVADO", "PLANEJADO", "SINTETICO", "PROXY_DERIVADO"])
    ac = sub.add_parser("access")
    for a in ("--territory", "--zone-version", "--network-id", "--feed", "--date"):
        ac.add_argument(a, required=True)
    ac.add_argument("--threshold", type=float, default=500); ac.add_argument("--hour-from", type=int); ac.add_argument("--hour-to", type=int)
    ac.add_argument("--persist", action="store_true"); ac.add_argument("--report")
    sc = sub.add_parser("scenario")
    for a in ("--territory", "--zone-version", "--network-id", "--feed", "--date"):
        sc.add_argument(a, required=True)
    sc.add_argument("--fleet", type=int, required=True); sc.add_argument("--equity-weight", type=float, default=1.0)
    ov = sub.add_parser("olhovivo-collect"); ov.add_argument("--source-id", required=True)
    na = sub.add_parser("actor-create"); na.add_argument("name"); na.add_argument("--role", required=True, choices=governance.ROLES)
    na.add_argument("--org")
    rv = sub.add_parser("actor-revoke"); rv.add_argument("key_id")
    sub.add_parser("backup")
    args = p.parse_args(argv)
    init_db()
    try:
        if args.cmd == "etl-gtfs":
            out = run_gtfs_etl(args.zip, args.source, args.license, synthetic=args.synthetic, timezone_name=args.timezone)
        elif args.cmd == "load-zones":
            out = load_zones(args.path, territory=args.territory, level=args.level, version=args.version,
                             source_id=args.source_id, grid_year=args.grid_year)
        elif args.cmd == "load-population":
            out = load_population(args.path, territory=args.territory, version=args.version, source_id=args.source_id,
                                  reference_year=args.year)
        elif args.cmd == "load-walk":
            out = load_walk_network(args.path, network_id=args.network_id, territory=args.territory, version=args.version,
                                    source_id=args.source_id)
        elif args.cmd == "register-source":
            with connection() as con:
                con.execute("""INSERT INTO data_sources (source_id, producer, title, license, evidence_nature, collected_at)
                               VALUES (?,?,?,?,?,?)""", (args.source_id, args.producer, args.title, args.license, args.nature,
                                                         datetime.now(timezone.utc).isoformat()))
            out = {"registered": args.source_id, "nature": args.nature}
        elif args.cmd == "access":
            params = dict(territory=args.territory, zone_version=args.zone_version, network_id=args.network_id,
                          feed_id=args.feed, service_date=args.date, threshold_m=args.threshold,
                          hour_from=args.hour_from, hour_to=args.hour_to)
            with connection() as con:
                result = access.evaluate(con, **params)
                base = {k: v for k, v in params.items() if k not in ("threshold_m", "hour_from", "hour_to")}
                sens = access.sensitivity(con, **base)
                equity = access.equity_gap(con, group="periferia", reference="referencia", threshold_m=args.threshold, **base)
                if args.persist:
                    result["result_id"] = access.persist(con, result)
            if args.report:
                Path(args.report).write_text(report_markdown(params, result, sens, equity), encoding="utf-8")
            out = {k: result[k] for k in ("indicator_code", "value", "status", "numerator", "denominator", "evidence_nature")}
            out.update(sensitivity=sens, A3=equity["value"])
        elif args.cmd == "scenario":
            with connection() as con:
                out = frequency_scenario(con, territory=args.territory, zone_version=args.zone_version, network_id=args.network_id,
                                         feed_id=args.feed, service_date=args.date, fleet_max=args.fleet,
                                         equity_weight=args.equity_weight)
            out = {k: out[k] for k in ("label", "evidence_nature", "score", "allocation", "vehicles_used", "pareto_frontier", "limitations")}
        elif args.cmd == "olhovivo-collect":
            client = OlhoVivoClient()
            if client.status() == "BLOCKED_BY_CONFIGURATION":
                print("BLOCKED_BY_CONFIGURATION: defina SPTRANS_OLHOVIVO_TOKEN e aceite os termos da SPTrans.", file=sys.stderr)
                return 3
            records = parse_positions(client.positions())
            with connection() as con:
                out = store_positions(con, records, args.source_id)
        elif args.cmd == "actor-create":
            with connection() as con:
                out = governance.create_actor(con, args.name, args.role, args.org)
            out["warning"] = "Guarde a chave agora: ela não é armazenada em texto e não será exibida de novo."
        elif args.cmd == "actor-revoke":
            with connection() as con:
                governance.revoke_key(con, args.key_id)
            out = {"revoked": args.key_id}
        elif args.cmd == "backup":
            out = {"backup": str(backup(db_path(), "manual"))}
    except (ValueError, OlhoVivoError, KeyError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
