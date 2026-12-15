# Plano implementável v0.3 → v0.6 (após a Entrega 1)

Prioridade até 09/12/2026: **v0.2.1 estável, offline e demonstrável**. Nada abaixo é pré-requisito da apresentação. Cada incremento só é declarado concluído com código, migration, testes, documentação, CHANGELOG e evidência de execução.

## Grafo de dependências

```
v0.2.1 (feito) ──► v0.3 dados reais ──► v0.4 GIS/PostGIS + A1 ──► v0.5 operação/governança ──► v0.6 ML/otimização
                     │  GTFS oficial          │ rede caminhável            │ AVL autorizado            │ série longitudinal
                     │  IBGE/GeoSampa/OSM     │ população alocada          │ RBAC, workflows           │ baseline ingênuo
                     └─ bloqueio: licença     └─ bloqueio: v0.3            └─ bloqueio: token/acordo    └─ bloqueio: dados v0.5
```

## v0.3 — Dados reais e ETL (Entrega 2)

| # | Tarefa | Depende de | Critério de aceite | Estado |
|---|---|---|---|---|
| 3.1 | Obter o GTFS oficial SPTrans pelo canal do desenvolvedor, registrar termos, data de acesso e SHA-256 | decisão humana sobre termos | arquivo fora do git; `data_sources` com licença e data real; nenhum espelho de terceiros | **BLOQUEADO**: aceite de termos pelo autor |
| 3.2 | Camadas raw (imutável) → staged → validated → curated com manifest | 3.1 | reexecução idempotente; quarentena de linhas rejeitadas com motivo; manifest com hash por arquivo | a fazer |
| 3.3 | Validação com ferramenta oficial (MobilityData GTFS Validator) em paralelo à validação própria | 3.1 | relatório do validador anexado ao snapshot; divergências documentadas | a fazer |
| 3.4 | Carga do feed real e materialização de 1 mês | 3.2 | `import_gtfs.py` + `materialize.py` sem erro; tempo e memória medidos; contagem de itinerários/variantes e % de C07 com distância medida | a fazer |
| 3.5 | Cliente Olho Vivo (token via env, sessão, limites, backoff, cache) | registro de token | sem token: fixtures gravadas + status `BLOCKED_BY_CONFIGURATION`; com token: coleta mínima autorizada, nunca em git | **BLOQUEADO**: token |
| 3.6 | IBGE (Censo 2022, grade estatística), limites municipais/distritais (GeoSampa), OSM com atribuição ODbL | — | CRS e ano de malha registrados; C03 com geometria e versão; C28 por dimensão/categoria sem somar estratos sobrepostos | a fazer |
| 3.7 | Série publicada: manter 2023/2024 comparáveis e 2025 em grupo próprio | — | teste de preservação da série continua verde | feito na v0.2.1 |

## v0.4 — GIS e indicadores reprodutíveis (Entrega 3)

| # | Tarefa | Depende de | Critério de aceite |
|---|---|---|---|
| 4.1 | PostgreSQL/PostGIS opt-in (Compose profile), migrations equivalentes; caminho SQLite demo preservado | v0.2.1 | suíte roda nos dois backends; índices GiST só onde medido |
| 4.2 | Rede caminhável C21/C29 a partir de OSM/GeoSampa com ferramenta verificada (ex.: OSMnx/pgRouting) | 3.6, 4.1 | componentes desconectados reportados; snapping de paradas validado; comprimento em metros |
| 4.3 | **A1**: menor caminho ≤ 500 m até parada ativa com ≥ 1 partida na data/faixa; população ponderada, deduplicada, não alocáveis reportados | 3.4, 3.6, 4.2 | fixture calculada à mão confere; análise de sensibilidade (400/500/600 m); nunca rotulado 11.2.1 |
| 4.4 | A2, A3, A5 (programado e observado separados), O1–O4 com percentis de método explícito | 4.3, v0.5 para observados | denominadores e contagens no resultado C18/C30 |
| 4.5 | Painel GIS: município/distritos, Parelheiros/Marsilac, áreas não avaliadas, exportação CSV/GeoJSON com proveniência | 4.3 | nenhuma camada identifica pessoas; L1/L2 e A1 em painéis distintos |

## v0.5 — Operação, qualidade e intervenções (Entrega 4)

