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
