"""Indicator registry (C18/C19/C23/C30) and the operational indicators O1/Q2 by service date.

- Published SPTrans values are stored as PUBLISHED_SECONDARY with NO numerator/denominator (they were
  not published as counts and are never reconstructed by rounding).
- Every computed output carries method, version, period, unit, sources, coverage and limitations.
- Without eligible scheduled trips the status is NOT_CALCULABLE; zero is reserved for an observed zero.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from .catalog import INDICATORS
from .timeutil import TimeSemanticsError, parse_service_date

L_CODES = {"M0_DAY_300": "L1", "M0_NIGHT_300": "L2"}
COMPARABILITY = {"2023": "IPTC_2023_2024", "2024": "IPTC_2023_2024", "2025": "IPTC_2025_metodo_atualizado"}
NUMERATOR_NOTE = ("Valor transcrito do relatório; numerador e denominador não publicados como contagens "
                  "e não reconstruídos (sem reprodução independente).")


def ensure_registry(con) -> None:
    """Idempotently register C19 sources, C23 methods and C18/C30 published results."""
    now = datetime.now(timezone.utc).isoformat()
    con.execute("""INSERT OR IGNORE INTO data_sources (source_id, producer, title, origin, evidence_nature, license,
                   coverage, note) VALUES ('SRC_SIGTP_PROXY_CENTROID','SIGTP','Proxy de cobertura por centróide (demo)',
                   'backend/sigtp/geo.py','PROXY_DERIVADO','original_projeto','zonas sintéticas',
                   'Haversine centróide–ponto; NÃO é 11.2.1 nem metodologia SPTrans')""")
    for row in con.execute("SELECT * FROM provenance").fetchall():
        con.execute("""INSERT OR IGNORE INTO data_sources (source_id, producer, title, origin, reference_period,
                       collected_at, evidence_nature, license, coverage, note)
                       VALUES (?,?,?,?,?,?,'REAL_PUBLICADO','consultar_termos_site','Município de São Paulo',?)""",
                    (row["dataset_id"], row["producer"], row["title"], row["source_url"], row["reference_period"],
                     row["checked_at"], row["limitations"]))
    for row in con.execute("SELECT DISTINCT method_id, code, unit FROM published_indicators").fetchall():
        year = next((y for y in COMPARABILITY if y in row["method_id"]), None)
        con.execute("""INSERT OR IGNORE INTO indicator_methods (method_id, indicator_code, version, definition, unit,
                       parameters, limitations, status) VALUES (?,?,?,?,?,?,?,'PUBLISHED_EXTERNAL')""",
                    (row["method_id"], L_CODES.get(row["code"], row["code"]), year or "n/d",
                     "Metodologia publicada pela SPTrans (Relatório Integrado da Administração)", row["unit"],
                     json.dumps({"comparability_group": COMPARABILITY.get(year, "nao_avaliado")}),
                     "Transcrição de fonte secundária; não é 11.2.1; diferenças entre grupos de comparabilidade não são impacto causal"))
    for code, name, formula, unit, status, method_id in INDICATORS:
        if method_id:
            con.execute("""INSERT OR IGNORE INTO indicator_methods (method_id, indicator_code, version, definition,
                           formula, unit, limitations, status) VALUES (?,?,?,?,?,?,?,?)""",
                        (method_id, code, method_id.rsplit("_", 1)[-1], name, formula, unit,
                         "Ver docs/03_METODOS_INDICADORES.md; sem dados suficientes o status é NOT_CALCULABLE", status))
            con.execute("UPDATE indicator_methods SET status=? WHERE method_id=?", (status, method_id))
    for row in con.execute("SELECT * FROM published_indicators").fetchall():
        cur = con.execute("""INSERT OR IGNORE INTO indicator_results (indicator_code, method_id, zone_label, period_label,
                       value, unit, status, evidence_nature, numerator_note, calculated_at)
                       VALUES (?,?,?,?,?,?,'PUBLISHED_SECONDARY','REAL_PUBLICADO',?,?)""",
                          (L_CODES.get(row["code"], row["code"]), row["method_id"], row["region"], row["period"],
                           row["value"], row["unit"], NUMERATOR_NOTE, now))
        if cur.rowcount:
            con.execute("INSERT OR IGNORE INTO indicator_result_sources VALUES (?,?,?,?)",
                        (cur.lastrowid, row["source_id"], "publicação", row["note"]))


def operations_summary(con, feed_id: str, service_date: str, route_id: str | None = None) -> dict:
    """O1 and Q2 for the dated instances of one service date (Q04)."""
    try:
        parse_service_date(service_date)
    except TimeSemanticsError as exc:
        raise ValueError(str(exc)) from exc
    feed = con.execute("SELECT f.source_type, d.source_id, d.evidence_nature FROM feeds f LEFT JOIN data_sources d "
                       "ON d.feed_id=f.feed_id WHERE f.feed_id=?", (feed_id,)).fetchone()
    if feed is None:
        raise LookupError("Unknown feed")
    sql = """SELECT COALESCE(e.state,'NO_EVIDENCE') AS state, d.evidence_nature AS execution_nature,
                    e.source_id AS execution_source
             FROM scheduled_trip_instances i JOIN trip_models m ON m.trip_model_id=i.trip_model_id
             JOIN trips t ON t.feed_id=m.feed_id AND t.trip_id=m.trip_id
             LEFT JOIN trip_executions e ON e.instance_id=i.instance_id AND e.is_current=1
             LEFT JOIN data_sources d ON d.source_id=e.source_id
             WHERE m.feed_id=? AND i.service_date=? AND i.state='SCHEDULED'"""
    params = [feed_id, service_date]
    if route_id:
        sql += " AND t.route_id=?"
        params.append(route_id)
    rows = con.execute(sql, params).fetchall()
    counts = {state: 0 for state in ("COMPLETED", "PARTIAL", "CANCELLED_CONFIRMED", "INDETERMINATE", "NO_EVIDENCE")}
    for row in rows:
        counts[row["state"]] += 1
    eligible = len(rows)
    evidenced = counts["COMPLETED"] + counts["PARTIAL"] + counts["CANCELLED_CONFIRMED"]
    natures = sorted({r["execution_nature"] for r in rows if r["execution_nature"]})
    sources = sorted({r["execution_source"] for r in rows if r["execution_source"]} | ({feed["source_id"]} if feed["source_id"] else set()))
    legacy = con.execute("SELECT COUNT(*) FROM operational_events WHERE feed_id=? AND reconciliation_status='LEGACY_UNRECONCILED'",
                         (feed_id,)).fetchone()[0]

    def indicator(code, numerator, method_id, definition):
        base = {"code": code, "method_id": method_id, "definition": definition, "unit": "%",
                "period": service_date, "numerator": numerator, "denominator": eligible,
                "schedule_nature": feed["evidence_nature"], "execution_natures": natures, "sources": sources}
        if eligible == 0:
            return {**base, "value": None, "numerator": None, "denominator": None, "status": "NOT_CALCULABLE",
                    "reason": "Nenhuma viagem programada materializada para a data/filtro (C09)."}
        return {**base, "value": round(100 * numerator / eligible, 1), "status": "CALCULATED"}

    limitations = ["Ausência de registro (NO_EVIDENCE) não é cancelamento; O1 deve ser lido junto com Q2.",
                   "Um único dia de serviço não representa desempenho mensal."]
    if feed["source_type"] == "synthetic" or "SINTETICO" in natures:
        limitations.insert(0, "DEMONSTRAÇÃO SINTÉTICA: programação e execuções inventadas; não descreve a rede de São Paulo.")
    return {"feed_id": feed_id, "service_date": service_date, "route_id": route_id, "eligible_instances": eligible,
            "counts": counts, "legacy_unreconciled_events": legacy,
            "O1": indicator("O1", counts["COMPLETED"], "O1_SIGTP_v0.2", "viagens com conclusão comprovada / viagens programadas elegíveis"),
            "Q2": indicator("Q2", evidenced, "Q2_SIGTP_v0.2", "viagens com evidência suficiente (concluída, parcial ou cancelamento confirmado) / programadas elegíveis"),
            "limitations": limitations}
