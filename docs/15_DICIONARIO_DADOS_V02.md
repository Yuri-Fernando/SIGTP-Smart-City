# Dicionário de dados — domínio v0.2.1

DDL de referência: `backend/sigtp/migrations/0002_v02_dominio.sql`. Convenções: instantes em UTC `AAAA-MM-DDTHH:MM:SSZ`; horários locais ISO 8601 com offset; datas de serviço `AAAA-MM-DD`; distâncias em metros; NULL = não observado / não calculável (nunca zero implícito).

## Natureza da evidência (`evidence_nature`, C19/C18)

| Valor | Significado | Exemplo |
|---|---|---|
| `REAL_PUBLICADO` | valor publicado por fonte oficial, transcrito | IPTC SPTrans 2023–2025 |
| `REAL_OBSERVADO` | observação real com origem validada | planilha de despacho autorizada (nenhuma na v0.2.1) |
| `PLANEJADO` | oferta programada (GTFS Schedule) | feed externo importado |
| `SINTETICO` | inventado para demonstração | `DEMO_V02_SINTETICO`, `DEMO_2026_FAKE` |
| `PROXY_DERIVADO` | aproximação calculada pelo SIGTP | cobertura por centróide |

## C05 `itinerary_versions`

| Campo | Tipo | Regra |
|---|---|---|
| `itinerary_version_id` | TEXT PK | `<feed>:IT:<route>:<direction>:<hash10>`; imutável |
| `route_id`, `direction_id` | FK / INT | linha e sentido |
| `pattern_key` | TEXT | SHA-1 de linha + sentido + shape + sequência de (parada, pickup, drop-off); `UNIQUE(feed, pattern_key)` |
| `variant_label` | TEXT | `V<n>: primeira → última (k ocorrências)`; V1 = padrão com mais viagens |
| `stop_count` | INT ≥ 2 | viagens com < 2 paradas não geram itinerário (reportadas na qualidade) |
| `length_m`, `length_method` | REAL / TEXT | acumulada da última ocorrência, só se a origem for a 1ª ocorrência |
| `origin_sequence` | INT | ocorrência onde a acumulada é 0 m |
| `distance_unit_check` | TEXT | verificação da unidade de `shape_dist_traveled` do produtor |
| `crs` | TEXT | sistema e método de medida |
| `version` | TEXT | snapshot do feed |

## C07 `itinerary_stops`

| Campo | Tipo | Regra |
|---|---|---|
| `itinerary_stop_id` | INT PK | identifica a **ocorrência** (o ponto pode repetir) |
| `sequence` | INT ≥ 1 | ordinal 1..N; `UNIQUE(itinerary_version_id, sequence)` |
| `stop_id` | FK stops | — |
| `segment_distance_m` | REAL ≥ 0 / NULL | 0 na sequência 1 válida; delta da acumulada; NULL se a anterior for NULL |
| `cumulative_distance_m` | REAL ≥ 0 / NULL | não decrescente; NULL ⇔ `distance_method='unavailable'` (CHECK) |
| `distance_method` | TEXT | `shape_projection_spherical` \| `unavailable` |
| `distance_quality` | TEXT | `measured_on_shape` \| `ambiguous_projection` \| `off_shape` \| `no_shape` |
| `snap_offset_m` | REAL | distância perpendicular da parada ao shape |
| `approx_straight_line_m` | REAL | linha reta até a ocorrência anterior — **aproximação**, nunca usada em cálculo |
| `producer_shape_dist_traveled` | REAL | valor bruto do produtor, unidade não assumida |
| `pickup_type`, `drop_off_type` | INT 0–3 / NULL | 0 regular, 1 não permitido, 2 agendar, 3 combinar com motorista; NULL = não importado (v0.1) |

## C25 `trip_models` · C26 `scheduled_stop_times`

| Campo | Regra |
|---|---|
| `trip_model_id` | `<feed>:TM:<trip_id>`; `UNIQUE(feed, trip_id)` |
| `start_service_s`, `end_service_s` | segundos desde a referência do dia de serviço; podem passar de 86 400 |
| `arrival_s`, `departure_s` | idem, por ocorrência C07 |
| `time_kind` | `exact` \| `approximate` (`timepoint=0`) \| `not_provided` (sem horário; não interpolado) |
| gatilho `trg_c26_same_itinerary` | ocorrência deve pertencer ao itinerário do modelo |

## C09 `scheduled_trip_instances`

| Campo | Regra |
|---|---|
| `instance_id` | PK |
| `trip_model_id`, `service_date` | `UNIQUE` — uma instância por modelo e data |
| `timezone` | IANA do feed (`agency_timezone`) |
| `scheduled_start_utc/_local`, `scheduled_end_utc/_local` | instantes pela regra GTFS meio-dia − 12 h |
| `start_civil_date`, `end_civil_date` | dia civil local (≠ `service_date` após 24:00) |
| `schedule_version` | snapshot de origem |
| `state` | `SCHEDULED` \| `SUPERSEDED` |
| `planned_vehicle_id` | opcional |
| `run_id` | job de materialização que criou a linha |

