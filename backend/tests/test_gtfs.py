import csv
import io
import zipfile
from pathlib import Path
import pytest
from sigtp.gtfs import GTFSImportError,import_archive
from sigtp.db import connection


def pack(path,mapping):
    with zipfile.ZipFile(path,'w') as z:
        for name,(header,rows) in mapping.items():
            f=io.StringIO();writer=csv.writer(f);writer.writerow(header);writer.writerows(rows);z.writestr(name+'.txt',f.getvalue())


def feed_data():
    return {
      'routes':(['route_id','route_short_name','route_long_name','route_type'],[['r1','R1','Test bus','3'],['train','T','Rail','2']]),
      'stops':(['stop_id','stop_name','stop_lat','stop_lon'],[['s1','Test stop','-23.5','-46.6']]),
      'trips':(['route_id','service_id','trip_id'],[['r1','wd','t1'],['train','wd','traintrip']]),
      'stop_times':(['trip_id','arrival_time','departure_time','stop_id','stop_sequence'],[['t1','25:00:00','25:01:00','s1','1']]),
      'calendar':(['service_id','monday','tuesday','wednesday','thursday','friday','saturday','sunday','start_date','end_date'],[['wd',1,1,1,1,1,0,0,'20260101','20261231']]),
    }


def test_gtfs_import_bus_only_and_idempotency(tmp_path,demo_db):
    arc=tmp_path/'f.zip';pack(arc,feed_data());r=import_archive(arc,'unit test',db_path=demo_db)
    assert r['routes']==1 and r['trips']==1
    assert import_archive(arc,'unit test',db_path=demo_db)['already_imported']
    with connection(demo_db) as con:
        assert con.execute('SELECT COUNT(*) FROM routes WHERE feed_id=?',(r['feed_id'],)).fetchone()[0]==1
        assert con.execute('SELECT departure_time FROM stop_times WHERE feed_id=?',(r['feed_id'],)).fetchone()[0]=='25:01:00'


def test_invalid_gtfs_rolls_back(tmp_path,demo_db):
    obj=feed_data();obj['stops'][1][0][2]='100.0';arc=tmp_path/'invalid.zip';pack(arc,obj)
    with pytest.raises(Exception):import_archive(arc,'bad test',db_path=demo_db)
    with connection(demo_db) as con:
        assert con.execute("SELECT COUNT(*) FROM feeds WHERE source_type='gtfs_external'").fetchone()[0]==0


def test_no_calendar_rejected(tmp_path,demo_db):
    obj=feed_data();obj.pop('calendar');arc=tmp_path/'invalid.zip';pack(arc,obj)
    with pytest.raises(GTFSImportError):import_archive(arc,'bad test',db_path=demo_db)


def test_import_before_startup_preserves_demo_and_published_indicators(tmp_path, monkeypatch):
    import hashlib
    from fastapi.testclient import TestClient
    from sigtp.api import app

    db = tmp_path / "before_startup.sqlite3"
    monkeypatch.setenv("SIGTP_DB", str(db))
    archive = tmp_path / "synthetic.zip"
    pack(archive, feed_data())
    with zipfile.ZipFile(archive, "a") as zip_archive:
        zip_archive.writestr("shapes.txt", "shape_id,shape_pt_lat,shape_pt_lon,shape_pt_sequence\n")
    imported = import_archive(archive, "Original synthetic test", "confirmed_redistributable", synthetic=True)
    feed = imported["feed_id"]
    with TestClient(app) as client:
        assert client.get("/api/demo/quality").json()["stops"] == 9
        assert client.get("/api/observed").json()
        ids = {item["feed_id"] for item in client.get("/api/feeds").json()}
        assert ids == {"DEMO_2026_FAKE", "DEMO_V02_SINTETICO", feed}

        report = client.get(f"/api/network/{feed}/quality").json()
        assert report["classification"] == "synthetic"
        assert report["snapshot_kind"] == "gtfs_zip"
        assert report["sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()
        assert report["ignored_files"] == []  # v0.2: shapes.txt passou a ser importado
        assert report["calendar_start"] == "2026-01-01"
        assert report["calendar_end"] == "2026-12-31"
        assert report["routes"] == 1 and report["stops"] == 1
        assert client.get("/api/network/unknown/quality").status_code == 404
        assert client.get(f"/api/network/{feed}/departures", params={
            "service_date": "2026-11-18", "hour": 25,
        }).json()["items"][0]["departure_time"] == "25:01:00"


@pytest.mark.parametrize("problem", ["duplicate", "service", "date", "sequence", "frequency", "encoding", "corrupt"])
def test_import_rejects_invalid_archive_without_partial_snapshot(tmp_path, demo_db, problem):
    archive = tmp_path / "invalid.zip"
    data = feed_data()
    if problem == "duplicate":
        data["stop_times"][1].extend(data["stop_times"][1])
    elif problem == "service":
        data["trips"][1][0][1] = "unknown"
    elif problem == "date":
        data["calendar"][1][0][-1] = "20260230"
    elif problem == "sequence":
        data["stop_times"][1][0][-1] = "-1"
    elif problem == "frequency":
        data["frequencies"] = (["trip_id"], [["t1"]])
    pack(archive, data)
    if problem == "encoding":
        with zipfile.ZipFile(archive, "a") as zip_archive:
            zip_archive.writestr("calendar_dates.txt", b"service_id,date,exception_type\n\xff")
    elif problem == "corrupt":
        archive.write_bytes(b"not a ZIP")

    with connection(demo_db) as con:
        feeds_before = con.execute("SELECT COUNT(*) FROM feeds").fetchone()[0]
    with pytest.raises(GTFSImportError):
        import_archive(archive, "invalid", db_path=demo_db)
    with connection(demo_db) as con:
        assert con.execute("SELECT COUNT(*) FROM feeds").fetchone()[0] == feeds_before
        assert con.execute("SELECT COUNT(*) FROM gtfs_imports").fetchone()[0] == 0


def test_calendar_dates_only_and_departure_pagination(tmp_path, demo_db):
    from fastapi.testclient import TestClient
    from sigtp.api import app

    data = feed_data()
    del data["calendar"]
    data["calendar_dates"] = (["service_id", "date", "exception_type"], [["wd", "20261121", 1]])
    data["stop_times"][1][:] = [
        ["t1", "6:10:00", "6:10:00", "s1", "0"],
        ["t1", "06:20:00", "06:20:00", "s1", "5"],
    ]
    archive = tmp_path / "calendar_dates.zip"
    pack(archive, data)
    imported = import_archive(archive, "dates only", db_path=demo_db)
    legacy_time = "6:20:00"
    with connection(demo_db) as con:
        con.execute("UPDATE stop_times SET departure_time=? WHERE feed_id=? AND stop_sequence=5",
                    (legacy_time, imported["feed_id"]))

    with TestClient(app) as client:
        endpoint = f"/api/network/{imported['feed_id']}/departures"
        params = {"service_date": "2026-11-21", "hour": 6, "limit": 1}
        first = client.get(endpoint, params=params).json()
        second = client.get(endpoint, params={**params, "offset": 1}).json()
        assert first["items"][0]["departure_time"] == "06:10:00"
        assert second["items"][0]["departure_time"] == legacy_time
        assert client.get(endpoint, params={**params, "service_date": "2026-11-22"}).json()["items"] == []
        assert client.get(endpoint, params={**params, "service_date": "2026-02-30"}).status_code == 422
