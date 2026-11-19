PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS feeds (
    feed_id TEXT PRIMARY KEY, source_type TEXT NOT NULL CHECK(source_type IN ('synthetic','gtfs_external')),
    source_name TEXT NOT NULL, source_url TEXT, imported_at TEXT NOT NULL,
    license_status TEXT NOT NULL DEFAULT 'not_assessed', note TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS gtfs_imports (
    feed_id TEXT PRIMARY KEY REFERENCES feeds(feed_id),
    sha256 TEXT NOT NULL,
    ignored_files TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS routes (
    feed_id TEXT NOT NULL REFERENCES feeds(feed_id), route_id TEXT NOT NULL,
    route_short_name TEXT NOT NULL, route_long_name TEXT, route_type INTEGER NOT NULL DEFAULT 3,
    PRIMARY KEY(feed_id,route_id)
);
CREATE TABLE IF NOT EXISTS stops (
    feed_id TEXT NOT NULL REFERENCES feeds(feed_id), stop_id TEXT NOT NULL,
    stop_name TEXT NOT NULL, lat REAL NOT NULL CHECK(lat BETWEEN -90 AND 90),
    lon REAL NOT NULL CHECK(lon BETWEEN -180 AND 180), wheelchair_boarding INTEGER,
    PRIMARY KEY(feed_id,stop_id)
);
CREATE TABLE IF NOT EXISTS trips (
    feed_id TEXT NOT NULL, trip_id TEXT NOT NULL, route_id TEXT NOT NULL,
    service_id TEXT, trip_headsign TEXT, direction_id INTEGER,
    PRIMARY KEY(feed_id,trip_id),
    FOREIGN KEY(feed_id,route_id) REFERENCES routes(feed_id,route_id)
);
CREATE TABLE IF NOT EXISTS stop_times (
    feed_id TEXT NOT NULL, trip_id TEXT NOT NULL, stop_sequence INTEGER NOT NULL,
    stop_id TEXT NOT NULL, arrival_time TEXT, departure_time TEXT,
    PRIMARY KEY(feed_id,trip_id,stop_sequence),
    FOREIGN KEY(feed_id,trip_id) REFERENCES trips(feed_id,trip_id),
    FOREIGN KEY(feed_id,stop_id) REFERENCES stops(feed_id,stop_id)
);
CREATE TABLE IF NOT EXISTS calendar (
    feed_id TEXT NOT NULL, service_id TEXT NOT NULL, monday INTEGER NOT NULL, tuesday INTEGER NOT NULL,
    wednesday INTEGER NOT NULL, thursday INTEGER NOT NULL, friday INTEGER NOT NULL,
    saturday INTEGER NOT NULL, sunday INTEGER NOT NULL, start_date TEXT NOT NULL, end_date TEXT NOT NULL,
    PRIMARY KEY(feed_id,service_id)
);
CREATE TABLE IF NOT EXISTS calendar_dates (
    feed_id TEXT NOT NULL, service_id TEXT NOT NULL, date TEXT NOT NULL,
    exception_type INTEGER NOT NULL, PRIMARY KEY(feed_id,service_id,date)
);
CREATE TABLE IF NOT EXISTS zones (
    feed_id TEXT NOT NULL REFERENCES feeds(feed_id), zone_id TEXT NOT NULL,
    zone_name TEXT NOT NULL, population INTEGER NOT NULL CHECK(population>=0),
    representative_lat REAL NOT NULL, representative_lon REAL NOT NULL,
    population_year INTEGER, evidence TEXT NOT NULL DEFAULT 'synthetic',
    PRIMARY KEY(feed_id,zone_id)
);
CREATE TABLE IF NOT EXISTS operational_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT, feed_id TEXT NOT NULL REFERENCES feeds(feed_id),
    trip_id TEXT, type TEXT NOT NULL, event_at TEXT NOT NULL, status TEXT NOT NULL,
    observed_at TEXT, source TEXT NOT NULL, note TEXT,
    FOREIGN KEY(feed_id,trip_id) REFERENCES trips(feed_id,trip_id)
);
CREATE TABLE IF NOT EXISTS provenance (
    id INTEGER PRIMARY KEY AUTOINCREMENT, dataset_id TEXT UNIQUE NOT NULL,
    classification TEXT NOT NULL CHECK(classification IN ('observed_official','synthetic','external_import','derived_proxy')),
    title TEXT NOT NULL, reference_period TEXT, producer TEXT NOT NULL,
    source_url TEXT, method TEXT, limitations TEXT, checked_at TEXT
);
CREATE TABLE IF NOT EXISTS published_indicators (
    id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT NOT NULL, period TEXT NOT NULL,
    region TEXT NOT NULL, value REAL NOT NULL, unit TEXT NOT NULL,
    method_id TEXT NOT NULL, source_id TEXT NOT NULL REFERENCES provenance(dataset_id),
    note TEXT, UNIQUE(code,period,region,method_id)
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT, event TEXT NOT NULL, target TEXT NOT NULL,
    happened_at TEXT NOT NULL, actor TEXT NOT NULL, detail TEXT
);
CREATE INDEX IF NOT EXISTS idx_stoptimes_stop ON stop_times(feed_id,stop_id);
CREATE INDEX IF NOT EXISTS idx_trips_service ON trips(feed_id,service_id);
CREATE INDEX IF NOT EXISTS idx_calendar_dates_day ON calendar_dates(feed_id,date);
CREATE INDEX IF NOT EXISTS idx_trips_route ON trips(feed_id,route_id);
CREATE INDEX IF NOT EXISTS idx_events_trip ON operational_events(feed_id,trip_id);
