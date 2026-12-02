#!/usr/bin/env python3
"""Materialise dated scheduled trips (C09) for a feed and window. Idempotent: re-running creates nothing new.

Example: python scripts/materialize.py GTFS_xxxxxxxx --from 2026-12-01 --to 2026-12-31
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from sigtp.db import connection, init_db  # noqa: E402
from sigtp.materialize import MaterializationError, materialize  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="Gera instâncias C09 (viagens programadas datadas).")
    parser.add_argument("feed_id")
    parser.add_argument("--from", dest="date_from", required=True, help="YYYY-MM-DD (data de serviço)")
    parser.add_argument("--to", dest="date_to", required=True, help="YYYY-MM-DD (inclusiva; máx. 92 dias)")
    args = parser.parse_args()
    init_db()
    try:
        with connection() as con:
            con.execute("BEGIN IMMEDIATE")
            print(materialize(con, args.feed_id, args.date_from, args.date_to, actor="cli"))
    except MaterializationError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
