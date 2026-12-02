# Changelog

## 0.2.1 — Entrega 1 da fase final: C07 distância, C09 data de serviço, C11/C27 execução (02/12/2026)

Correções pedidas no parecer final (documento acadêmico v4.0). P02, P03, P04, P05, P06 · Q01, Q03, Q04, Q06, Q12 · R02–R06, R09, R11–R14.

### Concluído
- **Migrations versionadas** (`backend/sigtp/migrate.py`, `migrations/0001`, `0002`): baseline v0.1 detectada sem reexecutar, migração aditiva, backup verificado (`integrity_check` + contagens) antes de alterar banco existente. `schema.sql` virou `migrations/0001_baseline_v01.sql`. ADR-001.
- **Importador GTFS**: `agency.txt` (fuso IANA), `feed_info.txt`, `shapes.txt`, `pickup_type`/`drop_off_type`, `timepoint`, `shape_dist_traveled` do produtor, `location_type`/`parent_station`, horários não decrescentes, limite total descompactado e de taxa de compressão, `--timezone` para feeds sem agency.
- **C05/C07** (`itinerary.py`): itinerário por variante (sentido + shape + sequência + regras de embarque); distância por trecho e acumulada sobre o shape, origem 0 m na 1ª ocorrência válida, loops por programação dinâmica, projeção ambígua = NULL, sem shape = NULL. Linha reta só em `approx_straight_line_m`. Unidade do produtor verificada, não assumida. ADR-002.
- **C25/C26/C09** (`timeutil.py`, `materialize.py`): segundos de serviço > 24 h, regra GTFS meio-dia − 12 h (DST testado), instantes UTC/local, data civil separada, materialização idempotente com `UNIQUE(modelo, data)`, exceções de calendário aplicadas.
- **C11/C27** (`execution.py`): estados COMPLETED/PARTIAL/CANCELLED_CONFIRMED/INDETERMINATE, evidência obrigatória, `NO_EVIDENCE` derivado (≠ cancelamento), revisões com uma vigente, idempotência por `ingest_key`, passagem ligada à ocorrência C07 por gatilho, sobreposição de veículo, fonte sintética recusada em feed real. Eventos v0.1 marcados `LEGACY_UNRECONCILED`.
- **C18/C19/C23/C30** (`indicators.py`): natureza da evidência; série IPTC como `PUBLISHED_SECONDARY` sem numerador/denominador; grupos de comparabilidade 2023–2024 × 2025; O1/Q2 por data de serviço com `NOT_CALCULABLE`.
- **Série publicada**: acrescentados L1 Parelheiros 78/79 % e Marsilac 31/31 % (nov/2023–2024), conforme documento v4.0 e pesquisa de 18/11/2026 — **sem reconferência online nesta sessão**. URL do RIA 2023 corrigida para a página do relatório.
- **API v2** (`/api/v2/*`): itinerários, ocorrências C07 com geometria, modelos, horários C26, instâncias por data com filtros/paginação, detalhe com revisões e passagens, O1/Q2, qualidade, fontes, indicadores, classes C01–C34, regras R01–R16, perguntas Q01–Q15, materialização idempotente. Rotas v0.1/v0.2.0 preservadas.
- **Painel “Operação v0.2”**: filtro por data de serviço/linha/sentido, O1/Q2 com num./den., tabela de instâncias, linha do tempo com meia-noite, detalhe programado × observado, revisões, mapa do itinerário com distância/método, badges de natureza.
- **Demo offline determinística** (`scripts/build_demo_v02.py` → `datasets/demo_v02/`, ZIP `demo_v02_gtfs_sintetico.zip`): circular com ponto repetido, duas variantes, viagem 24:40–25:10, exceções de calendário, rota sem shape, horário intermediário ausente, execuções concluída/parcial/cancelada confirmada/sem evidência e uma revisão.
- CLIs: `scripts/materialize.py`, `scripts/ingest_executions.py`, `scripts/export_traceability.py`.
- Catálogo Q01–Q15 (era Q01–Q12), R01–R16, indicadores e C01–C34 com status.
- Documentação: `docs/AUDITORIA_V02.md`, ADR-001, ADR-002, `docs/14_PLANO_V03_V06.md`, `docs/15_DICIONARIO_DADOS_V02.md`, `docs/MATRIZ_RASTREABILIDADE_V02.csv`, ER v0.2. O documento acadêmico final e as notas de pesquisa ficam no acervo local do autor (não versionados).

### Testes
- 61 testes passaram (29 anteriores + 30 de aceite + 2 Playwright em 1280/375 px).
- Asserções antigas ajustadas por mudança intencional de fixture, não para mascarar falha: 2 feeds sintéticos (era 1), `shapes.txt` agora importado (não mais ignorado), 15 perguntas (eram 12), contagem de feeds medida antes/depois em vez de número fixo.
- `conftest.py` semeia um banco-modelo por sessão e o copia por teste.

### Pendente (não entregue)
- GTFS oficial SPTrans, Olho Vivo, IBGE/GeoSampa/OSM, PostGIS, rede caminhável, A1–A8, O2–O4, G1, Q1, Q3, RBAC, workflows P07–P11, ML. Ver `docs/14_PLANO_V03_V06.md`.
- Laboratório v0.1 e feeds importados antes da v0.2 não têm fuso declarado e por isso não materializam C09.

## 0.2.0 — Fluxo local de programação e auditoria (18/11/2026)

- Q01, Q03, Q06, Q10 / P02, P03, P05, P11. Corrigido o carregamento da demonstração após uma primeira importação e adicionadas auditoria por snapshot e consulta GTFS no navegador.
- Backend, scripts, testes, frontend e documentação atualizados. Relatório de inventário e procedência com hash, calendário declarado e avisos de escopo. ZIP sintético reproduzível e reimportação idempotente.
- Q08 / P06. Laboratório esquemático com Leaflet local, atualização coordenada do raio e do cenário e N/D quando não há população. O método Haversine por centróide e os valores publicados da SPTrans foram preservados.
- Validação no Windows com 29 testes, importação idempotente, OpenAPI e Chromium em 1280 px e 375 px. Resultados em `VERIFICACAO_AMBIENTE.md`.
- O aceite com dados reais, o fuso da agência, as frequências, os shapes, o uso de malha caminhável e a carga metropolitana seguem na Entrega 1 e nas fases seguintes.

## 0.1.0 — Base do SIGTP (18/11/2026)

### Construído

- Backend FastAPI com endpoints documentados, dashboard, seed e storage SQLite.
- Dados SPTrans publicados 2023–2025, com origem/método em tabela própria.
- Rede de teste **inteiramente sintética**, gerador e GTFS ZIP fictício.
- Importador GTFS transacional offline, hash, filtro de ônibus, calendário de serviço e endpoints de feed.
- Proxy de cobertura por centróide e cenário geométrico, com avisos permanentes.
- Requisitos, arquitetura, indicadores, roadmap, pesquisa, riscos, guia de continuação técnica e 19 testes.

### Não entregue

- Feed oficial importado com validação de licença; população espacial real; rede caminhável; PostGIS; dados GPS; RBAC; APIs de escrita institucional; IA/otimização; deploy público.

### Limitação de validação

Testes de Python automatizados concluídos no ambiente de geração. Inspeção visual em browsers reais e carga de dados metropolitanos devem ser realizadas no ambiente de desenvolvimento.
