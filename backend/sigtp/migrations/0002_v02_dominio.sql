-- SIGTP migration 0002 — domínio v0.2 (parecer final: C07 distância, C09 data de serviço).
-- Aditiva: nenhuma tabela v0.1 é removida; colunas novas são anuláveis para preservar bancos existentes.
-- Classes conceituais do documento acadêmico v4.0 indicadas entre parênteses.

-- GTFS bruto: campos que a v0.1 descartava.
ALTER TABLE feeds ADD COLUMN timezone TEXT;
ALTER TABLE feeds ADD COLUMN timezone_origin TEXT;
ALTER TABLE routes ADD COLUMN agency_id TEXT;
ALTER TABLE stops ADD COLUMN location_type INTEGER;
ALTER TABLE stops ADD COLUMN parent_station TEXT;
ALTER TABLE trips ADD COLUMN shape_id TEXT;
ALTER TABLE stop_times ADD COLUMN pickup_type INTEGER;
ALTER TABLE stop_times ADD COLUMN drop_off_type INTEGER;
ALTER TABLE stop_times ADD COLUMN shape_dist_traveled REAL;
ALTER TABLE stop_times ADD COLUMN timepoint INTEGER;

CREATE TABLE IF NOT EXISTS agencies (
    feed_id TEXT NOT NULL REFERENCES feeds(feed_id), agency_id TEXT NOT NULL,
    agency_name TEXT NOT NULL, agency_url TEXT, agency_timezone TEXT NOT NULL, agency_lang TEXT,
    PRIMARY KEY(feed_id, agency_id)
);
CREATE TABLE IF NOT EXISTS feed_info (
    feed_id TEXT PRIMARY KEY REFERENCES feeds(feed_id), feed_publisher_name TEXT,
    feed_publisher_url TEXT, feed_lang TEXT, feed_start_date TEXT, feed_end_date TEXT, feed_version TEXT
);
CREATE TABLE IF NOT EXISTS shapes (
    feed_id TEXT NOT NULL REFERENCES feeds(feed_id), shape_id TEXT NOT NULL,
    shape_pt_sequence INTEGER NOT NULL, lat REAL NOT NULL CHECK(lat BETWEEN -90 AND 90),
    lon REAL NOT NULL CHECK(lon BETWEEN -180 AND 180), shape_dist_traveled REAL,
    PRIMARY KEY(feed_id, shape_id, shape_pt_sequence)
);

-- (C19) Fonte de dados com natureza da evidência explícita.
CREATE TABLE IF NOT EXISTS data_sources (
    source_id TEXT PRIMARY KEY, producer TEXT NOT NULL, title TEXT NOT NULL, origin TEXT,
    reference_period TEXT, collected_at TEXT, version TEXT, checksum TEXT,
    license TEXT NOT NULL DEFAULT 'not_assessed',
    evidence_nature TEXT NOT NULL CHECK(evidence_nature IN
        ('REAL_PUBLICADO','REAL_OBSERVADO','PLANEJADO','SINTETICO','PROXY_DERIVADO')),
    coverage TEXT, quality TEXT, access_restriction TEXT NOT NULL DEFAULT 'public',
    feed_id TEXT REFERENCES feeds(feed_id), note TEXT
);

-- (C05) Itinerário versionado: padrão = linha + sentido + shape + sequência de paradas com regras de embarque.
CREATE TABLE IF NOT EXISTS itinerary_versions (
    itinerary_version_id TEXT PRIMARY KEY, feed_id TEXT NOT NULL, route_id TEXT NOT NULL,
    direction_id INTEGER, pattern_key TEXT NOT NULL, shape_id TEXT, variant_label TEXT NOT NULL,
    stop_count INTEGER NOT NULL CHECK(stop_count >= 2),
    length_m REAL CHECK(length_m IS NULL OR length_m >= 0),
    length_method TEXT NOT NULL, crs TEXT NOT NULL, origin_sequence INTEGER,
    distance_unit_check TEXT NOT NULL, version TEXT NOT NULL, valid_from TEXT, valid_to TEXT,
    source_id TEXT REFERENCES data_sources(source_id), built_at TEXT NOT NULL,
    UNIQUE(feed_id, pattern_key),
    FOREIGN KEY(feed_id, route_id) REFERENCES routes(feed_id, route_id)
);

