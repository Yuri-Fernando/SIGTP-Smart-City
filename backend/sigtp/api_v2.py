"""API v2: itineraries (C05/C07), trip models (C25/C26), dated instances (C09), executions/passages
(C11/C27), provenance (C19/C23/C18/C30) and quality. Read-only except the idempotent C09 materialisation.
Every response carries the evidence nature; no endpoint writes executions (CLI only, ADR-001)."""
from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from .catalog import CLASSES, INDICATORS, QUESTIONS, RULES
from .db import connection
from .indicators import operations_summary
from .itinerary import PICKUP_LABELS
from .materialize import MaterializationError, materialize
from .timeutil import TimeSemanticsError, format_service_seconds, parse_service_date

router = APIRouter(prefix="/api/v2", tags=["v2 — domínio C05–C34"])
DATE = r"^\d{4}-\d{2}-\d{2}$"


def _rows(con, sql, args=()):
    return [dict(r) for r in con.execute(sql, args).fetchall()]


def _feed(con, feed_id):
    row = con.execute("""SELECT f.feed_id, f.source_type, f.source_name, f.timezone, f.timezone_origin, f.license_status,
            d.source_id, d.evidence_nature FROM feeds f LEFT JOIN data_sources d ON d.source_id='SRC_'||f.feed_id
            WHERE f.feed_id=?""", (feed_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Unknown feed")
    return dict(row)


def _page(limit, offset, items, **extra):
    return {"items": items, "limit": limit, "offset": offset, **extra}


@router.get("/classes", summary="Mapeamento C01–C34 → implementação")
def classes():
    return [{"id": c, "name": n, "status": s, "persistence": p, "note": note} for c, n, s, p, note in CLASSES]


@router.get("/rules", summary="Regras R01–R16 e estado de implementação")
def rules():
    return [{"id": r, "name": n, "status": s, "evidence": e} for r, n, s, e in RULES]


@router.get("/questions", summary="Perguntas gerenciais Q01–Q15 (não confundir com indicadores Q1–Q3)")
def questions_v2():
    return [{"id": q, "question": t, "processes": p, "classes": c, "measure": m, "implementation": s}
            for q, t, p, c, m, s in QUESTIONS]


@router.get("/sources", summary="Fontes de dados (C19) com natureza da evidência")
def sources():
    with connection() as con:
        return _rows(con, "SELECT * FROM data_sources ORDER BY evidence_nature, source_id")


@router.get("/indicators", summary="Fichas de indicadores (C23) e série histórica (C18/C30)")
def indicators():
    with connection() as con:
        results = _rows(con, """SELECT r.*, m.parameters AS method_parameters, m.status AS method_status
                                FROM indicator_results r JOIN indicator_methods m USING(method_id)
                                ORDER BY r.indicator_code, r.zone_label, r.period_label""")
        links = _rows(con, "SELECT * FROM indicator_result_sources")
    for row in results:
        row["method_parameters"] = json.loads(row["method_parameters"]) if row["method_parameters"] else None
        row["sources"] = [link for link in links if link["result_id"] == row["result_id"]]
    catalog = [{"code": c, "name": n, "formula": f, "unit": u, "status": s, "method_id": m,
                "value": None if s == "SPECIFIED_NOT_IMPLEMENTED" else "ver resultados/operations",
                "result_status": "NOT_CALCULABLE" if s == "SPECIFIED_NOT_IMPLEMENTED" else None}
               for c, n, f, u, s, m in INDICATORS]
    return {"catalog": catalog, "results": results,
            "warning": "L1/L2 são transcrições SPTrans (300 m em linha reta); A1 e 11.2.1 não foram calculados."}


@router.get("/feeds/{feed_id}/itineraries", summary="Itinerários versionados (C05)")
def itineraries(feed_id: str, route_id: str | None = None, direction_id: int | None = Query(None, ge=0, le=1),
                limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
    with connection() as con:
        feed = _feed(con, feed_id)
        sql = """SELECT i.*, r.route_short_name, (SELECT COUNT(*) FROM trip_models m
                 WHERE m.itinerary_version_id=i.itinerary_version_id) AS trip_models
                 FROM itinerary_versions i JOIN routes r ON r.feed_id=i.feed_id AND r.route_id=i.route_id
                 WHERE i.feed_id=?"""
        args = [feed_id]
        if route_id:
            sql += " AND i.route_id=?"
            args.append(route_id)
        if direction_id is not None:
            sql += " AND i.direction_id=?"
            args.append(direction_id)
        sql += " ORDER BY r.route_short_name, i.direction_id, i.variant_label LIMIT ? OFFSET ?"
        items = _rows(con, sql, (*args, limit, offset))
    return _page(limit, offset, items, feed_id=feed_id, evidence_nature=feed["evidence_nature"])


@router.get("/itineraries/{itinerary_version_id}", summary="Ocorrências de parada (C07) com distâncias e geometria")
def itinerary(itinerary_version_id: str):
    with connection() as con:
        head = con.execute("""SELECT i.*, r.route_short_name, r.route_long_name FROM itinerary_versions i
                              JOIN routes r ON r.feed_id=i.feed_id AND r.route_id=i.route_id
                              WHERE i.itinerary_version_id=?""", (itinerary_version_id,)).fetchone()
        if head is None:
            raise HTTPException(404, "Unknown itinerary version")
        head = dict(head)
        feed = _feed(con, head["feed_id"])
        stops = _rows(con, """SELECT o.*, s.stop_name, s.lat, s.lon FROM itinerary_stops o
                              JOIN stops s ON s.feed_id=o.feed_id AND s.stop_id=o.stop_id
                              WHERE o.itinerary_version_id=? ORDER BY o.sequence""", (itinerary_version_id,))
        shape = _rows(con, "SELECT lat, lon FROM shapes WHERE feed_id=? AND shape_id=? ORDER BY shape_pt_sequence",
                      (head["feed_id"], head["shape_id"])) if head["shape_id"] else []
    counts = {}
    for stop in stops:
        counts[stop["stop_id"]] = counts.get(stop["stop_id"], 0) + 1
        stop["pickup_label"] = PICKUP_LABELS.get(stop["pickup_type"], "código desconhecido")
        stop["drop_off_label"] = PICKUP_LABELS.get(stop["drop_off_type"], "código desconhecido")
    for stop in stops:
        stop["repeated_stop"] = counts[stop["stop_id"]] > 1
    return {**head, "evidence_nature": feed["evidence_nature"], "stops": stops,
            "shape": [[p["lat"], p["lon"]] for p in shape],
            "distance_semantics": ("Distância ao longo da geometria do itinerário do ônibus (shape). Não é distância "
                                   "caminhável nem raio. NULL = sem evidência geométrica confiável. "
                                   "approx_straight_line_m é linha reta entre paradas consecutivas (aproximação)."),
            "unit": "m"}


@router.get("/feeds/{feed_id}/trip-models", summary="Modelos recorrentes de viagem (C25)")
def trip_models(feed_id: str, route_id: str | None = None, limit: int = Query(100, ge=1, le=500),
                offset: int = Query(0, ge=0)):
    with connection() as con:
        feed = _feed(con, feed_id)
        sql = """SELECT m.*, t.route_id, t.direction_id, t.trip_headsign FROM trip_models m
                 JOIN trips t ON t.feed_id=m.feed_id AND t.trip_id=m.trip_id WHERE m.feed_id=?"""
        args = [feed_id]
        if route_id:
            sql += " AND t.route_id=?"
            args.append(route_id)
        items = _rows(con, sql + " ORDER BY m.start_service_s, m.trip_id LIMIT ? OFFSET ?", (*args, limit, offset))
    for item in items:
        item["start_service_time"] = format_service_seconds(item["start_service_s"])
        item["end_service_time"] = format_service_seconds(item["end_service_s"])
    return _page(limit, offset, items, feed_id=feed_id, evidence_nature=feed["evidence_nature"],
                 note="Modelo recorrente: horários em segundos desde a referência do dia de serviço (podem exceder 24h).")


@router.get("/trip-models/{trip_model_id}/stop-times", summary="Horários programados por ocorrência (C26)")
def model_stop_times(trip_model_id: str):
    with connection() as con:
        items = _rows(con, """SELECT h.*, o.sequence, o.stop_id, s.stop_name FROM scheduled_stop_times h
                              JOIN itinerary_stops o ON o.itinerary_stop_id=h.itinerary_stop_id
                              JOIN stops s ON s.feed_id=o.feed_id AND s.stop_id=o.stop_id
                              WHERE h.trip_model_id=? ORDER BY o.sequence""", (trip_model_id,))
    if not items:
        raise HTTPException(404, "Unknown trip model")
    for item in items:
        item["arrival_service_time"] = format_service_seconds(item["arrival_s"])
        item["departure_service_time"] = format_service_seconds(item["departure_s"])
    return items


def _execution_label(state):
    return state or "NO_EVIDENCE"


@router.get("/feeds/{feed_id}/instances", summary="Viagens programadas datadas (C09) com estado de execução")
def instances(feed_id: str, service_date: str = Query(pattern=DATE), route_id: str | None = None,
              direction_id: int | None = Query(None, ge=0, le=1),
              hour_from: int = Query(0, ge=0, le=48, description="Hora de serviço inicial (inclusiva)"),
              hour_to: int = Query(48, ge=1, le=48, description="Hora de serviço final (exclusiva)"),
              limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
    try:
        parse_service_date(service_date)
    except TimeSemanticsError as exc:
        raise HTTPException(422, str(exc)) from exc
    if hour_to <= hour_from:
        raise HTTPException(422, "hour_to must be greater than hour_from")
    with connection() as con:
        feed = _feed(con, feed_id)
        sql = """SELECT i.*, m.trip_id, m.start_service_s, m.end_service_s, m.itinerary_version_id,
                        t.route_id, t.direction_id, t.trip_headsign, r.route_short_name,
                        e.execution_id, e.state AS execution_state, e.revision, e.actual_start_utc, e.actual_end_utc,
                        e.evidence, d.evidence_nature AS execution_nature,
                        (SELECT COUNT(*) FROM observed_stop_passages p WHERE p.execution_id=e.execution_id) AS passages
                 FROM scheduled_trip_instances i JOIN trip_models m ON m.trip_model_id=i.trip_model_id
                 JOIN trips t ON t.feed_id=m.feed_id AND t.trip_id=m.trip_id
                 JOIN routes r ON r.feed_id=t.feed_id AND r.route_id=t.route_id
                 LEFT JOIN trip_executions e ON e.instance_id=i.instance_id AND e.is_current=1
                 LEFT JOIN data_sources d ON d.source_id=e.source_id
                 WHERE m.feed_id=? AND i.service_date=?
                   AND COALESCE(m.start_service_s,0) >= ? AND COALESCE(m.start_service_s,0) < ?"""
        args = [feed_id, service_date, hour_from * 3600, hour_to * 3600]
        if route_id:
            sql += " AND t.route_id=?"
            args.append(route_id)
        if direction_id is not None:
            sql += " AND t.direction_id=?"
            args.append(direction_id)
        items = _rows(con, sql + " ORDER BY m.start_service_s, m.trip_id LIMIT ? OFFSET ?", (*args, limit, offset))
        materialized = con.execute("""SELECT COUNT(*) FROM scheduled_trip_instances i JOIN trip_models m
                                      ON m.trip_model_id=i.trip_model_id WHERE m.feed_id=? AND i.service_date=?""",
                                   (feed_id, service_date)).fetchone()[0]
    for item in items:
        item["execution_state"] = _execution_label(item["execution_state"])
        item["start_service_time"] = format_service_seconds(item["start_service_s"])
        item["end_service_time"] = format_service_seconds(item["end_service_s"])
        item["crosses_midnight"] = bool(item["end_civil_date"] and item["end_civil_date"] != service_date)
        item["schedule_nature"] = feed["evidence_nature"]
    return _page(limit, offset, items, feed_id=feed_id, service_date=service_date, timezone=feed["timezone"],
                 materialized_instances_for_date=materialized, evidence_nature=feed["evidence_nature"],
                 note=("NO_EVIDENCE = nenhum registro de execução; não significa cancelamento. "
                       "Horários de serviço ≥ 24:00 ocorrem no dia civil seguinte."))


@router.get("/instances/{instance_id}", summary="Detalhe da viagem datada: horários absolutos, revisões e passagens")
def instance_detail(instance_id: int):
    with connection() as con:
        head = con.execute("""SELECT i.*, m.trip_id, m.itinerary_version_id, m.feed_id, t.route_id, r.route_short_name
                              FROM scheduled_trip_instances i JOIN trip_models m ON m.trip_model_id=i.trip_model_id
                              JOIN trips t ON t.feed_id=m.feed_id AND t.trip_id=m.trip_id
                              JOIN routes r ON r.feed_id=t.feed_id AND r.route_id=t.route_id
                              WHERE i.instance_id=?""", (instance_id,)).fetchone()
        if head is None:
            raise HTTPException(404, "Unknown scheduled trip instance")
        head = dict(head)
        feed = _feed(con, head["feed_id"])
        schedule = _rows(con, """SELECT o.itinerary_stop_id, o.sequence, o.stop_id, s.stop_name, o.cumulative_distance_m,
                                        o.distance_method, h.arrival_s, h.departure_s, h.time_kind
                                 FROM scheduled_stop_times h JOIN itinerary_stops o ON o.itinerary_stop_id=h.itinerary_stop_id
                                 JOIN stops s ON s.feed_id=o.feed_id AND s.stop_id=o.stop_id
                                 WHERE h.trip_model_id=? ORDER BY o.sequence""", (head["trip_model_id"],))
        revisions = _rows(con, """SELECT e.*, d.evidence_nature FROM trip_executions e JOIN data_sources d USING(source_id)
                                  WHERE e.instance_id=? ORDER BY e.revision""", (instance_id,))
        current = next((r for r in revisions if r["is_current"]), None)
        passages = _rows(con, """SELECT p.*, o.sequence, o.stop_id FROM observed_stop_passages p
                                 JOIN itinerary_stops o ON o.itinerary_stop_id=p.itinerary_stop_id
                                 WHERE p.execution_id=? ORDER BY o.sequence""",
                         (current["execution_id"],)) if current else []
    from datetime import date as _date
    from .timeutil import service_instant
    day = _date.fromisoformat(head["service_date"])
    by_occurrence = {p["itinerary_stop_id"]: p for p in passages}
    for row in schedule:
        row["arrival"] = service_instant(day, row["arrival_s"], head["timezone"])
        row["departure"] = service_instant(day, row["departure_s"], head["timezone"])
        row["arrival_service_time"] = format_service_seconds(row["arrival_s"])
        row["departure_service_time"] = format_service_seconds(row["departure_s"])
        observed = by_occurrence.get(row["itinerary_stop_id"])
        row["observed"] = {"arrival_utc": observed["actual_arrival_utc"], "departure_utc": observed["actual_departure_utc"],
                           "method": observed["method"]} if observed else None
    return {**head, "schedule_nature": feed["evidence_nature"], "execution_state": _execution_label(current and current["state"]),
            "current_execution": current, "revisions": revisions, "stops": schedule,
            "note": "Passagens referenciam a ocorrência C07 (sequência), não apenas o ponto; um ponto repetido aparece duas vezes."}


class MaterializeRequest(BaseModel):
    date_from: str
    date_to: str


@router.post("/feeds/{feed_id}/materialize", summary="Gerar instâncias C09 para uma janela (idempotente)")
def materialize_window(feed_id: str, payload: MaterializeRequest):
    try:
        with connection() as con:
            _feed(con, feed_id)
            con.execute("BEGIN IMMEDIATE")
            return materialize(con, feed_id, payload.date_from, payload.date_to, actor="api_v2")
    except MaterializationError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/feeds/{feed_id}/operations", summary="O1/Q2 por data de serviço (Q04)")
def operations(feed_id: str, service_date: str = Query(pattern=DATE), route_id: str | None = None):
    try:
        with connection() as con:
            return operations_summary(con, feed_id, service_date, route_id)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/feeds/{feed_id}/quality", summary="Qualidade do domínio v0.2 por snapshot")
def domain_quality(feed_id: str):
    with connection() as con:
        feed = _feed(con, feed_id)
        one = lambda sql: con.execute(sql, (feed_id,)).fetchone()[0]  # noqa: E731
        occurrences = one("SELECT COUNT(*) FROM itinerary_stops WHERE feed_id=?")
        by_quality = _rows(con, """SELECT distance_quality, COUNT(*) AS n FROM itinerary_stops WHERE feed_id=?
                                   GROUP BY distance_quality ORDER BY distance_quality""", (feed_id,))
        unit_checks = _rows(con, """SELECT distance_unit_check, COUNT(*) AS n FROM itinerary_versions WHERE feed_id=?
                                    GROUP BY distance_unit_check""", (feed_id,))
        report = {
            "feed_id": feed_id, "evidence_nature": feed["evidence_nature"], "timezone": feed["timezone"],
            "timezone_origin": feed["timezone_origin"],
            "agencies": one("SELECT COUNT(*) FROM agencies WHERE feed_id=?"),
            "shapes": one("SELECT COUNT(DISTINCT shape_id) FROM shapes WHERE feed_id=?"),
            "itineraries": one("SELECT COUNT(*) FROM itinerary_versions WHERE feed_id=?"),
            "stop_occurrences": occurrences,
            "occurrences_with_distance": one("SELECT COUNT(*) FROM itinerary_stops WHERE feed_id=? AND cumulative_distance_m IS NOT NULL"),
            "distance_quality": by_quality, "distance_unit_check": unit_checks,
            "trip_models": one("SELECT COUNT(*) FROM trip_models WHERE feed_id=?"),
            "trips_without_itinerary": one("""SELECT COUNT(*) FROM trips t WHERE t.feed_id=? AND NOT EXISTS
                                              (SELECT 1 FROM trip_models m WHERE m.feed_id=t.feed_id AND m.trip_id=t.trip_id)"""),
            "stop_times_not_provided": one("""SELECT COUNT(*) FROM scheduled_stop_times h JOIN trip_models m
                                              USING(trip_model_id) WHERE m.feed_id=? AND h.time_kind='not_provided'"""),
            "instances": one("""SELECT COUNT(*) FROM scheduled_trip_instances i JOIN trip_models m USING(trip_model_id)
                                WHERE m.feed_id=?"""),
            "legacy_unreconciled_events": one("SELECT COUNT(*) FROM operational_events WHERE feed_id=? AND reconciliation_status='LEGACY_UNRECONCILED'"),
        }
    report["limitations"] = ["Distâncias C07 medidas sobre shape com Terra esférica (erro típico < 0,5% em escala urbana).",
                             "Sem shape: distância NULL; nada é inferido da linha reta.",
                             "Sem agency_timezone: instâncias C09 não são materializadas."]
    return report