| # | Tarefa | Depende de | Critério de aceite |
|---|---|---|---|
| 5.1 | Ingestão AVL autorizada (C12), map matching, conciliação com C09; eventos não conciliados separados | 3.5 | Q2 reportado junto de O1/O2; sem inferência de desembarque/ocupação |
| 5.2 | RBAC (perfis do Word, seção 4.1), segredos via env, rate limit, logs minimizados, retenção, backup/restore | — | escrita HTTP só autenticada; testes de autorização por perfil |
| 5.3 | Formulários C14 (vistoria), C15 (ocorrência), C16 (ação), C24 (evidência com hash), C32 (ator) e workflow P07–P11 com revisão humana | 5.2 | A4 e G1 calculáveis em fixture; decisões auditadas em C20 |
| 5.4 | Simulação de cenário em namespace próprio | — | nunca altera a rede real; rótulo persistente |

## v0.6+ — ML, otimização, produto (Entrega 5)

Só com série longitudinal real (≥ 12 meses recomendado). Baseline ingênuo e sazonal, split temporal sem vazamento, MAE/RMSE/quantis/calibração, estabilidade por região, drift. Otimização (OR-Tools/Pyomo) com frota, orçamento, cobertura e equidade; Pareto e sensibilidade; nunca aplicar mudança real sem gestor. RAG opcional apenas sobre indicadores rastreáveis, SQL somente leitura parametrizado. Sem custo de nuvem ou deploy sem autorização.

## Backlog técnico herdado da v0.2.1

- `frequencies.txt` de ônibus é recusado. Suporte exato (`exact_times=1`) pode virar C25 expandido na v0.3.
- `transfers.txt`, `pathways.txt` e tarifas ignorados (listados no relatório).
- Vigência própria de linha/ponto (C04/C06) ainda é a do snapshot.
- Interpolação de horários intermediários ausentes não é feita (`not_provided`). Se necessária, como estimativa rotulada.
- Desempenho da suíte no Google Drive (~4–6 min) é E/S do Drive; em disco local é muito mais rápido.


## Atualização de 02/12/2026 — estado após a v0.6.0

| Tarefa | Estado | Evidência |
|---|---|---|
| 3.1 GTFS oficial | **BLOQUEADO** (aceite de termos) | caminho ETL pronto: `sigtp_cli.py etl-gtfs` |
| 3.2 raw → validado → curado + manifest + quarentena | Feito (v0.3.0) | `etl.py`, testes |
| 3.3 Validador oficial | Pendente | requer ferramenta externa |
| 3.4 Carga e materialização do feed real | Pendente (depende de 3.1) | — |
| 3.5 Olho Vivo | Implementado, **BLOCKED_BY_CONFIGURATION** | `olhovivo.py`, teste com transporte falso |
| 3.6 Território C03/C28 | Feito com dados sintéticos (v0.3.0) | `territory.py` |
| 4.1 PostGIS | **Adiado** | ADR-003 |
| 4.2 Rede caminhável | Feito com rede sintética (v0.4.0) | `walknet.py` |
| 4.3 A1 | Feito (v0.4.0), oráculo manual | `access.py` |
| 4.4 A2, A3, A5, O1–O4 | Feito (v0.4.0) | `access.py`, `opsmetrics.py` |
| 4.5 Painel GIS + exportação | Feito (v0.4.0) | aba "Acesso e cenários" |
| 5.1 AVL e map matching | Parcial: armazenamento C12, sem map matching | — |
| 5.2 RBAC, segredos, limite de taxa, backup | Feito (v0.5.0); sem TLS/retenção | ADR-004 |
| 5.3 C14/C15/C16/C24/C32 + P07–P11 | Feito (v0.5.0) | `governance.py` |
| 5.4 Simulação separada | Feito (v0.6.0) | `scenario.py` |
| v0.6 ML | Só harness de baselines; sem modelo (sem série real) | `forecast.py` |

Detalhes: `docs/16_ENTREGAS_V03_V06.md`.


## Atualização de 15/12/2026 — F7 (dados reais) parcial

| Tarefa | Estado |
|---|---|
| 3.6 Território C03/C28 reais | **Feito** para os 96 distritos e 506 setores focais (IBGE Censo 2022) |
| 4.2 Rede caminhável real | **Feita** para Parelheiros/Marsilac (OSM, 296 componentes; sem barreiras) |
| 4.3 Acesso real | **Parcial**: A1C/L1R com cadastro de pontos; **A1** aguarda o GTFS |
| Índice espacial do *snapping* | **Feito** (grade); PostGIS segue adiado |
| 3.1 GTFS oficial / 3.5 Olho Vivo | **Bloqueado**: login de desenvolvedor da SPTrans (ação do autor) |
| 3.3 Validador MobilityData | Pendente (depende do GTFS) |
| Cidade inteira | Pendente: carga de ~100 mil setores e banco espacial |

Detalhes e comandos: `docs/17_DADOS_REAIS.md`.