-- (C07) Ocorrência de parada no itinerário: PK própria; o ponto pode repetir em itinerários circulares.
CREATE TABLE IF NOT EXISTS itinerary_stops (
    itinerary_stop_id INTEGER PRIMARY KEY,
    itinerary_version_id TEXT NOT NULL REFERENCES itinerary_versions(itinerary_version_id),
    sequence INTEGER NOT NULL CHECK(sequence >= 1),
    feed_id TEXT NOT NULL, stop_id TEXT NOT NULL,
    segment_distance_m REAL CHECK(segment_distance_m IS NULL OR segment_distance_m >= 0),
    cumulative_distance_m REAL CHECK(cumulative_distance_m IS NULL OR cumulative_distance_m >= 0),
    distance_method TEXT NOT NULL CHECK(distance_method IN ('shape_projection_spherical','unavailable')),
    distance_quality TEXT NOT NULL CHECK(distance_quality IN
        ('measured_on_shape','ambiguous_projection','off_shape','no_shape')),
    snap_offset_m REAL, approx_straight_line_m REAL, producer_shape_dist_traveled REAL,
    pickup_type INTEGER CHECK(pickup_type IS NULL OR pickup_type IN (0,1,2,3)),
    drop_off_type INTEGER CHECK(drop_off_type IS NULL OR drop_off_type IN (0,1,2,3)),
    UNIQUE(itinerary_version_id, sequence),
    CHECK((distance_method = 'unavailable') = (cumulative_distance_m IS NULL)),
    FOREIGN KEY(feed_id, stop_id) REFERENCES stops(feed_id, stop_id)
);

-- (C25) Modelo recorrente de viagem (trip GTFS).
CREATE TABLE IF NOT EXISTS trip_models (
    trip_model_id TEXT PRIMARY KEY, feed_id TEXT NOT NULL, trip_id TEXT NOT NULL,
    itinerary_version_id TEXT NOT NULL REFERENCES itinerary_versions(itinerary_version_id),
    service_id TEXT NOT NULL, start_service_s INTEGER, end_service_s INTEGER,
    schedule_version TEXT NOT NULL, source_id TEXT REFERENCES data_sources(source_id),
    UNIQUE(feed_id, trip_id),
    CHECK(start_service_s IS NULL OR end_service_s IS NULL OR end_service_s >= start_service_s),
    FOREIGN KEY(feed_id, trip_id) REFERENCES trips(feed_id, trip_id)
);

-- (C26) Horário programado por ocorrência de parada, em segundos desde a referência do dia de serviço.
CREATE TABLE IF NOT EXISTS scheduled_stop_times (
    scheduled_stop_time_id INTEGER PRIMARY KEY,
    trip_model_id TEXT NOT NULL REFERENCES trip_models(trip_model_id),
    itinerary_stop_id INTEGER NOT NULL REFERENCES itinerary_stops(itinerary_stop_id),
    arrival_s INTEGER CHECK(arrival_s IS NULL OR arrival_s >= 0),
    departure_s INTEGER CHECK(departure_s IS NULL OR departure_s >= 0),
    time_kind TEXT NOT NULL CHECK(time_kind IN ('exact','approximate','not_provided')),
    UNIQUE(trip_model_id, itinerary_stop_id),
    CHECK(arrival_s IS NULL OR departure_s IS NULL OR departure_s >= arrival_s),
    CHECK((time_kind = 'not_provided') = (arrival_s IS NULL AND departure_s IS NULL))
);
CREATE TRIGGER IF NOT EXISTS trg_c26_same_itinerary BEFORE INSERT ON scheduled_stop_times
WHEN (SELECT itinerary_version_id FROM itinerary_stops WHERE itinerary_stop_id = NEW.itinerary_stop_id)
     IS NOT (SELECT itinerary_version_id FROM trip_models WHERE trip_model_id = NEW.trip_model_id)
BEGIN SELECT RAISE(ABORT, 'C26: itinerary_stop does not belong to the trip model itinerary'); END;

