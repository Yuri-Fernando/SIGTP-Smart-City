from __future__ import annotations
import json
import re
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .db import connection
from .seed import DEMO_FEED_ID, ROOT, seed
from .schedule import active_service_query
from .geo import centroid_coverage, scenario_add_stop
from .catalog import QUESTIONS, PROCESSES
from .api_v2 import router as v2_router
from .api_analytics import router as analytics_router
from .api_gov import router as gov_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    seed()
    yield

app = FastAPI(title="SIGTP Smart City", version="0.6.0", description="API de pesquisa; indicadores SPTrans publicados separados de dados operacionais sintéticos.", lifespan=lifespan)
app.include_router(v2_router)
app.include_router(analytics_router)
app.include_router(gov_router)
app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")


def rows(sql: str, args=()):
    with connection() as con:
        return [dict(x) for x in con.execute(sql, args).fetchall()]


def demo_feed():
    return DEMO_FEED_ID


@app.get("/")
def home():
    return FileResponse(ROOT / "frontend" / "index.html")


@app.get("/api/health")
def health():
    return {"status":"ok","project":"SIGTP","mode":"research_prototype"}


@app.get("/api/meta")
def meta():
    return {"scope":"Ônibus urbano","ods":"11","meta":"11.2",
            "real_data":"Indicadores publicados pela SPTrans 2023-2025, NÃO recalculados",
            "operational_data":"DEMONSTRAÇÃO TOTALMENTE SINTÉTICA",
            "not_official":"Proxies espaciais deste software NÃO são o indicador ODS 11.2.1",
            "readiness":"MVP validável; não produção nem acompanhamento tempo real",
            "v02_domain":"C07 distância no itinerário, C09 viagem datada, C11/C27 execução — demo sintética em DEMO_V02_SINTETICO; ver /api/v2"}


@app.get("/api/feeds")
def feeds():
    return rows("SELECT * FROM feeds ORDER BY imported_at DESC")


@app.get("/api/observed")
def observed():
    return rows("""SELECT i.*,p.title,p.producer,p.source_url,p.classification,p.limitations
        FROM published_indicators i JOIN provenance p ON i.source_id=p.dataset_id
        ORDER BY i.code,i.period""")


@app.get("/api/demo/stops")
def stops():
    return rows("SELECT stop_id,stop_name,lat,lon,wheelchair_boarding FROM stops WHERE feed_id=? ORDER BY stop_id",(demo_feed(),))


@app.get("/api/demo/zones")
def zones():
    return rows("SELECT zone_id,zone_name,population,representative_lat,representative_lon,evidence FROM zones WHERE feed_id=? ORDER BY zone_id",(demo_feed(),))


@app.get("/api/demo/routes")
def routes():
    return rows("""SELECT r.route_id,r.route_short_name,r.route_long_name,COUNT(DISTINCT t.trip_id) AS scheduled_trips
        FROM routes r LEFT JOIN trips t ON r.feed_id=t.feed_id AND r.route_id=t.route_id
        WHERE r.feed_id=? GROUP BY r.route_id,r.route_short_name,r.route_long_name ORDER BY r.route_id""",(demo_feed(),))


@app.get("/api/demo/route/{route_id}/stops")
def route_stops(route_id: str):
    result=rows("""SELECT st.stop_sequence,s.stop_id,s.stop_name,s.lat,s.lon,st.departure_time
        FROM trips t JOIN stop_times st ON st.feed_id=t.feed_id AND st.trip_id=t.trip_id
        JOIN stops s ON s.feed_id=st.feed_id AND s.stop_id=st.stop_id
        WHERE t.feed_id=? AND t.route_id=? AND t.trip_id=(SELECT MIN(trip_id) FROM trips WHERE feed_id=? AND route_id=?)
        ORDER BY st.stop_sequence""", (demo_feed(),route_id,demo_feed(),route_id))
    if not result: raise HTTPException(404,"Route not found")
    return result


@app.get("/api/demo/coverage")
def coverage(radius_m: float = Query(500,gt=0,le=2000)):
    return centroid_coverage(zones(),stops(),radius_m)


class ScenarioStop(BaseModel):
    lat: float = Field(ge=-90,le=90)
    lon: float = Field(ge=-180,le=180)
    radius_m: float = Field(default=500,gt=0,le=2000)


@app.post("/api/demo/scenario/add-stop")
def scenario(payload: ScenarioStop):
    return scenario_add_stop(zones(),stops(),payload.lat,payload.lon,payload.radius_m)


