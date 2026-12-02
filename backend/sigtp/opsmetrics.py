"""Operational and audit indicators (v0.4): A5, O2, O3, O4, Q3.

Percentiles use the NEAREST-RANK method (P = value at rank ceil(p/100·n)). Planned (C09/C26) and observed
(C27, current C11 revision) values are always reported separately. Without valid observations the result
is NOT_CALCULABLE; an empty interval is not "no service".
O2 needs a punctuality tolerance approved by the manager; the default here is a DEMONSTRATION parameter.
"""
from __future__ import annotations

from datetime import date, datetime
from math import ceil

from .timeutil import parse_service_date, service_instant

DEMO_TOLERANCE_S = (-60, 300)


def nearest_rank(values: list[float], p: float):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, ceil(p / 100 * len(ordered)) - 1)]


def _ts(iso: str) -> datetime:
    return datetime.fromisoformat(iso.replace("Z", "+00:00"))


def _not_calculable(code, reason, **extra):
    return {"code": code, "status": "NOT_CALCULABLE", "value": None, "reason": reason, **extra}


def _occurrence_rows(con, feed_id, service_date, route_id=None):
    sql = """SELECT i.instance_id, i.service_date, i.timezone, m.trip_id, t.route_id, t.direction_id, o.itinerary_stop_id,
                    o.sequence, o.stop_id, h.departure_s, e.execution_id, e.state, p.actual_departure_utc, p.actual_arrival_utc
             FROM scheduled_trip_instances i JOIN trip_models m ON m.trip_model_id=i.trip_model_id
             JOIN trips t ON t.feed_id=m.feed_id AND t.trip_id=m.trip_id
             JOIN scheduled_stop_times h ON h.trip_model_id=m.trip_model_id
             JOIN itinerary_stops o ON o.itinerary_stop_id=h.itinerary_stop_id
             LEFT JOIN trip_executions e ON e.instance_id=i.instance_id AND e.is_current=1
             LEFT JOIN observed_stop_passages p ON p.execution_id=e.execution_id AND p.itinerary_stop_id=o.itinerary_stop_id
             WHERE m.feed_id=? AND i.service_date=? AND i.state='SCHEDULED'"""
    args = [feed_id, service_date]
    if route_id:
        sql += " AND t.route_id=?"
        args.append(route_id)
    return [dict(r) for r in con.execute(sql, args)]


def frequency_a5(con, feed_id: str, service_date: str, hour_from: int, hour_to: int, route_id: str | None = None) -> dict:
    parse_service_date(service_date)
    if not 0 <= hour_from < hour_to <= 48:
        raise ValueError("janela horária inválida")
    hours = hour_to - hour_from
    groups = {}
    for r in _occurrence_rows(con, feed_id, service_date, route_id):
        if r["departure_s"] is None or not hour_from * 3600 <= r["departure_s"] < hour_to * 3600:
            continue
        key = (r["route_id"], r["direction_id"], r["stop_id"])
        g = groups.setdefault(key, {"planned": set(), "observed": set()})
        g["planned"].add(r["instance_id"])
        if r["actual_departure_utc"]:
            g["observed"].add(r["instance_id"])
    items = [{"route_id": k[0], "direction_id": k[1], "stop_id": k[2],
              "planned_departures": len(v["planned"]), "planned_per_hour": round(len(v["planned"]) / hours, 2),
              "observed_departures": len(v["observed"]),
              "observed_per_hour": round(len(v["observed"]) / hours, 2) if v["observed"] else None}
             for k, v in sorted(groups.items(), key=lambda kv: (kv[0][0], str(kv[0][1]), kv[0][2]))]
    return {"code": "A5", "method_id": "A5_SIGTP_v1", "unit": "partidas/h", "service_date": service_date,
            "hour_from": hour_from, "hour_to": hour_to, "items": items,
            "note": "Programado (C09/C26) e observado (C27) separados; observado ausente = sem registro, não ausência de serviço."}


