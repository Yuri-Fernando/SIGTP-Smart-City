"""Layered ETL (v0.3): raw (immutable, SHA-256) → staged/validated (report + quarantine) → curated.

- The raw snapshot is copied once to ``<db dir>/raw/<sha256>.<ext>`` and never overwritten.
- A manifest (per-file hash, bytes, rows, validation report) is stored in ``etl_runs`` and in
  ``<db dir>/manifests/<sha256>.json``.
- Blocking problems put the run in QUARANTINED with one row per rule; nothing is curated.
- Re-running the same content is idempotent (ALREADY_CURATED).
- Q1 (completeness) = records_valid / records_received per run.
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from .db import connection, db_path, init_db
from .gtfs import GTFSImportError, _prepare, _read_archive, import_archive

RECOMMENDED = ("agency", "feed_info", "shapes")


def _now():
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def data_dir(db=None) -> Path:
    return Path(db or db_path()).parent


def store_raw(path: Path, sha: str, db=None) -> Path:
    raw = data_dir(db) / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    target = raw / f"{sha}{path.suffix.lower()}"
    if target.exists():
        if sha256_file(target) != sha:
            raise RuntimeError(f"Raw snapshot {target.name} was altered; refusing to continue")
    else:
        shutil.copyfile(path, target)
    return target


def write_manifest(sha: str, manifest: dict, db=None) -> Path:
    folder = data_dir(db) / "manifests"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{sha}.json"
    target.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def start_run(kind: str, name: str, sha: str, raw_path, db=None) -> int:
    with connection(db) as con:
        return con.execute("""INSERT INTO etl_runs (source_kind, input_name, sha256, raw_path, started_at, status)
                              VALUES (?,?,?,?,?,'RUNNING')""", (kind, name, sha, str(raw_path), _now())).lastrowid


def finish_run(run_id: int, status: str, *, received=None, valid=None, feed_id=None, manifest=None,
               message=None, quarantine=(), db=None) -> None:
    with connection(db) as con:
        con.execute("""UPDATE etl_runs SET finished_at=?, status=?, records_received=?, records_valid=?, feed_id=?,
                       manifest_json=?, message=? WHERE run_id=?""",
                    (_now(), status, received, valid, feed_id, json.dumps(manifest, ensure_ascii=False) if manifest else None,
                     message, run_id))
        con.executemany("INSERT INTO etl_quarantine (run_id, file, line, rule, detail) VALUES (?,?,?,?,?)",
                        [(run_id, *q) for q in quarantine])


def already_curated(kind: str, sha: str, db=None):
    with connection(db) as con:
        return con.execute("""SELECT run_id, feed_id FROM etl_runs WHERE source_kind=? AND sha256=? AND status='CURATED'
                              ORDER BY run_id LIMIT 1""", (kind, sha)).fetchone()


def validation_report(data: dict, ignored: list[str]) -> dict:
    """Non-blocking findings of a GTFS snapshot (blocking ones are raised by the importer)."""
    warnings = []
    for name in RECOMMENDED:
        if not data.get(name):
            warnings.append(f"{name}.txt ausente")
    if not data.get("agency"):
        warnings.append("sem agency_timezone: viagens datadas (C09) não poderão ser materializadas sem --timezone")
    served = {r["stop_id"] for r in data["stop_times"]}
    unused_stops = [r["stop_id"] for r in data["stops"] if r["stop_id"] not in served and r.get("location_type", "") in ("", "0")]
    if unused_stops:
        warnings.append(f"{len(unused_stops)} paradas sem stop_times")
    trips_no_shape = [r["trip_id"] for r in data["trips"] if not r.get("shape_id")]
    if trips_no_shape:
        warnings.append(f"{len(trips_no_shape)} viagens sem shape_id: distância C07 ficará NULL")
    used_shapes = {r.get("shape_id") for r in data["trips"]}
    unused_shapes = {r["shape_id"] for r in data["shapes"]} - used_shapes
    if unused_shapes:
        warnings.append(f"{len(unused_shapes)} shapes não referenciados")
    if ignored:
        warnings.append("arquivos fora do escopo: " + ", ".join(ignored))
    if data.get("feed_info"):
        info = data["feed_info"][0]
        dates = [r["end_date"] for r in data["calendar"]] + [r["date"] for r in data["calendar_dates"]]
        if info.get("feed_end_date") and dates and max(dates) > info["feed_end_date"]:
            warnings.append("calendário ultrapassa feed_end_date de feed_info.txt")
    return {"rows": {name: len(rows) for name, rows in data.items()}, "warnings": warnings}


def run_gtfs_etl(path, source_name: str, license_status: str = "not_assessed", *, synthetic: bool = False,
                 timezone_name: str | None = None, db=None) -> dict:
    path = Path(path)
    init_db(db)
    sha = sha256_file(path)
    previous = already_curated("gtfs_zip", sha, db)
    raw = store_raw(path, sha, db)
    run_id = start_run("gtfs_zip", path.name, sha, raw, db)
    if previous:
        finish_run(run_id, "ALREADY_CURATED", feed_id=previous["feed_id"], message=f"igual à execução {previous['run_id']}", db=db)
        return {"run_id": run_id, "status": "ALREADY_CURATED", "feed_id": previous["feed_id"], "sha256": sha}
    files = {}
    try:
        with zipfile.ZipFile(raw) as archive:
            for member in archive.infolist():
                if not member.is_dir() and member.file_size <= 200 * 1024 * 1024:
                    files[member.filename] = {"bytes": member.file_size,
                                              "sha256": hashlib.sha256(archive.read(member)).hexdigest()}
        with raw.open("rb") as stream:
            data, ignored = _read_archive(stream, 2_000_000, 200)
        received = sum(len(rows) for rows in data.values())
        report = validation_report(data, ignored)
        for name, rows in report["rows"].items():
            if f"{name}.txt" in files:
                files[f"{name}.txt"]["rows"] = rows
        _prepare(data, timezone_name)
    except (GTFSImportError, ValueError, zipfile.BadZipFile, csv.Error, OSError) as exc:
        manifest = {"sha256": sha, "files": files, "stage": "validation", "error": str(exc)}
        write_manifest(sha, manifest, db)
        finish_run(run_id, "QUARANTINED", received=locals().get("received"), valid=0, manifest=manifest,
                   message=str(exc), quarantine=[("*", None, "structural_or_referential", str(exc))], db=db)
        return {"run_id": run_id, "status": "QUARANTINED", "sha256": sha, "reason": str(exc)}
    result = import_archive(raw, source_name, license_status, synthetic=synthetic, timezone_name=timezone_name, db_path=db)
    manifest = {"sha256": sha, "files": files, "report": report, "feed_id": result["feed_id"],
                "layers": {"raw": str(raw), "validated": True, "curated": result["feed_id"]},
                "collected_at": _now(), "license_status": license_status}
    write_manifest(sha, manifest, db)
    finish_run(run_id, "CURATED", received=received, valid=received, feed_id=result["feed_id"], manifest=manifest,
               message="; ".join(report["warnings"]) or None, db=db)
    return {"run_id": run_id, "status": "CURATED", "sha256": sha, "feed_id": result["feed_id"],
            "warnings": report["warnings"], "records": received}


def read_csv_rows(path: Path, required: set[str]) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = required - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"colunas ausentes em {path.name}: {', '.join(sorted(missing))}")
        return [dict(row, __line__=reader.line_num) for row in reader]


def q1_completeness(con) -> list[dict]:
    """Q1 per ETL run: valid / received (NOT_CALCULABLE when nothing was received)."""
    rows = []
    for run in con.execute("SELECT * FROM etl_runs WHERE status IN ('CURATED','QUARANTINED') ORDER BY run_id"):
        received, valid = run["records_received"], run["records_valid"]
        rows.append({"run_id": run["run_id"], "source_kind": run["source_kind"], "input": run["input_name"],
                     "status": run["status"], "numerator": valid, "denominator": received,
                     "value": round(100 * valid / received, 1) if received else None,
                     "result_status": "CALCULATED" if received else "NOT_CALCULABLE", "method_id": "Q1_SIGTP_v0.3"})
    return rows
