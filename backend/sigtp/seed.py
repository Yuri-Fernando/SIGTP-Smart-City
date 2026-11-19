"""Load precisely separated source-derived indicators and synthetic demo network."""
from __future__ import annotations
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from .db import connection, init_db

ROOT = Path(__file__).resolve().parents[2]
DEMO_FEED_ID = "DEMO_2026_FAKE"


def seed(path=None):
    init_db(path)
    now = datetime.now(timezone.utc).isoformat()
    with connection(path) as con:
        con.execute("BEGIN IMMEDIATE")
        if con.execute("SELECT 1 FROM feeds WHERE feed_id=?", (DEMO_FEED_ID,)).fetchone():
            return
        feed = DEMO_FEED_ID
        con.execute("INSERT INTO feeds VALUES(?,?,?,?,?,?,?)", (feed,"synthetic","Cidade Exemplo - rede inventada",None,now,"original_demo","Dados totalmente fictícios: não representam linhas, pontos ou população de São Paulo"))
        for table in ("routes", "stops", "trips", "stop_times", "calendar", "calendar_dates", "zones"):
            pathcsv = ROOT / "datasets" / "demo" / f"{table}.csv"
            with pathcsv.open(encoding="utf-8", newline="") as fh:
                for row in csv.DictReader(fh):
                    row["feed_id"] = feed
                    cols = list(row)
                    con.execute(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join(['?']*len(cols))})", tuple(row.values()))
        with (ROOT/"datasets"/"observed"/"sptrans_indicators_2023_2025.csv").open(encoding="utf-8",newline="") as f:
            for row in csv.DictReader(f):
                con.execute("INSERT OR IGNORE INTO provenance (dataset_id,classification,title,reference_period,producer,source_url,method,limitations,checked_at) VALUES(?,?,?,?,?,?,?,?,?)",
                (row["source_id"],"observed_official",row["dataset_title"],row["period"],"SPTrans",row["source_url"],row["method_id"],row["limitations"],now))
                con.execute("INSERT OR IGNORE INTO published_indicators (code,period,region,value,unit,method_id,source_id,note) VALUES(?,?,?,?,?,?,?,?)",
                (row["code"],row["period"],row["region"],float(row["value"]),row["unit"],row["method_id"],row["source_id"],row["note"]))
        con.execute("INSERT INTO audit_log(event,target,happened_at,actor,detail) VALUES(?,?,?,?,?)",
                    ("bootstrap","DEMO_2026_FAKE",now,"seed",json.dumps({"real_indicator_source":"SPTrans 2025","demo":"invented"})))

if __name__ == "__main__":
    seed()
    print("Database seeded with distinct real published indicators and synthetic operational fixtures.")