def punctuality_o2(con, feed_id: str, service_date: str, tolerance_s=DEMO_TOLERANCE_S, approved: bool = False) -> dict:
    delays = []
    for r in _occurrence_rows(con, feed_id, service_date):
        if r["sequence"] != 1 or not r["actual_departure_utc"] or r["departure_s"] is None:
            continue
        planned = service_instant(date.fromisoformat(r["service_date"]), r["departure_s"], r["timezone"])["utc"]
        delays.append((_ts(r["actual_departure_utc"]) - _ts(planned)).total_seconds())
    if not delays:
        return _not_calculable("O2", "nenhuma partida observada elegível")
    early, late = tolerance_s
    ok = sum(1 for d in delays if early <= d <= late)
    return {"code": "O2", "method_id": "O2_SIGTP_v1", "status": "CALCULATED", "unit": "%", "value": round(100 * ok / len(delays), 1),
            "numerator": ok, "denominator": len(delays), "tolerance_s": list(tolerance_s),
            "delay_p50_min": round(nearest_rank(delays, 50) / 60, 2), "delay_p90_min": round(nearest_rank(delays, 90) / 60, 2),
            "tolerance_status": "APROVADA" if approved else "PARAMETRO_DE_DEMONSTRACAO_NAO_APROVADO",
            "percentile_method": "nearest-rank"}


def headway_o3(con, feed_id: str, service_date: str) -> dict:
    by_key = {}
    for r in _occurrence_rows(con, feed_id, service_date):
        if r["departure_s"] is None:
            continue
        by_key.setdefault((r["route_id"], r["direction_id"], r["stop_id"]), []).append(r)
    deviations, unpaired = [], 0
    for rows in by_key.values():
        rows.sort(key=lambda r: r["departure_s"])
        for a, b in zip(rows, rows[1:]):
            obs_a = a["actual_departure_utc"] or a["actual_arrival_utc"]
            obs_b = b["actual_departure_utc"] or b["actual_arrival_utc"]
            if not (obs_a and obs_b):
                unpaired += 1
                continue
            observed = (_ts(obs_b) - _ts(obs_a)).total_seconds()
            deviations.append(abs(observed - (b["departure_s"] - a["departure_s"])) / 60)
    if not deviations:
        return _not_calculable("O3", "sem pares consecutivos correspondentes com passagem observada", unpaired_pairs=unpaired)
    return {"code": "O3", "method_id": "O3_SIGTP_v1", "status": "CALCULATED", "unit": "min",
            "p50": round(nearest_rank(deviations, 50), 2), "p90": round(nearest_rank(deviations, 90), 2),
            "pairs": len(deviations), "unpaired_pairs": unpaired, "percentile_method": "nearest-rank"}


def duration_o4(con, feed_id: str, service_date: str) -> dict:
    rows = con.execute("""SELECT e.actual_start_utc, e.actual_end_utc FROM trip_executions e
            JOIN scheduled_trip_instances i ON i.instance_id=e.instance_id JOIN trip_models m ON m.trip_model_id=i.trip_model_id
            WHERE m.feed_id=? AND i.service_date=? AND e.is_current=1 AND e.state='COMPLETED'
              AND e.actual_start_utc IS NOT NULL AND e.actual_end_utc IS NOT NULL""", (feed_id, service_date)).fetchall()
    minutes = [(_ts(r[1]) - _ts(r[0])).total_seconds() / 60 for r in rows]
    if not minutes:
        return _not_calculable("O4", "nenhuma viagem concluída com relógios válidos")
    return {"code": "O4", "method_id": "O4_SIGTP_v1", "status": "CALCULATED", "unit": "min",
            "p50": round(nearest_rank(minutes, 50), 2), "p90": round(nearest_rank(minutes, 90), 2), "n": len(minutes),
            "percentile_method": "nearest-rank", "note": "Viagens parciais/indeterminadas excluídas."}


def auditability_q3(con) -> dict:
    rows = con.execute("""SELECT r.result_id, r.status, r.value, r.numerator, r.denominator, r.numerator_note, r.method_id,
            (SELECT COUNT(*) FROM indicator_result_sources s WHERE s.result_id=r.result_id) AS n_sources
            FROM indicator_results r""").fetchall()
    if not rows:
        return _not_calculable("Q3", "nenhum indicador publicado no registro C18")
    def auditable(r):
        if not r["n_sources"] or not r["method_id"]:
            return False
        if r["status"] == "NOT_CALCULABLE":
            return True
        has_counts = r["numerator"] is not None and r["denominator"] is not None
        return r["value"] is not None and (has_counts or bool(r["numerator_note"]))
    ok = sum(1 for r in rows if auditable(r))
    return {"code": "Q3", "method_id": "Q3_SIGTP_v1", "status": "CALCULATED", "unit": "%", "value": round(100 * ok / len(rows), 1),
            "numerator": ok, "denominator": len(rows),
            "note": "Transcrições contam como auditáveis por terem fonte, método e justificativa da falta de contagens; não são reprodução independente."}
