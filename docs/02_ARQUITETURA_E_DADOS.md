# 02 — Arquitetura, modelagem de dados e engenharia

## 1. Níveis de arquitetura

**Implementado hoje:** FastAPI -> SQLite -> dados estruturados -> dashboard Web. Simulações geométricas simples usam Haversine e zonas populacionais fictícias. Todo processamento é local e não chama APIs governamentais automaticamente.

**Projetado para dados reais:** Extração controlada por fonte -> armazenamento bruto imutável com checksum -> staging -> validação de esquema/geometria/tempo -> normalização/versionamento -> PostGIS -> API de indicadores -> dashboard -> auditoria e relatórios.

**Projetado para escala metropolitana:** processamento de GTFS/AVL/validadores em pipelines isolados; partições temporais para eventos; filas para streams; cache de tiles e queries; PostGIS GIST, observabilidade, CI/CD e RBAC.

```mermaid
flowchart TB
    subgraph FONTES[Fontes externas]
      GTFS[GTFS Schedule]
      AVL[AVL / GPS opcional]
      IBGE[IBGE 2022 + grades]
      MAP[GeoSampa / OSM]
      RIA[SPTrans RIA 2025]
    end
    GTFS --> RAW[Raw snapshots / SHA-256]
    AVL -.-> RAW
    IBGE -.-> RAW
    MAP -.-> RAW
    RIA --> PUB[Indicadores publicados / metadados]
    RAW --> ETL[Validação / harmonização / versionamento]
    ETL --> DB[(Postgres / PostGIS FUTURO)]
    PUB --> DB
    DB --> API[FastAPI / RBAC FUTURO]
    API --> DASH[Dashboard / GIS]
    API --> MEAS[Engine de medidas + incerteza]
    MEAS --> REPORT[Relatórios auditáveis]
```

Setas tracejadas indicam fontes **ainda não integradas**. A infraestrutura PostGIS é proposta, não implantada.

## 2. Classes do modelo acadêmico (C01–C24)

| Classe | Função | Associações essenciais |
|---|---|---|
| C01 ÓrgãoGestor | Jurisdição e governança | C02 Operadora, C22 Intervenção |
| C02 Operadora | Executor contratado | C04 Linha, C12 ViagemRealizada |
| C03 ZonaAnálise | Unidade territorial/população | C17 MedidaAcesso, C21 Indicador |
| C04 Linha | Serviço planejado | C05 Itinerário, C08 Programação |
| C05 Itinerário | Geometria/variante/sentido | C07 ItinerárioPonto |
| C06 PontoParada | Local de parada | C07 ItinerárioPonto, C17 MedidaAcesso |
| C07 ItinerárioPonto | Ordem e permissão embarque | C05, C06 |
| C08 Programação | Calendário/versionamento | C09 ViagemProgramada |
| C09 ViagemProgramada | Partida planejada | C04, C05, C12 |
| C10 Veículo | Recurso operacional | C12 ViagemRealizada |
| C11 RegistroPosição | Posição observada com fonte | C10, C12 |
| C12 ViagemRealizada | Execução comprovada/não confirmada | C09, C13 EventoOperacional |
| C13 EventoOperacional | Ocorrência e estado de operação | C12, C22 |
| C14 DadosDemográficos | População por estratos e versão | C03, C17 |
| C15 RedeCaminhável | Grafos e restrições de pedestres | C17 |
| C16 QuadroOferta | Oferta por janela/sentido | C08, C17 |
| C17 MedidaAcesso | Proxy ou indicador mensurado | C03, C06, C14, C15 |
| C18 SolicitaçãoCidadão | Relato e canal | C22 |
| C19 VistoriaAcessibilidade | Checklist auditável | C06, C22 |
| C20 ObjetivoMetaLocal | Linha de base/prazo | C21, C22 |
| C21 IndicadorHistórico | Valor, numerador/denominador/fonte | C20, C03, C23 |
| C22 Intervenção | Plano, execução, evidência, aceite | C01, C18, C19, C21 |
| C23 FonteProveniência | Licença, método e origem | C21, C17 |
| C24 Auditoria | Alterações e consultas críticas | Todas as classes sensíveis |

A numeração corresponde ao **modelo conceitual de autoria do aluno** apresentado na terceira fase, mas nomes e dependências devem ser revistos caso a implementação mude. O SQLite atual materializa apenas um subconjunto funcional dessas classes; **não afirmar implementação de 24 tabelas**.

## 3. Esquema SQL já materializado