## C11 `trip_executions`

| Campo | Regra |
|---|---|
| `revision`, `is_current` | `UNIQUE(instance, revision)`; índice único parcial: 1 vigente por instância |
| `state` | `COMPLETED` \| `PARTIAL` \| `CANCELLED_CONFIRMED` \| `INDETERMINATE` |
| `evidence` | obrigatória salvo `INDETERMINATE` (CHECK) |
| `actual_start_utc`, `actual_end_utc` | fim ≥ início |
| `observed_at`, `received_at` | observação × recebimento |
| `source_id` | C19; natureza `REAL_OBSERVADO` ou `SINTETICO` (compatível com o feed) |
| `ingest_key` | UNIQUE — idempotência |
| `supersedes_execution_id` | revisão anterior |
| derivado `NO_EVIDENCE` | instância sem nenhuma execução — **não** é cancelamento |

## C27 `observed_stop_passages`

`UNIQUE(execution_id, itinerary_stop_id)`; ao menos chegada ou partida; gatilho `trg_c27_same_itinerary` exige ocorrência do itinerário da instância; `ingest_key` UNIQUE.

## C18 `indicator_results` · C23 `indicator_methods` · C30 `indicator_result_sources`

| Campo | Regra |
|---|---|
| `status` | `PUBLISHED_SECONDARY` \| `CALCULATED` \| `NOT_CALCULABLE` (valor NULL obrigatório) |
| `numerator`, `denominator` | proibidos em `PUBLISHED_SECONDARY` (CHECK); `numerator_note` explica |
| `method_id` → C23 | `parameters.comparability_group` separa IPTC 2023–2024 de 2025 |
| C30 | PK (resultado, fonte) + papel |

## Legado

`operational_events.reconciliation_status` = `LEGACY_UNRECONCILED` e `instance_id` NULL para eventos v0.1 (sem data de serviço reconciliável).


## Tabelas v0.3–v0.5 (migrations 0003–0005)

| Tabela | Classe | Regras principais |
|---|---|---|
| `etl_runs` | — | `status` ∈ RUNNING/QUARANTINED/CURATED/ALREADY_CURATED/FAILED; `sha256` do raw; `records_received`/`records_valid` (Q1); `manifest_json` |
| `etl_quarantine` | — | arquivo, linha, regra e detalhe por problema bloqueante |
| `zone_versions` | C03 | PK `território:nível:código:versão`; GeoJSON EPSG:4326; centróide; área (m²) > 0; `group_label` |
| `population_strata` | C28 | `UNIQUE(zona, fonte, ano, dimensão, categoria)`; `dimension='total'` ⇒ `category='total'`; `not_allocable ≥ 0` |
| `avl_observations` | C12 | `event_key` UNIQUE (idempotência); `reconciliation_status` (UNRECONCILED por padrão); fonte `REAL_OBSERVADO` |
| `walk_networks` | C21 | nós, segmentos, componentes, participação do maior, relatório topológico |
| `walk_nodes` / `walk_segments` | C29 | `length_m > 0`; `bidirectional`; `barrier` (excluída do roteamento); `from_node ≠ to_node` |
| `access_measurements` | C17 | A1/A2/A3; limiar, janela, estrato, numerador/denominador, não alocável, cobertura, parâmetros JSON, vínculo C18 |
| `actors` / `api_keys` | C32 | perfis do documento; chave guardada como PBKDF2-SHA256 + sal; revogação |
| `stop_assessments` | C14 | checklist JSON booleano; `conclusion` APPROVED/REJECTED; `valid_until ≥ assessed_on` |
| `occurrences` | C15 | protocolo UNIQUE; escopo obrigatório; descrição ≤ 500; status OPEN→TRIAGED→IN_ACTION→CLOSED (ou REJECTED) |
| `improvement_actions` | C16 | origem (ocorrência ou indicador) obrigatória; decisão ≠ PENDING exige decisor e justificativa; VERIFIED exige verificador ≠ executor |
| `evidences` | C24 | exatamente um proprietário (`owner_kind`, `owner_id`); `sha256` opcional com 64 caracteres |


## Tabelas v0.7 (migration 0006)

| Tabela | Regras principais |
|---|---|
| `reference_stops` | PK (fonte, ponto); coordenadas válidas; cadastro **sem horários** |
| `cadastral_access_measurements` | `mode` ∈ walk_network/straight_line; `network_id` obrigatório só no modo walk_network (CHECK); grupo, numerador, denominador, não alocável, cobertura; sempre `PROXY_DERIVADO`; vínculo ao resultado C18 |
| `etl_runs` / `etl_quarantine` | recriadas: `source_kind` passa a aceitar `stops_geojson` |
