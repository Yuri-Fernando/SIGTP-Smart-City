# Modelo relacional implementado — recorte v0.1

```mermaid
erDiagram
    FEEDS ||--o{ ROUTES : contains
    FEEDS ||--o{ STOPS : contains
    FEEDS ||--o{ ZONES : demo_only
    ROUTES ||--o{ TRIPS : schedules
    TRIPS ||--o{ STOP_TIMES : has
    STOPS ||--o{ STOP_TIMES : appears_in
    TRIPS ||--o{ OPERATIONAL_EVENTS : may_observe
    PROVENANCE ||--o{ PUBLISHED_INDICATORS : sources
    FEEDS {
      text feed_id PK
      text source_type
      text source_name
      text imported_at
      text license_status
    }
    ROUTES {
      text feed_id PK,FK
      text route_id PK
      text route_short_name
      int route_type
    }
    STOPS {
      text feed_id PK,FK
      text stop_id PK
      real lat
      real lon
    }
    TRIPS {
      text feed_id PK,FK
      text trip_id PK
      text route_id FK
      text service_id
    }
    STOP_TIMES {
      text feed_id PK
      text trip_id PK,FK
      int stop_sequence PK
      text stop_id FK
    }
    ZONES {
      text feed_id PK
      text zone_id PK
      int population
      real representative_lat
    }
    PUBLISHED_INDICATORS {
      int id PK
      text code
      text period
      real value
      text method_id
      text source_id FK
    }
    PROVENANCE {
      int id PK
      text dataset_id UK
      text classification
      text source_url
    }
```

**Tabelas adicionais:** `calendar`, `calendar_dates`, `audit_log`. O diagrama mostra o relacionamento principal, não todas as 24 classes do modelo acadêmico que ainda são futuro. A tabela `operational_events` foi criada como suporte, sem dados reais populados.

---

# Modelo relacional implementado — recorte v0.2.1 (migration 0002)

Acréscimo ao recorte v0.1 acima, que continua válido. Classes do documento v4.0 entre parênteses. Dicionário completo em `docs/15_DICIONARIO_DADOS_V02.md`; decisões em `docs/adr/ADR-002-mapeamento-gtfs-dominio.md`.

```mermaid
erDiagram
    FEEDS ||--o{ AGENCIES : "agency.txt (C02 parcial)"
    FEEDS ||--o{ SHAPES : geometria
    FEEDS ||--o| FEED_INFO : metadados
    FEEDS ||--o{ DATA_SOURCES : "C19"
    ROUTES ||--o{ ITINERARY_VERSIONS : "C04→C05"
    ITINERARY_VERSIONS ||--|{ ITINERARY_STOPS : "C05 1→2..N C07"
    STOPS ||--o{ ITINERARY_STOPS : "C06 1→0..N C07"
    ITINERARY_VERSIONS ||--o{ TRIP_MODELS : "C05→C25"
    TRIPS ||--|| TRIP_MODELS : "trip GTFS = modelo"
    TRIP_MODELS ||--|{ SCHEDULED_STOP_TIMES : "C25→C26"
    ITINERARY_STOPS ||--o{ SCHEDULED_STOP_TIMES : "C07→C26 (gatilho: mesmo itinerário)"
    TRIP_MODELS ||--o{ SCHEDULED_TRIP_INSTANCES : "C25 1→0..N C09, UNIQUE(modelo,data)"
    SCHEDULED_TRIP_INSTANCES ||--o{ TRIP_EXECUTIONS : "C09→C11 revisões, 1 vigente"
    TRIP_EXECUTIONS ||--o{ OBSERVED_STOP_PASSAGES : "C11→C27"
    ITINERARY_STOPS ||--o{ OBSERVED_STOP_PASSAGES : "C07→C27 (gatilho)"
    VEHICLES |o--o{ TRIP_EXECUTIONS : "C10 opcional"
    DATA_SOURCES ||--o{ TRIP_EXECUTIONS : evidência
    INDICATOR_METHODS ||--o{ INDICATOR_RESULTS : "C23→C18"
    INDICATOR_RESULTS ||--|{ INDICATOR_RESULT_SOURCES : "C18 1→1..N C30"
    DATA_SOURCES ||--o{ INDICATOR_RESULT_SOURCES : "C19→C30"
    ITINERARY_STOPS {
      int itinerary_stop_id PK
      text itinerary_version_id FK
      int sequence "UNIQUE com itinerário"
      text stop_id FK "pode repetir"
      real segment_distance_m "NULL sem evidência"
      real cumulative_distance_m "0 na 1a válida"
      text distance_method
      text distance_quality
      real approx_straight_line_m "aproximação rotulada"
      int pickup_type
      int drop_off_type
    }
    SCHEDULED_TRIP_INSTANCES {
      int instance_id PK
      text trip_model_id FK
      text service_date "AAAA-MM-DD local"
      text timezone "IANA"
      text scheduled_start_utc
      text scheduled_end_local
      text end_civil_date "≠ data de serviço após 24h"
      text state
    }
    TRIP_EXECUTIONS {
      int execution_id PK
      int instance_id FK
      int revision
      int is_current "índice único parcial"
      text state "COMPLETED|PARTIAL|CANCELLED_CONFIRMED|INDETERMINATE"
      text evidence "obrigatória exceto INDETERMINATE"
      text ingest_key UK
      text source_id FK
    }
```

Classes sem tabela na v0.2.1 (sem dado ou fluxo; não foram criadas tabelas vazias): C01, C12–C17, C21, C22, C28, C29, C32–C34. Ver `GET /api/v2/classes`.


---

# Acréscimos v0.3–v0.5 (migrations 0003–0005)

```mermaid
erDiagram
    DATA_SOURCES ||--o{ ZONE_VERSIONS : "C19→C03"
    ZONE_VERSIONS ||--o{ POPULATION_STRATA : "C03 1→0..N C28"
    DATA_SOURCES ||--o{ WALK_NETWORKS : "C19→C21"
    WALK_NETWORKS ||--o{ WALK_NODES : "nós"
    WALK_NETWORKS ||--o{ WALK_SEGMENTS : "C21 1→0..N C29"
    WALK_NETWORKS ||--o{ ACCESS_MEASUREMENTS : "C21→C17"
    ACCESS_MEASUREMENTS |o--|| INDICATOR_RESULTS : "C17→C18"
    TRIP_EXECUTIONS |o--o{ AVL_OBSERVATIONS : "C11→C12 após conciliação"
    ETL_RUNS ||--o{ ETL_QUARANTINE : "quarentena"
    ACTORS ||--o{ API_KEYS : "C32"
    STOPS ||--o{ STOP_ASSESSMENTS : "C06→C14"
    OCCURRENCES |o--o{ IMPROVEMENT_ACTIONS : "C15→C16"
    INDICATOR_RESULTS |o--o{ IMPROVEMENT_ACTIONS : "C18→C16"
    ACTORS ||--o{ IMPROVEMENT_ACTIONS : "responsável/decisor/verificador"
    IMPROVEMENT_ACTIONS ||--o{ EVIDENCES : "C16→C24"
    OCCURRENCES ||--o{ EVIDENCES : "C15→C24"
```

Classes ainda sem tabela: C01 (órgão gestor), C13 (demanda), C22 (destinos), C33 (custo) e C34 (segurança viária), por ausência de fonte autorizada.
