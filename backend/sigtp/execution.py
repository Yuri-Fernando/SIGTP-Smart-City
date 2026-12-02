"""C11 trip executions and C27 observed stop passages, always bound to a DATED instance (C09).

Rules (R13 and parecer final):
- states COMPLETED, PARTIAL, CANCELLED_CONFIRMED, INDETERMINATE; anything but INDETERMINATE requires evidence;
- an instance without any execution record is NO_EVIDENCE (derived, never stored as cancellation);
- revisions are append-only: a new revision becomes current and the previous one is kept, not deleted;
- ingestion is idempotent by ``ingest_key``; the same key with a different payload is rejected;
- a passage references the stop OCCURRENCE (C07) of the instance itinerary, so repeated stops are explicit;
- an optional vehicle cannot be on two current executions with overlapping actual intervals;
- synthetic sources may only write into synthetic feeds and real observations only into non-synthetic
  feeds: no fictitious execution is ever attached to a real schedule.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from .timeutil import TimeSemanticsError, normalize_instant

STATES = ("COMPLETED", "PARTIAL", "CANCELLED_CONFIRMED", "INDETERMINATE")
EXECUTION_NATURES = ("REAL_OBSERVADO", "SINTETICO")


class ExecutionError(ValueError):
    pass


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _instant(value, field):
    try:
        return normalize_instant(value)
    except TimeSemanticsError as exc:
        raise ExecutionError(f"{field}: {exc}") from exc


def _check_source(con, instance_id, source_id):
    row = con.execute("""SELECT f.source_type, d.evidence_nature FROM scheduled_trip_instances i
            JOIN trip_models m ON m.trip_model_id=i.trip_model_id JOIN feeds f ON f.feed_id=m.feed_id
            LEFT JOIN data_sources d ON d.source_id=? WHERE i.instance_id=?""", (source_id, instance_id)).fetchone()
    if row is None:
        raise ExecutionError("Unknown scheduled trip instance (C09)")
    nature = row["evidence_nature"]
    if nature is None:
        raise ExecutionError("Unknown source_id (C19)")
    if nature not in EXECUTION_NATURES:
        raise ExecutionError(f"Source nature {nature} cannot evidence an execution")
    if nature == "SINTETICO" and row["source_type"] != "synthetic":
        raise ExecutionError("Synthetic execution refused on a non-synthetic schedule")
    if nature == "REAL_OBSERVADO" and row["source_type"] == "synthetic":
        raise ExecutionError("Real observation refused on a synthetic schedule")
    return nature


def _check_vehicle_overlap(con, vehicle_id, start, end, instance_id):
    if not vehicle_id:
        return
    if not con.execute("SELECT 1 FROM vehicles WHERE vehicle_id=?", (vehicle_id,)).fetchone():
        raise ExecutionError("Unknown vehicle_id (C10)")
    if start is None or end is None:
        return
    clash = con.execute("""SELECT e.execution_id FROM trip_executions e
            WHERE e.vehicle_id=? AND e.is_current=1 AND e.instance_id<>?
              AND e.actual_start_utc IS NOT NULL AND e.actual_end_utc IS NOT NULL
              AND e.actual_start_utc < ? AND ? < e.actual_end_utc""", (vehicle_id, instance_id, end, start)).fetchone()
    if clash:
        raise ExecutionError(f"Vehicle {vehicle_id} overlaps current execution {clash['execution_id']}")


def ingest_execution(con, *, instance_id: int, state: str, ingest_key: str, source_id: str,
                     actual_start: str | None = None, actual_end: str | None = None, vehicle_id: str | None = None,
                     reason: str | None = None, evidence: str | None = None, observed_at: str | None = None,
                     received_at: str | None = None, quality: str | None = None, actor: str = "ingest") -> dict:
    if state not in STATES:
        raise ExecutionError(f"state must be one of {', '.join(STATES)}")
    if not ingest_key or not ingest_key.strip():
        raise ExecutionError("ingest_key is required for idempotent ingestion")
    if state != "INDETERMINATE" and not (evidence and evidence.strip()):
        raise ExecutionError(f"{state} requires evidence; absence of telemetry is not cancellation")
    start, end = _instant(actual_start, "actual_start"), _instant(actual_end, "actual_end")
    if start and end and end < start:
        raise ExecutionError("actual_end precedes actual_start")
    payload = {"instance_id": instance_id, "state": state, "actual_start_utc": start, "actual_end_utc": end,
               "vehicle_id": vehicle_id, "evidence": evidence, "source_id": source_id}
    existing = con.execute("SELECT * FROM trip_executions WHERE ingest_key=?", (ingest_key,)).fetchone()
    if existing:
        if any(existing[key] != value for key, value in payload.items()):
            raise ExecutionError("ingest_key already used with a different payload")
        return {"execution_id": existing["execution_id"], "revision": existing["revision"], "duplicate": True}
    _check_source(con, instance_id, source_id)
    _check_vehicle_overlap(con, vehicle_id, start, end, instance_id)
    current = con.execute("SELECT execution_id, revision FROM trip_executions WHERE instance_id=? AND is_current=1",
                          (instance_id,)).fetchone()
    last_revision = con.execute("SELECT COALESCE(MAX(revision),0) FROM trip_executions WHERE instance_id=?",
                                (instance_id,)).fetchone()[0]
    if current:
        con.execute("UPDATE trip_executions SET is_current=0 WHERE execution_id=?", (current["execution_id"],))
    received = _instant(received_at, "received_at") or _now()
    cur = con.execute("""INSERT INTO trip_executions (instance_id, revision, is_current, state, actual_start_utc,
            actual_end_utc, vehicle_id, reason, evidence, observed_at, received_at, source_id, quality, ingest_key,
            supersedes_execution_id) VALUES (?,?,1,?,?,?,?,?,?,?,?,?,?,?,?)""",
                      (instance_id, last_revision + 1, state, start, end, vehicle_id, reason, evidence,
                       _instant(observed_at, "observed_at"), received, source_id, quality, ingest_key,
                       current["execution_id"] if current else None))
    con.execute("INSERT INTO audit_log(event,target,happened_at,actor,detail) VALUES(?,?,?,?,?)",
                ("c11_revision", f"instance:{instance_id}", received, actor,
                 json.dumps({"revision": last_revision + 1, "state": state, "supersedes": current and current["execution_id"]})))
    return {"execution_id": cur.lastrowid, "revision": last_revision + 1, "duplicate": False}


def ingest_passage(con, *, execution_id: int, ingest_key: str, source_id: str, method: str,
                   sequence: int | None = None, stop_id: str | None = None, actual_arrival: str | None = None,
                   actual_departure: str | None = None, precision_s: int | None = None,
                   observed_at: str | None = None, received_at: str | None = None, quality: str | None = None) -> dict:
    execution = con.execute("""SELECT e.execution_id, e.instance_id, m.itinerary_version_id FROM trip_executions e
            JOIN scheduled_trip_instances i ON i.instance_id=e.instance_id
            JOIN trip_models m ON m.trip_model_id=i.trip_model_id WHERE e.execution_id=?""", (execution_id,)).fetchone()
    if execution is None:
        raise ExecutionError("Unknown execution (C11)")
    if sequence is not None:
        occurrences = con.execute("SELECT itinerary_stop_id FROM itinerary_stops WHERE itinerary_version_id=? AND sequence=?",
                                  (execution["itinerary_version_id"], sequence)).fetchall()
    elif stop_id is not None:
        occurrences = con.execute("SELECT itinerary_stop_id FROM itinerary_stops WHERE itinerary_version_id=? AND stop_id=?",
                                  (execution["itinerary_version_id"], stop_id)).fetchall()
        if len(occurrences) > 1:
            raise ExecutionError(f"Stop {stop_id} repeats in this itinerary; provide the occurrence sequence")
    else:
        raise ExecutionError("Provide the occurrence sequence (preferred) or a non-repeated stop_id")
    if not occurrences:
        raise ExecutionError("Stop occurrence does not belong to the itinerary of this dated trip")
    arrival, departure = _instant(actual_arrival, "actual_arrival"), _instant(actual_departure, "actual_departure")
    if arrival is None and departure is None:
        raise ExecutionError("A passage needs an observed arrival or departure")
    existing = con.execute("SELECT * FROM observed_stop_passages WHERE ingest_key=?", (ingest_key,)).fetchone()
    occurrence_id = occurrences[0]["itinerary_stop_id"]
    if existing:
        same = (existing["execution_id"], existing["itinerary_stop_id"], existing["actual_arrival_utc"],
                existing["actual_departure_utc"]) == (execution_id, occurrence_id, arrival, departure)
        if not same:
            raise ExecutionError("ingest_key already used with a different payload")
        return {"passage_id": existing["passage_id"], "duplicate": True}
    _check_source(con, execution["instance_id"], source_id)
    cur = con.execute("""INSERT INTO observed_stop_passages (execution_id, itinerary_stop_id, actual_arrival_utc,
            actual_departure_utc, method, precision_s, observed_at, received_at, source_id, quality, ingest_key)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                      (execution_id, occurrence_id, arrival, departure, method, precision_s,
                       _instant(observed_at, "observed_at"), _instant(received_at, "received_at") or _now(),
                       source_id, quality, ingest_key))
    return {"passage_id": cur.lastrowid, "duplicate": False}


def find_instance(con, feed_id: str, trip_id: str, service_date: str):
    row = con.execute("""SELECT i.instance_id FROM scheduled_trip_instances i JOIN trip_models m
            ON m.trip_model_id=i.trip_model_id WHERE m.feed_id=? AND m.trip_id=? AND i.service_date=?""",
                      (feed_id, trip_id, service_date)).fetchone()
    if row is None:
        raise ExecutionError(f"No dated instance for trip {trip_id} on {service_date}; materialize first")
    return row["instance_id"]