@app.get("/api/demo/frequency")
def frequency():
    """Scheduled START trips (not operated headways), by route/hour, without calendar expansion."""
    return rows("""SELECT r.route_short_name AS route, substr(st.departure_time,1,2) AS hour,
        COUNT(*) AS scheduled_departures
        FROM trips t JOIN routes r ON r.feed_id=t.feed_id AND r.route_id=t.route_id
        JOIN stop_times st ON st.feed_id=t.feed_id AND st.trip_id=t.trip_id AND st.stop_sequence=1
        WHERE t.feed_id=? GROUP BY r.route_short_name,substr(st.departure_time,1,2) ORDER BY route,hour""",(demo_feed(),))


@app.get("/api/demo/quality")
def quality():
    return network_quality(demo_feed())


@app.get("/api/network/{feed_id}/quality", summary="Auditar um snapshot da rede")
def network_quality(feed_id: str):
    """Inventory and structural checks of the subset persisted by SIGTP."""
    feed = feed_id
    with connection() as con:
        metadata = con.execute("""
            SELECT f.*, g.sha256, g.ignored_files
            FROM feeds f LEFT JOIN gtfs_imports g USING (feed_id)
            WHERE f.feed_id=?
        """, (feed,)).fetchone()
        if metadata is None:
            raise HTTPException(404, "Unknown feed")
        def count(table): return con.execute(f"SELECT count(*) FROM {table} WHERE feed_id=?",(feed,)).fetchone()[0]
        count_routes,count_stops,count_trips,count_times=(count(x) for x in ("routes","stops","trips","stop_times"))
        orphan_stops=con.execute("""SELECT COUNT(*) FROM stops s WHERE s.feed_id=? AND NOT EXISTS (
            SELECT 1 FROM stop_times t WHERE t.feed_id=s.feed_id AND t.stop_id=s.stop_id)""",(feed,)).fetchone()[0]
        trips_without_stops=con.execute("""SELECT COUNT(*) FROM trips t WHERE t.feed_id=? AND NOT EXISTS (
            SELECT 1 FROM stop_times s WHERE s.feed_id=t.feed_id AND s.trip_id=t.trip_id)""",(feed,)).fetchone()[0]
        invalid=con.execute("SELECT COUNT(*) FROM stops WHERE feed_id=? AND (ABS(lat)>90 OR ABS(lon)>180)",(feed,)).fetchone()[0]
        start, end = con.execute("""
            WITH used AS (SELECT DISTINCT service_id FROM trips WHERE feed_id=?),
            declared AS (
                SELECT start_date AS first_date, end_date AS last_date FROM calendar
                WHERE feed_id=? AND service_id IN used
                  AND (monday+ tuesday+ wednesday+ thursday+ friday+ saturday+ sunday)>0
                UNION ALL
                SELECT date, date FROM calendar_dates
                WHERE feed_id=? AND service_id IN used AND exception_type=1
            )
            SELECT MIN(first_date), MAX(last_date) FROM declared
        """, (feed, feed, feed)).fetchone()
        untimed = con.execute("""
            SELECT COUNT(*) FROM stop_times WHERE feed_id=? AND COALESCE(departure_time, '')=''
        """, (feed,)).fetchone()[0]

    classification = metadata["source_type"]
    checksum = metadata["sha256"]
    ignored = json.loads(metadata["ignored_files"]) if metadata["ignored_files"] is not None else None
    limitations = ["GTFS Schedule representa horários programados. A execução depende de evidência observada.",
                   "A janela de calendário é declarada e pode conter dias sem serviço."]
    if classification == "synthetic":
        limitations.insert(0, "Dados inteiramente inventados, sem representação da rede municipal.")
    if feed != DEMO_FEED_ID and checksum is None:
        match = re.fullmatch(r"Imported local GTFS ZIP SHA256=([0-9a-f]{64})", metadata["note"])
        checksum = match[1] if match else None
        limitations.append("Importação anterior à auditoria atual. Revise o ZIP antes de usar seus horários.")
    return {
        "feed_id": feed, "classification": classification,
        "source_name": metadata["source_name"], "imported_at": metadata["imported_at"],
        "license_status": metadata["license_status"], "sha256": checksum,
        "snapshot_kind": "demo_fixture" if feed == DEMO_FEED_ID else "gtfs_zip",
        "routes": count_routes, "stops": count_stops, "trips": count_trips, "stop_times": count_times,
        "unreferenced_stops": orphan_stops, "trips_without_stop_times": trips_without_stops,
        "invalid_coordinates": invalid, "stop_times_without_departure": untimed,
        "calendar_start": _iso_date(start), "calendar_end": _iso_date(end),
        "ignored_files": ignored, "limitations": limitations,
    }


