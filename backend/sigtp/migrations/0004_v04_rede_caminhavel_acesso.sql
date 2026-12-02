-- SIGTP migration 0004 — v0.4: rede caminhável (C21/C29) e medição de acesso (C17).

CREATE TABLE IF NOT EXISTS walk_networks (
    network_id TEXT PRIMARY KEY, territory TEXT NOT NULL, crs TEXT NOT NULL, version TEXT NOT NULL,
    reference_date TEXT, source_id TEXT NOT NULL REFERENCES data_sources(source_id),
    build_method TEXT NOT NULL, nodes INTEGER NOT NULL, segments INTEGER NOT NULL,
    components INTEGER NOT NULL, largest_component_share REAL, topology_report TEXT, built_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS walk_nodes (
    network_id TEXT NOT NULL REFERENCES walk_networks(network_id), node_id INTEGER NOT NULL,
    lat REAL NOT NULL, lon REAL NOT NULL, component INTEGER NOT NULL,
    PRIMARY KEY(network_id, node_id)
);
-- (C29) Segmento caminhável; comprimento em metros; barreira registrada impede o uso no roteamento.
CREATE TABLE IF NOT EXISTS walk_segments (
    segment_id INTEGER PRIMARY KEY, network_id TEXT NOT NULL REFERENCES walk_networks(network_id),
    from_node INTEGER NOT NULL, to_node INTEGER NOT NULL, length_m REAL NOT NULL CHECK(length_m > 0),
    bidirectional INTEGER NOT NULL DEFAULT 1 CHECK(bidirectional IN (0,1)), barrier TEXT, quality TEXT,
    FOREIGN KEY(network_id, from_node) REFERENCES walk_nodes(network_id, node_id),
    FOREIGN KEY(network_id, to_node) REFERENCES walk_nodes(network_id, node_id),
    CHECK(from_node <> to_node)
);
CREATE INDEX IF NOT EXISTS idx_c29_from ON walk_segments(network_id, from_node);

-- (C17) Medição de acesso: população, rede, método e versão de oferta explícitos.
CREATE TABLE IF NOT EXISTS access_measurements (
    access_id INTEGER PRIMARY KEY, indicator_code TEXT NOT NULL CHECK(indicator_code IN ('A1','A2','A3')),
    territory TEXT NOT NULL, zone_version TEXT NOT NULL, network_id TEXT NOT NULL REFERENCES walk_networks(network_id),
    feed_id TEXT NOT NULL REFERENCES feeds(feed_id), method_id TEXT NOT NULL REFERENCES indicator_methods(method_id),
    service_date TEXT NOT NULL, hour_from INTEGER, hour_to INTEGER, threshold_m REAL NOT NULL, stratum TEXT NOT NULL,
    numerator REAL, denominator REAL, value REAL, not_allocable REAL NOT NULL, coverage_evaluated REAL,
    status TEXT NOT NULL CHECK(status IN ('CALCULATED','NOT_CALCULABLE')),
    evidence_nature TEXT NOT NULL, parameters TEXT NOT NULL, calculated_at TEXT NOT NULL,
    result_id INTEGER REFERENCES indicator_results(result_id),
    CHECK(status <> 'NOT_CALCULABLE' OR value IS NULL)
);
