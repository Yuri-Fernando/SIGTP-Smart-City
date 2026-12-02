-- SIGTP migration 0005 — v0.5: atores e perfis (C32), vistorias (C14), ocorrências (C15), ações (C16),
-- evidências (C24) e chaves de API com hash. Nenhum dado pessoal de passageiro.

CREATE TABLE IF NOT EXISTS actors (
    actor_id TEXT PRIMARY KEY, display_name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('gestor','planejamento','operadora','analista','atendimento','cidadao')),
    organization TEXT, status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK(status IN ('ACTIVE','INACTIVE')),
    valid_from TEXT NOT NULL, valid_to TEXT
);
CREATE TABLE IF NOT EXISTS api_keys (
    key_id TEXT PRIMARY KEY, actor_id TEXT NOT NULL REFERENCES actors(actor_id),
    salt TEXT NOT NULL, key_hash TEXT NOT NULL, created_at TEXT NOT NULL, revoked_at TEXT
);

-- (C14) Vistoria de ponto com protocolo versionado (C23); "não vistoriado" deriva da ausência de vistoria válida.
CREATE TABLE IF NOT EXISTS stop_assessments (
    assessment_id INTEGER PRIMARY KEY, feed_id TEXT NOT NULL, stop_id TEXT NOT NULL,
    method_id TEXT NOT NULL REFERENCES indicator_methods(method_id), assessed_on TEXT NOT NULL,
    actor_id TEXT NOT NULL REFERENCES actors(actor_id), checklist_json TEXT NOT NULL,
    conclusion TEXT NOT NULL CHECK(conclusion IN ('APPROVED','REJECTED')), valid_until TEXT NOT NULL,
    source_id TEXT REFERENCES data_sources(source_id),
    FOREIGN KEY(feed_id, stop_id) REFERENCES stops(feed_id, stop_id),
    CHECK(valid_until >= assessed_on)
);

-- (C15) Ocorrência/manifestação: descrição minimizada, escopo obrigatório.
CREATE TABLE IF NOT EXISTS occurrences (
    occurrence_id INTEGER PRIMARY KEY, protocol TEXT NOT NULL UNIQUE,
    feed_id TEXT, route_id TEXT, stop_id TEXT, instance_id INTEGER REFERENCES scheduled_trip_instances(instance_id),
    scope TEXT NOT NULL, observed_at TEXT, received_at TEXT NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('barreira_acessibilidade','seguranca','pontualidade','lotacao','informacao','outro')),
    description TEXT NOT NULL CHECK(length(description) <= 500),
    priority TEXT NOT NULL DEFAULT 'normal' CHECK(priority IN ('baixa','normal','alta')),
    status TEXT NOT NULL DEFAULT 'OPEN' CHECK(status IN ('OPEN','TRIAGED','IN_ACTION','CLOSED','REJECTED')),
    registered_by TEXT REFERENCES actors(actor_id), assigned_to TEXT REFERENCES actors(actor_id)
);

-- (C16) Ação de melhoria: origem justificada, decisão humana, prazo, critério de aceite e verificação.
CREATE TABLE IF NOT EXISTS improvement_actions (
    action_id INTEGER PRIMARY KEY, occurrence_id INTEGER REFERENCES occurrences(occurrence_id),
    indicator_result_id INTEGER REFERENCES indicator_results(result_id),
    responsible_id TEXT NOT NULL REFERENCES actors(actor_id), objective TEXT NOT NULL,
    estimated_cost_brl REAL CHECK(estimated_cost_brl IS NULL OR estimated_cost_brl >= 0), actual_cost_brl REAL,
    acceptance_criteria TEXT NOT NULL, due_date TEXT NOT NULL,
    decision TEXT NOT NULL DEFAULT 'PENDING' CHECK(decision IN ('PENDING','APPROVED','REJECTED')),
    decision_justification TEXT, decided_by TEXT REFERENCES actors(actor_id), decided_at TEXT,
    status TEXT NOT NULL DEFAULT 'PLANNED' CHECK(status IN ('PLANNED','IN_PROGRESS','DONE','VERIFIED','CANCELLED')),
    completed_by TEXT REFERENCES actors(actor_id), completed_at TEXT,
    verified_by TEXT REFERENCES actors(actor_id), verified_at TEXT, result TEXT, version INTEGER NOT NULL DEFAULT 1,
    created_by TEXT NOT NULL REFERENCES actors(actor_id), created_at TEXT NOT NULL,
    CHECK(occurrence_id IS NOT NULL OR indicator_result_id IS NOT NULL),
    CHECK(decision = 'PENDING' OR (decided_by IS NOT NULL AND length(trim(COALESCE(decision_justification,''))) > 0)),
    CHECK(status <> 'VERIFIED' OR (verified_by IS NOT NULL AND verified_by <> completed_by))
);

-- (C24) Evidência com exatamente um proprietário.
CREATE TABLE IF NOT EXISTS evidences (
    evidence_id INTEGER PRIMARY KEY,
    owner_kind TEXT NOT NULL CHECK(owner_kind IN ('occurrence','action','assessment','execution')),
    owner_id INTEGER NOT NULL, kind TEXT NOT NULL, uri TEXT NOT NULL, sha256 TEXT CHECK(sha256 IS NULL OR length(sha256)=64),
    captured_at TEXT, received_at TEXT NOT NULL, restriction TEXT NOT NULL DEFAULT 'restricted',
    validation_state TEXT NOT NULL DEFAULT 'PENDING' CHECK(validation_state IN ('PENDING','VALID','INVALID')),
    registered_by TEXT NOT NULL REFERENCES actors(actor_id)
);
CREATE INDEX IF NOT EXISTS idx_c24_owner ON evidences(owner_kind, owner_id);