Tabelas: `feeds`, `routes`, `stops`, `trips`, `stop_times`, `calendar`, `calendar_dates`, `zones`, `operational_events`, `provenance`, `published_indicators`, `audit_log`. Chaves compostas `(feed_id, entity_id)` evitam colisões entre provedores/snapshots. `feed_id` incorpora SHA-256 do arquivo em importações reais; o feed DEMO possui ID inequívoco.

### Exemplos de cardinalidades

- `Feed 1:N Route`; `Feed 1:N Stop`; `Route 1:N Trip`; `Trip 1:N StopTime`; `Stop 1:N StopTime`.
- `Route N:M Stop` é derivada por `Trip` e `StopTime`; no modelo operacional definitivo convém versionar Itinerário/ItinerárioPonto independentemente do feed.
- `Provenance 1:N PublishedIndicator`; `Feed 1:N Zone` para fixture, mas não se deve ligar população pública ao feed operacional sem metodologia.
- `Trip 1:N OperationalEvent` somente quando um evento real tiver correlação validada e fonte confiável.

### Decisões de engenharia (ADRs)

- **ADR-001 SQLite no MVP:** acelera entrega local e testes sem credenciais; em produção, concorrência, GIS e histórico requerem PostGIS.
- **ADR-002 dados publicados distintos de dados simulados:** facilita auditoria e impede que simulação seja tomada como evidência urbana.
- **ADR-003 ausência de execução não é cancelamento:** qualidade de evidência antecede qualquer KPI operacional.
- **ADR-004 GTFS como plano de serviço:** não tomar GTFS Schedule como telemetria ou presença efetiva no ponto.
- **ADR-005 sem reconhecimento facial/bilhetagem nominal:** reduz risco LGPD; acesso agregado pode cumprir a finalidade analítica.
- **ADR-006 métodos de cálculo versionados:** alteração da malha/população ou regras de raio causa quebra de série, exigir backfill/comparação documentada.
- **ADR-007 importação offline:** respeita autorização/termos da fonte e permite revisão jurídica prévia.

## 4. Contratos de APIs implementados

| Endpoint | Uso |
|---|---|
| `GET /api/health` | Saúde da aplicação |
| `GET /api/meta` | Classificações, escopo, limitações |
| `GET /api/observed` | Indicadores SPTrans publicados, com fonte |
| `GET /api/feeds` | Inventário de feeds sintéticos e importados |
| `GET /api/demo/stops`, `/zones`, `/routes` | Fixture demonstrativa |
| `GET /api/demo/route/{route_id}/stops` | Ordem da primeira viagem da rota fictícia |
| `GET /api/demo/coverage?radius_m=500` | Proxy geodésico de centróides inventados |
| `POST /api/demo/scenario/add-stop` | Contrafactual geométrico sintético |
| `GET /api/demo/frequency` | Partidas agendadas por linha/faixa na fixture, sem expansão de calendário |
| `GET /api/demo/quality` | Regras de consistência básicas do ambiente inventado |
| `GET /api/questions`, `/api/processes` | Catálogo rastreável |
| `GET /api/network/{feed_id}/quality` | Origem, hash quando disponível, janela declarada e inventário do snapshot |
| `GET /api/network/{feed_id}/routes`, `/stops` | Rotas e paradas de um snapshot, paginadas |
| `GET /api/network/{feed_id}/departures?service_date=YYYY-MM-DD&hour=7` | Passagens programadas com calendário aplicado e paginação |

Não existem endpoints de escrita de produção. A operação de importação é CLI local com privilégios do operador; a rota POST de cenário só calcula resposta em memória e não grava alterações.

## 5. Modelagem espacial para próxima versão

**PostGIS recomendado:** SRID WGS84 4326 para intercâmbio e CRS métrico apropriado para medições; `ST_Transform`, `ST_DWithin`, `ST_Intersects`, índices GIST, tabelas de `stop_access_area`, `walking_edge`, `population_grid`, `source_snapshot`.

**Nunca:** medir distância em graus como se fosse metros; comparar buffers euclidianos de 300 m ao acesso caminhável ONU; somar populações de polígonos sobrepostos; usar centróides de setores enormes sem ponderação subespacial.

**Primeiro algoritmo real:** importar grade estatística IBGE e pontos da operadora, validar CRS; mapear população por célula; gerar isócronas ou áreas alcançáveis ao longo do grafo de pedestres; agregar sem dupla contagem; confrontar com trabalho de campo e metadados oficiais.

## 6. Desempenho e persistência

Para um GTFS com milhões de `stop_times`, a versão atual usa CSV inteiros em memória **até limites configurados** e SQLite em transação. Para scale-up: leitor em streaming, importação em lotes, índice de `trip_id`/`stop_id`, Postgres `COPY`, tarefas idempotentes e checkpoint por snapshot. Não usar a importação experimental atual para qualquer feed gigante em produção.
