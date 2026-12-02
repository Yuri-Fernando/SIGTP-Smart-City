"""Versioned, additive SQLite migrations with a verified backup before changing an existing database.

Rules (ADR-001):
- migrations are files ``NNNN_name.sql`` applied in order and recorded in ``schema_migrations``;
- a database created by v0.1/v0.2.0 (has ``feeds`` but no ``schema_migrations``) is recognised as
  baseline ``0001`` without re-running it;
- before applying any migration to a non-empty database, a copy is made with the SQLite backup API and
  checked with ``PRAGMA integrity_check``; rollback = restore that file;
- each migration runs inside one transaction; on error nothing of that migration persists.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).with_name("migrations")


class MigrationError(RuntimeError):
    pass


def available() -> list[tuple[str, Path]]:
    files = sorted(MIGRATIONS_DIR.glob("[0-9][0-9][0-9][0-9]_*.sql"))
    return [(path.name.split("_", 1)[0], path) for path in files]


def _has_table(con: sqlite3.Connection, name: str) -> bool:
    return con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def applied(con: sqlite3.Connection) -> set[str]:
    if not _has_table(con, "schema_migrations"):
        return set()
    return {row[0] for row in con.execute("SELECT version FROM schema_migrations")}


def backup(db_file: Path, label: str) -> Path:
    """Copy the database with the online backup API and verify the copy."""
    folder = db_file.parent / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    target = folder / f"{db_file.stem}.{stamp}.pre-{label}.sqlite3"
    src = sqlite3.connect(db_file)
    dst = sqlite3.connect(target)
    try:
        src.backup(dst)
        if dst.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise MigrationError(f"Backup integrity check failed: {target}")
        tables = [r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        for table in tables:
            a = src.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            b = dst.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            if a != b:
                raise MigrationError(f"Backup row count mismatch on {table}")
    finally:
        dst.close()
        src.close()
    return target


def migrate(db_file: str | Path) -> dict:
    db_file = Path(db_file)
    db_file.parent.mkdir(parents=True, exist_ok=True)
    existed = db_file.exists() and db_file.stat().st_size > 0
    con = sqlite3.connect(db_file, isolation_level=None)
    con.execute("PRAGMA foreign_keys=ON")
    report = {"applied": [], "baseline_detected": False, "backup": None}
    try:
        if not _has_table(con, "schema_migrations"):
            con.execute("""CREATE TABLE schema_migrations (
                version TEXT PRIMARY KEY, name TEXT NOT NULL, applied_at TEXT NOT NULL, note TEXT)""")
            if _has_table(con, "feeds"):
                con.execute("INSERT INTO schema_migrations VALUES(?,?,?,?)",
                            ("0001", "0001_baseline_v01.sql", datetime.now(timezone.utc).isoformat(),
                             "baseline detectada em banco v0.1/v0.2.0 existente; script não reexecutado"))
                report["baseline_detected"] = True
        done = applied(con)
        pending = [(v, p) for v, p in available() if v not in done]
        if pending and existed and _has_table(con, "feeds"):
            report["backup"] = str(backup(db_file, pending[0][0]))
        for version, path in pending:
            script = path.read_text(encoding="utf-8")
            try:
                con.execute("BEGIN IMMEDIATE")
                for statement in _split(script):
                    con.execute(statement)
                con.execute("INSERT INTO schema_migrations VALUES(?,?,?,?)",
                            (version, path.name, datetime.now(timezone.utc).isoformat(), None))
                con.execute("COMMIT")
            except sqlite3.Error as exc:
                con.execute("ROLLBACK")
                raise MigrationError(f"Migration {path.name} failed and was rolled back: {exc}") from exc
            report["applied"].append(path.name)
    finally:
        con.close()
    return report


def _split(script: str) -> list[str]:
    """Split a migration into statements, keeping trigger bodies (BEGIN ... END;) intact."""
    statements, buffer = [], []
    for line in script.splitlines():
        stripped = line.strip()
        if not buffer and (not stripped or stripped.startswith("--")):
            continue
        buffer.append(line)
        candidate = "\n".join(buffer)
        if sqlite3.complete_statement(candidate):
            text = candidate.strip()
            if not text.upper().startswith("PRAGMA"):
                statements.append(text)
            buffer = []
    if "\n".join(buffer).strip():
        raise MigrationError("Incomplete SQL statement at end of migration")
    return statements
