"""C09 materialisation job: recurring models (C25) × calendar (C08) + exceptions (C31) → dated instances.

Idempotent: UNIQUE(trip_model_id, service_date) plus INSERT OR IGNORE; re-running a window creates nothing
new. Feeds with only calendar_dates.txt are supported (schedule.service_ids_for_day). Without a declared
IANA timezone, instants cannot be computed and the job refuses to run (no naive datetimes).
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

from .schedule import service_ids_for_day
from .timeutil import TimeSemanticsError, parse_service_date, service_instant, zone

MAX_WINDOW_DAYS = 92


class MaterializationError(ValueError):
    pass


def materialize(con, feed_id: str, date_from: str, date_to: str, actor: str = "local_cli") -> dict:
    try:
        first, last = parse_service_date(date_from), parse_service_date(date_to)
    except TimeSemanticsError as exc:
        raise MaterializationError(str(exc)) from exc
    if last < first:
        raise MaterializationError("date_to precedes date_from")
    if (last - first).days + 1 > MAX_WINDOW_DAYS:
        raise MaterializationError(f"Window limited to {MAX_WINDOW_DAYS} days per run")
    feed = con.execute("SELECT timezone FROM feeds WHERE feed_id=?", (feed_id,)).fetchone()
    if feed is None:
        raise MaterializationError("Unknown feed")
    tz_name = feed["timezone"]
    try:
        zone(tz_name)
    except TimeSemanticsError as exc:
        raise MaterializationError(
            "Feed sem fuso IANA declarado (agency_timezone); instâncias datadas não podem ser materializadas") from exc
    source = con.execute("SELECT source_id FROM data_sources WHERE feed_id=? ORDER BY source_id LIMIT 1",
                         (feed_id,)).fetchone()
    models = [dict(r) for r in con.execute(
        "SELECT trip_model_id, service_id, start_service_s, end_service_s, schedule_version FROM trip_models WHERE feed_id=?",
        (feed_id,))]
    now = datetime.now(timezone.utc).isoformat()
    run = con.execute("""INSERT INTO materialization_runs (feed_id, date_from, date_to, created, already_present,
                         started_at, actor) VALUES (?,?,?,?,?,?,?)""", (feed_id, date_from, date_to, 0, 0, now, actor))
    run_id = run.lastrowid
    created = present = 0
    day = first
    while day <= last:
        active = service_ids_for_day(con, feed_id, day.isoformat())
        for model in models:
            if model["service_id"] not in active:
                continue
            start = service_instant(day, model["start_service_s"], tz_name)
            end = service_instant(day, model["end_service_s"], tz_name)
            cur = con.execute("""INSERT OR IGNORE INTO scheduled_trip_instances (trip_model_id, service_date, timezone,
                    scheduled_start_utc, scheduled_end_utc, scheduled_start_local, scheduled_end_local,
                    start_civil_date, end_civil_date, schedule_version, state, source_id, run_id)
                    VALUES (?,?,?,?,?,?,?,?,?,?,'SCHEDULED',?,?)""",
                              (model["trip_model_id"], day.isoformat(), tz_name,
                               start and start["utc"], end and end["utc"], start and start["local"],
                               end and end["local"], start and start["civil_date"], end and end["civil_date"],
                               model["schedule_version"], source["source_id"] if source else None, run_id))
            if cur.rowcount:
                created += 1
            else:
                present += 1
        day += timedelta(days=1)
    con.execute("UPDATE materialization_runs SET created=?, already_present=? WHERE run_id=?", (created, present, run_id))
    con.execute("INSERT INTO audit_log(event,target,happened_at,actor,detail) VALUES(?,?,?,?,?)",
                ("materialize_c09", feed_id, now, actor,
                 json.dumps({"date_from": date_from, "date_to": date_to, "created": created, "already_present": present})))
    return {"feed_id": feed_id, "date_from": date_from, "date_to": date_to, "timezone": tz_name,
            "created": created, "already_present": present, "run_id": run_id}
