# 🚌 SIGTP Smart City — Informação para gestão e avaliação do transporte público urbano por ônibus

### Python 3.10 · FastAPI · SQLite (migrations versionadas) · GTFS Schedule · GeoJSON · Dijkstra · zoneinfo/IANA · Leaflet · pytest · Playwright · ODS 11

![Status](https://img.shields.io/badge/status-em%20desenvolvimento-c8742a)
![Curso](https://img.shields.io/badge/UFSCar-Cidades%20Inteligentes-2a78d6)
![ODS](https://img.shields.io/badge/ODS-11.2-2a78d6)
[![Testes locais](https://img.shields.io/badge/testes%20locais-85%20aprovados-0a8a0a)](VERIFICACAO_AMBIENTE.md)
[![Navegador](https://img.shields.io/badge/Chromium-1280px%20%2B%20375px-2a78d6)](VERIFICACAO_AMBIENTE.md)
![Versão](https://img.shields.io/badge/vers%C3%A3o-v0.7.0-4a5563)
[![license](https://img.shields.io/badge/license-MIT-4a5563)](LICENSE)

<p align="center">
  <a href="docs/images/acesso-desktop.png"><img src="docs/images/acesso-desktop-tela.png" width="100%" alt="Aba Acesso e cenários do SIGTP: A1 pela rede caminhável comparado à linha reta, A2, A3, mapa de zonas alcançadas a pé com barreira, sensibilidade, métricas operacionais e cenário de frota"></a>
  <br>
  <sub>Aba “Acesso e cenários” (v0.4–v0.6) em Chromium a 1280 px. Território, população, rede e operação são <b>inteiramente sintéticos</b>.</sub>
</p>

## 🟡 Status

**🟡 Em desenvolvimento — v0.7.0: plano implementado com dados sintéticos e primeira rodada com dados reais (Parelheiros e Marsilac); o A1 real aguarda o GTFS da SPTrans, que exige login do autor.**

O protótipo cobre o ciclo completo do modelo acadêmico, com uma etapa por versão:

| Versão | Entrega |
|---|---|
| v0.2.1 | Cadastro, programação e viagem datada: distância no itinerário (C07), data de serviço (C09), execução (C11/C27) |
| v0.3.0 | ETL por camadas com quarentena, território e população versionados, cliente da API Olho Vivo |
| v0.4.0 | Rede caminhável e acesso: A1, A2, A3, sensibilidade e métricas O2–O4 |
| v0.5.0 | Governança: perfis, chaves com hash, ocorrências, ações, vistorias e evidências |
| v0.6.0 | Simulação de frota e avaliação de baselines de previsão |
| **v0.7.0** | **Dados reais conectados:** Censo 2022, GeoSampa e OpenStreetMap; acesso a pé a ponto cadastrado em Parelheiros e Marsilac |

A suíte local tem **85 testes aprovados**, incluindo 4 testes de interface em Chromium.

**Há dados reais territoriais, mas não operacionais.** O Censo 2022 (IBGE), os pontos de ônibus (GeoSampa) e as vias (OpenStreetMap) foram baixados e carregados em um banco separado. O GTFS da SPTrans (horários) e a API Olho Vivo exigem login de desenvolvedor e aceite de termos pelo autor, e **não foram obtidos**: por isso o A1 real ainda não existe, e o que foi medido é o acesso a ponto *cadastrado* (A1C), um proxy rotulado.

| Frente | Situação | Evidência |
|---|---|---|
| Linha de base documental (L1/L2 SPTrans) | Dado secundário publicado | 12 registros 2023–2025 com fonte e método, sem numeradores reconstruídos |
| Domínio C07 / C09 / C11 / C27 (v0.2.1) | Implementado (sintético) | 30 testes de aceite |
| ETL, território e Olho Vivo (v0.3.0) | Implementado; Olho Vivo bloqueado por token | 4 testes; nenhuma coleta real |
| Rede caminhável, A1–A3, métricas (v0.4.0) | Implementado (sintético) | 5 testes com oráculo manual + 2 de UI |
| Governança P07–P11 e RBAC (v0.5.0) | Implementado | 5 testes |
| Cenário de frota e harness de previsão (v0.6.0) | Implementado como simulação / só baselines | 2 testes |
| **Dados reais territoriais (v0.7.0)** | **Carregados** (IBGE, GeoSampa, OSM) em Parelheiros e Marsilac | 6 execuções ETL `CURATED`; reproduzido do zero com números idênticos; [docs/17_DADOS_REAIS.md](docs/17_DADOS_REAIS.md) |
| PostGIS | Adiado (ADR-003) | Docker indisponível; sem rede real |
| Linux, Docker, CI | Não verificado nesta revisão | — |

---

## Descrição / Contexto

O **SIGTP** — *Sistema de Informação para Gestão e Avaliação do Transporte Público Urbano por Ônibus* — é o protótipo técnico de um trabalho do curso de extensão **Introdução às Cidades Inteligentes: Conceitos, Processos e Sistemas**, da **Universidade Federal de São Carlos (UFSCar)**. O trabalho parte da **Meta 11.2 do ODS 11** (transporte seguro, acessível e sustentável) e responde a uma pergunta de engenharia: que dados, processos, regras e indicadores são necessários para avaliar a oferta de ônibus e o acesso da população a ela, sem confundir o que foi publicado, planejado, observado ou estimado?

O sistema mantém separadas cinco naturezas de evidência, e todas as saídas carregam a sua:

| Natureza | Exemplo no SIGTP |
|---|---|
| `REAL_PUBLICADO` | Indicadores IPTC transcritos dos relatórios da SPTrans |
| `REAL_OBSERVADO` | Execuções ou posições de fonte autorizada (nenhuma carregada) |
| `PLANEJADO` | Programação GTFS importada |
| `SINTETICO` | Todas as demonstrações |
| `PROXY_DERIVADO` | Cálculos próprios sobre dados reais, como o A1 |

São Paulo/SP é o recorte documental, com os distritos de Parelheiros e Marsilac como contraste. Rotas, paradas, horários, execuções, território, população e rede caminhável das demonstrações são **inventados**. O projeto é independente e não tem parceria com a SPTrans nem com a Prefeitura.

---

## 🧭 Origem do Projeto

1. **1ª fase do curso**: delimitação (ônibus urbano, sem manutenção) e escolha do ODS 11 / Meta 11.2.
2. **2ª fase**: processos P01–P11, classes C01–C24, indicadores e protocolo de linha de base.
3. **3ª fase**: São Paulo como piloto documental; série IPTC 2023–2024 como linha de base; separação entre IPTC (300 m em linha reta), A1 (500 m pela rede caminhável) e o indicador oficial 11.2.1. Código v0.1.0 e v0.2.0.
4. **Fase final (documento v4.0)**: o parecer pediu para esclarecer **C07 (distância)** e **C09 (data)** e revisar as demais classes; o modelo ganhou C25–C34, Q13–Q15, A5–A8 e R01–R16. A partir daí, o plano de implementação dividiu o trabalho em Entregas 0 a 5 com *gates* de evidência. Esta árvore implementa as seis.

As conclusões que orientaram o código:

1. Uma *trip* GTFS é um **modelo recorrente**; a viagem programada só existe com **data de serviço**.
2. `25:10:00` pertence ao dia de serviço anterior e acontece no dia civil seguinte; sem fuso não existe instante.
3. Distância no itinerário (C07), distância a pé (A1) e raio em linha reta (IPTC) são **grandezas diferentes**.
4. Ausência de registro **não** é cancelamento; sem denominador, o indicador é `NOT_CALCULABLE`, nunca zero.
5. Dado publicado sem contagens não ganha numerador inventado; simulação não altera a rede; previsão sem série real não reporta desempenho.

---

## 🎯 Objetivo

- Representar sem ambiguidade **linha → itinerário → ocorrência de parada → modelo → viagem datada → execução → passagem** (v0.2.1).
- Ingerir fontes por camadas auditáveis — raw imutável, validação com quarentena, curadoria idempotente — com manifest e SHA-256 (v0.3.0).
- Medir **acesso pela rede caminhável** com população alocada, não alocáveis, cobertura e sensibilidade, separado da linha reta (v0.4.0).
- Calcular métricas operacionais com **planejado e observado separados** e percentis de método explícito (v0.4.0).
- Garantir **decisão humana justificada**, separação de funções e menor privilégio no ciclo P07–P11 (v0.5.0).
- Simular alocação de frota e avaliar baselines de previsão **sem confundir simulação com realidade** (v0.6.0).

---

## 🔬 Linha de Desenvolvimento

| Área | Desenvolvimento | Classes / processos / perguntas |
|---|---|---|
| Modelagem de transporte | GTFS → domínio com itinerário versionado e instância diária | C05, C07, C09, C25, C26 · P02, P03 |
| Geometria do itinerário | Projeção ordenada de paradas no traçado por programação dinâmica; ambiguidade → NULL | C07 · R04 |
| Semântica temporal | Segundos de serviço > 24 h, regra GTFS “meio-dia − 12 h”, data civil × data de serviço | C09, C26 · R11, R12 |
| Registro operacional | Revisões com uma vigente, evidência, idempotência, posições AVL | C11, C12, C27 · P04, P05 · R13 |
| Engenharia de dados | Migrations aditivas com backup, ETL raw → curado, quarentena, manifest | ADR-001 · Q12 |
| Análise territorial | Zonas e estratos versionados; rede caminhável com componentes e barreiras; Dijkstra multiorigem | C03, C17, C21, C28, C29 · Q02, Q03, Q09 · ADR-003 |
| Indicadores | A1–A5, O1–O4, G1, Q1–Q3 com fonte, método, numerador e denominador | C18, C19, C23, C30 · Q04–Q07, Q12 |
| Governança | Perfis, chaves PBKDF2, ocorrências, ações, vistorias, evidências, limite de taxa | C14, C15, C16, C24, C32 · P07–P11 · R08, R10, R16 · ADR-004 |
| Apoio à decisão | Cenário de frota exato com Pareto; harness de baselines de previsão | v0.6 · R10 |
| Interface | Painel responsivo com badges de natureza da evidência | Q01–Q12 |

---

## 🏗️ Arquitetura

O backend é um pacote Python único (`backend/sigtp/`) sobre SQLite. Cada fonte entra por um carregador que grava um snapshot imutável, valida tudo antes de curar e manda o lote inteiro para a quarentena se houver problema bloqueante. Os indicadores são calculados a partir das tabelas curadas e expostos pela API FastAPI, que também serve o painel estático (`/static`, Leaflet local, sem CDN).

### Sistema

```mermaid
flowchart LR
    F["Fontes<br/>SPTrans · GTFS · GeoJSON<br/>demos · Olho Vivo"]
    I["Ingestão<br/>seed · etl · olhovivo"]
    Q["Quarentena"]
    D[("SQLite<br/>migrações 0001–0005")]
    C["Cálculo<br/>GTFS · acesso · indicadores<br/>governança · cenários"]
    A["FastAPI<br/>/api · /api/v2"]
    U["Painel web<br/>Leaflet · 7 abas"]
    F --> I --> D --> C --> A --> U
    I -.->|"lote bloqueado"| Q
```

| Camada | Módulos | Papel |
|---|---|---|
| Ingestão | `seed.py`, `etl.py`, `olhovivo.py` | bootstrap idempotente; raw → validado → curado (Q1); coleta C12 |
| Banco | `migrate.py` | migrações 0001–0005 com backup |
| Domínio | `gtfs`, `itinerary`, `materialize`, `execution` | C05 · C07 · C25 · C26 → C09; C11 · C27 |
| Acesso e métricas | `walknet`, `access`, `indicators`, `opsmetrics` | A1–A3; O1–O4 · A5 · Q2 · Q3 |
| Governança e simulação | `governance`, `scenario`, `forecast` | RBAC · P07–P11 · A4 · G1; SIMULACAO |

| Camada | Arquivos | O que faz |
|---|---|---|
| Fontes | `datasets/observed/sptrans_indicators_2023_2025.csv` | Indicadores publicados, transcritos com fonte (`REAL_PUBLICADO`) |
| | `datasets/demo/` (CSV + ZIP) | Laboratório sintético da v0.1 (`DEMO_2026_FAKE`) |
| | `datasets/demo_v02/` (GTFS + execuções e passagens simuladas) | Demo operacional `DEMO_V02_SINTETICO` |
| | `datasets/demo_v04/` (`zones.geojson`, `population.csv`, `walk_network.geojson`) | Território `DEMO` e rede `DEMO_WALK_V04`, com rio fictício |
| | `datasets/manifests/CATALOGO_FONTES.csv` | Catálogo de fontes (registro via `register-source`) |
| | GTFS oficial e Olho Vivo | Bloqueados: aceite de termos e token próprio |
| Geração das demos | `scripts/build_demo_gtfs.py`, `build_demo_v02.py`, `build_demo_v04.py`, `generate_demo_data.py` | Constroem os dados sintéticos de forma reprodutível |
| Ingestão | `seed.py`, `etl.py`, `gtfs.py`, `territory.py`, `walknet.py`, `olhovivo.py` | Bootstrap, snapshot raw com SHA-256, validação, quarentena, curadoria |
| Banco | `migrate.py`, `db.py`, `migrations/0001`–`0005` | Migrations aditivas com backup verificado antes de alterar um banco existente |
| Cálculo | `itinerary.py`, `timeutil.py`, `schedule.py`, `materialize.py`, `execution.py`, `access.py`, `indicators.py`, `opsmetrics.py`, `governance.py`, `scenario.py`, `forecast.py`, `geo.py`, `catalog.py` | Domínio, indicadores, governança, simulação e rastreabilidade |
| Exposição | `api.py` (`/api`), `api_v2.py`, `api_analytics.py`, `api_gov.py` (`/api/v2`), `frontend/` | Rotas v0.1 preservadas, domínio, análises somente leitura, governança com `X-API-Key` |
| Operação | `scripts/sigtp_cli.py`, `import_gtfs.py`, `materialize.py`, `ingest_executions.py`, `export_traceability.py`, `run_windows.ps1`, `run_linux.sh` | CLI (`etl-gtfs`, `load-zones`, `load-population`, `load-walk`, `register-source`, `access`, `scenario`, `olhovivo-collect`, `actor-create`, `actor-revoke`, `backup`) e scripts de execução |

| Migration | Tabelas criadas |
|---|---|
| `0001_baseline_v01.sql` | Linha de base v0.1: `feeds`, `gtfs_imports`, `routes`, `stops`, `trips`, `stop_times`, `calendar`, `calendar_dates`, `zones`, `operational_events`, `provenance`, `published_indicators`, `audit_log` |
| `0002_v02_dominio.sql` | Domínio v0.2: `agencies`, `feed_info`, `shapes`, `data_sources`, `itinerary_versions`, `itinerary_stops`, `trip_models`, `scheduled_stop_times`, `vehicles`, `materialization_runs`, `scheduled_trip_instances`, `trip_executions`, `observed_stop_passages`, `indicator_methods`, `indicator_results`, `indicator_result_sources` |
| `0003_v03_etl_territorio.sql` | ETL e território: `etl_runs`, `etl_quarantine`, `zone_versions`, `population_strata`, `avl_observations` |
| `0004_v04_rede_caminhavel_acesso.sql` | Rede e acesso: `walk_networks`, `walk_nodes`, `walk_segments`, `access_measurements` |
| `0005_v05_governanca.sql` | Governança: `actors`, `api_keys`, `stop_assessments`, `occurrences`, `improvement_actions`, `evidences` |

### Pipeline de dados e cálculo

```mermaid
flowchart TB
    subgraph R1["Entrada validada"]
        direction LR
        S["Fonte local<br/>ZIP · GeoJSON · CSV"] --> R["Snapshot<br/>SHA-256"] --> V{"Validação"}
        V -->|"bloqueante"| Q["Quarentena"]
        V -->|"ok"| C["Curadoria<br/>+ manifest"]
    end
    subgraph R2["Análise"]
        direction LR
        G["GTFS e viagens<br/>C05–C27"] --> I["Indicadores<br/>A1–A5 · O1–O4 · Q1 · Q3"]
        T["Território e rede<br/>C03 · C21 · C28 · C29"] --> I
        I --> D["Apoio à decisão<br/>cenários · previsão"]
    end
    R1 -->|"dados curados"| R2
```

| Etapa | Códigos | Detalhe |
|---|---|---|
| Snapshot raw | — | `store_raw` grava `runtime/raw/<sha256>.<ext>`, imutável; reprocessar o mesmo conteúdo não duplica nada |
| Validação | Q1 | Validação completa antes de curar; problema bloqueante → `QUARANTINED` (`etl_quarantine`), nada curado; Q1 por execução |
| Curadoria | — | Transação única + manifest `runtime/manifests/<sha256>.json` |
| Domínio GTFS | C05 · C07 · C25 · C26 | C05 itinerário · C07 ocorrências e distâncias sobre o traçado · C25 modelos · C26 horários |
| Materialização | C09 (de C25 × C08 + C31) | `materialize` cria as viagens datadas com instante UTC, horário local e data civil |
| Execução | C11 · C27 | Ingestão pelo CLI ou pela API autenticada: C11 execuções, C27 passagens; posições AVL em C12 como não conciliadas |
| Território | C03 · C28 | Zonas e estratos de população versionados |
| Rede | C21 · C29 | Rede caminhável e segmentos, com barreiras |
| Acesso | A1 · A2 · A3 → C17 → C18 / C30 | Dijkstra multiorigem pela rede, ≤ limiar, população no centróide contada uma vez |
| Métricas | A5 · O1 · O2 · O3 · O4 · Q1 · Q3 · A4 · G1 (Q2 junto de O1) | `NOT_CALCULABLE` quando falta base |
| Apoio à decisão | — | Cenário de frota (`SIMULACAO`, nada gravado) · baselines de previsão (só `REAL_OBSERVADO`) |

### Módulos

| Módulo | Função | Teste |
|---|---|---|
| `migrate.py`, `migrations/0001–0005` | Migrations aditivas, baseline v0.1, backup verificado | `test_migration_from_v01_database_keeps_data_and_marks_legacy_events`, `test_fresh_database_applies_all_migrations` |
| `db.py`, `seed.py` | Conexão SQLite; bootstrap idempotente das fontes publicadas e das demos | `test_seed_separates_sources`, `test_observed_and_demo_are_not_mixed` |
| `gtfs.py` | Importador GTFS validado (agency, shapes, feed_info, regras de embarque, location_type) | `test_import_v02_*`, `test_gtfs.py` |
| `schedule.py` | Datas de serviço GTFS e precedência das exceções do calendário | `test_schedule.py` |
| `itinerary.py` | C05/C07/C25/C26, projeção no shape, verificação de unidade | `test_c07_*` |
| `timeutil.py`, `materialize.py` | Tempo de serviço, fuso, C09 idempotente | `test_c09_*`, `test_timezone_and_dst_follow_gtfs_reference` |
| `execution.py` | C11/C27: revisões, evidência, idempotência, veículo | `test_c11_*`, `test_c27_*`, `test_vehicle_cannot_overlap_two_current_executions` |
| `indicators.py` | C18/C19/C23/C30, O1/Q2 | `test_iptc_series_preserved_without_invented_numerators`, `test_absence_of_evidence_is_not_cancellation` |
| `etl.py` | Raw imutável, manifest, quarentena, Q1 | `test_etl_raw_manifest_curated_and_idempotent`, `test_etl_quarantines_invalid_snapshot_without_curating` |
| `territory.py` | C03/C28 a partir de GeoJSON/CSV | `test_territory_loaders_quarantine_and_metrics` |
| `olhovivo.py` | Cliente Olho Vivo e armazenamento C12 | `test_olhovivo_blocked_without_token_and_robust_with_fake_transport` |
| `walknet.py` | C21/C29, componentes, barreiras, *snapping*, Dijkstra | `test_walk_network_topology_and_hand_calculated_path` |
| `access.py` | A1/A2/A3, estratos, sensibilidade, persistência C17 | `test_a1_walk_vs_straight_line_with_hand_checked_zones`, `test_a2_a3_strata_sensitivity_and_persistence` |
| `opsmetrics.py` | A5, O2, O3, O4, Q3 (*nearest-rank*) | `test_operational_metrics_hand_calculated` |
| `governance.py` | RBAC, chaves PBKDF2, limite de taxa, P07–P11, C14/C15/C16/C24/C32, A4, G1 | `test_keys_are_hashed_and_revocable`, `test_full_workflow_p07_to_p10_with_rbac`, `test_separation_of_duties_and_db_checks`, `test_assessments_a4_and_authenticated_execution`, `test_rate_limiter_sliding_window` |
| `scenario.py` | Alocação exata de frota, Pareto | `test_frequency_scenario_is_simulation_within_fleet` |
| `forecast.py` | Baselines com *rolling origin* | `test_forecast_harness_only_baselines_and_guards` |
| `geo.py` | Proxy por centróide da v0.1, explicitamente limitado (não é o 11.2.1) | `test_geo.py` |
| `catalog.py` | Rastreabilidade C01–C34, Q01–Q15, R01–R16, indicadores | `test_api_v2_contracts` |
| `api.py`, `api_v2.py`, `api_analytics.py`, `api_gov.py` | Rotas preservadas, domínio, análises, governança | `test_endpoints_and_docs`, `test_api_v2_contracts`, `test_analytics_api_and_exports` |
| `frontend/*.js` | Painel com 7 abas | `test_ui_playwright.py` |

---

## ⚙️ Funcionamento

1. **Inicialização.** Migrations pendentes são aplicadas com backup prévio do banco existente. O bootstrap idempotente carrega os indicadores publicados, o laboratório v0.1, a demo operacional v0.2 e a demo territorial v0.4. As duas demos passam pelos mesmos carregadores ETL usados para dados reais.
2. **Ingestão.** Cada fonte vira um snapshot raw imutável com SHA-256. Uma validação completa precede a curadoria. Problemas bloqueantes colocam a execução em quarentena e nada é curado. Reprocessar o mesmo conteúdo não duplica nada.
3. **Domínio.** O GTFS é derivado em itinerários (variantes), ocorrências com distância sobre o traçado, modelos e horários. O job de materialização cria as viagens datadas com instantes em UTC e em horário local.
4. **Execução.** Execuções e passagens entram pelo CLI ou pela API autenticada (perfil operadora). Cada registro cria uma revisão vigente, e fontes sintéticas são recusadas em feeds reais. Posições AVL ficam em C12 como não conciliadas.
5. **Acesso.** As paradas com embarque e partida na data (ou na janela) são as origens de um Dijkstra pela rede caminhável, sem cruzar barreiras. A população de cada zona é contada uma única vez, se alcançada dentro do limiar. Zonas não alocáveis permanecem no denominador. A linha reta é exibida apenas para comparação.
6. **Indicadores.** A1–A5, O1–O4, G1 e Q1–Q3 são calculados com método, fontes e contagens, ou retornam `NOT_CALCULABLE`.
7. **Governança.** Uma ocorrência gera triagem, depois uma ação com origem, prazo e critério de aceite. Seguem a decisão justificada do gestor, a execução com evidência e a verificação por outro ator. Tudo fica em trilha de auditoria.
8. **Simulação e previsão.** O cenário aloca intervalos sob limite de frota e devolve a fronteira de Pareto, sem gravar nada. O harness de previsão só avalia baselines e só com série real.

Fluxo da demonstração:

```mermaid
flowchart LR
    feed["DEMO_V02_SINTETICO<br/>181 viagens em dez/2026"] --> op["Operação 01/12<br/>O1 · Q2"]
    terr["Território DEMO<br/>+ rede DEMO_WALK_V04"] --> ac["Acesso<br/>A1 · A2 · A3"]
    op --> met["Métricas<br/>O2 · O4 · Q3"]
    ac --> cen["Cenário frota 8<br/>SIMULACAO"]
    met --> cen
```

| Etapa | Entrada | Resultado |
|---|---|---|
| Feed demo | `DEMO_V02_SINTETICO`: 3 linhas, 8 paradas, 2 shapes, 4 itinerários, 10 modelos, 181 viagens em dez/2026 | — |
| Operação 01/12 | 2 concluídas · 1 parcial · 1 cancelada confirmada · 4 sem evidência | O1 25,0 % · Q2 50,0 % |
| Território e rede | Território DEMO (181 zonas, 71.590 hab.) + rede `DEMO_WALK_V04` (783 nós, 2 componentes, rio com 1 ponte) | — |
| Acesso | Dijkstra pela rede | A1 01/12 = 37,74 % (linha reta seria 53,81 %) · sábado 18,23 % · A2 7–9h 30,96 % · A3 −46,31 p.p. |
| Métricas | Execuções e passagens da demo | O2 3/3 (tolerância de demonstração) · O4 P50/P90 16,17/31,5 min · Q3 100 % |
| Cenário | Frota de 8 veículos | CIRC-01 10 min (3 veículos) + EX-550 15 min (5 veículos) · `SIMULACAO` |

---

## 🧱 Versões em detalhe

### v0.1.0 — Base do protótipo (18/11/2026)
- **Objetivo:** demonstrar API, banco, mapa e separação entre dado publicado e dado sintético.
- **Entregue:** FastAPI, SQLite, indicadores SPTrans 2023–2025 transcritos com fonte, rede inventada (4 linhas, 9 paradas, 8 zonas), importador GTFS básico com SHA-256 e filtro de ônibus, cobertura por centróide rotulada como proxy, 19 testes.
- **Limites:** sem data de serviço, sem distância, sem fuso, sem migrations.

### v0.2.0 — Programação GTFS auditável (18/11/2026)
- **Entregue:** inicialização corrigida após importação, auditoria por snapshot, consulta de passagens por dia de serviço com paginação, ZIP sintético reprodutível, Leaflet local, verificação em Chromium a 1280/375 px; 29 testes.

### v0.2.1 — Correções do parecer final (02/12/2026)
- **Objetivo:** esclarecer C07 (distância) e C09 (data) e revisar as demais classes.
- **Entregue:** migrations 0001/0002 com backup verificado; importador com `agency.txt` (fuso), `shapes.txt`, `feed_info.txt`, regras de embarque, `timepoint`, `location_type`/`parent_station`; C07 com distância por trecho e acumulada sobre o traçado (loops por programação dinâmica, ambiguidade → NULL, linha reta só como aproximação, unidade do produtor verificada); C25/C26/C09 com segundos de serviço > 24 h, regra “meio-dia − 12 h” e data civil; C11/C27 com revisões, evidência obrigatória e `NO_EVIDENCE` ≠ cancelamento; C18/C19/C23/C30; API v2; aba Operação; demo determinística.
- **Evidência:** 61 testes; migração do banco local real.
- **Documentos:** [AUDITORIA_V02](docs/AUDITORIA_V02.md), [ADR-001](docs/adr/ADR-001-persistencia-e-migrations.md), [ADR-002](docs/adr/ADR-002-mapeamento-gtfs-dominio.md).

### v0.3.0 — Dados reais e ETL (02/12/2026)
- **Objetivo:** preparar a entrada de dados reais com rastreabilidade, sem baixar nada sem autorização.
- **Entregue:** migration 0003; ETL raw imutável → validado → curado com manifest por arquivo, quarentena e idempotência; Q1 por execução; zonas C03 (GeoJSON EPSG:4326, centróide, área, versão) e população C28 por dimensão/categoria; cliente Olho Vivo (token por variável de ambiente, sessão, intervalo mínimo, backoff, cache) e armazenamento C12 idempotente só como `REAL_OBSERVADO`; CLI `sigtp_cli.py`.
- **Evidência:** 4 testes (o Olho Vivo é testado com transporte falso; nenhuma chamada real).
- **Bloqueado:** GTFS oficial (aceite de termos), token Olho Vivo, validador MobilityData.

### v0.4.0 — GIS e indicadores reprodutíveis (02/12/2026)
- **Objetivo:** medir acesso pela rede caminhável, não por raio.
- **Entregue:** migration 0004; rede C21/C29 com componentes conexos e barreiras; A1 (≤ 500 m até parada com embarque e partida na data), A2 (janela), A3 (equidade), estratos C28, sensibilidade, não alocáveis, cobertura mínima; persistência C17 → C18/C30; A5, O2, O3, O4, Q3; exportação CSV/GeoJSON com proveniência; aba “Acesso e cenários”; relatório reprodutível por CLI; demo territorial com rio fictício.
- **Evidência:** 5 testes com oráculo manual (zona Z0602 a 414,1 m; Z0504 a 498 m em linha reta, mas bloqueada pelo rio; O4 = 16,17/31,5 min) e 2 testes de UI.
- **Decisão:** PostGIS adiado ([ADR-003](docs/adr/ADR-003-rede-caminhavel-sem-postgis.md)).

### v0.5.0 — Operação, governança e intervenções (02/12/2026)
- **Objetivo:** tornar o ciclo P07–P11 executável com responsabilidades e auditoria.
- **Entregue:** migration 0005; perfis do documento acadêmico; chaves de API PBKDF2 com revogação; ocorrências (C15) com protocolo e descrição minimizada; ações (C16) com origem, prazo, critério de aceite, decisão justificada do gestor, conclusão com evidência (C24) e verificação por outro ator; vistorias (C14) com A4 e taxa de vistoria; G1; ingestão HTTP autenticada de execuções; limite de taxa; resumo público com supressão de células pequenas; backup por CLI.
- **Evidência:** 5 testes, incluindo o fluxo completo via API e os CHECKs do banco.
- **Decisão:** [ADR-004](docs/adr/ADR-004-governanca-rbac.md). Pendentes: TLS, retenção automatizada, map matching AVL.

### v0.7.0 — Primeira rodada com dados reais (15/12/2026)
- **Objetivo:** sair da demonstração e medir o acesso em Parelheiros e Marsilac com fontes públicas reais, sem login e sem inventar o que falta.
- **Fontes conectadas** (todas com SHA-256 e licença registrados, fora do git e do Drive):

| Fonte | O que entrou |
|---|---|
| IBGE, Censo 2022 | 96 distritos de SP e 506 setores censitários dos dois distritos, com moradores por sexo e idade (11,44 milhões no município; 164.089 no recorte) |
| GeoSampa (WFS) | 22.591 pontos de ônibus oficiais; 1.261 na caixa do estudo |
| OpenStreetMap (Overpass) | 34.397 vias de pedestres: 267.066 nós, 283.377 segmentos, 296 componentes |

- **Como foi feito:** scripts que baixam, conferem somas (a população dos 506 setores bate exatamente com a dos distritos) e carregam pelos mesmos carregadores ETL da demonstração; resíduos do IBGE viram categorias derivadas e explícitas; um índice espacial em grade tornou viável o encaixe de pontos na rede de ~270 mil nós, com resultado idêntico à busca por força bruta.
- **Resultado** (limiar de 500 m, sem horários):

| | Parelheiros | Marsilac |
|---|---|---|
| A pé pela rede (A1C) | **73,65 %** | **42,74 %** |
| Em linha reta | 90,72 % | 63,58 % |
| Reprodução do L1 (linha reta, 300 m) | 73,71 % | 41,12 % |
| L1 publicado pela SPTrans (nov/2024) | 79 % | 31 % |

- **Município inteiro (linha reta, sem OSM):** com todos os 26.889 setores e os 22.591 pontos, o L1 reproduzido dá **95,8 %**, contra 95,7 % (2023) e 95,2 % (2024) publicados pela SPTrans; entre os 96 distritos, os dois menores são Marsilac e Parelheiros. Valida o método e a ordem de grandeza.
- **Leitura:** medir em linha reta superestima o acesso em 17 a 21 pontos percentuais; os dois distritos seguem em extremos opostos, como na série publicada. A diferença para o L1 da SPTrans não é erro nem calibração: o IPTC usa grade de 200 m e rede de 2024, e aqui o centróide do setor e o cadastro atual. **Não é o A1** (que exige partidas) nem o 11.2.1.
- **Evidência:** 6 testes novos; execução completa do zero reproduzida; relatório em [docs/resultados/acesso_real_parelheiros_marsilac.md](docs/resultados/acesso_real_parelheiros_marsilac.md).
- **Decisão:** [ADR-005](docs/adr/ADR-005-dados-reais-fora-do-repositorio.md). **Bloqueado pelo autor:** GTFS e token Olho Vivo (login e termos da SPTrans).

### v0.6.0 — Otimização e previsão com salvaguardas (02/12/2026)
- **Objetivo:** apoiar discussão de cenários sem prometer resultados.
- **Entregue:** alocação exata de intervalos por linha sob limite de frota (mochila de múltipla escolha), peso de equidade, fronteira de Pareto, saída `SIMULACAO`; harness de previsão que só avalia baselines (ingênuo e sazonal ingênuo, *rolling origin*, MAE/RMSE) e recusa série sintética sem rótulo explícito.
- **Evidência:** 2 testes (nenhum dado da rede é alterado; a série sazonal perfeita tem MAE 0 no baseline sazonal).
- **Não feito:** modelo de ML treinado (sem série real), RAG.

Detalhamento por item do plano: [docs/16_ENTREGAS_V03_V06.md](docs/16_ENTREGAS_V03_V06.md).

---

## 🧠 Verificação / Modelagem

| Camada | O que prova | Resultado |
|---|---|---|
| Herdados (v0.1–v0.2.0) | Separação de fontes, importação idempotente, rollback, calendário, paginação, proxy espacial | 29 aprovados |
| C07 / C09 / fuso | Origem 0 m, monotonicidade, loops, NULL sem shape, ambiguidade; 25:10 no dia seguinte, exceções, idempotência, DST em `America/New_York` | 15 aprovados |
| C11 / C27 / importador / série IPTC / migrations / API v2 | Revisões, duplicidade, cancelamento sem evidência recusado, FK por gatilho, veículo, rollback (6 casos), série IPTC sem numerador, banco v0.1 migrado, contratos | 15 aprovados |
| Interface (Operação) | 8 viagens, O1 25 %, “sem evidência”, dia civil, revisões; sem erros nem requisições externas | 2 aprovados (1280/375 px) |
| ETL e território (v0.3) | Raw/manifest/idempotência, quarentena sem curadoria, quadrado de 200 m = 40.000 m² ± 1 %, estratos válidos, Olho Vivo bloqueado/backoff/cache/idempotência | 4 aprovados |
| Rede e acesso (v0.4) | 2 componentes e 30 barreiras; Z0602 = 414,1 m; Z0504 bloqueada; A1 < linha reta; sábado < dia útil; A2 ≤ A1; A3 = diferença; estrato feminino ≈ 52 %; sensibilidade monotônica; persistência idempotente | 3 aprovados |
| Métricas (v0.4) | *nearest-rank*; O4 16,17/31,5; O2 3/3 com P50 de 20 s; O3 com pares não conciliados; A5; Q3 | 1 aprovado |
| Exportação e API de análises | GeoJSON com 181 zonas e proveniência; CSV; 422 para limiar inválido; previsão `INSUFFICIENT_DATA` | 1 aprovado |
| Governança (v0.5) | Hash e revogação; fluxo P07–P10 via API com 401/403/422 corretos; separação de funções e CHECKs; A4 50 % (2/8); execução autenticada; limite de taxa | 5 aprovados |
| Simulação e previsão (v0.6) | Frota respeitada, Pareto monotônico, nada gravado; baselines com guardas | 2 aprovados |
| Interface (Acesso) | Cards A1/linha reta/A3, 3 linhas de sensibilidade, cenário, > 150 zonas no mapa; sem erros | 2 aprovados (1280/375 px) |

**Independência do oráculo.** Os valores esperados vêm da construção das demos e de contas feitas à mão, não do código testado:

- **Traçados e rede:** o circular é um retângulo de 600 × 500 m; a rede é uma grade de 100 m; o rio só tem ponte em x = 1.400 m.
- **Tempos e durações:** derivados dos instantes simulados; as datas seguem a especificação GTFS.

---

## 🧪 Desenvolvimento Experimental

```mermaid
flowchart TB
    subgraph R1[" "]
        direction LR
        e0["Entrega 0<br/>auditoria · 29 testes"] --> e1["Entrega 1<br/>C07/C09/C11 · 61 testes"] --> v3["v0.3<br/>ETL · território · Olho Vivo"] --> v4["v0.4<br/>rede · A1–A3 · métricas"]
    end
    subgraph R2[" "]
        direction LR
        v5["v0.5<br/>governança"] --> v6["v0.6<br/>simulação · previsão"] --> fim["85 testes<br/>dados reais v0.7"]
    end
    R1 --> R2
    style R1 fill:none,stroke:none
    style R2 fill:none,stroke:none
```

Ao fim da v0.7: 85 testes, migração do banco real 0001→0006, dados reais de dois distritos reproduzidos do zero, capturas em Chromium e documentação.

**Achados reais (não plantados):**

| Hipótese ou defeito | O que se testou | Causa real | Tratamento |
|---|---|---|---|
| “`trips` já é a viagem do dia” | Schema e consultas da v0.2.0 | Eventos ligados ao `trip_id` recorrente | C09 + C11; eventos antigos `LEGACY_UNRECONCILED` ([ADR-002](docs/adr/ADR-002-mapeamento-gtfs-dominio.md)) |
| Conflito sobre distância sem geometria | Documento v4.0 × plano | Compatíveis em colunas separadas | Distância oficial NULL; linha reta em `approx_straight_line_m` |
| Demo v0.2 dava 610 m em vez de 600 m | Distâncias projetadas | Parada desenhada deslocada ao longo da via | Coordenadas corrigidas; algoritmo inalterado |
| Linha reta superestima o acesso | A1 pela rede × linha reta na demo | Barreira (rio) que a linha reta ignora | A1 = 37,74 % contra 53,81 % em linha reta; comparação exibida, nunca gravada como A1 |
| Última parada contada como oferta | Regras de embarque na demo | `pickup_type = 1` no fim da viagem | A1/A2 só consideram paradas com embarque permitido |
| PostGIS no plano | Docker do ambiente | Daemon indisponível; sem rede real | Python + SQLite; PostGIS adiado com critério de revisão ([ADR-003](docs/adr/ADR-003-rede-caminhavel-sem-postgis.md)) |
| Teste de permissão retornava 422 | Corpo de 2 caracteres na verificação | Validação do corpo ocorre antes da autorização | Teste corrigido para isolar a regra de perfil |
| Suíte lenta | `--durations` | Seed completo por teste e disco sincronizado | Banco-modelo por sessão, copiado por teste |

---

## 🛠️ Tecnologias

- **Linguagens:** Python 3.10, SQL (SQLite), JavaScript, HTML, CSS.
- **Frameworks e bibliotecas:** FastAPI, Pydantic, Uvicorn, `zoneinfo` + `tzdata`, `hashlib` (PBKDF2), Leaflet 1.9.4 local. Nenhuma dependência geoespacial pesada.
- **Dados e padrões:** GTFS Schedule, GeoJSON (EPSG:4326), CSV, ZIP, SHA-256, fusos IANA, ISO 8601.
- **Algoritmos:** programação dinâmica (projeção no traçado e mochila de múltipla escolha), Dijkstra multiorigem, *union-find*, percentil *nearest-rank*, *rolling origin*.
- **Testes:** pytest, FastAPI TestClient, Playwright + Chromium, `node --check`.
- **Infra:** SQLite com migrations próprias; Docker Compose (configuração, não verificada nesta revisão); workflow manual do GitHub Actions.

---

## 📊 Resultados

Execução local de 01–02/12/2026 (Windows 11, Python 3.10.8). Os valores operacionais e territoriais são de **demonstrações sintéticas**: provam o comportamento do software, não descrevem São Paulo.

| Métrica | Resultado | Origem |
|---|---|---|
| Suíte automatizada | 85 testes aprovados | `python -m pytest -q` |
| C07 — circular | 0 / 600 / 1.100 / 1.700 / 2.200 m, ponto inicial nas ocorrências 1 e 5 | `test_c07_loop_*` |
| C09 — viagem noturna | Serviço 01/12, 24:40–25:10 → 02/12 00:40–01:10 (UTC−3) | `test_c09_2510_*` |
| O1 / Q2 em 01/12 | 25,0 % (2/8) / 50,0 % (4/8) | `/api/v2/feeds/…/operations` |
| A1 em 01/12 (500 m, rede) | 37,74 % (27.016 / 71.590 hab.) | `test_a1_*`, CLI `access` |
| Mesma medida em linha reta | 53,81 % (só comparação) | idem |
| A1 em sábado 05/12 | 18,23 % (4 paradas com embarque) | idem |
| A2 7h–9h · A3 periferia − referência | 30,96 % · −46,31 p.p. (6,12 % × 52,43 %) | `test_a2_a3_*` |
| Sensibilidade 400/500/600 m | 20,32 / 37,74 / 41,70 % | idem |
| Não alocáveis · cobertura avaliada | 500 hab. · 99,3 % | idem |
| O2 · O3 · O4 | 3/3 (tolerância de demonstração) · P50 0,17 min · P50/P90 16,17/31,5 min | `test_operational_metrics_*` |
| Q3 | 100 % (15/15 resultados com fonte e método) | idem |
| A4 após 2 vistorias fictícias | 50 % (taxa de vistoria 2/8) | `test_assessments_*` |
| Cenário frota 8 | 24.451 pontos; Pareto 0→0 … 8→24.451 | `test_frequency_scenario_*` |
| Migração do banco real | 0001→0005 com backups e `integrity_check = ok` | [VERIFICACAO_AMBIENTE.md](VERIFICACAO_AMBIENTE.md) |

**Como ler.** A1 = população alcançada a pé ÷ população elegível total (inclui não alocáveis), com cobertura mínima de 80 %. Os percentis são *nearest-rank*. O O2 usa uma tolerância de −60 s a +300 s marcada como **não aprovada**. A pontuação do cenário é população alcançada × frequência limitada a 6 viagens/h, sem demanda nem custo. Cada número acima tem um teste ou comando de origem.

**Linha de base documental (dado secundário, SPTrans).** Atendimento diurno municipal 95,7 % (nov/2023) e 95,2 % (nov/2024); noturno 65,1 % e 65,9 %; Parelheiros 78 % e 79 %; Marsilac 31 % e 31 %. A métrica conta moradores a até 300 m **em linha reta** de um ponto. Os valores foram transcritos, não recalculados, e não equivalem ao A1 nem ao 11.2.1. Os valores de 2025 estão em outro grupo de comparabilidade.

---

## 🖼️ Evidências

<p align="center">
  <a href="docs/images/operacao-desktop.png"><img src="docs/images/operacao-desktop-tela.png" width="100%" alt="Aba Operação: viagens datadas, linha do tempo e itinerário"></a>
  <br>
  <sub>Aba Operação a 1280 px: viagens datadas, linha do tempo e itinerário. Dados sintéticos.</sub>
</p>

<p align="center">
  <a href="docs/images/acesso-mobile.png"><img src="docs/images/acesso-mobile-tela.png" width="32%" alt="Aba Acesso a 375 px"></a>
  <a href="docs/images/operacao-mobile.png"><img src="docs/images/operacao-mobile-tela.png" width="32%" alt="Aba Operação a 375 px"></a>
  <br>
  <sub>Abas Acesso e Operação a 375 px. Dados sintéticos. Clique para ver a página inteira.</sub>
</p>

<p align="center">
  <a href="docs/images/programacao-desktop.png"><img src="docs/images/programacao-desktop-tela.png" width="49%" alt="Aba Programação GTFS da v0.2.0"></a>
  <a href="docs/images/laboratorio-desktop.png"><img src="docs/images/laboratorio-desktop-tela.png" width="49%" alt="Laboratório espacial da v0.2.0"></a>
  <br>
  <sub>Programação GTFS e laboratório espacial da v0.2.0 a 1280 px. Dados sintéticos.</sub>
</p>

- [Acesso e cenários no desktop](docs/images/acesso-desktop.png) e [no celular](docs/images/acesso-mobile.png).
- [Operação no desktop](docs/images/operacao-desktop.png) e [no celular](docs/images/operacao-mobile.png).
- [Programação GTFS](docs/images/programacao-desktop.png) e [laboratório espacial](docs/images/laboratorio-desktop.png) da v0.2.0.
- [Registro de verificação](VERIFICACAO_AMBIENTE.md), [auditoria](docs/AUDITORIA_V02.md) e [entregas v0.3–v0.6](docs/16_ENTREGAS_V03_V06.md).

---

## 🚀 Aplicações

- Ensino de sistemas de informação de transporte: linha, itinerário, modelo, viagem datada, execução e acesso.
- Referência de implementação da semântica temporal GTFS e de medição de acesso pela rede caminhável.
- Base para um piloto acadêmico com GTFS autorizado, malha viária e população reais.
- Exemplo de governança de dados públicos: natureza da evidência, decisão humana, separação de funções e supressão de células pequenas.

---

## 🔭 Visão de Longo Prazo

```mermaid
flowchart LR
    atual["v0.7.0 (atual)<br/>IBGE · GeoSampa · OSM em 2 distritos"] --> carga["Carga real restante<br/>GTFS SPTrans · Olho Vivo"] --> a1["A1 real por distrito<br/>comparado ao IPTC"] --> escala["PostGIS e AVL<br/>com map matching"] --> serie["Série longitudinal<br/>modelos e cenários"]
```

| Etapa | Detalhe |
|---|---|
| v0.7.0 | Plataforma testada; dados territoriais reais em Parelheiros e Marsilac (atual) |
| Carga real | IBGE, GeoSampa e OSM já carregados em dois distritos; falta o GTFS oficial (login do autor) e o validador MobilityData |
| A1 real | Por distrito (Parelheiros/Marsilac), comparado ao IPTC, sem forçar igualdade |
| Escala | PostGIS e índice espacial quando a rede real exigir ([ADR-003](docs/adr/ADR-003-rede-caminhavel-sem-postgis.md)); AVL autorizado com map matching |
| Série longitudinal | Modelos que superem os baselines nas mesmas dobras; cenários com custo e demanda |

---

## 🗺️ Roadmap

- **F0 — Protótipo e requisitos** ✅ Concluída — v0.1.0, 19 testes.
- **F1 — Programação GTFS auditável** ✅ Concluída — v0.2.0, 29 testes.
- **F2 — Correções do parecer final (C07, C09, C11/C27)** ✅ Concluída — v0.2.1, 61 testes.
- **F3 — ETL, território, Olho Vivo** 🟡 Parcial — v0.3.0; código pronto, dados reais bloqueados (termos/token).
- **F4 — Rede caminhável e indicadores** 🟡 Parcial — v0.4.0 com demo sintética; PostGIS adiado.
- **F5 — Governança P07–P11** ✅ Concluída no escopo do protótipo — v0.5.0; sem TLS/retenção e sem map matching.
- **F6 — Simulação e previsão** 🟡 Parcial — v0.6.0; só baselines, sem modelo treinado.
- **F7 — Carga e validação com dados reais** 🟡 Parcial — v0.7.0: Censo 2022, GeoSampa e OSM carregados em dois distritos; GTFS e Olho Vivo bloqueados por login do autor.

### Roadmap futuro (a implementar)

Fases planejadas depois da v0.6.0, em ordem de dependência. Nada abaixo está implementado. Cada fase só é considerada concluída com código, migration, testes, documentação e evidência de execução registrada em `VERIFICACAO_AMBIENTE.md`.

| Fase | Escopo | Depende de | Critério de pronto |
|---|---|---|---|
| **F7 — Dados reais** (v0.7, parcial) | **Feito:** IBGE, GeoSampa e OSM em Parelheiros/Marsilac. **Falta:** GTFS oficial da SPTrans (termos aceitos) carregado pelo ETL; validador MobilityData; população do IBGE (Censo 2022) e limites do GeoSampa; malha de pedestres do OSM com atribuição ODbL | Autorização e aceite de termos pelo autor | Execuções `CURATED`; relatório do validador anexado; % de C07 com distância medida; A1 real por distrito, com Parelheiros e Marsilac comparados ao IPTC sem forçar igualdade |
| **F8 — GIS em escala** (v0.8) | PostGIS opt-in via Docker Compose, índice espacial para *snapping*, projeção métrica SIRGAS 2000 / UTM 23S, comparação com o cálculo esférico | F7 (rede real) e Docker disponível | Suíte passando nos dois backends; A1 municipal em menos de 30 s (critério do ADR-003) |
| **F9 — Operação observada** (v0.9) | Coleta autorizada da API Olho Vivo; *map matching* GPS → viagem datada (C12 → C09/C11) com incerteza; tolerância de pontualidade aprovada pelo gestor; O2, O3 e O4 com dados reais | Token Olho Vivo e acordo de uso | Eventos conciliados × não conciliados reportados; Q2 publicado junto de O1/O2 |
| **F10 — Indicadores restantes** (v0.10) | A6 custo × renda (C33, pesquisa autorizada), A7 segurança viária no entorno (C34, fonte oficial georreferenciada), A8 destinos essenciais (C22 + roteamento caminhada–ônibus–caminhada), órgão gestor (C01) e demanda agregada (C13) | F7 e fontes autorizadas | Cada indicador com ficha C23, fixture calculada à mão e `NOT_CALCULABLE` quando a fonte faltar |
| **F11 — GTFS completo** | `frequencies.txt` com `exact_times=1`, `transfers.txt`, `pathways.txt` e tarifas | — | Testes de importação para cada arquivo; nenhum horário-modelo tratado como partida real |
| **F12 — Uso público seguro** | TLS, rotação de chaves, política de retenção, revisão LGPD, limite de taxa compartilhado, painel público agregado; Linux, Docker e CI verificados | Decisão de implantação e custo autorizados | Checklist de segurança aprovado; nenhuma informação pessoal exposta; CI verde |
| **F13 — Apoio à decisão avançado** | Previsão de demanda/ETA que supere os baselines nas mesmas dobras; cenários de frota com demanda, custo operacional e capacidade | Série longitudinal real (≥ 12 meses recomendado) | Métricas fora da amostra, calibração e estabilidade por região; cenários continuam rotulados como simulação |

Decisões pendentes do autor, que destravam o roadmap: escolha da licença do código, aceite dos termos do GTFS SPTrans, pedido do token Olho Vivo e reconferência online da série IPTC distrital. O passo a passo com comandos está em [🏁 Como finalizar o projeto](#-como-finalizar-o-projeto-checklist-executável).

---

## 🕓 Histórico e Mudanças

| Versão | Data | O que mudou |
|---|---|---|
| `0.1.0` | 18/11/2026 | API, SQLite, indicadores SPTrans transcritos, rede sintética, importador básico, laboratório espacial, 19 testes |
| `0.2.0` | 18/11/2026 | Auditoria por snapshot, consulta GTFS paginada, ZIP reprodutível, mapa local, 29 testes |
| `0.2.1` | 02/12/2026 | Migrations, C07, C09, C11/C27, C18/C19/C23/C30, API v2, aba Operação, 61 testes |
| `0.3.0` | 02/12/2026 | ETL raw → curado com quarentena e manifest, C03/C28, cliente Olho Vivo e C12, CLI |
| `0.4.0` | 02/12/2026 | Rede caminhável C21/C29, A1/A2/A3, A5/O2/O3/O4/Q3, exportações, aba Acesso, ADR-003 |
| `0.5.0` | 02/12/2026 | RBAC com chaves PBKDF2, C14/C15/C16/C24/C32, fluxo P07–P11, A4, G1, ADR-004 |
| `0.6.0` | 02/12/2026 | Cenário de frota exato com Pareto, harness de baselines de previsão; 79 testes |
| `0.7.0` | 15/12/2026 | Dados reais (IBGE, GeoSampa, OSM) em Parelheiros e Marsilac; A1C/L1R; índice espacial; migration 0006; 85 testes |

Detalhes em [CHANGELOG.md](CHANGELOG.md).

---

## 🔮 Próximos Passos

**Concluídos nesta versão ✅**
- Todas as entregas do plano (v0.2.1 a v0.6.0) implementadas, com dados sintéticos.
- Dados reais territoriais conectados e reproduzíveis (v0.7.0), com 85 testes.

**Dependem de terceiros**
- Aceite dos termos e download do GTFS oficial pelo canal de desenvolvedores da SPTrans.
- Token individual da API Olho Vivo e confirmação de limites de uso.
- Bases IBGE (Censo 2022, grade estatística), GeoSampa e OSM com licença e atribuição verificadas.
- Reconferência online dos recortes distritais da série IPTC.

**Próximos técnicos**
- Rodar o validador MobilityData no feed real e medir carga (tempo, memória, % de C07 medida).
- Índice espacial para *snapping* e avaliação de PostGIS conforme o critério do ADR-003.
- Map matching AVL → C09/C11 com incerteza; TLS e política de retenção antes de qualquer implantação.
- Executar e documentar Linux, Docker e CI.

---

## 🏁 Como finalizar o projeto (checklist executável)

O código está pronto para receber dados reais. O que falta depende de decisões e autorizações do autor. Cada passo abaixo usa comandos que já existem no repositório.

| # | Passo | Responsável | Como fazer | Critério de pronto |
|---|---|---|---|---|
| 1 | Decidir a licença do código | Autor | ✅ Concluído: MIT, arquivo `LICENSE` versionado | Arquivo `LICENSE` versionado |
| 2 | Obter o GTFS oficial da SPTrans | Autor | Cadastro no portal de desenvolvedores da SPTrans, leitura e aceite dos termos, download do ZIP | Termos e data de acesso registrados; ZIP fora do git |
| 3 | Carregar o GTFS real | Técnico | `python scripts/sigtp_cli.py etl-gtfs SPTrans.zip --source "SPTrans GTFS <data>" --license internal_only` | Execução `CURATED` (ou quarentena lida e resolvida) |
| 4 | Validar com ferramenta oficial | Técnico | Rodar o MobilityData GTFS Validator no mesmo ZIP e anexar o relatório | Divergências documentadas |
| 5 | Gerar viagens datadas de um mês | Técnico | `python scripts/materialize.py <feed_id> --from AAAA-MM-01 --to AAAA-MM-30` | Tempo e memória medidos; % de C07 com distância medida |
| 6 | Território e população reais | Técnico | Converter limites distritais (GeoSampa) e grade/setores (IBGE, Censo 2022) para GeoJSON EPSG:4326; `sigtp_cli.py register-source ... --nature REAL_PUBLICADO`; `load-zones` e `load-population` | Zonas e estratos `CURATED`, com ano de malha e fonte |
| 7 | Rede caminhável real | Técnico | Exportar a malha de pedestres (OSM, com atribuição ODbL) como LineStrings GeoJSON; `sigtp_cli.py load-walk ...` | Relatório de componentes revisado; barreiras conferidas |
| 8 | A1 real | Técnico | `sigtp_cli.py access --territory SP --zone-version <v> --network-id <rede> --feed <feed_id> --date <dia útil> --persist --report a1_sp.md` | A1 por município e para Parelheiros/Marsilac, com sensibilidade; comparado ao IPTC sem forçar igualdade |
| 9 | Olho Vivo (opcional) | Autor | Obter o token; definir `SPTRANS_OLHOVIVO_TOKEN` só no ambiente local; `sigtp_cli.py register-source SRC_AVL ... --nature REAL_OBSERVADO`; `olhovivo-collect --source-id SRC_AVL` | Coleta mínima autorizada; nenhum token no git |
| 10 | Reconferir a série IPTC | Autor | Abrir os relatórios SPTrans 2023/2024 e confirmar Parelheiros e Marsilac | Data da conferência anotada em `datasets/observed` |
| 11 | Linux, Docker e CI | Técnico | `bash scripts/run_linux.sh`; `docker compose up --build`; disparar o workflow manual | Os três executados e registrados em `VERIFICACAO_AMBIENTE.md` |
| 12 | Apresentação de 09/12/2026 | Autor | Seguir `docs/11_APRESENTACAO_10_MIN.md`; ter as capturas de `docs/images` como plano B | Demo de 10 min ensaiada |

Antes de qualquer implantação pública: TLS, retenção de dados, rotação de chaves e revisão de LGPD (ADR-004). Nada disso é necessário para o uso acadêmico local.

---

## ▶️ Como rodar localmente

**Pré-requisitos:** Python 3.10+. Para os testes de interface, também `pip install playwright` e `python -m playwright install chromium`; sem o navegador, esses testes são pulados.

```bash
python -m pip install -r backend/requirements-dev.txt

# servidor: aplica migrations (com backup se houver banco antigo) e carrega as demos
python -m uvicorn sigtp.api:app --app-dir backend --host 127.0.0.1 --port 8000
# → http://127.0.0.1:8000 (painel) · http://127.0.0.1:8000/docs (OpenAPI)

python -m pytest -q                                    # 85 testes

# demos determinísticas
python scripts/build_demo_v02.py                       # GTFS e execuções sintéticas
python scripts/build_demo_v04.py                       # território, população e rede sintéticos

# CLI operacional (v0.3–v0.6)
python scripts/sigtp_cli.py etl-gtfs datasets/demo/demo_v02_gtfs_sintetico.zip --source "Demo" --synthetic
python scripts/sigtp_cli.py access --territory DEMO --zone-version demo-v0.4 --network-id DEMO_WALK_V04 \
       --feed DEMO_V02_SINTETICO --date 2026-12-01 --report relatorio_a1.md
python scripts/sigtp_cli.py scenario --territory DEMO --zone-version demo-v0.4 --network-id DEMO_WALK_V04 \
       --feed DEMO_V02_SINTETICO --date 2026-12-01 --fleet 8
python scripts/sigtp_cli.py actor-create "Gestora de teste" --role gestor     # mostra a chave uma única vez
python scripts/sigtp_cli.py olhovivo-collect --source-id SRC_AVL              # sem token: BLOCKED_BY_CONFIGURATION
python scripts/sigtp_cli.py backup

# dados REAIS de Parelheiros e Marsilac (v0.7.0; sem login; banco separado, fora do repositório e do Drive)
python -m pip install -r backend/requirements-geo.txt
python scripts/download_real_inputs.py --dir "D:/pasta/sigtp-real"        # IBGE, GeoSampa e OSM (SHA-256 no final)
python scripts/prepare_ibge_sp.py      --out "D:/pasta/sigtp-real"        # distritos e população do Censo 2022
python scripts/prepare_focal_sp.py     --dir "D:/pasta/sigtp-real"        # setores, rede de pedestres e pontos do recorte
python scripts/run_real_pipeline.py    --dir "D:/pasta/sigtp-real" --db "D:/pasta/sigtp_real.sqlite3" --fresh

# dados próprios (com direitos verificados)
python scripts/sigtp_cli.py register-source SRC_MALHA --producer "..." --title "..." --nature PROXY_DERIVADO
python scripts/sigtp_cli.py load-walk rede.geojson --network-id REDE_X --territory SP --version 2026 --source-id SRC_MALHA
```

No painel: na aba **Operação v0.2**, consulte 01/12/2026, em que a viagem noturna termina no dia civil seguinte. Na aba **Acesso e cenários**, troque a data para 05/12 (sábado), o limiar ou a frota.

| Ambiente | Comando | Verificado nesta revisão |
|---|---|---|
| Windows | `python -m uvicorn ...` ou `scripts/run_windows.ps1` | Sim |
| Linux / macOS | `bash scripts/run_linux.sh` | Não |
| Docker | `docker compose up --build` | Não |
| CI | `.github/workflows/tests.yml` (manual) | Não |

### 🌐 API

| Grupo | Rotas principais |
|---|---|
| Preservadas (v0.1–v0.2.0) | `/api/health`, `/api/meta`, `/api/feeds`, `/api/observed`, `/api/demo/*`, `/api/network/{feed}/*` |
| Domínio (v0.2.1) | `/api/v2/feeds/{feed}/itineraries`, `/api/v2/itineraries/{id}`, `/trip-models`, `/instances`, `/api/v2/instances/{id}`, `/operations`, `/quality`, `POST /materialize` |
| Registro | `/api/v2/indicators`, `/sources`, `/classes`, `/rules`, `/questions`, `/indicators/q1`, `/indicators/q3` |
| Dados (v0.3) | `/api/v2/etl/runs`, `/api/v2/territory/{t}/zones.geojson`, `/api/v2/integrations/olhovivo` |
| Acesso e métricas (v0.4) | `/api/v2/access`, `/access/equity`, `/access/sensitivity`, `/access/export` (CSV/GeoJSON), `/walk-networks`, `/walk-networks/{id}.geojson`, `/api/v2/feeds/{feed}/metrics` |
| Governança (v0.5, `X-API-Key`) | `POST /api/v2/occurrences`, `/occurrences/{id}/status`, `/actions`, `/actions/{id}/decision`, `/start`, `/complete`, `/verify`, `/evidences`, `/assessments`, `/executions`; públicos: `/occurrences/summary`, `/indicators/a4`, `/indicators/g1` |
| Simulação e previsão (v0.6) | `/api/v2/scenarios/frequency`, `/api/v2/forecast/baselines` |

---

## 📁 Estrutura do repositório

```text
SIGTP-Smart-City/
├── backend/
│   ├── sigtp/
│   │   ├── migrations/     # 0001–0005 (baseline, domínio, ETL, rede/acesso, governança)
│   │   ├── api*.py         # api, api_v2, api_analytics, api_gov
│   │   ├── gtfs.py · itinerary.py · materialize.py · execution.py  # v0.2.1
│   │   ├── etl.py · territory.py · olhovivo.py  # v0.3
│   │   ├── walknet.py · access.py · opsmetrics.py  # v0.4
│   │   ├── governance.py · scenario.py · forecast.py  # v0.5 e v0.6
│   │   └── indicators.py · catalog.py · migrate.py · db.py · seed.py  # base comum
│   └── tests/              # 85 testes
├── frontend/               # painel web e Leaflet local
├── datasets/
│   ├── demo*/              # demonstrações sintéticas determinísticas
│   ├── observed/           # indicadores SPTrans transcritos
│   └── manifests/          # catálogo de fontes
├── scripts/                # demos, importação, materialização, ingestão, CLI, matriz
├── docs/                   # spec, métodos, auditoria, ADRs, dicionário, plano, imagens
├── .github/workflows/      # CI
└── compose.yaml · Dockerfile · Makefile · pytest.ini · CHANGELOG.md · LICENSE
```

Não versionado (ver [`.gitignore`](.gitignore)): `runtime/` (banco, backups, snapshots raw e manifests), feeds de terceiros, segredos (`.env`, tokens), o documento acadêmico em Word e as notas de trabalho locais do autor.

---

## 📚 Documentação

| Documento | Conteúdo |
|---|---|
| [docs/17_DADOS_REAIS.md](docs/17_DADOS_REAIS.md) | Dados reais (v0.7.0): fontes, datas, SHA-256, licenças, resultados, limites e o que depende do autor |
| [docs/resultados/acesso_real_parelheiros_marsilac.md](docs/resultados/acesso_real_parelheiros_marsilac.md) | Relatório gerado: A1C e L1R por distrito |
| [docs/16_ENTREGAS_V03_V06.md](docs/16_ENTREGAS_V03_V06.md) | Item a item das entregas v0.3–v0.6, verificação e pendências |
| [docs/AUDITORIA_V02.md](docs/AUDITORIA_V02.md) | Baseline, lacunas, decisões e rastreabilidade (com adendo v0.6) |
| [ADR-001](docs/adr/ADR-001-persistencia-e-migrations.md) · [ADR-002](docs/adr/ADR-002-mapeamento-gtfs-dominio.md) · [ADR-003](docs/adr/ADR-003-rede-caminhavel-sem-postgis.md) · [ADR-004](docs/adr/ADR-004-governanca-rbac.md) · [ADR-005](docs/adr/ADR-005-dados-reais-fora-do-repositorio.md) | Migrations; GTFS → domínio; rede caminhável sem PostGIS; governança e RBAC |
| [docs/15_DICIONARIO_DADOS_V02.md](docs/15_DICIONARIO_DADOS_V02.md) | Campos e regras das tabelas v0.2–v0.5 |
| [docs/MATRIZ_RASTREABILIDADE_V02.csv](docs/MATRIZ_RASTREABILIDADE_V02.csv) | C01–C34, Q01–Q15, indicadores e R01–R16 com status (gerada do catálogo) |
| [docs/14_PLANO_V03_V06.md](docs/14_PLANO_V03_V06.md) | Plano com dependências, critérios e estado atualizado |
| [docs/architecture/ER_DIAGRAM.md](docs/architecture/ER_DIAGRAM.md) | Modelo relacional v0.1, v0.2.1 e acréscimos v0.3–v0.5 |
| [docs/03_METODOS_INDICADORES.md](docs/03_METODOS_INDICADORES.md) | Fórmulas e interpretação |
| [docs/11_APRESENTACAO_10_MIN.md](docs/11_APRESENTACAO_10_MIN.md) | Roteiro da apresentação |
| [docs/01](docs/01_ESPECIFICACAO_FUNCIONAL.md) · [02](docs/02_ARQUITETURA_E_DADOS.md) · [04](docs/04_FONTES_E_PROCEDENCIA.md) · [05](docs/05_QUALIDADE_E_TESTES.md) · [06](docs/06_SEGURANCA_LGPD.md) · [07](docs/07_PLANO_CIENTIFICO.md) · [09](docs/09_EVOLUCAO_PRODUTO.md) · [13](docs/13_AUDITORIA_FASE3.md) | Especificação, arquitetura, fontes, qualidade, LGPD, plano científico, evolução, fase 3 |
| [VERIFICACAO_AMBIENTE.md](VERIFICACAO_AMBIENTE.md) · [CHANGELOG.md](CHANGELOG.md) | Comandos e resultados por versão; histórico detalhado |

---

## ⚠️ Limitações

- **Sem dados reais operacionais.** Há dados territoriais reais só em Parelheiros e Marsilac (v0.7.0); horários (GTFS) e execução (Olho Vivo) não foram obtidos. As demonstrações continuam sintéticas, o sistema recusa execução sintética em feed real e a previsão recusa série sintética sem rótulo.
- **Rodada real parcial:** o acesso é a *ponto cadastrado* (A1C), sem oferta; a rede do OSM não tem barreiras e tem 296 componentes; população no centróide do setor; cadastro atual × Censo 2022 × série 2023–2024 são datas diferentes. Detalhes em [docs/17_DADOS_REAIS.md](docs/17_DADOS_REAIS.md).
- **A1 é um proxy local restrito a ônibus.** A população fica no centróide da zona, sem desagregação intrazona, e a acessibilidade física das calçadas não é inferida. Não é o 11.2.1, e não foi calculado com dados reais.
- **Parâmetros do protótipo ainda não calibrados com dados reais:**
  - tolerâncias de *snapping* de 60 m (C07) e de 100 m (acesso);
  - margem de ambiguidade de 5 m;
  - cobertura mínima de 80 %;
  - tolerância do O2, marcada como não aprovada.
- **Escala:** o *snapping* por varredura e o Dijkstra em Python servem para a demo; a cidade inteira exige índice espacial (ADR-003).
- **Segurança:** sem TLS, rotação automática de chaves ou retenção automatizada. O limite de taxa fica em memória.
- **Não implementado:**
  - indicadores A6, A7 e A8 e as classes C01, C13, C22, C33 e C34;
  - map matching AVL;
  - suporte a `frequencies.txt` e `transfers.txt`;
  - modelos de ML e RAG.
- **Não verificado nesta revisão:** Linux, Docker, CI, chamadas reais à API Olho Vivo e reconferência online da série SPTrans.

---

## Status

**🟡 Em desenvolvimento — v0.7.0.** Todas as entregas do plano estão implementadas e cobertas por 85 testes aprovados. Os dados territoriais reais (IBGE, GeoSampa, OSM) estão conectados em Parelheiros e Marsilac; o A1 real aguarda o GTFS da SPTrans e a API Olho Vivo, que exigem login e aceite de termos pelo autor.

---

## Contexto / Observações

Projeto acadêmico e peça de portfólio do autor, desenvolvido no curso de extensão de Cidades Inteligentes da UFSCar. **Não é afiliado à SPTrans, à Prefeitura de São Paulo nem a operadoras.** Os indicadores atribuídos à SPTrans são transcrições de relatórios públicos e não foram reproduzidos de forma independente. Todas as demonstrações são fictícias, e os resultados de cenário são simulações para discussão, não recomendações. O repositório não inclui GTFS de terceiros, dados pessoais, credenciais nem o documento acadêmico em Word.

---

## 🔗 Projetos Relacionados

| Projeto | Relação |
|---|---|
| [BuildingEdge BMS Lab](https://github.com/Yuri-Fernando/BuildingEdge-BMS-Lab) | Telemetria e observabilidade de infraestrutura urbana/predial |
| [Industrial Control Lab](https://github.com/Yuri-Fernando/Industrial-Control-Lab) | Controle e integração de dados operacionais |
| [ReconPilot AI](https://github.com/Yuri-Fernando/reconpilot-ai) | Importação determinística e rastreabilidade de decisões |

---

## 🤖 Autor

**Yuri Fernando Dubbern**

Engenharia Elétrica · Ciência da Computação · Inteligência Artificial ·
Sistemas Embarcados · Projeto de Hardware · Pesquisa e Desenvolvimento

[LinkedIn](https://www.linkedin.com/in/yuridubbern) · [GitHub](https://github.com/Yuri-Fernando) · [Lattes](http://lattes.cnpq.br/7151392692642166) · [Linktree](https://linktr.ee/yuri.f.dubbern)

---

## Licença

MIT — ver [LICENSE](LICENSE).
