# Changelog

## 0.7.0 — Primeira rodada com dados reais: Parelheiros e Marsilac (15/12/2026)
- **Dados reais conectados** (sem login, sem credenciais): IBGE Censo 2022 (96 distritos, 506 setores, população por sexo e idade), GeoSampa (22.591 pontos de ônibus), OpenStreetMap (34.397 vias de pedestres). Scripts: `download_real_inputs.py`, `prepare_ibge_sp.py`, `prepare_focal_sp.py`, `run_real_pipeline.py`. Manifest com SHA-256 por arquivo. Documento: `docs/17_DADOS_REAIS.md`.
- **Resultados reais** (proxy sem horários): acesso a pé a ponto cadastrado de 73,65 % em Parelheiros e 42,74 % em Marsilac a 500 m; em linha reta, 90,72 % e 63,58 %. Reprodução do L1 (300 m, linha reta): 73,71 % e 41,12 %, contra 79 % e 31 % publicados. O caminho a pé reduz o acesso em ~17 a 21 p.p.
- Migration `0006`: `reference_stops`, `cadastral_access_measurements`; recria `etl_runs`/`etl_quarantine` para aceitar o tipo `stops_geojson` (o SQLite não altera CHECK; dados copiados).
- `cadastral.py`: A1C (rede) e L1R (linha reta), por grupo (distrito), com não alocáveis, cobertura mínima de 80 %, persistência em C17/C18/C30; nunca gravado como A1. Endpoint `GET /api/v2/cadastral-access`. CLI: `load-stops`, `access-cadastral`.
- **Índice espacial** no `WalkGraph.snap` (grade de ≈ 111 m): resultado idêntico à busca por força bruta (teste com 240 consultas), viável para ~270 mil nós. Era o item de escala do ADR-003.
- Correção: `cadastral.persist` não era idempotente (rótulo do grupo divergia entre consulta e gravação); achado pelo teste.
- ADR-005 (dados reais fora do repositório e do Drive, banco separado).
- Testes: 6 novos (`test_v07_real_data.py`) + migrations atualizadas; **suíte completa: 85 aprovados**.

- **Município inteiro (linha reta):** 26.889 setores e 22.591 pontos; L1 reproduzido = **95,8 %** contra 95,2 % (nov/2024) publicado; Marsilac e Parelheiros são os dois menores entre 96 distritos. Script `prepare_municipio_sp.py`; `access-cadastral` aceita rodar sem rede (só L1R).

### Bloqueios que dependem do autor
- GTFS da SPTrans e token Olho Vivo: exigem login e aceite de termos no portal de desenvolvedores. Passo a passo em `docs/17_DADOS_REAIS.md`, seção 5.

## 0.6.0 — Cenário de frequências e harness de previsão (02/12/2026)
- `scenario.py`: alocação de intervalos por linha sob restrição de frota, resolvida exatamente (mochila de múltipla escolha por programação dinâmica); fronteira de Pareto frota × pontuação; peso opcional de equidade; saída `SIMULACAO`, sem gravar nada na rede.
- `forecast.py`: avaliação somente de baselines (ingênuo e sazonal ingênuo) com *rolling origin* sem vazamento, MAE/RMSE; recusa série sintética sem rótulo explícito e responde `INSUFFICIENT_DATA` sem série longitudinal. Nenhum modelo treinado.
- API: `/api/v2/scenarios/frequency`, `/api/v2/forecast/baselines`. CLI: `sigtp_cli.py scenario`.
- Testes: `test_frequency_scenario_is_simulation_within_fleet`, `test_forecast_harness_only_baselines_and_guards`.

## 0.5.0 — Governança, RBAC e fluxo P07–P11 (02/12/2026)
- Migration `0005`: `actors` (C32), `api_keys` (PBKDF2), `stop_assessments` (C14), `occurrences` (C15), `improvement_actions` (C16), `evidences` (C24), com CHECKs de decisão justificada, origem obrigatória e separação de funções.
- `governance.py` + `api_gov.py`: autenticação `X-API-Key`, matriz de permissões por perfil, limite de taxa, fluxo ocorrência → triagem → ação → decisão do gestor → execução com evidência → verificação por outro ator; A4 e taxa de vistoria; G1; resumo público com supressão de células < 3; ingestão HTTP autenticada de execuções (perfil operadora).
- CLI: `actor-create`, `actor-revoke`, `backup`. ADR-004.
- Testes: 5 testes de governança (chaves, fluxo completo, separação de funções e CHECKs, A4/execução autenticada, limite de taxa).

## 0.4.0 — Rede caminhável, A1/A2/A3 e métricas operacionais (02/12/2026)
- Migration `0004`: `walk_networks` (C21), `walk_nodes`, `walk_segments` (C29), `access_measurements` (C17).
- `walknet.py`: carga de GeoJSON, componentes conexos, barreiras excluídas do roteamento, *snapping*, Dijkstra multiorigem.
- `access.py`: A1 (≤ 500 m pela rede até parada com embarque e ≥ 1 partida na data), A2 (janela horária), A3 (equidade), estratos C28, sensibilidade 400/500/600 m, não alocáveis, cobertura mínima, comparação em linha reta separada, persistência C17 → C18/C30.
- `opsmetrics.py`: A5 (programado × observado), O2 (tolerância de demonstração rotulada), O3 (pares correspondentes), O4 (P50/P90 *nearest-rank*), Q3.
- Demo territorial `scripts/build_demo_v04.py` → `datasets/demo_v04/` (grade de 100 m, rio fictício com uma ponte, componente isolado, 181 zonas, estratos por sexo).
- Aba "Acesso e cenários"; exportação CSV/GeoJSON com proveniência; CLI `access --report` (relatório reprodutível). ADR-003 (PostGIS adiado).
- Testes: 5 testes de rede/acesso/métricas com oráculo manual (Z0602 = 414,1 m; Z0504 bloqueada pelo rio; O4 = 16,17/31,5 min) + 2 testes Playwright.

## 0.3.0 — ETL por camadas, território e Olho Vivo (02/12/2026)
- Migration `0003`: `etl_runs`, `etl_quarantine`, `zone_versions` (C03), `population_strata` (C28), `avl_observations` (C12).
- `etl.py`: raw imutável com SHA-256, manifest por arquivo, validação → quarentena → curado, idempotência, Q1.
- `territory.py`: zonas GeoJSON EPSG:4326 com centróide/área e população por dimensão/categoria, tudo-ou-nada.
- `olhovivo.py`: cliente com token via ambiente, sessão, intervalo mínimo, backoff e cache; armazenamento idempotente de posições só como `REAL_OBSERVADO`. Sem token → `BLOCKED_BY_CONFIGURATION`. **Nenhuma coleta real foi feita.**
- CLI `scripts/sigtp_cli.py` (etl-gtfs, load-zones, load-population, load-walk, register-source, olhovivo-collect).
- Testes: 4 testes (ETL idempotente, quarentena, território, Olho Vivo com transporte falso).

### Testes v0.3–v0.6
- 79 testes aprovados (61 anteriores + 16 + 2 de UI). Os testes de migração da v0.2 foram atualizados para esperar as migrations 0003–0005 (mudança intencional).

### Pendente (dependem de terceiros ou de dados reais)
- GTFS oficial SPTrans (aceite de termos), token Olho Vivo, bases IBGE/GeoSampa/OSM reais, validador MobilityData, PostGIS (ADR-003), map matching AVL, A6/A7/A8, modelos de ML treinados, RAG.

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
