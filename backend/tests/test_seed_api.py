from fastapi.testclient import TestClient
from sigtp.api import app
from sigtp.db import connection


def test_seed_separates_sources(demo_db):
    with connection(demo_db) as con:
        # v0.2: laboratório v0.1 + demo operacional v0.2, ambos sintéticos
        assert con.execute("SELECT COUNT(*) FROM feeds WHERE source_type='synthetic'").fetchone()[0]==2
        assert con.execute("SELECT COUNT(*) FROM published_indicators").fetchone()[0]>=6
        assert con.execute("SELECT DISTINCT classification FROM provenance").fetchone()[0]=='observed_official'


def test_observed_and_demo_are_not_mixed(demo_db):
    with TestClient(app) as client:
        o=client.get('/api/observed').json()
        assert o and all(r['classification']=='observed_official' for r in o)
        assert any(r['code']=='M0_JOBS_60' and r['value']==20.2 for r in o)
        d=client.get('/api/demo/quality').json()
        assert d['classification']=='synthetic' and d['routes']==4 and d['stops']==9


def test_endpoints_and_docs(demo_db):
    with TestClient(app) as client:
        for url in ['/','/api/health','/api/meta','/api/feeds','/api/questions','/api/processes','/api/demo/stops','/api/demo/zones','/api/demo/routes','/api/demo/coverage','/api/demo/frequency','/api/demo/quality','/openapi.json']:
            r=client.get(url)
            assert r.status_code==200,(url,r.text)
        assert len(client.get('/api/questions').json())==15  # Q01–Q15 do documento v4.0


def test_scenario_validation_and_boundary(demo_db):
    with TestClient(app) as client:
        c=client.get('/api/demo/coverage?radius_m=300').json()
        assert c['method'].endswith('NOT_11_2_1')
        bad=client.post('/api/demo/scenario/add-stop',json={'lat':200,'lon':-46})
        assert bad.status_code==422
        good=client.post('/api/demo/scenario/add-stop',json={'lat':-23.549,'lon':-46.635,'radius_m':500})
        assert good.status_code==200
        assert good.json()['after']>=good.json()['before']


def test_stop_order(demo_db):
    with TestClient(app) as client:
        r=client.get('/api/demo/route/R01/stops')
        assert r.status_code==200
        nums=[x['stop_sequence'] for x in r.json()]
        assert nums==sorted(nums)
        assert client.get('/api/demo/route/unknown/stops').status_code==404
