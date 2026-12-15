-- SIGTP migration 0006 — v0.7: pontos de referência cadastrais (sem oferta) e acesso a ponto cadastrado.
-- A1 exige oferta (partida na data). Sem GTFS carregado, só o CADASTRO de pontos é conhecido; por isso o
-- acesso é medido como A1C (proxy cadastral) e nunca gravado como A1.

-- Recria as tabelas do ETL para aceitar o tipo 'stops_geojson' (o SQLite não altera CHECK; dados copiados).
CREATE TABLE etl_runs_v2 (
    run_id INTEGER PRIMARY KEY, source_kind TEXT NOT NULL CHECK(source_kind IN ('gtfs_zip','zones_geojson','population_csv','walk_geojson','avl_snapshot','stops_geojson')),
    input_name TEXT NOT NULL, sha256 TEXT NOT NULL, raw_path TEXT, started_at TEXT NOT NULL, finished_at TEXT,
    status TEXT NOT NULL CHECK(status IN ('RUNNING','QUARANTINED','CURATED','ALREADY_CURATED','FAILED')),
    records_received INTEGER, records_valid INTEGER, feed_id TEXT REFERENCES feeds(feed_id),
    manifest_json TEXT, message TEXT
);
INSERT INTO etl_runs_v2 SELECT * FROM etl_runs;
CREATE TABLE etl_quarantine_v2 (
    quarantine_id INTEGER PRIMARY KEY, run_id INTEGER NOT NULL REFERENCES etl_runs_v2(run_id),
    file TEXT NOT NULL, line INTEGER, rule TEXT NOT NULL, detail TEXT NOT NULL
);
INSERT INTO etl_quarantine_v2 SELECT * FROM etl_quarantine;
DROP TABLE etl_quarantine;
DROP TABLE etl_runs;
ALTER TABLE etl_runs_v2 RENAME TO etl_runs;
ALTER TABLE etl_quarantine_v2 RENAME TO etl_quarantine;
CREATE INDEX IF NOT EXISTS idx_etl_sha ON etl_runs(sha256, source_kind);

CREATE TABLE IF NOT EXISTS reference_stops (
    source_id TEXT NOT NULL REFERENCES data_sources(source_id), stop_ref TEXT NOT NULL, name TEXT,
    lat REAL NOT NULL CHECK(lat BETWEEN -90 AND 90), lon REAL NOT NULL CHECK(lon BETWEEN -180 AND 180),
    PRIMARY KEY(source_id, stop_ref)
);

CREATE TABLE IF NOT EXISTS cadastral_access_measurements (
    measurement_id INTEGER PRIMARY KEY, territory TEXT NOT NULL, zone_version TEXT NOT NULL,
    network_id TEXT REFERENCES walk_networks(network_id), stops_source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    mode TEXT NOT NULL CHECK(mode IN ('walk_network','straight_line')), threshold_m REAL NOT NULL,
    group_label TEXT NOT NULL, numerator REAL, denominator REAL, not_allocable REAL NOT NULL, value REAL,
    coverage_evaluated REAL, status TEXT NOT NULL CHECK(status IN ('CALCULATED','NOT_CALCULABLE')),
    evidence_nature TEXT NOT NULL, parameters TEXT NOT NULL, calculated_at TEXT NOT NULL,
    result_id INTEGER REFERENCES indicator_results(result_id),
    CHECK(status <> 'NOT_CALCULABLE' OR value IS NULL),
    CHECK((mode = 'walk_network') = (network_id IS NOT NULL))
);