def _iso_date(compact):
    if compact is None or not re.fullmatch(r"[0-9]{8}", compact):
        return None
    return f"{compact[:4]}-{compact[4:6]}-{compact[6:]}"


@app.get("/api/questions")
def questions():
    return [{"id":q,"question":title,"processes":proc,"entities":classes,"measure":measure,"requirements_or_limitations":status}
            for q,title,proc,classes,measure,status in QUESTIONS]


@app.get("/api/processes")
def processes():
    return [{"id":p,"name":n} for p,n in PROCESSES]


@app.get('/api/network/{feed_id}/routes')
def imported_routes(feed_id: str, limit:int=Query(100,ge=1,le=500), offset:int=Query(0,ge=0)):
    """Works for external imported GTFS and the synthetic feed; no operational claim."""
    if not rows('SELECT feed_id FROM feeds WHERE feed_id=?',(feed_id,)):raise HTTPException(404,'Unknown feed')
    return {'feed_id':feed_id,'items':rows('''SELECT r.route_id,r.route_short_name,r.route_long_name,r.route_type,
        COUNT(t.trip_id) as trips_in_static_feed FROM routes r LEFT JOIN trips t
        ON t.feed_id=r.feed_id AND t.route_id=r.route_id WHERE r.feed_id=?
        GROUP BY r.route_id,r.route_short_name,r.route_long_name,r.route_type
        ORDER BY r.route_short_name, r.route_id LIMIT ? OFFSET ?''',(feed_id,limit,offset)),
        'limit':limit,'offset':offset,'temporal_warning':'Trips in feed are not trips on an arbitrary calendar day.'}


@app.get('/api/network/{feed_id}/stops')
def imported_stops(feed_id: str, limit:int=Query(100,ge=1,le=500), offset:int=Query(0,ge=0)):
    if not rows('SELECT feed_id FROM feeds WHERE feed_id=?',(feed_id,)):raise HTTPException(404,'Unknown feed')
    return {'feed_id':feed_id,'items':rows('''SELECT stop_id,stop_name,lat,lon,wheelchair_boarding
        FROM stops WHERE feed_id=? ORDER BY stop_id LIMIT ? OFFSET ?''',(feed_id,limit,offset)),
        'limit':limit,'offset':offset}


@app.get("/api/network/{feed_id}/departures", summary="Consultar passagens programadas em paradas")
def departures(feed_id: str,
               service_date: str = Query(pattern=r"^\d{4}-\d{2}-\d{2}$", description="Dia de serviço GTFS"),
               hour: int = Query(7, ge=0, le=99, description="Hora no dia de serviço GTFS"),
               limit: int = Query(100, ge=1, le=300),
               offset: int = Query(0, ge=0)):
    try:
        active_sql, params = active_service_query(feed_id, service_date)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    with connection() as con:
        if not con.execute("SELECT 1 FROM feeds WHERE feed_id=?", (feed_id,)).fetchone():
            raise HTTPException(404, "Unknown feed")
        sql = f"""WITH active AS ({active_sql})
            SELECT t.trip_id, r.route_short_name AS route, st.departure_time, st.stop_id, s.stop_name
            FROM trips t
            JOIN routes r ON r.feed_id=t.feed_id AND r.route_id=t.route_id
            JOIN stop_times st ON st.feed_id=t.feed_id AND st.trip_id=t.trip_id
            JOIN stops s ON s.feed_id=st.feed_id AND s.stop_id=st.stop_id
            WHERE t.feed_id=? AND t.service_id IN active
              AND instr(st.departure_time, ':') > 1
              AND CAST(substr(st.departure_time, 1, instr(st.departure_time, ':') - 1) AS INTEGER)=?
            ORDER BY substr(st.departure_time,-5), t.trip_id, st.stop_sequence LIMIT ? OFFSET ?
        """
        items = [dict(row) for row in con.execute(sql, (*params, feed_id, hour, limit, offset))]
    return {"feed_id": feed_id, "service_date": service_date, "hour": hour, "items": items,
            "limit": limit, "offset": offset,
            "note": "GTFS scheduled stop times; no real-time status. GTFS times >=24h reflect service-day offset."}
