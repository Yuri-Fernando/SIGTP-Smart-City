"""SQLite zero-config demonstration backend; spatial scaling requires PostgreSQL/PostGIS."""
from __future__ import annotations
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DEFAULT_DB = Path(__file__).resolve().parents[2] / "runtime" / "sigtp.sqlite3"


def db_path() -> Path:
    return Path(os.environ.get("SIGTP_DB", str(DEFAULT_DB)))


@contextmanager
def connection(path: str | Path | None = None):
    target = Path(path) if path else db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(target)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def init_db(path: str | Path | None = None) -> None:
    with connection(path) as con:
        con.executescript((Path(__file__).with_name("schema.sql")).read_text(encoding="utf-8"))
