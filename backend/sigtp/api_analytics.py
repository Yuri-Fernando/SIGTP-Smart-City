"""API v2 — analytics (v0.3 ETL/território, v0.4 acesso e indicadores, v0.6 cenários e previsão). Read-only."""
from __future__ import annotations

import csv
import io
import json

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from . import access, opsmetrics
from .db import connection
from .etl import q1_completeness
from .forecast import ForecastError, completed_trips_series, evaluate_baselines
from .olhovivo import OlhoVivoClient
from .scenario import frequency_scenario
from .territory import zones_geojson
from .walknet import WalkNetworkError

router = APIRouter(prefix="/api/v2", tags=["v2 — análises (v0.3–v0.6)"])
DATE = r"^\d{4}-\d{2}-\d{2}$"


def _guard(fn):
    try:
        return fn()
    except (access.AccessError, WalkNetworkError, ValueError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(404, f"Referência desconhecida: {exc}") from exc


@router.get("/etl/runs", summary="Execuções ETL (raw → validado → curado) e quarentena")
def etl_runs():
    with connection() as con:
        runs = [dict(r) for r in con.execute("SELECT * FROM etl_runs ORDER BY run_id DESC LIMIT 200")]
        quarantine = [dict(r) for r in con.execute("SELECT * FROM etl_quarantine ORDER BY quarantine_id DESC LIMIT 500")]
    for run in runs:
        run["manifest"] = json.loads(run.pop("manifest_json")) if run.get("manifest_json") else None
    return {"runs": runs, "quarantine": quarantine}


@router.get("/indicators/q1", summary="Q1 — completude por execução ETL")
def q1():
    with connection() as con:
        return q1_completeness(con)


@router.get("/integrations/olhovivo", summary="Estado da integração Olho Vivo (sem chamada externa)")
def olhovivo_status():
    client = OlhoVivoClient(transport=object())
    return {"status": client.status(), "base_url": client.base_url,
            "note": "Coleta só por CLI local com token próprio e termos aceitos; nenhum token é exposto pela API."}


@router.get("/cadastral-access", summary="A1C/L1R: acesso a ponto cadastrado (sem horários), por grupo")
def cadastral_access(territory: str | None = None):
    sql = "SELECT * FROM cadastral_access_measurements"
    args = ()
    if territory:
        sql, args = sql + " WHERE territory=?", (territory,)
    with connection() as con:
        rows = [dict(r) for r in con.execute(sql + " ORDER BY mode, threshold_m, group_label", args)]
    for row in rows:
        row["parameters"] = json.loads(row["parameters"])
    return {"items": rows, "warning": "Proxy cadastral sem oferta: não é A1 nem o indicador oficial 11.2.1.",
            "evidence_nature": "PROXY_DERIVADO"}


@router.get("/territory/{territory}/zones.geojson", summary="Zonas (C03) com população total (C28)")
def territory_zones(territory: str, version: str | None = None):
    with connection() as con:
        data = zones_geojson(con, territory, version)
    if not data["features"]:
        raise HTTPException(404, "Território sem zonas carregadas")
    return data


@router.get("/walk-networks", summary="Redes caminháveis (C21) e relatório topológico")
def walk_networks():
    with connection() as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM walk_networks")]
    for row in rows:
        row["topology_report"] = json.loads(row["topology_report"] or "{}")
    return rows


@router.get("/walk-networks/{network_id}.geojson", summary="Segmentos (C29) como GeoJSON; barreiras marcadas")
def walk_network_geojson(network_id: str):
    with connection() as con:
        nodes = {r["node_id"]: (r["lon"], r["lat"]) for r in con.execute(
            "SELECT node_id, lat, lon FROM walk_nodes WHERE network_id=?", (network_id,))}
        if not nodes:
            raise HTTPException(404, "Rede desconhecida")
        features = [{"type": "Feature", "properties": {"length_m": r["length_m"], "barrier": r["barrier"]},
                     "geometry": {"type": "LineString", "coordinates": [nodes[r["from_node"]], nodes[r["to_node"]]]}}
                    for r in con.execute("SELECT from_node, to_node, length_m, barrier FROM walk_segments WHERE network_id=?", (network_id,))]
    return {"type": "FeatureCollection", "features": features}


def _access_params(territory, zone_version, network_id, feed_id, service_date, threshold_m, hour_from, hour_to,
                   dimension, category):
    return dict(territory=territory, zone_version=zone_version, network_id=network_id, feed_id=feed_id,
                service_date=service_date, threshold_m=threshold_m, hour_from=hour_from, hour_to=hour_to,
                dimension=dimension, category=category)


@router.get("/access", summary="A1 (dia) ou A2 (janela) pela rede caminhável, com comparação em linha reta")
def access_indicator(territory: str, zone_version: str, network_id: str, feed_id: str,
                     service_date: str = Query(pattern=DATE), threshold_m: float = Query(500, gt=0, le=2000),
                     hour_from: int | None = Query(None, ge=0, le=47), hour_to: int | None = Query(None, ge=1, le=48),
                     dimension: str = "total", category: str = "total", group: str | None = None):
    params = _access_params(territory, zone_version, network_id, feed_id, service_date, threshold_m, hour_from, hour_to,
                            dimension, category)
    with connection() as con:
        return _guard(lambda: access.evaluate(con, group=group, **params))


@router.get("/access/equity", summary="A3 — diferença de A1 entre grupo e referência (p.p.)")
def access_equity(territory: str, zone_version: str, network_id: str, feed_id: str,
                  service_date: str = Query(pattern=DATE), group: str = "periferia", reference: str = "referencia",
                  threshold_m: float = Query(500, gt=0, le=2000)):
    with connection() as con:
        return _guard(lambda: access.equity_gap(con, group=group, reference=reference, territory=territory,
                                                zone_version=zone_version, network_id=network_id, feed_id=feed_id,
                                                service_date=service_date, threshold_m=threshold_m))


@router.get("/access/sensitivity", summary="Sensibilidade do A1 ao limiar (400/500/600 m)")
def access_sensitivity(territory: str, zone_version: str, network_id: str, feed_id: str,
                       service_date: str = Query(pattern=DATE)):
    with connection() as con:
        return _guard(lambda: access.sensitivity(con, territory=territory, zone_version=zone_version,
                                                 network_id=network_id, feed_id=feed_id, service_date=service_date))


@router.get("/access/export", summary="Exportar A1/A2 por zona em CSV ou GeoJSON com proveniência")
def access_export(territory: str, zone_version: str, network_id: str, feed_id: str,
                  service_date: str = Query(pattern=DATE), format: str = Query("geojson", pattern="^(geojson|csv)$"),
                  threshold_m: float = Query(500, gt=0, le=2000)):
    params = _access_params(territory, zone_version, network_id, feed_id, service_date, threshold_m, None, None, "total", "total")
    with connection() as con:
        result = _guard(lambda: access.evaluate(con, **params))
        zones = {f["properties"]["code"]: f for f in zones_geojson(con, territory, zone_version)["features"]}
    provenance = {"indicator": result["indicator_code"], "method_id": result["method_id"], "service_date": service_date,
                  "threshold_m": threshold_m, "network_id": network_id, "feed_id": feed_id, "sources": result["sources"],
                  "evidence_nature": result["evidence_nature"], "value_total": result["value"]}
    if format == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(["code", "status", "walk_m", "population", "straight_line_within", "method_id", "service_date",
                         "threshold_m", "evidence_nature", "sources"])
        for z in result["zones"]:
            writer.writerow([z["code"], z["status"], z["walk_m"], z["population"], z.get("straight_line_within"), result["method_id"],
                             service_date, threshold_m, result["evidence_nature"], ";".join(result["sources"])])
        return Response(buffer.getvalue(), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="sigtp_{result["indicator_code"]}_{service_date}.csv"'})
    features = []
    for z in result["zones"]:
        base = zones.get(z["code"])
        if base:
            features.append({"type": "Feature", "geometry": base["geometry"], "properties": {**z, "group": base["properties"]["group_label"]}})
    return {"type": "FeatureCollection", "features": features, "provenance": provenance}


@router.get("/feeds/{feed_id}/metrics", summary="A5, O2, O3, O4 por data de serviço")
def feed_metrics(feed_id: str, service_date: str = Query(pattern=DATE), hour_from: int = Query(6, ge=0, le=47),
                 hour_to: int = Query(9, ge=1, le=48)):
    with connection() as con:
        return _guard(lambda: {"A5": opsmetrics.frequency_a5(con, feed_id, service_date, hour_from, hour_to),
                               "O2": opsmetrics.punctuality_o2(con, feed_id, service_date),
                               "O3": opsmetrics.headway_o3(con, feed_id, service_date),
                               "O4": opsmetrics.duration_o4(con, feed_id, service_date)})


@router.get("/indicators/q3", summary="Q3 — auditabilidade do registro C18")
def q3():
    with connection() as con:
        return opsmetrics.auditability_q3(con)


@router.get("/scenarios/frequency", summary="SIMULAÇÃO de intervalos por linha sob restrição de frota")
def scenario_frequency(territory: str, zone_version: str, network_id: str, feed_id: str,
                       service_date: str = Query(pattern=DATE), fleet_max: int = Query(8, ge=0, le=200),
                       equity_weight: float = Query(1.0, ge=1, le=5)):
    with connection() as con:
        return _guard(lambda: frequency_scenario(con, territory=territory, zone_version=zone_version, network_id=network_id,
                                                 feed_id=feed_id, service_date=service_date, fleet_max=fleet_max,
                                                 equity_weight=equity_weight))


@router.get("/forecast/baselines", summary="Avaliação de baselines (somente com série REAL_OBSERVADO)")
def forecast_baselines(feed_id: str):
    with connection() as con:
        series, nature = completed_trips_series(con, feed_id)
    try:
        return evaluate_baselines(series, nature=nature)
    except ForecastError as exc:
        raise HTTPException(422, str(exc)) from exc
