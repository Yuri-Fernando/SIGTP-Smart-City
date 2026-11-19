from sigtp.db import connection
from sigtp.schedule import service_ids_for_day
from fastapi.testclient import TestClient
from sigtp.api import app

def test_weekday_and_weekend(demo_db):
    with connection(demo_db) as con:
        assert service_ids_for_day(con,'DEMO_2026_FAKE','2026-11-18')=={'WD'}
        assert service_ids_for_day(con,'DEMO_2026_FAKE','2026-11-21')==set()

def test_date_exceptions(demo_db):
    with connection(demo_db) as con:
        con.execute("INSERT INTO calendar_dates VALUES(?,?,?,?)",('DEMO_2026_FAKE','WD','20261118',2))
        con.execute("INSERT INTO calendar_dates VALUES(?,?,?,?)",('DEMO_2026_FAKE','WD','20261121',1))
    with connection(demo_db) as con:
        assert service_ids_for_day(con,'DEMO_2026_FAKE','2026-11-18')==set()
        assert service_ids_for_day(con,'DEMO_2026_FAKE','2026-11-21')=={'WD'}

def test_imported_feed_api(demo_db):
    with TestClient(app) as client:
        feed='DEMO_2026_FAKE'
        r=client.get(f'/api/network/{feed}/routes');assert r.status_code==200 and len(r.json()['items'])==4
        r=client.get(f'/api/network/{feed}/departures',params={'service_date':'2026-11-18','hour':6})
        assert r.status_code==200 and r.json()['items']
        r=client.get(f'/api/network/{feed}/departures',params={'service_date':'2026-11-21','hour':6})
        assert r.status_code==200 and not r.json()['items']
        assert client.get('/api/network/notfound/stops').status_code==404