-- (C10) Veículo, mínimo para alocação opcional; sem manutenção.
CREATE TABLE IF NOT EXISTS vehicles (
    vehicle_id TEXT PRIMARY KEY, feed_id TEXT REFERENCES feeds(feed_id), prefix TEXT NOT NULL,
    capacity_total INTEGER CHECK(capacity_total IS NULL OR capacity_total > 0),
    accessible_declared INTEGER CHECK(accessible_declared IS NULL OR accessible_declared IN (0,1)),
    source_id TEXT NOT NULL REFERENCES data_sources(source_id)
);

CREATE TABLE IF NOT EXISTS materialization_runs (
    run_id INTEGER PRIMARY KEY, feed_id TEXT NOT NULL REFERENCES feeds(feed_id),
    date_from TEXT NOT NULL, date_to TEXT NOT NULL, created INTEGER NOT NULL,
    already_present INTEGER NOT NULL, started_at TEXT NOT NULL, actor TEXT NOT NULL
);

-- (C09) Viagem programada: instância diária do modelo, com data de serviço e instantes com fuso.
CREATE TABLE IF NOT EXISTS scheduled_trip_instances (
    instance_id INTEGER PRIMARY KEY,
    trip_model_id TEXT NOT NULL REFERENCES trip_models(trip_model_id),
    service_date TEXT NOT NULL CHECK(service_date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    timezone TEXT NOT NULL,
    scheduled_start_utc TEXT, scheduled_end_utc TEXT,
    scheduled_start_local TEXT, scheduled_end_local TEXT,
    start_civil_date TEXT, end_civil_date TEXT,
    schedule_version TEXT NOT NULL,
    state TEXT NOT NULL DEFAULT 'SCHEDULED' CHECK(state IN ('SCHEDULED','SUPERSEDED')),
    planned_vehicle_id TEXT REFERENCES vehicles(vehicle_id),
    source_id TEXT REFERENCES data_sources(source_id),
    run_id INTEGER REFERENCES materialization_runs(run_id),
    UNIQUE(trip_model_id, service_date)
);
CREATE INDEX IF NOT EXISTS idx_c09_date ON scheduled_trip_instances(service_date);

-- (C11) Execução da viagem datada: revisões históricas, no máximo uma vigente.
CREATE TABLE IF NOT EXISTS trip_executions (
    execution_id INTEGER PRIMARY KEY,
    instance_id INTEGER NOT NULL REFERENCES scheduled_trip_instances(instance_id),
    revision INTEGER NOT NULL CHECK(revision >= 1),
    is_current INTEGER NOT NULL CHECK(is_current IN (0,1)),
    state TEXT NOT NULL CHECK(state IN ('COMPLETED','PARTIAL','CANCELLED_CONFIRMED','INDETERMINATE')),
    actual_start_utc TEXT, actual_end_utc TEXT,
    vehicle_id TEXT REFERENCES vehicles(vehicle_id),
    reason TEXT, evidence TEXT, observed_at TEXT, received_at TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id), quality TEXT,
    ingest_key TEXT NOT NULL UNIQUE,
    supersedes_execution_id INTEGER REFERENCES trip_executions(execution_id),
    UNIQUE(instance_id, revision),
    CHECK(state = 'INDETERMINATE' OR length(trim(COALESCE(evidence, ''))) > 0),
    CHECK(actual_start_utc IS NULL OR actual_end_utc IS NULL OR actual_end_utc >= actual_start_utc)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_c11_one_current ON trip_executions(instance_id) WHERE is_current = 1;

-- (C27) Passagem observada por ocorrência de parada (não apenas pelo ponto).
CREATE TABLE IF NOT EXISTS observed_stop_passages (
    passage_id INTEGER PRIMARY KEY,
    execution_id INTEGER NOT NULL REFERENCES trip_executions(execution_id),
    itinerary_stop_id INTEGER NOT NULL REFERENCES itinerary_stops(itinerary_stop_id),
    actual_arrival_utc TEXT, actual_departure_utc TEXT,
    method TEXT NOT NULL, precision_s INTEGER CHECK(precision_s IS NULL OR precision_s >= 0),
    observed_at TEXT, received_at TEXT NOT NULL,
    source_id TEXT NOT NULL REFERENCES data_sources(source_id), quality TEXT,
    ingest_key TEXT NOT NULL UNIQUE,
    UNIQUE(execution_id, itinerary_stop_id),
    CHECK(actual_arrival_utc IS NOT NULL OR actual_departure_utc IS NOT NULL)
);
CREATE TRIGGER IF NOT EXISTS trg_c27_same_itinerary BEFORE INSERT ON observed_stop_passages
WHEN (SELECT itinerary_version_id FROM itinerary_stops WHERE itinerary_stop_id = NEW.itinerary_stop_id)
     IS NOT (SELECT m.itinerary_version_id FROM trip_executions e
             JOIN scheduled_trip_instances i ON i.instance_id = e.instance_id
             JOIN trip_models m ON m.trip_model_id = i.trip_model_id
             WHERE e.execution_id = NEW.execution_id)
BEGIN SELECT RAISE(ABORT, 'C27: passage must reference a stop occurrence of the instance itinerary'); END;

-- Eventos v0.1 vinculados ao trip_id recorrente: preservados como legado não conciliado.
ALTER TABLE operational_events ADD COLUMN reconciliation_status TEXT NOT NULL DEFAULT 'LEGACY_UNRECONCILED';
ALTER TABLE operational_events ADD COLUMN instance_id INTEGER REFERENCES scheduled_trip_instances(instance_id);

-- (C23) Versão de metodologia, (C18) indicador histórico, (C30) fontes N:N do resultado.
CREATE TABLE IF NOT EXISTS indicator_methods (
    method_id TEXT PRIMARY KEY, indicator_code TEXT NOT NULL, version TEXT NOT NULL,
    definition TEXT NOT NULL, formula TEXT, unit TEXT NOT NULL, parameters TEXT,
    eligibility TEXT, aggregation TEXT, min_coverage REAL, limitations TEXT NOT NULL, valid_from TEXT,
    status TEXT NOT NULL CHECK(status IN
        ('PUBLISHED_EXTERNAL','IMPLEMENTED_DEMO','IMPLEMENTED','SPECIFIED_NOT_IMPLEMENTED'))
);
CREATE TABLE IF NOT EXISTS indicator_results (
    result_id INTEGER PRIMARY KEY, indicator_code TEXT NOT NULL,
    method_id TEXT NOT NULL REFERENCES indicator_methods(method_id),
    zone_label TEXT NOT NULL, period_label TEXT NOT NULL, period_start TEXT, period_end TEXT,
    stratum TEXT NOT NULL DEFAULT 'total', value REAL, unit TEXT NOT NULL,
    numerator REAL, denominator REAL, n_observations INTEGER, coverage REAL,
    status TEXT NOT NULL CHECK(status IN ('PUBLISHED_SECONDARY','CALCULATED','NOT_CALCULABLE')),
    evidence_nature TEXT NOT NULL CHECK(evidence_nature IN
        ('REAL_PUBLICADO','REAL_OBSERVADO','PLANEJADO','SINTETICO','PROXY_DERIVADO')),
    numerator_note TEXT, quality TEXT, calculated_at TEXT NOT NULL,
    UNIQUE(indicator_code, method_id, zone_label, period_label, stratum),
    CHECK(status <> 'NOT_CALCULABLE' OR value IS NULL),
    CHECK(status <> 'PUBLISHED_SECONDARY' OR (numerator IS NULL AND denominator IS NULL AND numerator_note IS NOT NULL))
);
CREATE TABLE IF NOT EXISTS indicator_result_sources (
    result_id INTEGER NOT NULL REFERENCES indicator_results(result_id),
    source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    role TEXT NOT NULL, subset_ref TEXT,
    PRIMARY KEY(result_id, source_id)
);

CREATE INDEX IF NOT EXISTS idx_c07_stop ON itinerary_stops(feed_id, stop_id);
CREATE INDEX IF NOT EXISTS idx_c25_itinerary ON trip_models(itinerary_version_id);
CREATE INDEX IF NOT EXISTS idx_c11_instance ON trip_executions(instance_id);
CREATE INDEX IF NOT EXISTS idx_c27_execution ON observed_stop_passages(execution_id);
