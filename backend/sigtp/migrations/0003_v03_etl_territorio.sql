-- SIGTP migration 0003 — v0.3: ETL por camadas, território versionado (C03/C28) e observações AVL (C12).

CREATE TABLE IF NOT EXISTS etl_runs (
    run_id INTEGER PRIMARY KEY, source_kind TEXT NOT NULL CHECK(source_kind IN ('gtfs_zip','zones_geojson','population_csv','walk_geojson','avl_snapshot')),
    input_name TEXT NOT NULL, sha256 TEXT NOT NULL, raw_path TEXT, started_at TEXT NOT NULL, finished_at TEXT,
    status TEXT NOT NULL CHECK(status IN ('RUNNING','QUARANTINED','CURATED','ALREADY_CURATED','FAILED')),
    records_received INTEGER, records_valid INTEGER, feed_id TEXT REFERENCES feeds(feed_id),
    manifest_json TEXT, message TEXT
);
CREATE INDEX IF NOT EXISTS idx_etl_sha ON etl_runs(sha256, source_kind);

CREATE TABLE IF NOT EXISTS etl_quarantine (
    quarantine_id INTEGER PRIMARY KEY, run_id INTEGER NOT NULL REFERENCES etl_runs(run_id),
    file TEXT NOT NULL, line INTEGER, rule TEXT NOT NULL, detail TEXT NOT NULL
);

-- (C03) Zona de análise versionada, com geometria GeoJSON e CRS declarado.
CREATE TABLE IF NOT EXISTS zone_versions (
    zone_version_id TEXT PRIMARY KEY, territory TEXT NOT NULL, code TEXT NOT NULL, name TEXT NOT NULL,
    level TEXT NOT NULL CHECK(level IN ('municipio','distrito','setor','grid','zona_demo')),
    group_label TEXT, geometry_geojson TEXT NOT NULL, crs TEXT NOT NULL, grid_year INTEGER,
    version TEXT NOT NULL, valid_from TEXT, centroid_lat REAL NOT NULL, centroid_lon REAL NOT NULL,
    area_m2 REAL CHECK(area_m2 IS NULL OR area_m2 > 0), source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    UNIQUE(territory, code, version)
);

-- (C28) População por zona, dimensão e categoria; estratos sobrepostos não são somados.
CREATE TABLE IF NOT EXISTS population_strata (
    population_id INTEGER PRIMARY KEY, zone_version_id TEXT NOT NULL REFERENCES zone_versions(zone_version_id),
    source_id TEXT NOT NULL REFERENCES data_sources(source_id), reference_year INTEGER NOT NULL,
    dimension TEXT NOT NULL CHECK(dimension IN ('total','sexo','idade','deficiencia')), category TEXT NOT NULL,
    eligible_population REAL NOT NULL CHECK(eligible_population >= 0),
    not_allocable REAL NOT NULL DEFAULT 0 CHECK(not_allocable >= 0),
    allocation_method TEXT NOT NULL, coverage REAL, uncertainty TEXT,
    UNIQUE(zone_version_id, source_id, reference_year, dimension, category),
    CHECK(dimension <> 'total' OR category = 'total')
);

-- (C12) Observação de posição (AVL); vínculo a C11 só após conciliação.
CREATE TABLE IF NOT EXISTS avl_observations (
    position_id INTEGER PRIMARY KEY, execution_id INTEGER REFERENCES trip_executions(execution_id),
    vehicle_ref TEXT NOT NULL, route_ref TEXT, observed_at TEXT NOT NULL, received_at TEXT NOT NULL,
    lat REAL NOT NULL CHECK(lat BETWEEN -90 AND 90), lon REAL NOT NULL CHECK(lon BETWEEN -180 AND 180),
    crs TEXT NOT NULL DEFAULT 'EPSG:4326', precision_m REAL, accessible_declared INTEGER,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id), quality TEXT,
    event_key TEXT NOT NULL UNIQUE,
    reconciliation_status TEXT NOT NULL DEFAULT 'UNRECONCILED' CHECK(reconciliation_status IN ('UNRECONCILED','RECONCILED','REJECTED'))
);
CREATE INDEX IF NOT EXISTS idx_c12_vehicle_time ON avl_observations(vehicle_ref, observed_at);
