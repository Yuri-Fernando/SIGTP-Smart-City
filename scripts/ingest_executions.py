#!/usr/bin/env python3
"""Ingest trip executions (C11) from a CSV, bound to dated instances (C09). All-or-nothing transaction.

The source must already exist in data_sources (C19) with nature REAL_OBSERVADO (real feeds) or SINTETICO
(synthetic feeds only). Rows are idempotent by ingest_key. Columns:
ingest_key,trip_id,service_date,state,actual_start,actual_end,vehicle_id,reason,evidence,received_at
(state: COMPLETED|PARTIAL|CANCELLED_CONFIRMED|INDETERMINATE; instants ISO 8601 with offset or Z).

Register a real source first, e.g.:
python scripts/ingest_executions.py --register-source SRC_DESPACHO_2026 --producer "Operadora X" \
    --title "Planilha de despacho autorizada" --license internal_only
"""
import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from sigtp.db import connection, init_db  # noqa: E402
from sigtp.execution import ExecutionError, find_instance, ingest_execution  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Ingestão idempotente de execuções C11.")
    parser.add_argument("csvfile", nargs="?", type=Path)
    parser.add_argument("--feed")
    parser.add_argument("--source")
    parser.add_argument("--register-source", metavar="SOURCE_ID")
    parser.add_argument("--producer")
    parser.add_argument("--title")
    parser.add_argument("--license", default="internal_only")
    args = parser.parse_args()
    init_db()
    try:
        with connection() as con:
            con.execute("BEGIN IMMEDIATE")
            if args.register_source:
                if not (args.producer and args.title):
                    raise ExecutionError("--producer e --title são obrigatórios para registrar a fonte")
                con.execute("""INSERT INTO data_sources (source_id, producer, title, license, evidence_nature,
                               access_restriction) VALUES (?,?,?,?, 'REAL_OBSERVADO', 'restricted')""",
                            (args.register_source, args.producer, args.title, args.license))
                print(f"Fonte {args.register_source} registrada como REAL_OBSERVADO (acesso restrito).")
            if args.csvfile:
                if not (args.feed and args.source):
                    raise ExecutionError("--feed e --source são obrigatórios para ingerir")
                stats = {"created": 0, "duplicate": 0}
                with args.csvfile.open(encoding="utf-8-sig", newline="") as fh:
                    for row in csv.DictReader(fh):
                        instance = find_instance(con, args.feed, row["trip_id"], row["service_date"])
                        result = ingest_execution(con, instance_id=instance, state=row["state"],
                                                  ingest_key=row["ingest_key"], source_id=args.source,
                                                  actual_start=row.get("actual_start") or None,
                                                  actual_end=row.get("actual_end") or None,
                                                  vehicle_id=row.get("vehicle_id") or None, reason=row.get("reason") or None,
                                                  evidence=row.get("evidence") or None,
                                                  received_at=row.get("received_at") or None, actor="cli")
                        stats["duplicate" if result["duplicate"] else "created"] += 1
                print(stats)
    except (ExecutionError, KeyError, OSError) as exc:
        print(f"ERRO (nada foi gravado): {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
